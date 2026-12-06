#!/usr/bin/env python3
"""Run the OpenXOntology external-evidence discovery agent once.

The worker is intentionally independent from the static workbench.  It reads only
allow-listed structured endpoints, stores article metadata (never publisher body
content), evaluates a proposed class against the pinned ontology snapshots and
emits a review batch.  It does not approve an instance or mutate the operational
workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, MutableMapping, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "discovery-agent.json"
DEFAULT_STATE = ROOT / "data" / "discovery" / "state.json"
DEFAULT_OUTPUT_DIR = ROOT / "data" / "discovery" / "inbox"
DEFAULT_BASE_ONTOLOGY = ROOT / "ontology" / "OpenXOntology.ttl"
DEFAULT_APPLICATION_ONTOLOGY = ROOT / "ontology" / "OpenXApplicationOntology.ttl"
DEFAULT_OPERATIONAL_SEED = ROOT / "data" / "operational_instance_seed.json"

BATCH_KIND = "ontology-discovery-proposal-batch"
BATCH_SCHEMA_VERSION = "1.0.0"
STATE_KIND = "ontology-discovery-agent-state"
STATE_SCHEMA_VERSION = "1.1.0"
FINGERPRINT_VERSION = "SituationFrame-v1"
IDENTITY_SCOPE = "OperationalSituationPattern"
ALLOWED_ENDPOINT = ("https", "api.gdeltproject.org", "/api/v2/doc/doc")

DOMAIN_NS = "http://ontology.asam.net/ontologies/Domain#"
CORE_NS = "http://ontology.asam.net/ontologies/Core#"

EU_SOURCE_COUNTRIES = (
    "austria", "belgium", "bulgaria", "croatia", "cyprus", "czechrepublic",
    "denmark", "estonia", "finland", "france", "germany", "greece",
    "hungary", "ireland", "italy", "latvia", "lithuania", "luxembourg",
    "malta", "netherlands", "poland", "portugal", "romania", "slovakia",
    "slovenia", "spain", "sweden",
)

TRACKING_PARAMETERS = {"fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid"}
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
TAG_RE = re.compile(r"<[^>]*>")
SPACE_RE = re.compile(r"\s+")


class DiscoveryAgentError(RuntimeError):
    """A deterministic configuration, input or collection failure."""


def read_json(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise DiscoveryAgentError("JSON root must be an object: {}".format(path))
    return value


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".{}-".format(path.name), suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def utc_iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_now(value: Optional[str]) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    candidate = value.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(candidate)
    if parsed.tzinfo is None:
        raise DiscoveryAgentError("--now must include an explicit timezone")
    return parsed


def clean_text(value: Any, limit: int = 900) -> str:
    text = html.unescape(str(value or ""))
    text = TAG_RE.sub(" ", text)
    text = CONTROL_RE.sub(" ", text)
    return SPACE_RE.sub(" ", text).strip()[:limit]


def canonical_source_uri(value: str) -> str:
    parsed = urllib.parse.urlsplit(clean_text(value, 4096))
    if parsed.scheme.lower() != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise DiscoveryAgentError("publisher URL must be credential-free HTTPS")
    port = "" if parsed.port in (None, 443) else ":{}".format(parsed.port)
    netloc = "{}{}".format(parsed.hostname.lower(), port)
    retained = []
    for key, item in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
        lowered = key.lower()
        if lowered.startswith("utm_") or lowered in TRACKING_PARAMETERS:
            continue
        retained.append((key, item))
    retained.sort()
    query = urllib.parse.urlencode(retained, doseq=True)
    return urllib.parse.urlunsplit(("https", netloc, parsed.path or "/", query, ""))


def _imul32(left: int, right: int) -> int:
    return (left * right) & 0xFFFFFFFF


def stable_fingerprint_token(value: str) -> str:
    """Match the workbench's four-slot ``Math.imul``/UTF-16 token."""
    hashes = [0x811C9DC5, 0x9E3779B9, 0x85EBCA6B, 0xC2B2AE35]
    primes = [0x01000193, 0x85EBCA77, 0xC2B2AE3D, 0x27D4EB2F]
    encoded = value.encode("utf-16-le", errors="surrogatepass")
    for offset in range(0, len(encoded), 2):
        code = encoded[offset] | (encoded[offset + 1] << 8)
        for index in range(4):
            hashes[index] = _imul32(hashes[index] ^ code, primes[index])
    return "".join("{:08x}".format(item) for item in hashes)


def normalize_seen_date(value: Any) -> str:
    compact = clean_text(value, 64)
    match = re.match(r"^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$", compact)
    if match:
        return "{}-{}-{}T{}:{}:{}Z".format(*match.groups())
    try:
        return utc_iso(datetime.fromisoformat(compact.replace("Z", "+00:00")))
    except (TypeError, ValueError):
        return ""


def validate_config(config: Mapping[str, Any]) -> None:
    if config.get("kind") != "autonomous-discovery-agent-config" or config.get("schemaVersion") != "1.0.0":
        raise DiscoveryAgentError("unsupported discovery-agent config")
    schedule = config.get("schedule") or {}
    if schedule.get("timezone") != "Asia/Seoul" or not re.match(r"^\d{2}:\d{2}$", str(schedule.get("localTime", ""))):
        raise DiscoveryAgentError("schedule must declare an Asia/Seoul local time")
    live = [item for item in config.get("sources", []) if item.get("enabled")]
    if len(live) != 1 or live[0].get("id") != "gdelt-doc-news":
        raise DiscoveryAgentError("v1 requires exactly one enabled GDELT metadata adapter")
    source = live[0]
    parsed = urllib.parse.urlsplit(str(source.get("endpoint", "")))
    if (parsed.scheme, parsed.hostname, parsed.path) != ALLOWED_ENDPOINT:
        raise DiscoveryAgentError("live source endpoint is not allow-listed")
    if source.get("rightsStatus") != "Allowed" or source.get("adapterStatus") != "Live" or source.get("contentMode") != "MetadataOnly":
        raise DiscoveryAgentError("live source must pass rights, adapter and metadata-only gates")
    if not all(bool(source.get("usageRights", {}).get(key)) for key in ("aiProcessing", "displayMetadata", "exportMetadata", "retention")):
        raise DiscoveryAgentError("live source usage rights are incomplete")
    limits = config.get("limits") or {}
    try:
        timeout_seconds = int(limits.get("timeoutSeconds", 0))
        maximum_bytes = int(limits.get("maxResponseBytes", 0))
        maximum_attempts = int(limits.get("maxAttempts", 0))
        retry_seconds = int(limits.get("retryBaseSeconds", 0))
    except (TypeError, ValueError) as error:
        raise DiscoveryAgentError("discovery limits must be integers") from error
    if not 1 <= timeout_seconds <= 60 or not 1024 <= maximum_bytes <= 10_000_000:
        raise DiscoveryAgentError("timeout or response-size limit is outside the guarded range")
    if not 1 <= maximum_attempts <= 3 or not 1 <= retry_seconds <= 30:
        raise DiscoveryAgentError("retry limit is outside the guarded range")
    planned = {str(item.get("id")): item for item in config.get("sources", []) if item is not source}
    required_planned = {"nhtsa-open-data", "eu-safety-gate", "taas", "eu-care"}
    if set(planned) != required_planned or any(item.get("enabled") or item.get("adapterStatus") != "Planned" for item in planned.values()):
        raise DiscoveryAgentError("NHTSA, Safety Gate, TAAS and CARE must remain planned behind their rights gates")


def blank_state() -> Dict[str, Any]:
    return {
        "kind": STATE_KIND,
        "schemaVersion": STATE_SCHEMA_VERSION,
        "lastAttemptLocalDate": "",
        "lastCompletedLocalDate": "",
        "lastAttemptKey": "",
        "lastCompletedKey": "",
        "sourceKeys": [],
        "sourceUris": [],
        "sourceFingerprints": [],
        "knownSemanticFingerprints": [],
        "candidateIndex": [],
    }


def load_state(path: Path, known_library: Optional[Path] = None) -> Dict[str, Any]:
    state = read_json(path) if path.is_file() else blank_state()
    state_version = state.get("schemaVersion")
    if state.get("kind") != STATE_KIND or state_version not in ("1.0.0", STATE_SCHEMA_VERSION):
        raise DiscoveryAgentError("unsupported discovery agent state")
    normalized = blank_state()
    normalized.update({
        "lastAttemptLocalDate": clean_text(state.get("lastAttemptLocalDate"), 10),
        "lastCompletedLocalDate": clean_text(state.get("lastCompletedLocalDate"), 10),
        "lastAttemptKey": clean_text(state.get("lastAttemptKey"), 64),
        "lastCompletedKey": clean_text(state.get("lastCompletedKey"), 64),
        "sourceKeys": sorted(set(map(str, state.get("sourceKeys", [])))),
        "sourceUris": sorted(set(map(str, state.get("sourceUris", [])))),
        "sourceFingerprints": sorted(set(map(str, state.get("sourceFingerprints", [])))),
        # v1.0 mixed generated proposals with externally confirmed library entries.
        # Do not migrate that field: an unimported proposal must not suppress every
        # later source for the same operational pattern.
        "knownSemanticFingerprints": sorted(set(map(str, state.get("knownSemanticFingerprints", [])))) if state_version == STATE_SCHEMA_VERSION else [],
        "candidateIndex": [item for item in state.get("candidateIndex", []) if isinstance(item, dict)],
    })
    if known_library and known_library.is_file():
        library = read_json(known_library)
        sources = library.get("sourceRecords", [])
        candidates = library.get("instances", [])
        normalized["sourceKeys"] = sorted(set(normalized["sourceKeys"]) | {str(item.get("sourceKey")) for item in sources if item.get("sourceKey")})
        normalized["sourceUris"] = sorted(set(normalized["sourceUris"]) | {canonical_source_uri(str(item.get("sourceUri"))) for item in sources if item.get("sourceUri")})
        normalized["sourceFingerprints"] = sorted(set(normalized["sourceFingerprints"]) | {str(item.get("sourceFingerprint")) for item in sources if item.get("sourceFingerprint")})
        normalized["knownSemanticFingerprints"] = sorted(set(normalized["knownSemanticFingerprints"]) | {str(item.get("semanticFingerprint")) for item in candidates if item.get("semanticFingerprint")})
        for item in candidates:
            if item.get("semanticFingerprint"):
                normalized["candidateIndex"].append({
                    "id": str(item.get("id", "")),
                    "semanticFingerprint": str(item.get("semanticFingerprint")),
                    "proposedTypeIri": str(item.get("proposedTypeIri", "")),
                    "situationKind": str(item.get("situationKind", "")),
                    "componentFamily": str(item.get("componentFamily", "")),
                })
    unique_index: Dict[str, Dict[str, Any]] = {}
    for item in normalized["candidateIndex"]:
        fingerprint = str(item.get("semanticFingerprint", ""))
        if fingerprint:
            unique_index[fingerprint] = item
    normalized["candidateIndex"] = [unique_index[key] for key in sorted(unique_index)]
    return normalized


def build_gdelt_url(config: Mapping[str, Any]) -> Tuple[str, str]:
    scope = config["scope"]
    phrases = [str(item) for item in config.get("terms", []) if str(item).strip()]
    quoted = ["\"{}\"".format(item.replace('"', "")) if " " in item else item for item in phrases]
    topic = "({}) (vehicle OR car OR automobile OR truck OR bus OR 차량 OR 자동차)".format(" OR ".join(quoted))
    countries: List[str] = []
    jurisdictions = set(scope.get("jurisdictions", []))
    if "KR" in jurisdictions:
        countries.append("southkorea")
    if "US" in jurisdictions:
        countries.append("unitedstates")
    if "EU" in jurisdictions:
        countries.extend(EU_SOURCE_COUNTRIES)
    if countries:
        topic += " ({})".format(" OR ".join("sourcecountry:{}".format(item) for item in countries))
    languages = set(scope.get("languages", []))
    language_tokens = []
    if "English" in languages:
        language_tokens.append("english")
    if "Korean" in languages:
        language_tokens.append("korean")
    if language_tokens:
        topic += " ({})".format(" OR ".join("sourcelang:{}".format(item) for item in language_tokens))
    source = next(item for item in config["sources"] if item.get("enabled"))
    query = urllib.parse.urlencode({
        "query": topic,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": str(min(250, max(1, int(scope.get("maxRecords", 250))))),
        "timespan": "{}d".format(min(90, max(1, int(scope.get("lookbackDays", 2))))),
        "sort": "DateDesc",
    })
    return "{}?{}".format(source["endpoint"], query), topic


class AllowListedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: urllib.request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> urllib.request.Request:
        parsed = urllib.parse.urlsplit(newurl)
        if (
            (parsed.scheme, parsed.hostname, parsed.path) != ALLOWED_ENDPOINT
            or parsed.port not in (None, 443)
            or parsed.username
            or parsed.password
        ):
            raise DiscoveryAgentError("redirect left the allow-listed GDELT endpoint")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_json(
    url: str,
    timeout: int,
    maximum_bytes: int,
    maximum_attempts: int = 2,
    retry_base_seconds: int = 5,
) -> Dict[str, Any]:
    parsed = urllib.parse.urlsplit(url)
    if (
        (parsed.scheme, parsed.hostname, parsed.path) != ALLOWED_ENDPOINT
        or parsed.port not in (None, 443)
        or parsed.username
        or parsed.password
    ):
        raise DiscoveryAgentError("request URL is not allow-listed")
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "OpenXOntologyDailyDiscoveryAgent/1.0"})
    opener = urllib.request.build_opener(AllowListedRedirectHandler())
    payload = b""
    attempts = min(3, max(1, int(maximum_attempts)))
    for attempt in range(attempts):
        try:
            with opener.open(request, timeout=timeout) as response:
                content_type = response.headers.get_content_type()
                if content_type not in ("application/json", "text/json", "text/plain"):
                    raise DiscoveryAgentError("unexpected GDELT content type: {}".format(content_type))
                declared = response.headers.get("Content-Length")
                if declared and int(declared) > maximum_bytes:
                    raise DiscoveryAgentError("GDELT response exceeds the configured size cap")
                payload = response.read(maximum_bytes + 1)
                if len(payload) > maximum_bytes:
                    raise DiscoveryAgentError("GDELT response exceeds the configured size cap")
            break
        except urllib.error.HTTPError as error:
            retryable = error.code == 429 or 500 <= error.code < 600
            if retryable and attempt + 1 < attempts:
                time.sleep(min(30, max(1, int(retry_base_seconds))) * (attempt + 1))
                continue
            raise DiscoveryAgentError("GDELT request failed: HTTP {} {}".format(error.code, error.reason)) from error
        except urllib.error.URLError as error:
            if attempt + 1 < attempts:
                time.sleep(min(30, max(1, int(retry_base_seconds))) * (attempt + 1))
                continue
            raise DiscoveryAgentError("GDELT request failed: {}".format(error.reason)) from error
    value = json.loads(payload.decode("utf-8"))
    if not isinstance(value, dict):
        raise DiscoveryAgentError("GDELT response root must be an object")
    return value


def normalize_record(raw: Mapping[str, Any], search_uri: str, run_id: str, scope_signature: str, config: Mapping[str, Any], retrieved_at: str) -> Optional[Dict[str, Any]]:
    title = clean_text(raw.get("title"), int(config["limits"].get("maxTitleCharacters", 900)))
    raw_url = clean_text(raw.get("url"), 4096)
    if not title or not raw_url:
        return None
    try:
        source_uri = canonical_source_uri(raw_url)
    except (DiscoveryAgentError, ValueError):
        return None
    source_id = stable_fingerprint_token(source_uri)
    publisher = clean_text(raw.get("domain"), 255) or urllib.parse.urlsplit(source_uri).hostname or ""
    source_country = clean_text(raw.get("sourcecountry"), 80)
    record_date = normalize_seen_date(raw.get("seendate"))
    content_fingerprint = hashlib.sha256(title.casefold().encode("utf-8")).hexdigest()
    source_fingerprint = hashlib.sha256("{}|{}".format(title.casefold(), record_date[:10]).encode("utf-8")).hexdigest()
    return {
        "sourceKey": "gdelt:article:{}".format(source_id),
        "sourceType": "news",
        "sourceId": source_id,
        "sourceLabel": title,
        "sourceUri": source_uri,
        "contentFingerprint": content_fingerprint,
        "sourceFingerprint": source_fingerprint,
        "searchUri": search_uri,
        "provider": "GDELT Project",
        "publisher": publisher,
        "language": clean_text(raw.get("language"), 80),
        "sourceCountry": source_country,
        "attribution": "GDELT Project",
        "jurisdiction": source_country or "ALL",
        "evidenceLevel": "E0",
        "ontologyLevel": "O1 discovery",
        "evidenceRole": "SituationDiscoveryEvidence",
        "recordDate": record_date,
        "component": "",
        "vehicle": "",
        "excerpt": title,
        "retrievedAt": retrieved_at,
        "discoveryRunId": run_id,
        "discoveryScopeSignature": scope_signature,
        "registrySourceId": "gdelt-doc-news",
        "discoveryPlannerKind": config["agent"]["plannerKind"],
        "discoveryPolicy": config["agent"]["policyVersion"],
        "discoveryReason": "매일 독립 실행되는 허용 자료원 계획에서 GDELT 기사 메타데이터를 수집했습니다.",
        "matchedTerms": [],
        "candidateInclusionReason": "",
        "matchedApprovedInstanceId": "",
    }


def matched_terms(record: Mapping[str, Any], terms: Sequence[str]) -> List[str]:
    haystack = "{} {}".format(record.get("component", ""), record.get("excerpt", "")).lower()
    return sorted({term for term in terms if term.lower() in haystack})


def record_in_scope(record: Mapping[str, Any], config: Mapping[str, Any]) -> bool:
    scope = config["scope"]
    languages = {str(item).casefold() for item in scope.get("languages", [])}
    language = str(record.get("language", "")).casefold()
    if languages and "all" not in languages and language not in languages:
        return False
    jurisdictions = {str(item).upper() for item in scope.get("jurisdictions", [])}
    if not jurisdictions or "ALL" in jurisdictions:
        return True
    country = re.sub(r"[^a-z]", "", str(record.get("sourceCountry", "")).casefold())
    allowed: set[str] = set()
    if "KR" in jurisdictions:
        allowed.update(("southkorea", "republicofkorea", "korea"))
    if "US" in jurisdictions:
        allowed.update(("unitedstates", "unitedstatesofamerica", "usa"))
    if "EU" in jurisdictions:
        allowed.update(EU_SOURCE_COUNTRIES)
    return country in allowed


def label_index(graph: Graph) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for subject, label in graph.subject_objects(RDFS.label):
        if isinstance(subject, URIRef) and isinstance(label, Literal):
            result.setdefault(str(label).lower(), str(subject))
    return result


def infer_frame(record: Mapping[str, Any], labels: Mapping[str, str]) -> Dict[str, Any]:
    text = "{} {}".format(record.get("component", ""), record.get("excerpt", "")).lower()
    class_iri = labels.get("vehicle activity", DOMAIN_NS + "VehicleActivity")
    situation_kind = "ReportedVehicleActivity"
    demand_kind = "UnspecifiedDemand"
    response_kind = "ReportedVehicleActivity"
    component_family = "UnspecifiedComponent"
    reason = "특정 차량 활동을 확정할 표현이 부족해 상위 VehicleActivity 후보로 보수적으로 정렬했습니다."
    lexical_confidence = "Insufficient"

    if re.search(r"brake|abs|decelerat|stop|브레이크|제동|감속|멈추지", text):
        component_family = "BrakingSystem"
    elif re.search(r"power\s*train|powertrain|engine|motor|transmission|propulsion|stall|구동력|동력\s*상실|시동\s*꺼|엔진\s*정지", text):
        component_family = "Powertrain"
    elif re.search(r"throttle|accelerator|pedal|가속\s*페달|급발진", text):
        component_family = "DriverControl"

    if re.search(r"brake|braking|pedal|decelerat|stop|브레이크|제동|감속|멈추지", text):
        demand_kind = "BrakeDemand"
    elif re.search(r"accelerat|throttle|propulsion|power\s*train|powertrain|engine|motor|transmission|급발진|비의도.{0,12}가속|구동력|동력\s*상실|시동\s*꺼|엔진\s*정지", text):
        demand_kind = "PropulsionDemand"

    unintended = re.search(r"(?:unintended|unexpected|uncommanded|sudden|suddenly)[\w\s-]{0,24}(?:accelerat|surge|lunge)|accelerated\s+(?:on its own|without)|급발진|비의도.{0,12}가속", text)
    explicit_stop = re.search(r"(?:vehicle|car|suv|bus|truck)\s+(?:suddenly\s+|abruptly\s+)?(?:stopped|came to (?:a )?(?:complete )?stop|became immobile)|차량.{0,12}(?:정지|멈춤)", text)
    explicit_deceleration = re.search(r"(?:vehicle|car|suv|bus|truck)\s+(?:suddenly\s+|abruptly\s+)?(?:slowed|decelerated|slowed down)|차량.{0,12}감속", text)
    insufficient_braking = re.search(r"brakes?\s+(?:did not|failed|would not|were not)\s+(?:work|engage|stop)|fail(?:ed|ure)?\s+(?:to\s+)?(?:stop|slow|decelerate)|unable\s+(?:to\s+)?(?:stop|slow)|제동\s*실패|브레이크.{0,12}(?:고장|실패|작동하지)|멈추지", text)
    propulsion_loss = re.search(r"lost power|loss of (?:power|propulsion)|stall(?:ed|ing)?|shut down|구동력\s*상실|동력\s*상실|시동\s*꺼|엔진\s*정지", text)

    if unintended:
        class_iri = labels.get("accelerate", DOMAIN_NS + "Accelerate")
        situation_kind = response_kind = "UnintendedAcceleration"
        reason = "제목 메타데이터에 실제 비의도 가속을 나타내는 표현이 있어 Accelerate 클래스 후보로 정렬했습니다."
        lexical_confidence = "ExplicitActivity"
    elif explicit_stop:
        class_iri = labels.get("stop", DOMAIN_NS + "Stop")
        situation_kind = response_kind = "Stop"
        reason = "제목 메타데이터에 차량의 실제 정지가 명시되어 Stop 클래스 후보로 정렬했습니다."
        lexical_confidence = "ExplicitActivity"
    elif explicit_deceleration:
        class_iri = labels.get("decelerate", DOMAIN_NS + "Decelerate")
        situation_kind = response_kind = "Deceleration"
        reason = "제목 메타데이터에 차량의 실제 감속이 명시되어 Decelerate 클래스 후보로 정렬했습니다."
        lexical_confidence = "ExplicitActivity"
    elif insufficient_braking:
        situation_kind = "BrakeAppliedWithoutExpectedDeceleration"
        response_kind = "InsufficientBrakingResponse"
        reason = "제동 요구와 관찰 반응 불일치 가능성이 있으므로 Decelerate나 Stop을 단정하지 않고 VehicleActivity에 정렬했습니다."
        lexical_confidence = "NeedsMapping"
    elif propulsion_loss:
        situation_kind = response_kind = "PropulsionLoss"
        reason = "구동력 상실 표현은 있으나 현재 OpenXOntology의 구체 활동 클래스로 확정하기 어려워 VehicleActivity에 정렬했습니다."
        lexical_confidence = "NeedsMapping"

    uncertain = bool(re.search(r"suspect|alleg|claim|possible|potential|reported|의심|주장|추정|가능성", text))
    return {
        "candidateKind": "SituationCandidate",
        "identityScope": IDENTITY_SCOPE,
        "proposedTypeIri": class_iri,
        "situationKind": situation_kind,
        "demandKind": demand_kind,
        "responseKind": response_kind,
        "componentFamily": component_family,
        "mergeable": demand_kind != "UnspecifiedDemand" and response_kind != "ReportedVehicleActivity",
        "mappingReason": reason,
        "lexicalConfidence": "Insufficient" if uncertain else lexical_confidence,
    }


def semantic_fingerprint(frame: Mapping[str, Any], record: Mapping[str, Any]) -> str:
    parts = [
        FINGERPRINT_VERSION,
        frame["identityScope"], frame["candidateKind"], frame["proposedTypeIri"],
        frame["situationKind"], frame["demandKind"], frame["responseKind"], frame["componentFamily"],
    ]
    if not frame["mergeable"]:
        parts.extend(["source-bound", record["sourceKey"]])
    return "|".join(map(str, parts))


def candidate_label(situation_kind: str) -> str:
    return {
        "BrakeAppliedWithoutExpectedDeceleration": "제동 요구에 대한 불충분 반응",
        "UnintendedAcceleration": "비의도 가속",
        "PropulsionLoss": "주행 중 구동력 상실",
        "Stop": "차량 정지",
        "Deceleration": "차량 감속",
        "ReportedVehicleActivity": "보고된 차량 활동",
    }.get(situation_kind, situation_kind)


def class_layer(iri: str) -> str:
    if iri.startswith(CORE_NS):
        return "Core"
    if iri.startswith(DOMAIN_NS):
        return "Domain"
    return "Other"


def readable_rdf_name(graph: Graph, iri: URIRef) -> str:
    label = graph.value(iri, RDFS.label)
    if isinstance(label, Literal) and clean_text(label):
        return clean_text(label, 255)
    value = str(iri)
    return urllib.parse.unquote(value.rsplit("#", 1)[-1].rsplit("/", 1)[-1]) or value


def class_hierarchy(graph: Graph, class_iri: str) -> Tuple[List[Dict[str, Any]], List[Tuple[URIRef, BNode]]]:
    start = URIRef(class_iri)
    queue: List[Tuple[URIRef, int]] = [(start, 0)]
    seen: set[URIRef] = set()
    named: Dict[str, Dict[str, Any]] = {}
    restrictions: List[Tuple[URIRef, BNode]] = []
    while queue:
        current, distance = queue.pop(0)
        if current in seen:
            continue
        seen.add(current)
        for parent in graph.objects(current, RDFS.subClassOf):
            if isinstance(parent, URIRef):
                parent_iri = str(parent)
                known = named.get(parent_iri)
                if known is None or distance + 1 < known["distance"]:
                    named[parent_iri] = {
                        "iri": parent_iri,
                        "label": readable_rdf_name(graph, parent),
                        "distance": distance + 1,
                    }
                queue.append((parent, distance + 1))
            elif isinstance(parent, BNode) and (parent, RDF.type, OWL.Restriction) in graph:
                restrictions.append((current, parent))
    return sorted(named.values(), key=lambda item: (item["distance"], item["iri"])), restrictions


def restriction_check(graph: Graph, owner: URIRef, node: BNode) -> Dict[str, Any]:
    property_iri = str(graph.value(node, OWL.onProperty) or "")
    facets = (
        (OWL.someValuesFrom, "someValuesFrom"), (OWL.allValuesFrom, "allValuesFrom"),
        (OWL.hasValue, "hasValue"), (OWL.cardinality, "cardinality"),
        (OWL.minCardinality, "minCardinality"), (OWL.maxCardinality, "maxCardinality"),
        (OWL.qualifiedCardinality, "qualifiedCardinality"),
        (OWL.minQualifiedCardinality, "minQualifiedCardinality"),
        (OWL.maxQualifiedCardinality, "maxQualifiedCardinality"),
    )
    kind = "Restriction"
    target_value: Any = None
    for predicate, label in facets:
        value = graph.value(node, predicate)
        if value is not None:
            kind = label
            target_value = value
            break
    on_class = graph.value(node, OWL.onClass) or graph.value(node, OWL.onDataRange)
    target_iri = str(on_class) if isinstance(on_class, URIRef) else str(target_value) if isinstance(target_value, URIRef) else ""
    target_literal = str(target_value) if isinstance(target_value, Literal) else str(on_class) if isinstance(on_class, Literal) else ""
    signature = "|".join((str(owner), property_iri, kind, target_iri, target_literal))
    return {
        "restrictionIri": "urn:openxontology:restriction-check:{}".format(hashlib.sha256(signature.encode("utf-8")).hexdigest()[:24]),
        "ownerClassIri": str(owner),
        "onProperty": property_iri,
        "restrictionKind": kind,
        "targetIri": target_iri,
        "targetLiteral": target_literal,
        "status": "Unknown",
        "diagnostic": "기사 메타데이터만으로 occurrence 관계·cardinality를 충족하는지 확인할 수 없어 materialization 단계로 유보했습니다.",
    }


def disjoint_class_checks(graph: Graph, class_iri: URIRef, hierarchy: Sequence[Mapping[str, Any]]) -> List[Dict[str, str]]:
    considered = {class_iri} | {URIRef(str(item["iri"])) for item in hierarchy}
    targets: set[URIRef] = set()
    conflicts: set[URIRef] = set()
    for current in considered:
        direct = {item for item in graph.objects(current, OWL.disjointWith) if isinstance(item, URIRef)}
        reverse = {item for item in graph.subjects(OWL.disjointWith, current) if isinstance(item, URIRef)}
        targets.update(direct | reverse)
        conflicts.update((direct | reverse).intersection(considered))
    for group in graph.subjects(RDF.type, OWL.AllDisjointClasses):
        members = graph.value(group, OWL.members)
        if members is None:
            continue
        member_iris = {item for item in graph.items(members) if isinstance(item, URIRef)}
        overlap = considered.intersection(member_iris)
        if overlap:
            # Being a subclass of one member is valid.  A conflict exists only
            # when the proposed class closure contains two or more distinct
            # members of the same AllDisjointClasses group.
            targets.update(member_iris - overlap)
        if len(overlap) > 1:
            targets.update(overlap)
            conflicts.update(overlap)
    result = []
    for target in sorted(targets, key=str):
        conflict = target in conflicts
        result.append({
            "withClassIri": str(target),
            "status": "Fail" if conflict else "Pass",
            "diagnostic": (
                "제안 class의 명시·상속 closure가 서로 disjoint인 class를 동시에 포함합니다."
                if conflict else
                "제안 class의 명시·상속 closure가 이 disjoint class를 동시에 포함하지 않습니다."
            ),
        })
    return result


def factor_refs_for_frame(frame: Mapping[str, Any], seed: Mapping[str, Any]) -> List[Dict[str, str]]:
    wanted: List[Tuple[str, str]] = []
    if frame["proposedTypeIri"]:
        wanted.append((str(frame["proposedTypeIri"]), "proposedActivity"))
    if frame["demandKind"] == "BrakeDemand":
        wanted.append(("", "reportedDemand"))
    if frame["responseKind"] == "InsufficientBrakingResponse":
        wanted.append((DOMAIN_NS + "Decelerate", "expectedResponseNotObserved"))
    if frame["responseKind"] == "PropulsionLoss":
        wanted.append(("power-limit", "reportedVehicleCondition"))
    result: List[Dict[str, str]] = []
    for marker, role in wanted:
        for factor in seed.get("factors", []):
            match = factor.get("openXClassIri") == marker if marker and marker != "power-limit" else False
            if role == "reportedDemand" and factor.get("semanticRole") == "control-demand":
                match = True
            if marker == "power-limit" and factor.get("id") == "OS-L1-I03-POWER-LIMIT":
                match = True
            if match:
                item = {"factorId": str(factor["id"]), "factorRevision": str(factor["revision"]), "role": role}
                if item not in result:
                    result.append(item)
    return sorted(result, key=lambda item: (item["role"], item["factorId"]))


def matched_situation_refs(seed: Mapping[str, Any], factor_refs: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    """Link only already-materialized situations with explicit overlapping factors."""
    wanted = {str(item.get("factorId")) for item in factor_refs if item.get("factorId")}
    if not wanted:
        return []
    matches: List[Dict[str, str]] = []
    for situation in seed.get("situationPatterns", []):
        if not isinstance(situation, dict) or not situation.get("id") or not situation.get("revision"):
            continue
        explicit = {
            str(item.get("factorId"))
            for item in situation.get("factorRefs", [])
            if isinstance(item, dict) and item.get("factorId")
        }
        if wanted.intersection(explicit):
            matches.append({"id": str(situation["id"]), "revision": str(situation["revision"])})
    return sorted(matches, key=lambda item: (item["id"], item["revision"]))


def ontology_assessment(graph: Graph, application_graph: Graph, frame: Mapping[str, Any], now_iso: str, base_sha: str, app_sha: str) -> Dict[str, Any]:
    combined = graph + application_graph
    class_ref = URIRef(str(frame["proposedTypeIri"]))
    exists = (class_ref, RDF.type, OWL.Class) in combined or (class_ref, RDF.type, RDFS.Class) in combined
    hierarchy, restrictions = class_hierarchy(combined, str(class_ref)) if exists else ([], [])
    restriction_checks = [restriction_check(combined, owner, node) for owner, node in restrictions]
    disjointness_checks = disjoint_class_checks(combined, class_ref, hierarchy) if exists else []
    relation_checks = [
        {
            "check": "DomainRangeCompatibility",
            "status": "Unknown",
            "diagnostic": "제안 relation assertion이 없으므로 endpoint domain/range 호환성을 통과로 판정하지 않았습니다.",
            "checkedVocabulary": "OpenXApplicationOntology object-property domain/range",
        },
        {
            "check": "ApplicationRelationRoleCompatibility",
            "status": "Unknown",
            "diagnostic": "외부 제목 메타데이터에는 subject/object prototype과 역할이 없어 relation role schema 검사를 materialization 단계로 유보했습니다.",
            "checkedVocabulary": "OpenXApplicationOntology OntologyRelationAssertion and PredicateProfile",
        },
        {
            "check": "ClosedWorldOccurrenceCompleteness",
            "status": "Unknown",
            "diagnostic": "relation cardinality와 requires/excludes 입력이 완전하지 않아 closed-world subgraph 충족을 확정하지 않았습니다.",
            "checkedVocabulary": "operational relation inference profile",
        },
    ]
    limitations = [
        "E0 기사 메타데이터는 발견 근거이며 기사 주장이나 결함 원인을 사실로 확정하지 않습니다.",
        "OWL restriction의 Unknown 결과를 Pass로 승격하지 않으며 실제 occurrence materialization 전에 값을 보완해야 합니다.",
    ]
    if not exists or any(item["status"] == "Fail" for item in disjointness_checks):
        decision = "Inconsistent"
        if not exists:
            limitations.append("제안 class가 현재 ontology snapshot에 존재하지 않습니다.")
        else:
            limitations.append("제안 class의 상속 closure에 명시적인 disjointness 충돌이 있습니다.")
    elif frame["lexicalConfidence"] == "NeedsMapping":
        decision = "NeedsMapping"
        limitations.append("제어 요구·기능 상태와 실제 차량 활동을 같은 class로 확정할 수 없습니다.")
    elif frame["lexicalConfidence"] == "Insufficient":
        decision = "InsufficientEvidence"
        limitations.append("제목에 의심·주장 표현이 있거나 특정 활동을 확정할 정보가 부족합니다.")
    else:
        decision = "Eligible"
        limitations.append("Eligible은 사람 검토용 class 후보를 뜻하며 occurrence 관계 restriction의 완전 충족을 뜻하지 않습니다.")
    return {
        "decision": decision,
        "eligibilityScope": "ClassCandidateNotOccurrenceMaterialization",
        "proposedClassIri": str(class_ref),
        "classExists": exists,
        "classLayer": class_layer(str(class_ref)),
        "classHierarchy": hierarchy,
        "restrictionChecks": restriction_checks,
        "relationChecks": relation_checks,
        "disjointnessChecks": disjointness_checks,
        "limitations": limitations,
        "checkedAt": now_iso,
        "checkerVersion": "OpenXOntologyConsistencyChecker-v1",
        "baseOntologySha256": base_sha,
        "applicationOntologySha256": app_sha,
        "applicationVocabularyLoaded": len(application_graph) > 0,
    }


def similar_refs(frame: Mapping[str, Any], fingerprint: str, state: Mapping[str, Any], seed: Mapping[str, Any]) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    for item in state.get("candidateIndex", []):
        if item.get("semanticFingerprint") == fingerprint:
            continue
        reasons = []
        score = 0.0
        if item.get("proposedTypeIri") == frame["proposedTypeIri"]:
            score += 0.5
            reasons.append("same proposed class")
        if item.get("situationKind") == frame["situationKind"]:
            score += 0.3
            reasons.append("same situation kind")
        if item.get("componentFamily") == frame["componentFamily"]:
            score += 0.2
            reasons.append("same component family")
        if score >= 0.5:
            result.append({
                "id": item.get("id", ""),
                "revision": str(item.get("revision", "1")),
                "kind": "CandidateInstance",
                "similarity": round(score, 2),
                "reasons": reasons,
            })
    for factor in seed.get("factors", []):
        if factor.get("openXClassIri") and factor.get("openXClassIri") == frame["proposedTypeIri"]:
            result.append({
                "id": str(factor.get("id")),
                "revision": str(factor.get("revision")),
                "kind": "OperationalClassificationConcept",
                "similarity": 0.7,
                "reasons": ["같은 OpenXOntology class에 매핑된 기존 분류 prototype이며 외부 occurrence 후보와 동일 개체로 병합하지 않습니다."],
            })
    return sorted(result, key=lambda item: (-float(item["similarity"]), str(item["id"])))


def build_proposal(record: MutableMapping[str, Any], terms: Sequence[str], graph: Graph, app_graph: Graph, seed: Mapping[str, Any], state: Mapping[str, Any], config: Mapping[str, Any], now_iso: str, base_sha: str, app_sha: str) -> Dict[str, Any]:
    frame = infer_frame(record, label_index(graph))
    fingerprint = semantic_fingerprint(frame, record)
    identity_token = stable_fingerprint_token(fingerprint)
    candidate_id = "urn:openxontology:situation-candidate:{}".format(identity_token)
    record["matchedTerms"] = list(terms)
    record["candidateInclusionReason"] = "허용된 GDELT 제목 메타데이터에서 구동·제동 정책 용어 {}가 일치했습니다.".format(", ".join(terms))
    refs = similar_refs(frame, fingerprint, state, seed)
    # Only a library exported by the review workspace can establish an exact
    # existing candidate.  A proposal merely emitted on a previous day is not
    # enough: the user may never have imported that artifact.
    exact = fingerprint in set(state.get("knownSemanticFingerprints", []))
    novelty = "ExactExistingEvidence" if exact else "Similar" if refs else "New"
    assessment = ontology_assessment(graph, app_graph, frame, now_iso, base_sha, app_sha)
    factor_refs = factor_refs_for_frame(frame, seed)
    # v1 title metadata cannot prove a complete relation/profile subgraph.
    # Keep useful factor suggestions, but never pre-authorize an inferred
    # situation link. A future schema may carry a separately validated graph.
    situation_refs: List[Dict[str, str]] = []
    transfer_status = "NeedsRelationCompletion"
    transfer_diagnostic = "기존 분류 개념 후보는 제안했지만 외부 메타데이터만으로 완전한 허용 relation subgraph를 만들 수 없어 추론 상황을 생성하지 않습니다."
    candidate = {
        "id": candidate_id,
        "instanceKey": "openxontology:situation:{}".format(identity_token),
        "candidateKind": "SituationCandidate",
        "status": "Candidate",
        "label": candidate_label(str(frame["situationKind"])),
        "description": record["excerpt"],
        "proposedTypeIri": frame["proposedTypeIri"],
        "mappingReason": frame["mappingReason"],
        "semanticFingerprint": fingerprint,
        "fingerprintVersion": FINGERPRINT_VERSION,
        "identityScope": IDENTITY_SCOPE,
        "situationKind": frame["situationKind"],
        "demandKind": frame["demandKind"],
        "responseKind": frame["responseKind"],
        "componentFamily": frame["componentFamily"],
        "mergeable": frame["mergeable"],
        "supportingSources": [dict(record)],
        "matchedTerms": list(terms),
        "discoveryRunIds": [record["discoveryRunId"]],
        "plannerKind": config["agent"]["plannerKind"],
        "generationPolicy": config["agent"]["policyVersion"],
        "generationReason": "일일 독립 에이전트가 정책 용어, 결정적 상황 frame, ontology consistency gate를 순서대로 적용했습니다.",
        "createdAt": now_iso,
        "updatedAt": now_iso,
    }
    return {
        "proposalId": "urn:openxontology:discovery-proposal:{}".format(identity_token),
        "revision": "1",
        "proposalFingerprint": hashlib.sha256((fingerprint + "|" + base_sha + "|" + app_sha).encode("utf-8")).hexdigest(),
        "proposalStatus": "SuppressedExactExisting" if exact else "AwaitingReview",
        "reviewable": not exact and assessment["decision"] == "Eligible",
        "novelty": novelty,
        "similarInstanceRefs": refs,
        "ontologyAssessment": assessment,
        "operationalTransfer": {
            "factorRefs": factor_refs,
            "proposedRelationAssertions": [],
            "matchedSituationRefs": situation_refs,
            "status": transfer_status,
            "diagnostic": transfer_diagnostic,
        },
        "candidate": candidate,
    }


def scope_signature(config: Mapping[str, Any]) -> str:
    encoded = json.dumps({"scope": config["scope"], "terms": config["terms"], "policy": config["agent"]["policyVersion"]}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def run_agent(
    config_path: Path,
    state_path: Path,
    output_dir: Path,
    base_ontology_path: Path = DEFAULT_BASE_ONTOLOGY,
    application_ontology_path: Path = DEFAULT_APPLICATION_ONTOLOGY,
    operational_seed_path: Path = DEFAULT_OPERATIONAL_SEED,
    input_json_path: Optional[Path] = None,
    known_library_path: Optional[Path] = None,
    now: Optional[datetime] = None,
    force: bool = False,
) -> Tuple[Path, Dict[str, Any]]:
    config = read_json(config_path)
    validate_config(config)
    state = load_state(state_path, known_library_path)
    seed = read_json(operational_seed_path)
    graph = Graph().parse(base_ontology_path, format="turtle")
    app_graph = Graph().parse(application_ontology_path, format="turtle")
    base_sha = sha256_file(base_ontology_path)
    app_sha = sha256_file(application_ontology_path)
    current = now or datetime.now(timezone.utc)
    now_iso = utc_iso(current)
    local_date = current.astimezone(ZoneInfo(config["schedule"]["timezone"])).date().isoformat()
    signature = scope_signature(config)
    idempotency_material = "{}|{}|{}".format(local_date, signature, config["agent"]["policyVersion"])
    daily_key = hashlib.sha256(idempotency_material.encode("utf-8")).hexdigest()
    run_token = stable_fingerprint_token(idempotency_material)
    run_id = "urn:openxontology:discovery-run:daily-{}-{}".format(local_date, run_token)
    output_dir.mkdir(parents=True, exist_ok=True)

    skipped_daily = state.get("lastAttemptKey") == daily_key and not force
    search_uri, query = build_gdelt_url(config)
    live_source = next(item for item in config["sources"] if item.get("enabled"))
    excluded_sources = [{
        "registrySourceId": item["id"],
        "label": item["label"],
        "reason": "{} / {} / {}".format(item.get("adapterStatus"), item.get("rightsStatus"), "disabled" if not item.get("enabled") else "not selected"),
    } for item in config["sources"] if item["id"] != live_source["id"]]

    raw_articles: List[Mapping[str, Any]] = []
    collection_error = ""
    if not skipped_daily:
        if input_json_path:
            payload = read_json(input_json_path)
        else:
            try:
                payload = fetch_json(
                    search_uri,
                    int(config["limits"]["timeoutSeconds"]),
                    int(config["limits"]["maxResponseBytes"]),
                    int(config["limits"]["maxAttempts"]),
                    int(config["limits"]["retryBaseSeconds"]),
                )
            except (DiscoveryAgentError, json.JSONDecodeError, UnicodeDecodeError) as error:
                payload = {}
                collection_error = clean_text(error, 500)
        articles = payload.get("articles")
        if not collection_error and not isinstance(articles, list):
            if input_json_path:
                raise DiscoveryAgentError("GDELT payload must contain an articles array")
            collection_error = "GDELT payload did not contain an articles array"
        if isinstance(articles, list):
            raw_articles = [item for item in articles if isinstance(item, dict)]

    existing_keys = set(state.get("sourceKeys", []))
    existing_uris = set(state.get("sourceUris", []))
    existing_source_fingerprints = set(state.get("sourceFingerprints", []))
    seen_keys: set[str] = set()
    seen_uris: set[str] = set()
    seen_source_fingerprints: set[str] = set()
    normalized_records: List[Dict[str, Any]] = []
    duplicate_sources = 0
    normalization_excluded = 0
    for raw in raw_articles:
        record = normalize_record(raw, search_uri, run_id, signature, config, now_iso)
        if not record:
            normalization_excluded += 1
            continue
        if (
            record["sourceKey"] in existing_keys
            or record["sourceKey"] in seen_keys
            or record["sourceUri"] in existing_uris
            or record["sourceUri"] in seen_uris
            or record["sourceFingerprint"] in existing_source_fingerprints
            or record["sourceFingerprint"] in seen_source_fingerprints
        ):
            duplicate_sources += 1
            continue
        seen_keys.add(record["sourceKey"])
        seen_uris.add(record["sourceUri"])
        seen_source_fingerprints.add(record["sourceFingerprint"])
        normalized_records.append(record)

    proposals_by_fingerprint: Dict[str, Dict[str, Any]] = {}
    policy_excluded = 0
    duplicate_instances = 0
    relevant_records = 0
    for record in normalized_records:
        if not record_in_scope(record, config):
            policy_excluded += 1
            continue
        terms = matched_terms(record, [str(item) for item in config.get("terms", [])])
        if not terms:
            policy_excluded += 1
            continue
        relevant_records += 1
        proposal = build_proposal(record, terms, graph, app_graph, seed, state, config, now_iso, base_sha, app_sha)
        fingerprint = proposal["candidate"]["semanticFingerprint"]
        existing_proposal = proposals_by_fingerprint.get(fingerprint)
        if existing_proposal is None:
            proposals_by_fingerprint[fingerprint] = proposal
            continue
        duplicate_instances += 1
        existing_candidate = existing_proposal["candidate"]
        existing_candidate["supportingSources"].extend(proposal["candidate"]["supportingSources"])
        existing_candidate["supportingSources"].sort(key=lambda item: (item["sourceKey"], item["sourceUri"]))
        existing_candidate["description"] = existing_candidate["supportingSources"][0]["excerpt"]
        existing_candidate["matchedTerms"] = sorted(set(existing_candidate["matchedTerms"]) | set(proposal["candidate"]["matchedTerms"]))

    proposals = list(proposals_by_fingerprint.values())
    proposals.sort(key=lambda item: (item["novelty"], item["candidate"]["id"], item["proposalId"]))
    source_records = sorted(
        [source for proposal in proposals for source in proposal["candidate"]["supportingSources"]],
        key=lambda item: (item["sourceKey"], item["sourceUri"]),
    )
    exact_count = sum(item["novelty"] == "ExactExistingEvidence" for item in proposals)
    similar_count = sum(item["novelty"] == "Similar" for item in proposals)
    new_count = sum(item["novelty"] == "New" for item in proposals)
    eligible_count = sum(item["ontologyAssessment"]["decision"] == "Eligible" and item["novelty"] != "ExactExistingEvidence" for item in proposals)
    status = "Failed" if collection_error else "NoChange" if skipped_daily or not proposals else "Complete"
    counts = {
        "rawRecords": len(raw_articles),
        "normalizedRecords": len(normalized_records),
        "normalizationExcludedRecords": normalization_excluded,
        "policyExcludedRecords": policy_excluded,
        "relevantRecords": relevant_records,
        "duplicateSources": duplicate_sources,
        "duplicateInstances": duplicate_instances,
        "newSources": len(source_records),
        "newInstances": new_count + similar_count,
        "newProposals": new_count,
        "similarProposals": similar_count,
        "exactExistingEvidence": exact_count,
        "eligibleAwaitingReview": eligible_count,
    }
    batch_id = "urn:openxontology:discovery-batch:{}-{}".format(local_date, run_token)
    batch = {
        "kind": BATCH_KIND,
        "schemaVersion": BATCH_SCHEMA_VERSION,
        "batchId": batch_id,
        "createdAt": now_iso,
        "generatedAt": now_iso,
        "plannerKind": config["agent"]["plannerKind"],
        "generationPolicy": config["agent"]["policyVersion"],
        "agent": {
            "id": config["agent"]["id"],
            "version": config["agent"]["version"],
            "plannerKind": config["agent"]["plannerKind"],
            "policyVersion": config["agent"]["policyVersion"],
            "schedule": dict(config["schedule"]),
        },
        "ontologySnapshot": {
            "baseOntologyPath": str(base_ontology_path.relative_to(ROOT)) if base_ontology_path.is_relative_to(ROOT) else str(base_ontology_path),
            "baseOntologySha256": base_sha,
            "applicationOntologyPath": str(application_ontology_path.relative_to(ROOT)) if application_ontology_path.is_relative_to(ROOT) else str(application_ontology_path),
            "applicationOntologySha256": app_sha,
            "operationalDesignSourceRevision": seed.get("designSource", {}).get("revision", ""),
            "operationalDesignSourceSha256": seed.get("designSource", {}).get("sha256", ""),
        },
        "discoveryRun": {
            "runId": run_id,
            "agentId": config["agent"]["id"],
            "agentVersion": config["agent"]["version"],
            "plannerKind": config["agent"]["plannerKind"],
            "generationPolicy": config["agent"]["policyVersion"],
            "status": status,
            "startedAt": now_iso,
            "completedAt": now_iso,
            "localDate": local_date,
            "scheduledLocalTime": config["schedule"]["localTime"],
            "timezone": config["schedule"]["timezone"],
            "trigger": "OfflineFixture" if input_json_path else "ManualForce" if force else "Scheduled",
            "scopeSignature": signature,
            "scope": dict(config["scope"]),
            "policy": config["agent"]["policyVersion"],
            "registryVersion": "PublicSourceRegistry-v2",
            "sourceRegistry": [dict(item) for item in config["sources"]],
            "plannedSources": [{"registrySourceId": live_source["id"], "label": live_source["label"], "sourceType": "news", "searchUri": search_uri}],
            "excludedSources": excluded_sources,
            "successfulSourceIds": [] if skipped_daily or collection_error else [live_source["id"]],
            "failedSources": ([{
                "registrySourceId": live_source["id"],
                "label": live_source["label"],
                "sourceType": "news",
                "searchUri": search_uri,
                "reason": collection_error,
            }] if collection_error else []),
            "counts": counts,
            "metrics": counts,
            "diagnostics": [
                "GDELT ArtList 제목 메타데이터만 처리했으며 publisher 본문은 요청하거나 실행하지 않았습니다.",
                "Unknown restriction/relation 결과는 Pass로 취급하지 않았고 사람 승인 전에는 작업공간을 변경하지 않습니다.",
            ] + (["자료원 수집 실패: {}".format(collection_error)] if collection_error else []),
            "dailyGuard": "SkippedAlreadyAttempted" if skipped_daily else "Executed",
            "query": query,
        },
        "sourceRecords": source_records,
        "proposals": proposals,
    }

    suffix = "-force-{}".format(current.strftime("%H%M%S")) if force else ""
    output_path = output_dir / "discovery-{}{}.json".format(local_date, suffix)
    atomic_write_json(output_path, batch)

    if not skipped_daily:
        state["lastAttemptLocalDate"] = local_date
        state["lastAttemptKey"] = daily_key
        if not collection_error:
            state["lastCompletedLocalDate"] = local_date
            state["lastCompletedKey"] = daily_key
        state["sourceKeys"] = sorted(existing_keys | {item["sourceKey"] for item in normalized_records})
        state["sourceUris"] = sorted(existing_uris | {item["sourceUri"] for item in normalized_records})
        state["sourceFingerprints"] = sorted(existing_source_fingerprints | {item["sourceFingerprint"] for item in normalized_records})
        index = {item.get("semanticFingerprint"): item for item in state.get("candidateIndex", []) if item.get("semanticFingerprint")}
        for proposal in proposals:
            candidate = proposal["candidate"]
            index[candidate["semanticFingerprint"]] = {
                "id": candidate["id"],
                "semanticFingerprint": candidate["semanticFingerprint"],
                "proposedTypeIri": candidate["proposedTypeIri"],
                "situationKind": candidate["situationKind"],
                "componentFamily": candidate["componentFamily"],
            }
        state["candidateIndex"] = [index[key] for key in sorted(index)]
        atomic_write_json(state_path, state)
    return output_path, batch


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the independent OpenXOntology discovery agent")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run = subparsers.add_parser("run", help="perform one guarded daily discovery run")
    run.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    run.add_argument("--state", type=Path, default=DEFAULT_STATE)
    run.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    run.add_argument("--input-json", type=Path, help="offline GDELT payload fixture")
    run.add_argument("--known-library", type=Path, help="exported workbench candidate library used for deduplication")
    run.add_argument("--now", help="deterministic ISO-8601 clock for tests/manual replay")
    run.add_argument("--force", action="store_true", help="explicitly bypass the once-per-local-date guard")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        output, batch = run_agent(
            config_path=args.config,
            state_path=args.state,
            output_dir=args.output_dir,
            input_json_path=args.input_json,
            known_library_path=args.known_library,
            now=parse_now(args.now),
            force=args.force,
        )
    except (DiscoveryAgentError, json.JSONDecodeError, OSError) as error:
        print("ERROR: {}".format(error))
        return 2
    counts = batch["discoveryRun"]["counts"]
    print("Wrote {} ({}, new {}, similar {}, exact {}, eligible {})".format(
        output,
        batch["discoveryRun"]["status"],
        counts["newProposals"], counts["similarProposals"], counts["exactExistingEvidence"], counts["eligibleAwaitingReview"],
    ))
    return 3 if batch["discoveryRun"]["status"] == "Failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
