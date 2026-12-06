import copy
import json
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "tools" / "templates" / "openxontology_workbench.html"


def section(source: str, start: str, end: str) -> str:
    """Return an exact JavaScript source section bounded by stable declarations."""

    start_index = source.index(start)
    end_index = source.index(end, start_index)
    return source[start_index:end_index]


def run_javascript(source: str) -> dict:
    """Run browser-independent JavaScript in macOS JavaScriptCore."""

    executable = shutil.which("osascript")
    if not executable:
        raise unittest.SkipTest("osascript JavaScriptCore is not available")
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
        script.write(source)
        script.flush()
        completed = subprocess.run(
            [executable, "-l", "JavaScript", script.name],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    if completed.returncode:
        raise AssertionError(
            "JavaScriptCore contract probe failed:\n{}\n{}".format(
                completed.stdout, completed.stderr
            )
        )
    return json.loads(completed.stdout)


URL_POLYFILL = r"""
function SimpleSearchParams(initial) {
  this.values = {};
  if (typeof initial === "string") {
    initial.replace(/^\?/, "").split("&").filter(Boolean).forEach(pair => {
      const parts = pair.split("=");
      this.values[decodeURIComponent(parts.shift())] = decodeURIComponent(parts.join("=") || "");
    });
  } else if (initial && typeof initial === "object") {
    Object.keys(initial).forEach(key => { this.values[key] = String(initial[key]); });
  }
}
SimpleSearchParams.prototype.set = function(key, value) { this.values[key] = String(value); };
SimpleSearchParams.prototype.append = function(key, value) { this.values[key] = String(value); };
SimpleSearchParams.prototype.get = function(key) {
  return Object.prototype.hasOwnProperty.call(this.values, key) ? this.values[key] : null;
};
SimpleSearchParams.prototype.has = function(key) {
  return Object.prototype.hasOwnProperty.call(this.values, key);
};
SimpleSearchParams.prototype.entries = function() {
  return Object.keys(this.values).map(key => [key, this.values[key]])[Symbol.iterator]();
};
SimpleSearchParams.prototype.toString = function() {
  return Object.keys(this.values).map(key => encodeURIComponent(key) + "=" + encodeURIComponent(this.values[key])).join("&");
};

function URLSearchParams(initial) { return new SimpleSearchParams(initial); }
function URL(value) {
  const match = String(value).match(/^(https?):\/\/([^\/?#]+)([^?#]*)(?:\?([^#]*))?(?:#(.*))?/);
  if (!match) throw new Error("Invalid URL");
  this.protocol = match[1] + ":";
  const authority = match[2];
  const credentialsSplit = authority.split("@");
  const hostPort = credentialsSplit.pop();
  const credentials = credentialsSplit.join("@");
  const credentialParts = credentials.split(":");
  this.username = credentials ? credentialParts.shift() : "";
  this.password = credentials ? credentialParts.join(":") : "";
  const portMatch = hostPort.match(/^(.*?)(?::(\d+))?$/);
  this.hostname = portMatch[1].toLowerCase();
  this.port = portMatch[2] || "";
  this.pathname = match[3] || "/";
  this.searchParams = new SimpleSearchParams(match[4] || "");
  this.hash = match[5] ? "#" + match[5] : "";
}
Object.defineProperty(URL.prototype, "search", {
  set: function(value) { this.searchParams = new SimpleSearchParams(value); },
  get: function() { const query = this.searchParams.toString(); return query ? "?" + query : ""; }
});
URL.prototype.toString = function() {
  const credentials = this.username ? this.username + (this.password ? ":" + this.password : "") + "@" : "";
  const port = this.port ? ":" + this.port : "";
  return this.protocol + "//" + credentials + this.hostname + port + this.pathname + this.search + this.hash;
};
"""


class PublicRecommendationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TEMPLATE.read_text(encoding="utf-8")

    def test_legacy_draft_migrates_to_independent_evidence_and_plant_scopes(self):
        draft_factories = section(
            self.source,
            "    function blankDraft()",
            "    function textValue(value)",
        )
        text_value = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeApprovedMapping(raw)",
        )
        normalize_draft = section(
            self.source,
            "    function normalizeDraft(raw)",
            "    let legacyEvidenceScopeSeed",
        )
        load_draft = section(
            self.source,
            "    let legacyEvidenceScopeSeed = null;",
            "    function normalizeEvidenceDiscoveryScope(raw, fallback = null)",
        )
        scope_storage = section(
            self.source,
            "    function normalizeEvidenceDiscoveryScope(raw, fallback = null)",
            "    function blankInstanceLibrary()",
        )
        script = textwrap.dedent(
            f"""
            const STORAGE_KEY = "openxontology-plant-model-draft-v1";
            const EVIDENCE_SCOPE_STORAGE_KEY = "openxontology-evidence-discovery-scope-v1";
            const DISCOVERY_POLICY = Object.freeze({{focus: "longitudinal-drive-brake"}});
            const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v2";
            function clamp(value, minimum, maximum) {{ return Math.max(minimum, Math.min(maximum, value)); }}
            const storage = {{}};
            const localStorage = {{
              getItem: key => Object.prototype.hasOwnProperty.call(storage, key) ? storage[key] : null,
              setItem: (key, value) => {{ storage[key] = value; }}
            }};
            {draft_factories}
            {text_value}
            {normalize_draft}
            {load_draft}
            {scope_storage}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const legacy = {{
              schemaVersion: "0.3.0",
              status: "Draft",
              asset: {{id: "PM-1", name: "Brake model", revision: "r1", target: "repo", description: "legacy"}},
              discoveryProfile: {{jurisdiction: "US", vehicleYear: " 2022 ", vehicleMake: " hyundai ", vehicleModel: " tucson "}},
              elements: [], relations: []
            }};
            storage[STORAGE_KEY] = JSON.stringify(legacy);
            const nextDraft = loadDraft();
            const evidenceScope = loadEvidenceDiscoveryScope(legacyEvidenceScopeSeed);
            assert(nextDraft.schemaVersion === "0.5.0", "draft schema migrated");
            assert(!Object.prototype.hasOwnProperty.call(nextDraft, "discoveryProfile"), "combined discovery profile removed from draft");
            assert(nextDraft.plantTargetProfile.vehicleYear.trim() === "2022", "legacy target value retained");
            assert(evidenceScope.jurisdiction === "US" && evidenceScope.language === "ALL" && evidenceScope.lookbackDays === 30, "legacy evidence scope becomes vehicle-independent");
            assert(!Object.prototype.hasOwnProperty.call(evidenceScope, "vehicleYear") && !Object.prototype.hasOwnProperty.call(evidenceScope, "vehicleMake") && !Object.prototype.hasOwnProperty.call(evidenceScope, "vehicleModel"), "legacy vehicle filters are discarded from evidence scope");
            assert(evidenceScope.migratedFrom === "draft.discoveryProfile-v0.3", "migration provenance retained");
            saveEvidenceDiscoveryScope(evidenceScope);
            storage[STORAGE_KEY] = JSON.stringify({{...legacy, discoveryProfile: {{jurisdiction: "US", vehicleYear: "2024", vehicleMake: "KIA", vehicleModel: "EV9"}}}});
            legacyEvidenceScopeSeed = null;
            loadDraft();
            const persistedEvidence = loadEvidenceDiscoveryScope(legacyEvidenceScopeSeed);
            assert(persistedEvidence.jurisdiction === "US" && persistedEvidence.language === "ALL", "stored evidence scope makes legacy migration a one-time copy");
            nextDraft.plantTargetProfile.vehicleModel = "IONIQ 5";
            assert(!Object.prototype.hasOwnProperty.call(persistedEvidence, "vehicleModel"), "plant target and evidence scope are independent objects");
            assert(Array.isArray(nextDraft.situationBindings), "new plant situation bindings initialized");
            JSON.stringify({{
              draftVersion: nextDraft.schemaVersion,
              evidenceJurisdiction: persistedEvidence.jurisdiction,
              evidenceLanguage: persistedEvidence.language,
              targetModel: nextDraft.plantTargetProfile.vehicleModel,
              migratedFrom: persistedEvidence.migratedFrom
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["draftVersion"], "0.5.0")
        self.assertEqual(result["evidenceJurisdiction"], "US")
        self.assertEqual(result["evidenceLanguage"], "ALL")
        self.assertEqual(result["targetModel"], "IONIQ 5")
        self.assertEqual(result["migratedFrom"], "draft.discoveryProfile-v0.3")

    def test_record_normalization_mapping_and_privacy_execute_in_javascript(self):
        pure_functions = section(
            self.source,
            "    function compactPublicText(value)",
            "    function makeTextElement(tag, text, className = \"\")",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity"}},
              {{id: "urn:class:Vehicle", label: "Vehicle"}},
              {{id: "urn:class:FunctionalSystemComponentState", label: "FunctionalSystemComponentState"}},
              {{id: "urn:class:Accelerate", label: "Accelerate"}},
              {{id: "urn:class:Decelerate", label: "Decelerate"}},
              {{id: "urn:class:Stop", label: "Stop"}}
            ];
            const orderedClasses = classes;
            const classIriByLabel = new Map(classes.map(item => [item.label, item.id]));
            {pure_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const retrievedAt = "2026-12-06T01:02:03.000Z";
            const query = {{year: "2022", make: "HYUNDAI", model: "TUCSON"}};
            const complaint = normalizePublicRecord(
              "complaint",
              {{
                odiNumber: 12345678,
                summary: "VIN 1HGCM82633A004352 driver@example.com (202) 555-0136. The brakes failed to stop the vehicle.",
                components: "SERVICE BRAKES",
                products: [{{productYear: 2022, productMake: "HYUNDAI", productModel: "TUCSON"}}],
                dateOfIncident: "2025-02-03"
              }},
              "https://api.nhtsa.gov/complaints/complaintsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
              query,
              retrievedAt
            );
            const recall = normalizePublicRecord(
              "recall",
              {{
                NHTSACampaignNumber: "24V123456",
                Summary: "Fuel pump may fail.",
                Consequence: "A loss of drive power may increase crash risk.",
                Component: "FUEL SYSTEM",
                ModelYear: "2022",
                Make: "HYUNDAI",
                Model: "TUCSON",
                ReportReceivedDate: "2024-03-04"
              }},
              "https://api.nhtsa.gov/recalls/recallsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
              query,
              retrievedAt
            );
            const newsSearchUri = "https://api.gdeltproject.org/api/v2/doc/doc?query=brake&mode=ArtList&format=json&maxrecords=250&timespan=30d&sort=DateDesc";
            const news = normalizePublicRecord(
              "news",
              {{
                url: "https://News.Example/story/Brake-Failure?id=42&utm_source=feed#top",
                title: "Brakes failed and the vehicle was unable to stop",
                seendate: "20261205T010203Z",
                domain: "news.example",
                language: "English",
                sourcecountry: "United States",
                socialimage: "https://news.example/image.jpg",
                body: "This field must never enter the record."
              }},
              newsSearchUri,
              {{jurisdiction: "ALL", language: "ALL", lookbackDays: 30}},
              retrievedAt,
              {{registrySourceId: "gdelt-doc-news"}}
            );
            assert(complaint.sourceKey === "nhtsa:complaint:12345678", "complaint source key");
            assert(complaint.evidenceLevel === "E1" && complaint.evidenceRole === "SituationDiscoveryEvidence", "complaint evidence boundary");
            assert(recall.sourceKey === "nhtsa:recall:24v123456", "recall source key");
            assert(recall.evidenceLevel === "E4" && recall.evidenceRole === "DefectMechanismEvidence", "recall evidence boundary");
            assert(/^gdelt:article:[a-f0-9]{{32}}$/.test(news.sourceKey), "news source key derives from canonical URL");
            assert(news.sourceUri === "https://news.example/story/Brake-Failure?id=42", "tracking parameters and fragment removed without lowercasing the article path");
            assert(news.evidenceLevel === "E0" && news.ontologyLevel === "O1 discovery", "news is discovery evidence only");
            assert(news.excerpt === news.sourceLabel && news.excerpt === "Brakes failed and the vehicle was unable to stop", "only the article title is retained as excerpt");
            assert(news.vehicle === "" && news.component === "", "article vehicle mentions do not become candidate identity fields");
            assert(!Object.prototype.hasOwnProperty.call(news, "body") && !Object.prototype.hasOwnProperty.call(news, "socialimage"), "article body and image are not retained");
            assert(complaint.retrievedAt === retrievedAt && recall.retrievedAt === retrievedAt, "retrieval timestamp retained");
            assert(complaint.excerpt.indexOf("1HGCM82633A004352") < 0, "VIN must be redacted");
            assert(complaint.excerpt.indexOf("driver@example.com") < 0, "email must be redacted");
            assert(complaint.excerpt.indexOf("202) 555-0136") < 0, "phone must be redacted");
            assert(complaint.excerpt.indexOf("[VIN 제외]") >= 0, "VIN marker");
            assert(complaint.excerpt.indexOf("[이메일 제외]") >= 0, "email marker");
            assert(complaint.excerpt.indexOf("[전화번호 제외]") >= 0, "phone marker");

            const complaintSuggestion = suggestOntologyClass(complaint);
            const recallSuggestion = suggestOntologyClass(recall);
            const explicitStop = Object.assign({{}}, complaint, {{excerpt: "The vehicle suddenly stopped in traffic."}});
            assert(complaintSuggestion.classIri === "urn:class:VehicleActivity", "failure claim must remain conservative");
            assert(recallSuggestion.classIri === "urn:class:FunctionalSystemComponentState", "recall maps to a mechanism/state candidate rather than an observed activity");
            assert(suggestOntologyClass(explicitStop).classIri === "urn:class:Stop", "explicit observed stop mapping");
            const matches = candidateMatches(complaint, ["brake", "propulsion", "missing"]);
            assert(matches.length === 1 && matches[0] === "brake", "keyword matching");
            JSON.stringify({{
              complaintKey: complaint.sourceKey,
              recallKey: recall.sourceKey,
              newsKey: news.sourceKey,
              newsUri: news.sourceUri,
              complaintClass: complaintSuggestion.classIri,
              recallClass: recallSuggestion.classIri,
              explicitClass: suggestOntologyClass(explicitStop).classIri,
              matches: matches
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["complaintKey"], "nhtsa:complaint:12345678")
        self.assertEqual(result["recallKey"], "nhtsa:recall:24v123456")
        self.assertRegex(result["newsKey"], r"^gdelt:article:[a-f0-9]{32}$")
        self.assertEqual(result["newsUri"], "https://news.example/story/Brake-Failure?id=42")
        self.assertEqual(result["explicitClass"], "urn:class:Stop")

    def test_approval_decision_chain_and_import_validation_execute_in_javascript(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            completed = subprocess.run(
                [
                    str(ROOT / ".venv" / "bin" / "python"),
                    str(ROOT / "tools" / "discovery_agent.py"),
                    "run",
                    "--input-json",
                    str(ROOT / "tests" / "fixtures" / "gdelt_discovery_sample.json"),
                    "--state",
                    str(temp_path / "state.json"),
                    "--output-dir",
                    str(temp_path / "out"),
                    "--now",
                    "2026-12-05T23:00:00Z",
                    "--force",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
            output_files = list((temp_path / "out").glob("discovery-*.json"))
            self.assertEqual(len(output_files), 1)
            actual_worker_batch = json.loads(output_files[0].read_text(encoding="utf-8"))
        failed_worker_batch = copy.deepcopy(actual_worker_batch)
        failed_run = failed_worker_batch["discoveryRun"]
        failed_worker_batch["batchId"] = failed_worker_batch["batchId"] + "-failed"
        failed_run["runId"] = failed_run["runId"] + "-failed"
        failed_run["status"] = "Failed"
        failed_run["trigger"] = "ManualForce"
        failed_run["successfulSourceIds"] = []
        failed_run["failedSources"] = [{
            "registrySourceId": "gdelt-doc-news",
            "label": failed_run["plannedSources"][0]["label"],
            "sourceType": "news",
            "searchUri": failed_run["plannedSources"][0]["searchUri"],
            "reason": "GDELT request failed: HTTP 429 Too Many Requests",
        }]
        failed_run["counts"] = {key: 0 for key in failed_run["counts"]}
        failed_run["metrics"] = dict(failed_run["counts"])
        failed_run["diagnostics"] = ["자료원 수집 실패: HTTP 429 Too Many Requests"]
        failed_worker_batch["sourceRecords"] = []
        failed_worker_batch["proposals"] = []
        actual_worker_batch_json = json.dumps(actual_worker_batch, ensure_ascii=False)
        failed_worker_batch_json = json.dumps(failed_worker_batch, ensure_ascii=False)
        operational_seed_json = (ROOT / "data" / "operational_instance_seed.json").read_text(encoding="utf-8")
        actual_class_nodes = [
            {
                "id": proposal["ontologyAssessment"]["proposedClassIri"],
                "label": proposal["ontologyAssessment"]["proposedClassIri"].rsplit("#", 1)[-1],
                "layer": proposal["ontologyAssessment"]["classLayer"],
            }
            for proposal in actual_worker_batch["proposals"]
        ]
        actual_class_nodes_json = json.dumps(actual_class_nodes, ensure_ascii=False)
        approval_functions = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeDraft(raw)",
        )
        privacy_functions = section(
            self.source,
            "    function compactPublicText(value)",
            "    function normalizePublicRecord(",
        )
        library_functions = section(
            self.source,
            "    function normalizeLibrarySource(raw)",
            "    function loadInstanceLibrary()",
        )
        identity_functions = section(
            self.source,
            "    function stableFingerprintToken(value)",
            "    function candidateComponentFamily(record)",
        )
        fingerprint_function = section(
            self.source,
            "    function semanticFingerprint(frame, record)",
            "    function candidateLabel(frame)",
        )
        canonical_function = section(
            self.source,
            "    function canonicalSourceUri(value)",
            "    function dedupeDiscoveryRecords(records)",
        )
        transfer_functions = section(
            self.source,
            "    function buildOperationalCandidateTransfer(candidate, mapping, decision)",
            "    function approvePublicCandidate(candidateSnapshot, classIri)",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const FINGERPRINT_VERSION = "SituationFrame-v1";
            const SITUATION_PATTERN_SCOPE = "OperationalSituationPattern";
            const MECHANISM_PATTERN_SCOPE = "DefectMechanismPattern";
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "Partial", "Failed"]);
            const APPROVED_STORAGE_KEY = "openxontology-approved-instance-mappings-v1";
            const OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v2";
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyAwareDiscovery-v1",
              focus: "longitudinal-drive-brake",
              jurisdiction: "US",
              batchMode: "all-relevant-records"
            }});
            const DAILY_AGENT_POLICY = Object.freeze({{kind: "IndependentDailyDiscoveryAgent", version: "OntologyInstanceDiscovery-v4", batchKind: "ontology-discovery-proposal-batch", batchSchemaVersion: "1.0.0", schedule: "08:00", timezone: "Asia/Seoul"}});
            const DISCOVERY_PLANNER_KINDS = new Set([DISCOVERY_POLICY.kind, DAILY_AGENT_POLICY.kind]);
            const DISCOVERY_POLICY_VERSIONS = new Set([DAILY_AGENT_POLICY.version, "OntologyInstanceDiscovery-v3", "OntologyInstanceDiscovery-v2", "OntologyAwareDiscovery-v1"]);
            const ONTOLOGY_ASSESSMENT_DECISIONS = new Set(["Eligible", "NeedsMapping", "Inconsistent", "InsufficientEvidence"]);
            const CANDIDATE_NOVELTY_VALUES = new Set(["New", "Similar", "ExactExistingEvidence"]);
            const DISCOVERY_TERMS = Object.freeze(["brake", "braking", "stop", "decelerate", "accelerate", "acceleration", "propulsion", "power train", "engine", "stall", "throttle", "transmission", "torque", "pedal"]);
            const DISCOVERY_ADAPTERS = Object.freeze([
              {{id: "nhtsa-complaint", sourceType: "complaint", label: "NHTSA Complaint · E1", endpoint: "https://api.nhtsa.gov/complaints/complaintsByVehicle"}},
              {{id: "nhtsa-recall", sourceType: "recall", label: "NHTSA Recall · E4", endpoint: "https://api.nhtsa.gov/recalls/recallsByVehicle"}}
            ]);
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity", layer: "Domain"}},
              {{id: "urn:class:Vehicle", label: "Vehicle", layer: "Domain"}}
            ];
            const byId = new Map(classes.map(item => [item.id, item]));
            const operationalWorkspace = {{
              designSource: {{revision: "test", sha256: "c".repeat(64)}},
              inferenceProfile: {{baseOntologySha256: "a".repeat(64), applicationOntologySha256: "b".repeat(64)}},
              factors: [], situationPatterns: []
            }};
            const draft = {{}};
            const APPLICATION_RELATION_PREDICATES = new Set();
            function blankInstanceLibrary() {{ return {{schemaVersion: "0.5.0", kind: "ontology-instance-candidate-library", sourceRecords: [], instances: [], discoveryRuns: []}}; }}
            function normalizeDiscoveryRun(value) {{ return value; }}
            function isValidDiscoveryRun() {{ return true; }}
            const storage = {{}};
            let failOperationalWrite = false;
            const localStorage = {{
              getItem: function(key) {{ return Object.prototype.hasOwnProperty.call(storage, key) ? storage[key] : null; }},
              setItem: function(key, value) {{
                if (failOperationalWrite && key === OPERATIONAL_STORAGE_KEY) throw new Error("operational storage unavailable");
                storage[key] = value;
              }},
              removeItem: function(key) {{ delete storage[key]; }}
            }};
            {privacy_functions}
            {library_functions}
            {identity_functions}
            {fingerprint_function}
            {canonical_function}
            {approval_functions}
            {transfer_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            function approvedMapping(overrides) {{
              return normalizeApprovedMapping(Object.assign({{
                id: "urn:openxontology:approved-mapping:nhtsa:complaint:12345678",
                sourceKey: "nhtsa:complaint:12345678",
                sourceType: "complaint",
                sourceId: "12345678",
                sourceUri: "https://api.nhtsa.gov/complaints/odinumber?odinumber=12345678",
                searchUri: "https://api.nhtsa.gov/complaints/complaintsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
                provider: "NHTSA",
                jurisdiction: "US",
                evidenceLevel: "E1",
                ontologyLevel: "O2 candidate",
                evidenceRole: "SituationDiscoveryEvidence",
                label: "Complaint mapping",
                excerpt: "The vehicle stopped.",
                typeIri: "urn:class:VehicleActivity",
                mappingReason: "Human-approved conservative mapping.",
                decision: "ApprovedMapping",
                approvalDecisionId: "urn:openxontology:review-decision:test-1",
                approvedAt: "2026-12-06T02:00:00.000Z",
                retrievedAt: "2026-12-06T01:00:00.000Z",
                recordDate: "2025-01-02",
                component: "SERVICE BRAKES",
                vehicle: "2022 HYUNDAI TUCSON"
              }}, overrides || {{}}));
            }}
            function reviewDecision(overrides) {{
              return normalizeReviewDecision(Object.assign({{
                decisionId: "urn:openxontology:review-decision:test-1",
                sourceKey: "nhtsa:complaint:12345678",
                decision: "Approved",
                decidedAt: "2026-12-06T02:00:00.000Z",
                typeIri: "urn:class:VehicleActivity",
                reason: "Human-approved conservative mapping.",
                actor: "User",
                supersedesDecisionId: ""
              }}, overrides || {{}}));
            }}

            const mapping = approvedMapping();
            const approval = reviewDecision();
            assert(isValidApprovedMapping(mapping), "valid approved mapping");
            assert(isValidReviewDecision(approval), "valid review decision");
            assert(validateDecisionChain([approval], [mapping]), "valid one-decision chain");
            assert(deriveActiveApprovedMappings([mapping], [approval]).length === 1, "approved mapping active");
            const upgradedLegacy = upgradeApprovedMapping(mapping);
            assert(upgradedLegacy && isValidApprovedMapping(upgradedLegacy), "legacy mapping upgrades to a valid immutable approved revision");
            const recoveredLegacyCandidate = candidateFromApprovedMapping(upgradedLegacy);
            assert(recoveredLegacyCandidate && isValidCandidateInstance(recoveredLegacyCandidate), "legacy approval preserves a recoverable source-bound candidate lineage");

            const missingRetrievedAt = approvedMapping({{retrievedAt: ""}});
            assert(!isValidApprovedMapping(missingRetrievedAt), "missing retrieval timestamp rejected");
            const mismatchedReason = approvedMapping({{mappingReason: "Changed outside the decision."}});
            assert(!validateDecisionChain([approval], [mismatchedReason]), "decision/mapping mismatch rejected");
            const duplicateDecision = reviewDecision();
            assert(!validateDecisionChain([approval, duplicateDecision], [mapping]), "duplicate decision id rejected");

            const revocation = reviewDecision({{
              decisionId: "urn:openxontology:review-decision:test-2",
              decision: "Revoked",
              decidedAt: "2026-12-06T03:00:00.000Z",
              reason: "User revoked the mapping.",
              supersedesDecisionId: approval.decisionId
            }});
            assert(validateDecisionChain([approval, revocation], [mapping]), "append-only revocation chain valid");
            assert(deriveActiveApprovedMappings([mapping], [approval, revocation]).length === 0, "revocation deactivates without deleting history");
            const discard = reviewDecision({{
              decisionId: "urn:openxontology:review-decision:discard-1",
              decision: "Discarded",
              decidedAt: "2026-12-06T03:30:00.000Z",
              reason: "User discarded the candidate before approval."
            }});
            assert(isValidReviewDecision(discard), "candidate discard is a valid review decision");
            assert(validateDecisionChain([discard], []), "discard-only candidate history needs no approved mapping");
            assert(deriveActiveApprovedMappings([], [discard]).length === 0, "discard never creates an active approved mapping");
            const wrongTypeRevocation = reviewDecision({{
              decisionId: "urn:openxontology:review-decision:test-wrong-type",
              decision: "Revoked",
              decidedAt: "2026-12-06T03:00:00.000Z",
              typeIri: "urn:class:Vehicle",
              reason: "Invalid type-changing revocation.",
              supersedesDecisionId: approval.decisionId
            }});
            assert(!validateDecisionChain([approval, wrongTypeRevocation], [mapping]), "revocation must retain the superseded mapping type");

            const reapprovalMapping = approvedMapping({{
              id: "urn:openxontology:approved-mapping:nhtsa:complaint:12345678:revision-2",
              typeIri: "urn:class:Vehicle",
              mappingReason: "User re-approved with a revised class.",
              approvalDecisionId: "urn:openxontology:review-decision:test-3",
              approvedAt: "2026-12-06T01:30:00.000Z"
            }});
            const reapproval = reviewDecision({{
              decisionId: "urn:openxontology:review-decision:test-3",
              decision: "Approved",
              decidedAt: "2026-12-06T01:30:00.000Z",
              typeIri: "urn:class:Vehicle",
              reason: "User re-approved with a revised class.",
              supersedesDecisionId: revocation.decisionId
            }});
            const reapprovalHistory = [approval, revocation, reapproval];
            const reapprovalMappings = [mapping, reapprovalMapping];
            assert(validateDecisionChain(reapprovalHistory, reapprovalMappings), "linked chain remains valid when the system clock moves backward");
            assert(deriveActiveApprovedMappings(reapprovalMappings, reapprovalHistory)[0].typeIri === "urn:class:Vehicle", "chain head determines the active re-approval");

            const recallMapping = approvedMapping({{
              id: "urn:openxontology:approved-mapping:nhtsa:recall:24v123456",
              sourceKey: "nhtsa:recall:24v123456",
              sourceType: "recall",
              sourceId: "24V123456",
              sourceUri: "https://api.nhtsa.gov/recalls/campaignNumber?campaignNumber=24V123456",
              searchUri: "https://api.nhtsa.gov/recalls/recallsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
              evidenceLevel: "E4",
              evidenceRole: "DefectMechanismEvidence",
              approvalDecisionId: "urn:openxontology:review-decision:import-1",
              approvedAt: "2026-12-06T04:00:00.000Z",
              mappingReason: "Imported human review decision."
            }});
            const recallApproval = reviewDecision({{
              decisionId: "urn:openxontology:review-decision:import-1",
              sourceKey: "nhtsa:recall:24v123456",
              decidedAt: "2026-12-06T04:00:00.000Z",
              reason: "Imported human review decision."
            }});
            assert(validateDecisionChain([approval, recallApproval], [mapping, recallMapping]), "valid imported history merges");
            assert(deriveActiveApprovedMappings([mapping, recallMapping], [approval, recallApproval]).length === 2, "merged approvals active");
            const tamperedRecall = approvedMapping(Object.assign({{}}, recallMapping, {{sourceUri: "https://example.com/not-official"}}));
            assert(!validateDecisionChain([approval, recallApproval], [mapping, tamperedRecall]), "tampered imported source rejected");

            const gdeltSearch = "https://api.gdeltproject.org/api/v2/doc/doc?query=brake&mode=ArtList&format=json&maxrecords=250&timespan=2d&sort=DateDesc";
            const gdeltUri = "https://news.example/daily-agent-story";
            const gdeltId = stableFingerprintToken(gdeltUri);
            const agentSource = normalizeLibrarySource({{
              sourceKey: "gdelt:article:" + gdeltId, sourceType: "news", sourceId: gdeltId,
              sourceLabel: "Vehicle stopped after brake demand", sourceUri: gdeltUri, searchUri: gdeltSearch,
              provider: "GDELT Project", publisher: "news.example", language: "English", sourceCountry: "US", attribution: "GDELT Project", jurisdiction: "US",
              evidenceLevel: "E0", ontologyLevel: "O1 discovery", evidenceRole: "SituationDiscoveryEvidence", recordDate: "2026-12-05T00:00:00Z",
              component: "", vehicle: "", excerpt: "Vehicle stopped after brake demand", retrievedAt: "2026-12-06T00:00:00Z",
              discoveryRunId: "urn:openxontology:discovery-run:daily-test", discoveryScopeSignature: "scope-test", registrySourceId: "gdelt-doc-news",
              discoveryPlannerKind: DAILY_AGENT_POLICY.kind, discoveryPolicy: DAILY_AGENT_POLICY.version, discoveryReason: "scheduled daily worker",
              matchedTerms: ["brake"], candidateInclusionReason: "policy term matched"
            }});
            const agentFrame = {{candidateKind: "SituationCandidate", identityScope: SITUATION_PATTERN_SCOPE, proposedTypeIri: "urn:class:VehicleActivity", situationKind: "Stop", demandKind: "BrakeDemand", responseKind: "Stop", componentFamily: "BrakingSystem", mergeable: true}};
            const agentFingerprint = semanticFingerprint(agentFrame, agentSource);
            const agentIdentity = candidateIdentity(agentFrame.candidateKind, agentFingerprint);
            const proposal = {{
              proposalId: "urn:openxontology:discovery-proposal:test", revision: "1", proposalFingerprint: "f".repeat(64), proposalStatus: "AwaitingReview", reviewable: true, novelty: "New", similarInstanceRefs: [],
              ontologyAssessment: {{decision: "Eligible", proposedClassIri: agentFrame.proposedTypeIri, classExists: true, classLayer: "Domain", classHierarchy: [], restrictionChecks: [], relationChecks: [], disjointnessChecks: [], limitations: ["human review"], checkedAt: "2026-12-06T00:00:00Z", checkerVersion: "test", baseOntologySha256: "a".repeat(64), applicationOntologySha256: "b".repeat(64)}},
              operationalTransfer: {{factorRefs: [], proposedRelationAssertions: [], matchedSituationRefs: [], status: "NeedsRelationCompletion", diagnostic: "no eligible relation subgraph"}},
              candidate: Object.assign({{}}, agentFrame, agentIdentity, {{status: "Candidate", label: "Stop", description: agentSource.excerpt, mappingReason: "explicit activity", semanticFingerprint: agentFingerprint, fingerprintVersion: FINGERPRINT_VERSION, supportingSources: [agentSource], matchedTerms: ["brake"], discoveryRunIds: [agentSource.discoveryRunId], plannerKind: DAILY_AGENT_POLICY.kind, generationPolicy: DAILY_AGENT_POLICY.version, generationReason: "daily agent", createdAt: "2026-12-06T00:00:00Z", updatedAt: "2026-12-06T00:00:00Z"}})
            }};
            const rawBatch = {{kind: DAILY_AGENT_POLICY.batchKind, schemaVersion: DAILY_AGENT_POLICY.batchSchemaVersion, batchId: "urn:openxontology:discovery-batch:test", createdAt: "2026-12-06T00:00:00Z", plannerKind: DAILY_AGENT_POLICY.kind, generationPolicy: DAILY_AGENT_POLICY.version, ontologySnapshot: {{baseOntologySha256: "a".repeat(64), applicationOntologySha256: "b".repeat(64), operationalDesignSourceRevision: "test", operationalDesignSourceSha256: "c".repeat(64)}}, discoveryRun: {{runId: agentSource.discoveryRunId, status: "Complete", startedAt: "2026-12-06T00:00:00Z", completedAt: "2026-12-06T00:01:00Z", localDate: "2026-12-06", policy: DAILY_AGENT_POLICY.version, scopeSignature: agentSource.discoveryScopeSignature, plannedSources: [{{registrySourceId: "gdelt-doc-news", searchUri: gdeltSearch}}], successfulSourceIds: ["gdelt-doc-news"]}}, sourceRecords: [agentSource], proposals: [proposal]}};
            const normalizedBatch = normalizeDiscoveryProposalBatch(rawBatch);
            assert(discoveryProposalBatchErrors(normalizedBatch).length === 0, "v4 proposal batch validates: " + discoveryProposalBatchErrors(normalizedBatch).join(" | "));
            const mergedBatch = mergeDiscoveryProposalBatch(blankInstanceLibrary(), normalizedBatch);
            assert(mergedBatch.ok && mergedBatch.library.instances.length === 1 && mergedBatch.library.sourceRecords.length === 1, "valid batch merges atomically");
            const duplicateBatch = mergeDiscoveryProposalBatch(mergedBatch.library, normalizedBatch);
            assert(duplicateBatch.ok && duplicateBatch.library.instances.length === 1 && duplicateBatch.stats.duplicateCandidates === 1, "exact candidate and source duplicates are excluded");
            const exactUri = "https://news.example/daily-agent-story-followup";
            const exactId = stableFingerprintToken(exactUri);
            const exactSource = normalizeLibrarySource(Object.assign({{}}, agentSource, {{
              sourceKey: "gdelt:article:" + exactId, sourceId: exactId, sourceUri: exactUri,
              sourceLabel: "A second report of the same stop situation", excerpt: "A second report of the same stop situation",
              discoveryRunId: "urn:openxontology:discovery-run:daily-exact", retrievedAt: "2026-12-07T00:00:00Z"
            }}));
            const exactProposal = Object.assign({{}}, proposal, {{
              proposalId: "urn:openxontology:discovery-proposal:exact", proposalFingerprint: "e".repeat(64), proposalStatus: "SuppressedExactExisting",
              reviewable: false, novelty: "ExactExistingEvidence",
              candidate: Object.assign({{}}, proposal.candidate, {{supportingSources: [exactSource], discoveryRunIds: [exactSource.discoveryRunId], matchedTerms: ["stop"], createdAt: "2026-12-07T00:00:00Z", updatedAt: "2026-12-07T00:00:00Z"}})
            }});
            const exactRawBatch = Object.assign({{}}, rawBatch, {{
              batchId: "urn:openxontology:discovery-batch:exact", createdAt: "2026-12-07T00:00:00Z",
              discoveryRun: Object.assign({{}}, rawBatch.discoveryRun, {{runId: exactSource.discoveryRunId, startedAt: "2026-12-07T00:00:00Z", completedAt: "2026-12-07T00:01:00Z", localDate: "2026-12-07"}}),
              sourceRecords: [exactSource], proposals: [exactProposal]
            }});
            const exactMergedBatch = mergeDiscoveryProposalBatch(mergedBatch.library, normalizeDiscoveryProposalBatch(exactRawBatch));
            assert(exactMergedBatch.ok && exactMergedBatch.library.instances.length === 1 && exactMergedBatch.library.sourceRecords.length === 2, "ExactExistingEvidence creates no candidate node but retains its new SourceRecord");
            assert(exactMergedBatch.library.instances[0].supportingSources.length === 2 && exactMergedBatch.stats.exactExcluded === 1 && exactMergedBatch.stats.evidenceMerged === 1, "new exact evidence is linked to the existing candidate");
            const staleBatch = normalizeDiscoveryProposalBatch(Object.assign({{}}, rawBatch, {{ontologySnapshot: Object.assign({{}}, rawBatch.ontologySnapshot, {{baseOntologySha256: "d".repeat(64)}})}}));
            assert(!mergeDiscoveryProposalBatch(mergedBatch.library, staleBatch).ok && mergedBatch.library.instances.length === 1, "stale snapshot rejects the whole batch without mutation");

            const actualWorkerBatch = {actual_worker_batch_json};
            const actualOperationalSeed = {operational_seed_json};
            {actual_class_nodes_json}.forEach(node => byId.set(node.id, node));
            operationalWorkspace.designSource = actualOperationalSeed.designSource;
            operationalWorkspace.inferenceProfile = actualOperationalSeed.inferenceProfile;
            operationalWorkspace.factors = actualOperationalSeed.factors;
            operationalWorkspace.situationPatterns = [];
            const actualNormalizedBatch = normalizeDiscoveryProposalBatch(actualWorkerBatch);
            const actualBatchErrors = discoveryProposalBatchErrors(actualNormalizedBatch);
            assert(actualBatchErrors.length === 0, "actual worker v4 batch crosses the UI validator contract: " + actualBatchErrors.join(" | "));
            const actualProposalSourceKeys = new Set(actualWorkerBatch.proposals.flatMap(item => item.candidate.supportingSources.map(source => source.sourceKey)));
            assert(actualProposalSourceKeys.size === actualWorkerBatch.sourceRecords.length && actualWorkerBatch.sourceRecords.every(source => actualProposalSourceKeys.has(source.sourceKey)), "actual fixture SourceRecords equal the exact union of proposal supportingSources");
            const actualMergedBatch = mergeDiscoveryProposalBatch(blankInstanceLibrary(), actualNormalizedBatch);
            assert(actualMergedBatch.ok && actualMergedBatch.library.instances.length === actualWorkerBatch.proposals.length, "actual worker proposals merge without dropping rich metadata");
            assert(actualMergedBatch.library.instances.every(item => item.ontologyAssessment && item.operationalTransfer && item.novelty), "actual worker assessment, transfer and novelty survive normalization");
            assert(actualMergedBatch.library.discoveryRuns.length === 1 && actualMergedBatch.library.discoveryRuns[0].runId === actualWorkerBatch.discoveryRun.runId, "DailyAgentRun manifest persists with the candidate library");
            const actualReimport = mergeDiscoveryProposalBatch(actualMergedBatch.library, actualNormalizedBatch);
            assert(actualReimport.ok && actualReimport.library.discoveryRuns.length === 1 && actualReimport.stats.runImported === 0, "re-importing the same immutable run does not duplicate the manifest");

            const failedWorkerBatch = {failed_worker_batch_json};
            const failedNormalizedBatch = normalizeDiscoveryProposalBatch(failedWorkerBatch);
            assert(discoveryProposalBatchErrors(failedNormalizedBatch).length === 0, "Failed DailyAgentRun batch remains a valid auditable artifact");
            const failedMergedBatch = mergeDiscoveryProposalBatch(actualMergedBatch.library, failedNormalizedBatch);
            assert(failedMergedBatch.ok && failedMergedBatch.library.instances.length === actualMergedBatch.library.instances.length && failedMergedBatch.library.discoveryRuns.length === 2, "Failed run persists its manifest without creating candidates");

            const dailyCandidate = actualMergedBatch.library.instances.find(item => item.ontologyAssessment.decision === "Eligible");
            assert(dailyCandidate && dailyCandidate.reviewable, "fixture contains one reviewable Eligible candidate");
            const dailySource = dailyCandidate.supportingSources.find(source => source.excerpt === dailyCandidate.description) || dailyCandidate.supportingSources[0];
            const dailyDecisionId = "urn:openxontology:review-decision:daily-agent-test";
            const approvedAt = "2026-12-06T00:30:00Z";
            const dailyMapping = normalizeApprovedMapping(Object.assign({{}}, dailySource, {{
              id: "urn:openxontology:approved-instance:" + stableFingerprintToken(dailyCandidate.semanticFingerprint) + ":daily-agent-test",
              candidateId: dailyCandidate.id, instanceKey: dailyCandidate.instanceKey, candidateKind: dailyCandidate.candidateKind,
              semanticFingerprint: dailyCandidate.semanticFingerprint, fingerprintVersion: dailyCandidate.fingerprintVersion,
              identityScope: dailyCandidate.identityScope, situationKind: dailyCandidate.situationKind, demandKind: dailyCandidate.demandKind,
              responseKind: dailyCandidate.responseKind, componentFamily: dailyCandidate.componentFamily, mergeable: dailyCandidate.mergeable,
              proposedTypeIri: dailyCandidate.proposedTypeIri, candidateLabel: dailyCandidate.label,
              candidateDescription: dailyCandidate.description, candidateMappingReason: dailyCandidate.mappingReason,
              supportingSources: dailyCandidate.supportingSources, discoveryRunIds: dailyCandidate.discoveryRunIds,
              plannerKind: dailyCandidate.plannerKind, generationPolicy: dailyCandidate.generationPolicy, generationReason: dailyCandidate.generationReason,
              label: dailyCandidate.label, excerpt: dailyCandidate.description, typeIri: dailyCandidate.proposedTypeIri,
              mappingReason: dailyCandidate.mappingReason, matchedTerms: dailyCandidate.matchedTerms,
              decision: "ApprovedOperationalSituation", ontologyLevel: "O3 approved", approvalDecisionId: dailyDecisionId,
              approvedAt, discoveryRunId: dailySource.discoveryRunId, discoveryPlannerKind: dailySource.discoveryPlannerKind,
              discoveryPolicy: dailySource.discoveryPolicy, discoveryScopeSignature: dailySource.discoveryScopeSignature,
              discoveryReason: "ApprovedForTransfer runtime test"
            }}));
            const dailyDecision = normalizeReviewDecision({{
              decisionId: dailyDecisionId, reviewSubjectId: dailyCandidate.id, semanticFingerprint: dailyCandidate.semanticFingerprint,
              sourceKey: dailySource.sourceKey, decision: "ApprovedForTransfer", decidedAt: approvedAt,
              typeIri: dailyCandidate.proposedTypeIri, reason: dailyCandidate.mappingReason, actor: "User", supersedesDecisionId: ""
            }});
            assert(isValidApprovedMapping(dailyMapping), "Daily Agent approved mapping validates: " + JSON.stringify(dailyMapping));
            assert(isValidReviewDecision(dailyDecision), "Daily Agent ApprovedForTransfer decision validates: " + JSON.stringify(dailyDecision));
            assert(validateDecisionChain([dailyDecision], [dailyMapping]) && deriveActiveApprovedMappings([dailyMapping], [dailyDecision]).length === 1, "ApprovedForTransfer activates exactly one approved mapping");

            operationalWorkspace.situationPatterns = [{{id: "RIS-UNVERIFIED", revision: "1"}}];
            const unverifiedCandidate = Object.assign({{}}, dailyCandidate, {{operationalTransfer: Object.assign({{}}, dailyCandidate.operationalTransfer, {{matchedSituationRefs: [{{id: "RIS-UNVERIFIED", revision: "1"}}]}})}});
            const transferReceipt = buildOperationalCandidateTransfer(unverifiedCandidate, dailyMapping, dailyDecision);
            assert(transferReceipt.decision === "ApprovedForTransfer" && transferReceipt.status === "NoEligibleRelationSubgraph" && transferReceipt.matchedSituationRefs.length === 0, "v1 metadata cannot pre-authorize an inferred-situation link");

            storage[APPROVED_STORAGE_KEY] = "previous-approval";
            storage[OPERATIONAL_STORAGE_KEY] = "previous-operational";
            normalizeOperationalWorkspace = function(value) {{ return value; }};
            validateOperationalWorkspace = function() {{ return []; }};
            const transferWorkspace = {{marker: "next-workspace", operationalCandidateTransfers: [transferReceipt]}};
            failOperationalWrite = true;
            const failedAtomicCommit = saveApprovalAndOperationalTransfer([dailyMapping], [dailyDecision], transferWorkspace);
            assert(!failedAtomicCommit.ok && storage[APPROVED_STORAGE_KEY] === "previous-approval" && storage[OPERATIONAL_STORAGE_KEY] === "previous-operational", "operational write failure rolls both stores back");
            failOperationalWrite = false;
            const successfulAtomicCommit = saveApprovalAndOperationalTransfer([dailyMapping], [dailyDecision], transferWorkspace);
            const savedApproval = JSON.parse(storage[APPROVED_STORAGE_KEY]);
            const savedWorkspace = JSON.parse(storage[OPERATIONAL_STORAGE_KEY]);
            assert(successfulAtomicCommit.ok && savedApproval.decisions[0].decision === "ApprovedForTransfer" && savedWorkspace.operationalCandidateTransfers[0].status === "NoEligibleRelationSubgraph", "successful atomic commit preserves the decision and transfer together");
            const actualStaleRaw = Object.assign({{}}, actualWorkerBatch, {{ontologySnapshot: Object.assign({{}}, actualWorkerBatch.ontologySnapshot, {{applicationOntologySha256: "0".repeat(64)}})}});
            assert(!mergeDiscoveryProposalBatch(actualMergedBatch.library, normalizeDiscoveryProposalBatch(actualStaleRaw)).ok && actualMergedBatch.library.instances.length === actualWorkerBatch.proposals.length, "actual stale worker batch is rejected atomically");

            JSON.stringify({{
              activeBeforeRevoke: deriveActiveApprovedMappings([mapping], [approval]).length,
              activeAfterRevoke: deriveActiveApprovedMappings([mapping], [approval, revocation]).length,
              activeAfterReapproval: deriveActiveApprovedMappings(reapprovalMappings, reapprovalHistory).length,
              discardValid: validateDecisionChain([discard], []),
              mergedActive: deriveActiveApprovedMappings([mapping, recallMapping], [approval, recallApproval]).length,
              importedAgentCandidates: mergedBatch.library.instances.length,
              duplicateAgentCandidates: duplicateBatch.stats.duplicateCandidates,
              actualWorkerCandidates: actualMergedBatch.library.instances.length,
              actualRunCount: actualMergedBatch.library.discoveryRuns.length,
              failedRunCount: failedMergedBatch.library.discoveryRuns.length,
              dailyDecision: dailyDecision.decision,
              transferStatus: transferReceipt.status,
              exactEvidenceCount: exactMergedBatch.library.instances[0].supportingSources.length
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["activeBeforeRevoke"], 1)
        self.assertEqual(result["activeAfterRevoke"], 0)
        self.assertEqual(result["activeAfterReapproval"], 1)
        self.assertTrue(result["discardValid"])
        self.assertEqual(result["mergedActive"], 2)
        self.assertEqual(result["importedAgentCandidates"], 1)
        self.assertEqual(result["duplicateAgentCandidates"], 1)
        self.assertEqual(result["actualWorkerCandidates"], len(actual_worker_batch["proposals"]))
        self.assertEqual(result["actualRunCount"], 1)
        self.assertEqual(result["failedRunCount"], 2)
        self.assertEqual(result["dailyDecision"], "ApprovedForTransfer")
        self.assertEqual(result["transferStatus"], "NoEligibleRelationSubgraph")
        self.assertEqual(result["exactEvidenceCount"], 2)

    def test_daily_agent_full_run_manifest_normalization_and_failure_validation_execute_in_javascript(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            completed = subprocess.run(
                [
                    str(ROOT / ".venv" / "bin" / "python"),
                    str(ROOT / "tools" / "discovery_agent.py"),
                    "run",
                    "--input-json", str(ROOT / "tests" / "fixtures" / "gdelt_discovery_sample.json"),
                    "--state", str(temp_path / "state.json"),
                    "--output-dir", str(temp_path / "out"),
                    "--now", "2026-12-05T23:00:00Z",
                    "--force",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
            batch_path = next((temp_path / "out").glob("discovery-*.json"))
            complete_run = json.loads(batch_path.read_text(encoding="utf-8"))["discoveryRun"]

        failed_run = copy.deepcopy(complete_run)
        failed_run["runId"] = failed_run["runId"] + "-failed"
        failed_run["status"] = "Failed"
        failed_run["trigger"] = "ManualForce"
        failed_run["successfulSourceIds"] = []
        failed_run["failedSources"] = [{
            "registrySourceId": "gdelt-doc-news",
            "label": failed_run["plannedSources"][0]["label"],
            "sourceType": "news",
            "searchUri": failed_run["plannedSources"][0]["searchUri"],
            "reason": "GDELT request failed: HTTP 429 Too Many Requests",
        }]
        failed_run["counts"] = {key: 0 for key in failed_run["counts"]}
        failed_run["metrics"] = dict(failed_run["counts"])
        failed_run["diagnostics"] = ["자료원 수집 실패: HTTP 429 Too Many Requests"]

        run_functions = section(
            self.source,
            "    function normalizeDiscoveryRunSource(raw, includeSearchUri = false)",
            "    function normalizeLibrarySource(raw)",
        )
        script = textwrap.dedent(
            f"""
            const DAILY_AGENT_POLICY = Object.freeze({{kind: "IndependentDailyDiscoveryAgent", version: "OntologyInstanceDiscovery-v4", schedule: "08:00", timezone: "Asia/Seoul"}});
            const DISCOVERY_POLICY = Object.freeze({{focus: "longitudinal-drive-brake"}});
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "NoChange", "Partial", "Failed"]);
            const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v2";
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            function textArray(value) {{ return Array.isArray(value) ? value.map(textValue).filter(Boolean) : []; }}
            {run_functions}
            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const complete = normalizeDiscoveryRun({json.dumps(complete_run, ensure_ascii=False)});
            const failed = normalizeDiscoveryRun({json.dumps(failed_run, ensure_ascii=False)});
            assert(isValidDailyAgentDiscoveryRun(complete) && isValidDiscoveryRun(complete), "complete v4 run validates through both entry points");
            assert(isValidDailyAgentDiscoveryRun(failed) && isValidDiscoveryRun(failed), "failed v4 run remains a valid manifest");
            assert(complete.sourceRegistry.length === 5 && complete.plannedSources.length === 1 && complete.excludedSources.length === 4, "full registry plan survives normalization");
            assert(failed.failedSources.length === 1 && failed.successfulSourceIds.length === 0 && failed.counts.rawRecords === 0, "failure reason and zero counts survive normalization");
            const tampered = Object.assign({{}}, complete, {{scopeSignature: "not-a-sha"}});
            assert(!isValidDailyAgentDiscoveryRun(tampered), "tampered scope signature is rejected");
            JSON.stringify({{completeStatus: complete.status, failedStatus: failed.status, registryCount: complete.sourceRegistry.length, failureReason: failed.failedSources[0].reason}});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["completeStatus"], "Complete")
        self.assertEqual(result["failedStatus"], "Failed")
        self.assertEqual(result["registryCount"], 5)
        self.assertIn("HTTP 429", result["failureReason"])

    def test_vehicle_agnostic_news_plan_source_and_instance_deduplication_execute_in_javascript(self):
        registry_constants = section(
            self.source,
            '    const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v2";',
            '    const P_LEVELS = new Set(',
        )
        source_contract = section(
            self.source,
            '    function isValidOfficialSourceContract(source, validationContext = "source")',
            "    function isValidApprovedMapping(mapping, requireDecisionLink = true)",
        )
        scope_factory = section(
            self.source,
            "    function blankEvidenceDiscoveryScope()",
            "    function textValue(value)",
        )
        scope_functions = section(
            self.source,
            "    function normalizeEvidenceDiscoveryScope(raw, fallback = null)",
            "    function loadEvidenceDiscoveryScope(fallback = null)",
        )
        library_functions = section(
            self.source,
            "    function normalizeLibrarySource(raw)",
            "    function loadInstanceLibrary()",
        )
        discovery_functions = section(
            self.source,
            "    function compactPublicText(value)",
            '    function makeTextElement(tag, text, className = "")',
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const FINGERPRINT_VERSION = "SituationFrame-v1";
            const SITUATION_PATTERN_SCOPE = "OperationalSituationPattern";
            const MECHANISM_PATTERN_SCOPE = "DefectMechanismPattern";
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "Partial", "Failed"]);
            {registry_constants}
            function clamp(value, minimum, maximum) {{ return Math.max(minimum, Math.min(maximum, value)); }}
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity"}},
              {{id: "urn:class:Accelerate", label: "Accelerate"}},
              {{id: "urn:class:Stop", label: "Stop"}},
              {{id: "urn:class:Decelerate", label: "Decelerate"}}
            ];
            const orderedClasses = classes;
            const byId = new Map(classes.map(item => [item.id, item]));
            const classIriByLabel = new Map(classes.map(item => [item.label, item.id]));
            const instanceLibrary = {{sourceRecords: [], instances: []}};
            const approvedMappings = [];
            let publicCandidates = [];
            {source_contract}
            {scope_factory}
            {scope_functions}
            {library_functions}
            {discovery_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const scope = normalizeEvidenceDiscoveryScope({{
              jurisdiction: "US", language: "EN", lookbackDays: "30",
              vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON"
            }});
            assert(scope.jurisdiction === "US" && scope.language === "EN" && scope.lookbackDays === 30, "vehicle-independent evidence scope normalization");
            assert(!Object.prototype.hasOwnProperty.call(scope, "vehicleYear") && !Object.prototype.hasOwnProperty.call(scope, "vehicleMake") && !Object.prototype.hasOwnProperty.call(scope, "vehicleModel"), "vehicle filters are dropped from evidence scope");
            const signature = evidenceScopeSignature(scope);
            const targetA = {{vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON"}};
            const targetB = {{vehicleYear: "2025", vehicleMake: "KIA", vehicleModel: "EV9"}};
            assert(JSON.stringify(targetA) !== JSON.stringify(targetB) && signature === evidenceScopeSignature(scope), "plant target cannot affect evidence signature");

            const eligible = eligibleDiscoveryAdapters(scope);
            assert(eligible.length === 1 && eligible[0].id === "gdelt-doc-news", "GDELT is the sole live vehicle-independent adapter");
            assert(PUBLIC_SOURCE_REGISTRY.filter(source => source.id === "nhtsa-complaint" || source.id === "nhtsa-recall").every(source => !source.enabled && source.adapterStatus === "Planned"), "vehicle-bound NHTSA adapters remain planned");
            assert(!sourceRightsGatePassed(Object.assign({{}}, eligible[0], {{usageRights: Object.assign({{}}, eligible[0].usageRights, {{retention: false}})}})), "every usage-right dimension is a hard gate");

            const plan = buildAutonomousDiscoveryPlan(scope);
            assert(plan.length === 1 && plan[0].registrySourceId === "gdelt-doc-news", "one GDELT metadata query is planned");
            assert(plan[0].searchUri.indexOf("api.gdeltproject.org/api/v2/doc/doc") >= 0, "official GDELT endpoint");
            assert(plan[0].searchUri.indexOf("mode=ArtList") >= 0 && plan[0].searchUri.indexOf("format=json") >= 0 && plan[0].searchUri.indexOf("timespan=30d") >= 0, "bounded metadata query parameters");
            assert(plan[0].searchUri.indexOf("make=") < 0 && plan[0].searchUri.indexOf("model=") < 0 && plan[0].searchUri.indexOf("modelYear=") < 0, "query contains no vehicle filters");
            assert(plan[0].query.jurisdiction === "US" && plan[0].query.language === "EN", "scope provenance retained");

            const canonicalArticle = canonicalSourceUri("https://News.Example/story/Brake-Failure?id=7&utm_source=feed#top");
            const canonicalArticleVariant = canonicalSourceUri("https://news.example/story/Brake-Failure?id=7");
            assert(canonicalArticle === canonicalArticleVariant, "article canonicalization removes tracking and fragments");
            assert(canonicalArticle.indexOf("/story/Brake-Failure") >= 0, "article path case is preserved");

            const task = plan[0];
            function article(url, title, seenDate) {{
              return normalizePublicRecord(
                "news",
                {{url, title, seendate: seenDate || "20261205T010203Z", domain: "news.example", language: "English", sourcecountry: "United States"}},
                task.searchUri,
                task.query,
                "2026-12-06T01:00:00.000Z",
                {{
                  discoveryRunId: "urn:openxontology:discovery-run:test",
                  discoveryScopeSignature: signature,
                  registrySourceId: task.registrySourceId,
                  discoveryPlannerKind: DISCOVERY_POLICY.kind,
                  discoveryPolicy: DISCOVERY_POLICY.version,
                  discoveryReason: task.planReason
                }}
              );
            }}
            const articleA = article("https://news.example/story/brake-one?utm_source=feed", "Brakes failed and the vehicle was unable to stop");
            const articleADuplicate = article("https://news.example/story/brake-one", "Brakes failed and the vehicle was unable to stop");
            const articleB = article("https://another.example/story/brake-two", "Brakes failed and the vehicle was unable to stop");
            const unrelated = article("https://news.example/story/seat-trim", "Seat trim color options announced");
            assert([articleA, articleADuplicate, articleB, unrelated].every(Boolean), "news metadata normalizes");
            assert([articleA, articleB].every(source => source.vehicle === "" && source.component === "" && source.evidenceLevel === "E0"), "news evidence is vehicle-independent E0 metadata");
            assert(isValidOfficialSourceContract(articleA), "GDELT source contract validates");

            const deduped = dedupeDiscoveryRecords([articleA, articleADuplicate, articleB, unrelated]);
            assert(deduped.duplicateSources === 1 && deduped.records.length === 3, "canonical article duplicates are removed");
            const frameA = inferCandidateFrame(articleA, suggestOntologyClass(articleA));
            const frameB = inferCandidateFrame(articleB, suggestOntologyClass(articleB));
            const fingerprint = semanticFingerprint(frameA, articleA);
            assert(frameA.candidateKind === "SituationCandidate" && frameA.mergeable, "specific braking title creates a mergeable situation candidate");
            assert(fingerprint === semanticFingerprint(frameB, articleB), "same operational frame merges across publishers without vehicle identity");

            const merged = mergeDiscoveredInstances([articleA, articleADuplicate, articleB, unrelated], plan, [], [], []);
            assert(merged.sources.length === 2, "only relevant unique article sources are retained");
            assert(merged.instances.length === 1 && merged.instances[0].candidateKind === "SituationCandidate", "one vehicle-independent operational situation is generated");
            assert(merged.duplicateSources === 1 && merged.duplicateInstances === 1, "source and semantic duplicate counts are separate");
            assert(merged.policyExcludedRecords === 1, "title without ontology terms is excluded by policy");
            assert(merged.instances[0].supportingSources.length === 2, "merged candidate retains both article sources");
            assert(merged.instances[0].supportingSources.every(source => source.vehicle === ""), "no source injects a vehicle into candidate lineage");
            assert(merged.pending.length === 1, "unapproved situation enters human review");
            const excluded = refreshPendingCandidates(merged.instances, [{{semanticFingerprint: fingerprint, decision: "ApprovedOperationalSituation"}}]);
            assert(excluded.length === 0, "approved semantic fingerprint is not recommended twice");
            const tampered = normalizeLibrarySource(Object.assign({{}}, merged.sources[0], {{provider: "Unknown"}}));
            assert(!isValidLibrarySource(tampered), "tampered provider fails the source contract");

            JSON.stringify({{
              planCount: plan.length,
              duplicateSources: merged.duplicateSources,
              instanceCount: merged.instances.length,
              supportingSourceCount: merged.instances[0].supportingSources.length,
              duplicateInstances: merged.duplicateInstances,
              policyExcluded: merged.policyExcludedRecords,
              scopeHasVehicle: Object.prototype.hasOwnProperty.call(scope, "vehicleModel")
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["planCount"], 1)
        self.assertEqual(result["duplicateSources"], 1)
        self.assertEqual(result["instanceCount"], 1)
        self.assertEqual(result["supportingSourceCount"], 2)
        self.assertEqual(result["duplicateInstances"], 1)
        self.assertEqual(result["policyExcluded"], 1)
        self.assertFalse(result["scopeHasVehicle"])

    def test_v04_candidate_library_and_v2_run_are_preserved_during_normalization(self):
        registry_constants = section(
            self.source,
            '    const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v2";',
            '    const P_LEVELS = new Set(',
        )
        source_contract = section(
            self.source,
            '    function isValidOfficialSourceContract(source, validationContext = "source")',
            "    function isValidApprovedMapping(mapping, requireDecisionLink = true)",
        )
        library_functions = section(
            self.source,
            "    function blankInstanceLibrary()",
            "    function loadInstanceLibrary()",
        )
        discovery_functions = section(
            self.source,
            "    function compactPublicText(value)",
            '    function makeTextElement(tag, text, className = "")',
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const FINGERPRINT_VERSION = "SituationFrame-v1";
            const SITUATION_PATTERN_SCOPE = "OperationalSituationPattern";
            const MECHANISM_PATTERN_SCOPE = "DefectMechanismPattern";
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "Partial", "Failed"]);
            {registry_constants}
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity"}},
              {{id: "urn:class:FunctionalSystemComponentState", label: "FunctionalSystemComponentState"}},
              {{id: "urn:class:Accelerate", label: "Accelerate"}},
              {{id: "urn:class:Decelerate", label: "Decelerate"}},
              {{id: "urn:class:Stop", label: "Stop"}}
            ];
            const orderedClasses = classes;
            const byId = new Map(classes.map(item => [item.id, item]));
            const classIriByLabel = new Map(classes.map(item => [item.label, item.id]));
            let instanceLibrary = {{sourceRecords: [], instances: [], discoveryRuns: []}};
            let approvedMappings = [];
            let publicCandidates = [];
            {source_contract}
            {library_functions}
            {discovery_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const runId = "urn:openxontology:discovery-run:legacy-v2";
            const searchComplaint = "https://api.nhtsa.gov/complaints/complaintsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022";
            const searchRecall = "https://api.nhtsa.gov/recalls/recallsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022";
            const legacyScope = {{jurisdiction: "US", vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON", topic: DISCOVERY_POLICY.focus}};
            const legacySignature = [legacyScope.jurisdiction, legacyScope.vehicleYear, legacyScope.vehicleMake, legacyScope.vehicleModel, legacyScope.topic, "PublicSourceRegistry-v1", "OntologyInstanceDiscovery-v2"].join("|").toLocaleLowerCase();
            const excludedIds = ["nhtsa-fars", "nhtsa-crss", "taas", "korea-car-recall", "eu-care", "eu-safety-gate", "licensed-news"];
            const legacyRun = {{
              runId,
              status: "Complete",
              startedAt: "2026-12-06T00:00:00.000Z",
              completedAt: "2026-12-06T02:00:00.000Z",
              scopeSignature: legacySignature,
              scope: legacyScope,
              policy: "OntologyInstanceDiscovery-v2",
              registryVersion: "PublicSourceRegistry-v1",
              plannedSources: [
                {{registrySourceId: "nhtsa-complaint", label: "NHTSA Complaint · E1", sourceType: "complaint", searchUri: searchComplaint}},
                {{registrySourceId: "nhtsa-recall", label: "NHTSA Recall · E4", sourceType: "recall", searchUri: searchRecall}}
              ],
              excludedSources: excludedIds.map(id => ({{registrySourceId: id, label: id, sourceType: "", reason: "legacy gate"}})),
              successfulSourceIds: ["nhtsa-complaint", "nhtsa-recall"],
              failedSources: [],
              counts: {{
                rawRecords: 1, normalizedRecords: 1, normalizationExcludedRecords: 0,
                responseDuplicateRecords: 0, relevantRecords: 1, policyExcludedRecords: 0,
                newSources: 1, newInstances: 1, duplicateSources: 0, duplicateInstances: 0, approvedExcluded: 0
              }}
            }};
            assert(isValidDiscoveryRun(normalizeDiscoveryRun(legacyRun)), "legacy v2 manifest remains valid");

            const source = normalizePublicRecord(
              "complaint",
              {{
                odiNumber: 12345678,
                summary: "The brakes failed to stop the vehicle.",
                components: "SERVICE BRAKES",
                products: [{{productYear: 2022, productMake: "HYUNDAI", productModel: "TUCSON"}}],
                dateOfIncident: "2025-02-03"
              }},
              searchComplaint,
              {{year: "2022", make: "HYUNDAI", model: "TUCSON"}},
              "2026-12-06T01:00:00.000Z",
              {{
                discoveryRunId: runId,
                discoveryScopeSignature: legacySignature,
                registrySourceId: "nhtsa-complaint",
                discoveryPlannerKind: DISCOVERY_POLICY.kind,
                discoveryPolicy: "OntologyInstanceDiscovery-v2",
                discoveryReason: "Legacy vehicle-bound discovery retained for audit history."
              }}
            );
            const candidate = buildCandidateInstance(source, {{planReason: "Legacy deterministic planner."}}, ["brake", "stop"]);
            assert(isValidLibrarySource(source), "legacy source remains valid");
            assert(isValidCandidateInstance(candidate), "legacy candidate remains valid");

            const normalized = normalizeInstanceLibrary({{
              schemaVersion: "0.4.0",
              kind: "ontology-instance-candidate-library",
              sourceRecords: [source],
              instances: [candidate],
              discoveryRuns: [legacyRun]
            }});
            assert(normalized.schemaVersion === "0.5.0", "library envelope migrates to current schema");
            assert(normalized.sourceRecords.length === 1 && normalized.instances.length === 1 && normalized.discoveryRuns.length === 1, "legacy candidate lineage is preserved instead of reset");
            assert(normalized.discoveryRuns[0].scope.vehicleModel === "TUCSON", "legacy manifest retains its historical vehicle-bound scope");

            const currentRunShape = normalizeDiscoveryRun({{
              runId: "urn:openxontology:discovery-run:current-v3",
              status: "Complete",
              startedAt: "2026-12-06T03:00:00.000Z",
              completedAt: "2026-12-06T03:01:00.000Z",
              scopeSignature: "placeholder",
              scope: {{jurisdiction: "ALL", language: "ALL", lookbackDays: 30, topic: DISCOVERY_POLICY.focus, vehicleYear: "2025", vehicleMake: "KIA", vehicleModel: "EV9"}},
              policy: DISCOVERY_POLICY.version,
              registryVersion: PUBLIC_SOURCE_REGISTRY_VERSION,
              plannedSources: [], excludedSources: [], successfulSourceIds: [], failedSources: [], counts: {{}}
            }});
            assert(!Object.prototype.hasOwnProperty.call(currentRunShape.scope, "vehicleYear") && !Object.prototype.hasOwnProperty.call(currentRunShape.scope, "vehicleMake") && !Object.prototype.hasOwnProperty.call(currentRunShape.scope, "vehicleModel"), "current v3 run shape never carries vehicle filters");

            JSON.stringify({{
              migratedSchema: normalized.schemaVersion,
              sources: normalized.sourceRecords.length,
              instances: normalized.instances.length,
              runs: normalized.discoveryRuns.length,
              legacyVehicle: normalized.discoveryRuns[0].scope.vehicleModel,
              currentHasVehicle: Object.prototype.hasOwnProperty.call(currentRunShape.scope, "vehicleModel")
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["migratedSchema"], "0.5.0")
        self.assertEqual(result["sources"], 1)
        self.assertEqual(result["instances"], 1)
        self.assertEqual(result["runs"], 1)
        self.assertEqual(result["legacyVehicle"], "TUCSON")
        self.assertFalse(result["currentHasVehicle"])

    def test_populated_instance_graph_preserves_source_candidate_approval_and_model_lineage(self):
        graph_function = section(
            self.source,
            "    function buildInstanceGraph()",
            "    function updateInstanceDetails(node)",
        )
        script = textwrap.dedent(
            f"""
            function localName(iri) {{
              const hash = iri.lastIndexOf("#");
              const slash = iri.lastIndexOf("/");
              return iri.slice(Math.max(hash, slash) + 1) || iri;
            }}
            const classIri = "urn:class:VehicleActivity";
            const byId = new Map([[classIri, {{id: classIri, label: "VehicleActivity", layer: "Domain", comment: "Vehicle activity"}}]]);
            const source = {{
              sourceKey: "nhtsa:complaint:12345678", sourceType: "complaint", sourceId: "12345678",
              sourceLabel: "NHTSA Complaint ODI 12345678", sourceUri: "https://api.nhtsa.gov/complaints/odinumber?odinumber=12345678",
              searchUri: "https://api.nhtsa.gov/complaints/complaintsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
              provider: "NHTSA", jurisdiction: "US", evidenceLevel: "E1", evidenceRole: "SituationDiscoveryEvidence",
              excerpt: "The brakes failed to stop the vehicle.", retrievedAt: "2026-12-06T01:00:00.000Z",
              discoveryRunId: "urn:openxontology:discovery-run:test", registrySourceId: "nhtsa-complaint",
              matchedApprovedInstanceId: ""
            }};
            const candidate = {{
              id: "urn:openxontology:situation-candidate:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
              instanceKey: "openxontology:situation:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
              candidateKind: "SituationCandidate", label: "제동 요구에 대한 불충분 반응", description: source.excerpt,
              proposedTypeIri: classIri, mappingReason: "Conservative proposal", semanticFingerprint: "fingerprint",
              fingerprintVersion: "SituationFrame-v1", identityScope: "OperationalSituationPattern",
              situationKind: "BrakeAppliedWithoutExpectedDeceleration", demandKind: "BrakeDemand",
              responseKind: "InsufficientBrakingResponse", componentFamily: "BrakingSystem", mergeable: true,
              supportingSources: [source], discoveryRunIds: [source.discoveryRunId], createdAt: source.retrievedAt, updatedAt: source.retrievedAt
            }};
            const approved = {{
              id: "urn:openxontology:approved-instance:test", candidateId: candidate.id, instanceKey: candidate.instanceKey,
              candidateKind: candidate.candidateKind, label: "승인 운용상황", excerpt: candidate.description, typeIri: classIri,
              mappingReason: candidate.mappingReason, semanticFingerprint: candidate.semanticFingerprint,
              fingerprintVersion: candidate.fingerprintVersion, identityScope: candidate.identityScope,
              situationKind: candidate.situationKind, demandKind: candidate.demandKind, responseKind: candidate.responseKind,
              componentFamily: candidate.componentFamily, ontologyLevel: "O3 approved", approvalDecisionId: "urn:decision:test",
              approvedAt: "2026-12-06T02:00:00.000Z", supportingSources: [source], discoveryRunId: source.discoveryRunId,
              discoveryPolicy: "OntologyInstanceDiscovery-v2", discoveryReason: "Reviewed"
            }};
            const data = {{
              instances: [{{id: "base-1", label: "Base instance", iri: "urn:base:1", comment: "Base", types: [classIri]}}],
              instanceEdges: []
            }};
            const instanceLibrary = {{sourceRecords: [source], instances: [candidate]}};
            const approvedMappings = [approved];
            function situationPatternFingerprint(pattern) {{ return pattern.id + "@" + pattern.revision; }}
            function scenarioPatternFingerprint(scenario) {{ return scenario.id + "@" + scenario.revision; }}
            const operationalWorkspace = {{
              designSource: {{id: "urn:design:operational", title: "Operational baseline", kind: "CatalogDesignSource", status: "Baseline", sha256: "a".repeat(64), description: "Curated design source", path: "OPERATIONAL.md", revision: "v1"}},
              catalogSources: [{{id: "urn:design:operational", title: "Operational baseline", kind: "CatalogDesignSource", status: "Baseline", sha256: "a".repeat(64), description: "Curated design source", locator: "OPERATIONAL.md", revision: "v1"}}],
              factors: [{{id: "OS-L1-DECEL", revision: "1", label: "감속", definition: "실제 감속", reviewStatus: "Candidate", mappingStatus: "Exact", openXClassIri: classIri, mappingReason: "Direct mapping", catalogSourceId: "urn:design:operational", catalogSourceRevision: "v1", sourceRef: "OPERATIONAL.md:84"}}],
              situationPatterns: [{{id: "OS-L2-1", revision: "1", label: "감속 상황", description: "정적 상황", reviewStatus: "Candidate", factorRoles: [{{factorId: "OS-L1-DECEL", factorRevision: "1", role: "egoResponse"}}], constraints: [], assumptions: []}}],
              scenarioPatterns: [{{id: "OS-L3-1", revision: "1", label: "감속 시나리오", reviewStatus: "Candidate", initialSituationId: "OS-L2-1", initialSituationRevision: "1", steps: [{{order: 0, kind: "InitialScene", label: "초기", factorRefs: [{{factorId: "OS-L1-DECEL", factorRevision: "1"}}]}}], assumptions: []}}],
              assessments: [{{id: "ASSESS-1", scenarioId: "OS-L3-1", scenarioRevision: "1", status: "Undetermined", reviewStatus: "Candidate", rationale: "정량값 부족", gateResults: {{physical: "Unknown"}}, assumptions: []}}]
            }};
            const draft = {{
              asset: {{id: "PM-1", name: "Brake model", revision: "r1", target: "repo", description: "Draft"}},
              plantTargetProfile: {{jurisdiction: "KR", vehicleYear: "2025", vehicleMake: "HYUNDAI", vehicleModel: "IONIQ 5", powertrain: "EV", brakeSystem: "BBW"}},
              elements: [{{id: "brake", name: "Brake actuator", pLevel: "P2", notes: "Gap", semanticClassIri: classIri, modelPath: "Vehicle/Brake", interfaceRef: "brakeDemand", kind: "component"}}],
              relations: [],
              situationBindings: [{{approvedInstanceId: approved.id, elementId: "brake", relationType: "coversSituation", notes: "Coverage"}}]
            }};
            const instanceFilter = {{value: "all"}};
            {graph_function}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const allGraph = buildInstanceGraph();
            const kinds = new Set(allGraph.nodes.map(node => node.kind));
            ["base", "evidence", "candidate", "approved", "asset", "draft", "class"].forEach(kind => assert(kinds.has(kind), "missing node kind " + kind));
            ["supportsCandidate", "proposedType", "approvedAs", "supportsApproved", "rdf:type", "coversSituation"].forEach(label => assert(allGraph.edges.some(edge => edge.label === label), "missing lineage edge " + label));
            ["operational", "assessment"].forEach(kind => assert(kinds.has(kind), "missing operational node kind " + kind));
            const classificationNode = allGraph.nodes.find(node => node.id.indexOf("operational-factor:") === 0);
            const situationNode = allGraph.nodes.find(node => node.id.indexOf("operational-situation:") === 0);
            const scenarioNode = allGraph.nodes.find(node => node.id.indexOf("operational-scenario:") === 0);
            assert(classificationNode.rdfTypeIris.includes("urn:openxontology:application#OperationalClassificationConcept"), "classification concept exposes its Application Ontology rdf:type");
            assert(situationNode.rdfTypeIris.includes("urn:openxontology:application#InferredOperationalSituation"), "inferred situation exposes its Application Ontology rdf:type");
            assert(scenarioNode.rdfTypeIris.includes("urn:openxontology:application#TemporalScenario"), "temporal scenario exposes its Application Ontology rdf:type");
            assert(allGraph.edges.some(edge => edge.source === classificationNode.id && edge.label === "denotesClass"), "classification vocabulary mapping is shown as denotesClass");
            assert(allGraph.edges.filter(edge => [classificationNode.id, situationNode.id, scenarioNode.id].includes(edge.source) && edge.label === "rdf:type").length === 3, "every operational ontology instance has an explicit rdf:type edge");
            assert(!kinds.has("extension"), "retired plant extension cases are absent from the active graph");
            ["definesFactor", "usesFactor:egoResponse", "hasInitialSituation", "assessedBy"].forEach(label => assert(allGraph.edges.some(edge => edge.label === label), "missing operational lineage edge " + label));
            ["producesExtensionCase", "targetsRevision", "affectsElement"].forEach(label => assert(!allGraph.edges.some(edge => edge.label === label), "retired extension lineage edge must be absent: " + label));
            assert(allGraph.nodes.some(node => node.id.indexOf("design-source:") === 0), "all view retains classification catalog provenance");

            instanceFilter.value = "candidate";
            const candidateGraph = buildInstanceGraph();
            assert(candidateGraph.nodes.some(node => node.kind === "candidate") && candidateGraph.nodes.some(node => node.kind === "evidence"), "candidate view retains evidence lineage");
            assert(!candidateGraph.nodes.some(node => node.kind === "approved" || node.kind === "draft"), "candidate view excludes approval and model nodes");

            instanceFilter.value = "draft";
            const draftGraph = buildInstanceGraph();
            assert(draftGraph.nodes.some(node => node.kind === "approved") && draftGraph.nodes.some(node => node.kind === "draft"), "model view includes the bound approved instance");
            assert(draftGraph.edges.some(edge => edge.label === "coversSituation"), "model binding remains visible");
            assert(!draftGraph.nodes.some(node => node.id.indexOf("design-source:") === 0 || node.id === "source:" + source.sourceKey || node.kind === "candidate"), "model view avoids unrelated catalog and external discovery clutter after extension graph retirement");

            JSON.stringify({{
              allNodes: allGraph.nodes.length,
              allEdges: allGraph.edges.length,
              candidateNodes: candidateGraph.nodes.length,
              draftNodes: draftGraph.nodes.length
            }});
            """
        )
        result = run_javascript(script)
        self.assertGreaterEqual(result["allNodes"], 7)
        self.assertGreaterEqual(result["allEdges"], 6)
        self.assertGreaterEqual(result["candidateNodes"], 3)
        self.assertGreaterEqual(result["draftNodes"], 4)

    # Retained as a reference probe for a future explicit discovery reactivation.
    # The active Paused contract is exercised in test_operational_instance_runtime.py.
    def legacy_autonomous_news_generation_approval_and_plant_scope_independence_execute_in_javascript(self):
        registry_constants = section(
            self.source,
            '    const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v2";',
            '    const P_LEVELS = new Set(',
        )
        approval_functions = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeDraft(raw)",
        )
        scope_factory = section(
            self.source,
            "    function blankEvidenceDiscoveryScope()",
            "    function textValue(value)",
        )
        scope_functions = section(
            self.source,
            "    function normalizeEvidenceDiscoveryScope(raw, fallback = null)",
            "    function loadEvidenceDiscoveryScope(fallback = null)",
        )
        library_functions = section(
            self.source,
            "    function blankInstanceLibrary()",
            "    let draft = loadDraft();",
        )
        public_functions = section(
            self.source,
            "    function compactPublicText(value)",
            '    function makeTextElement(tag, text, className = "")',
        )
        approve_function = section(
            self.source,
            "    function approvePublicCandidate(candidateSnapshot, classIri)",
            "    function renderRecommendationList()",
        )
        revoke_function = section(
            self.source,
            "    function removeApprovedMapping(approvedInstanceId)",
            "    function renderApprovedMappings()",
        )
        agent_functions = section(
            self.source,
            "    function invalidateAutonomousDiscovery()",
            '    document.getElementById("agent-discovery-start").addEventListener("click",',
        )
        agent_functions = agent_functions.replace(
            "async function startAutonomousDiscovery", "function startAutonomousDiscovery"
        ).replace("await fetch(", "fetch(").replace(
            "await response.json()", "response.json()"
        )
        activate_function = section(
            self.source,
            "    function activateTab(name)",
            "    tabs.forEach((tab, index) =>",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const APPROVED_STORAGE_KEY = "openxontology-approved-instance-mappings-v1";
            const EVIDENCE_SCOPE_STORAGE_KEY = "openxontology-evidence-discovery-scope-v1";
            const INSTANCE_LIBRARY_STORAGE_KEY = "openxontology-instance-candidate-library-v1";
            const FINGERPRINT_VERSION = "SituationFrame-v1";
            const SITUATION_PATTERN_SCOPE = "OperationalSituationPattern";
            const MECHANISM_PATTERN_SCOPE = "DefectMechanismPattern";
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "Partial", "Failed"]);
            {registry_constants}
            function clamp(value, minimum, maximum) {{ return Math.max(minimum, Math.min(maximum, value)); }}
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity", layer: "Domain", comment: "Activity"}},
              {{id: "urn:class:Vehicle", label: "Vehicle", layer: "Domain", comment: "Vehicle"}},
              {{id: "urn:class:FunctionalSystemComponentState", label: "FunctionalSystemComponentState", layer: "Core", comment: "Component state"}},
              {{id: "urn:class:SystemState", label: "SystemState", layer: "Core", comment: "System state"}},
              {{id: "urn:class:Accelerate", label: "Accelerate", layer: "Domain", comment: "Accelerate"}},
              {{id: "urn:class:Decelerate", label: "Decelerate", layer: "Domain", comment: "Decelerate"}},
              {{id: "urn:class:Stop", label: "Stop", layer: "Domain", comment: "Stop"}}
            ];
            const byId = new Map(classes.map(item => [item.id, item]));
            const orderedClasses = classes;
            const classIriByLabel = new Map(classes.map(item => [item.label, item.id]));
            const storage = {{}};
            let storageFails = false;
            const localStorage = {{
              getItem: key => Object.prototype.hasOwnProperty.call(storage, key) ? storage[key] : null,
              setItem: (key, value) => {{ if (storageFails) throw new Error("quota"); storage[key] = value; }}
            }};
            let uuidCounter = 0;
            globalThis.crypto = {{randomUUID: () => "test-uuid-" + (++uuidCounter)}};
            {scope_factory}
            {scope_functions}
            {public_functions}
            {library_functions}
            {approval_functions}

            function makeElement(value) {{
              return {{
                value: value || "", textContent: "", className: "", disabled: false, files: [], handlers: {{}},
                addEventListener: function(type, handler) {{ this.handlers[type] = handler; }},
                focus: function() {{}}, scrollIntoView: function() {{}}, replaceChildren: function() {{}}, append: function() {{}}
              }};
            }}
            const elements = {{
              "agent-discovery-status": makeElement(),
              "agent-discovery-start": makeElement(),
              "agent-discovery-scope": makeElement(),
              "agent-discovery-sources": makeElement(),
              "agent-discovery-focus": makeElement(),
              "agent-discovery-policy": makeElement(),
              "agent-source-coverage": makeElement()
            }};
            const document = {{getElementById: id => elements[id] || (elements[id] = makeElement())}};
            const window = {{confirm: () => true}};
            const panels = new Map([
              ["ontology", {{hidden: false}}], ["instances", {{hidden: true}}],
              ["recommendations", {{hidden: true}}], ["composer", {{hidden: true}}]
            ]);
            const tabs = ["ontology", "instances", "recommendations", "composer"].map(name => ({{
              id: "tab-" + name,
              setAttribute: function(key, value) {{ if (key === "aria-selected") this.selected = value; }}
            }}));
            let renderCount = 0;
            function renderRecommendationWorkspace() {{ renderCount += 1; }}
            function renderComposer() {{}}
            function updateSummary() {{}}
            function drawInstanceGraph() {{}}

            let draft = {{
              schemaVersion: "0.5.0", status: "Draft",
              asset: {{id: "PM-1", name: "Brake model", revision: "r1", target: "", description: ""}},
              plantTargetProfile: {{jurisdiction: "US", vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON", powertrain: "ICE", brakeSystem: "ABS"}},
              elements: [], relations: [], situationBindings: []
            }};
            let evidenceScope = normalizeEvidenceDiscoveryScope({{jurisdiction: "ALL", language: "ALL", lookbackDays: 30}});
            let instanceLibrary = blankInstanceLibrary();
            let approvedMappingRecords = [];
            let reviewDecisions = [];
            let approvedMappings = [];
            let publicCandidates = [];
            let discoveryController = null;
            let discoverySequence = 0;
            let lastDiscoverySignature = "";
            let discoveryPhase = "idle";
            let abortCount = 0;
            function AbortController() {{ this.signal = {{}}; }}
            AbortController.prototype.abort = function() {{ abortCount += 1; }};

            let recordSet = "base";
            let fetchMode = "success";
            const fetchCalls = [];
            function article(url, title, date) {{
              return {{
                url,
                title,
                seendate: date || "20261205T010203Z",
                domain: url.indexOf("another.example") >= 0 ? "another.example" : "news.example",
                language: "English",
                sourcecountry: "United States",
                socialimage: "https://news.example/image.jpg"
              }};
            }}
            function articleRows() {{
              if (recordSet === "base") return [
                article("https://news.example/story/brake-one?utm_source=feed", "Vehicle brakes failed to stop on a highway"),
                article("https://news.example/story/brake-one", "Vehicle brakes failed to stop on a highway"),
                article("https://another.example/story/brake-two", "Vehicle brakes failed to stop on a highway"),
                article("https://news.example/story/seat-trim", "New seat trim color options announced")
              ];
              const suffix = recordSet === "new" ? "three" : "four";
              return [article("https://news.example/story/brake-" + suffix, "Vehicle brakes failed to stop on a highway", recordSet === "new" ? "20261205T020203Z" : "20261205T030203Z")];
            }}
            function fetch(uri) {{
              fetchCalls.push(String(uri));
              if (fetchMode === "abort") throw {{name: "AbortError"}};
              if (fetchMode === "error") return {{ok: false, status: 429, json: () => ({{articles: []}})}};
              return {{ok: true, status: 200, json: () => ({{articles: articleRows()}})}};
            }}

            {approve_function}
            {revoke_function}
            {agent_functions}
            {activate_function}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            activateTab("recommendations");
            assert(fetchCalls.length === 1, "one live GDELT adapter executes automatically");
            assert(fetchCalls[0].indexOf("api.gdeltproject.org/api/v2/doc/doc") >= 0 && fetchCalls[0].indexOf("make=") < 0 && fetchCalls[0].indexOf("model=") < 0, "runtime query is vehicle-independent");
            assert(instanceLibrary.sourceRecords.length === 2, "canonical duplicate and irrelevant article are not stored");
            assert(instanceLibrary.sourceRecords.every(source => source.sourceType === "news" && source.vehicle === "" && source.component === ""), "stored news sources contain no vehicle identity");
            assert(instanceLibrary.instances.length === 1 && publicCandidates.length === 1, "equivalent articles create one review candidate");
            assert(instanceLibrary.instances[0].candidateKind === "SituationCandidate" && instanceLibrary.instances[0].supportingSources.length === 2, "operational situation aggregates independent publishers");
            assert(approvedMappings.length === 0, "automatic generation never auto-approves");
            assert(instanceLibrary.discoveryRuns.length === 1 && instanceLibrary.discoveryRuns[0].status === "Complete", "complete run manifest is persisted");
            assert(instanceLibrary.discoveryRuns[0].plannedSources.length === 1 && instanceLibrary.discoveryRuns[0].plannedSources[0].registrySourceId === "gdelt-doc-news", "manifest records the sole live source");
            assert(instanceLibrary.discoveryRuns[0].counts.rawRecords === 4 && instanceLibrary.discoveryRuns[0].counts.normalizedRecords === 4, "raw and normalized counts retained");
            assert(instanceLibrary.discoveryRuns[0].counts.responseDuplicateRecords === 1 && instanceLibrary.discoveryRuns[0].counts.relevantRecords === 2 && instanceLibrary.discoveryRuns[0].counts.policyExcludedRecords === 1, "dedupe and title policy counts are distinct");
            assert(!Object.prototype.hasOwnProperty.call(instanceLibrary.discoveryRuns[0].scope, "vehicleYear") && !Object.prototype.hasOwnProperty.call(instanceLibrary.discoveryRuns[0].scope, "vehicleMake") && !Object.prototype.hasOwnProperty.call(instanceLibrary.discoveryRuns[0].scope, "vehicleModel"), "v3 manifest scope contains no vehicle filters");
            assert(instanceLibrary.sourceRecords.every(source => source.matchedTerms.length && source.candidateInclusionReason), "retained source explains why it became a candidate");
            activateTab("recommendations");
            assert(fetchCalls.length === 1, "same evidence scope is cached");

            draft.plantTargetProfile.vehicleYear = "2025";
            draft.plantTargetProfile.vehicleMake = "KIA";
            draft.plantTargetProfile.vehicleModel = "EV9";
            draft.elements.push({{id: "brake", semanticClassIri: "urn:class:Decelerate"}});
            activateTab("ontology");
            activateTab("recommendations");
            assert(fetchCalls.length === 1, "plant target changes cannot invalidate evidence discovery");

            evidenceScope = normalizeEvidenceDiscoveryScope({{jurisdiction: "ALL", language: "EN", lookbackDays: 30}});
            invalidateAutonomousDiscovery();
            recordSet = "new";
            activateTab("ontology");
            activateTab("recommendations");
            assert(fetchCalls.length === 2, "evidence language change creates an independent run");
            assert(instanceLibrary.discoveryRuns.length === 2 && instanceLibrary.discoveryRuns[1].scope.language === "EN", "new run records the vehicle-independent scope");
            assert(instanceLibrary.sourceRecords.length === 3 && instanceLibrary.instances.length === 1, "new article source enriches the same situation instance");
            assert(instanceLibrary.instances[0].supportingSources.length === 3, "candidate retains cross-run provenance");

            const situation = publicCandidates[0];
            storageFails = true;
            approvePublicCandidate(situation, "urn:class:VehicleActivity");
            assert(approvedMappings.length === 0 && reviewDecisions.length === 0, "failed approval persistence is atomic");
            storageFails = false;
            approvePublicCandidate(situation, "urn:class:VehicleActivity");
            assert(approvedMappings.length === 1 && approvedMappings[0].decision === "ApprovedOperationalSituation", "user approval creates the operational situation instance");
            assert(approvedMappings[0].supportingSources.length === 3 && reviewDecisions[0].reviewSubjectId === situation.id, "approval retains candidate and source lineage");
            assert(publicCandidates.length === 0, "approved fingerprint is removed from recommendations");

            evidenceScope = normalizeEvidenceDiscoveryScope({{jurisdiction: "ALL", language: "EN", lookbackDays: 31}});
            invalidateAutonomousDiscovery();
            recordSet = "approved-extra";
            activateTab("ontology");
            activateTab("recommendations");
            assert(fetchCalls.length === 3 && instanceLibrary.discoveryRuns.length === 3, "new period scope executes without a plant vehicle filter");
            const enriched = instanceLibrary.instances.find(item => item.semanticFingerprint === situation.semanticFingerprint);
            assert(enriched.supportingSources.length === 4 && publicCandidates.length === 0, "new evidence enriches but does not duplicate an active approval");

            const approvedId = approvedMappings[0].id;
            removeApprovedMapping(approvedId);
            assert(approvedMappings.length === 0 && reviewDecisions.length === 2 && reviewDecisions[1].decision === "Revoked", "revocation is append-only");
            const returned = publicCandidates.find(item => item.semanticFingerprint === situation.semanticFingerprint);
            assert(returned && returned.supportingSources.length === 4, "revoked situation returns with all accumulated evidence");

            fetchMode = "error";
            assert(!startAutonomousDiscovery({{force: true}}), "GDELT failure rejects candidate generation");
            assert(instanceLibrary.discoveryRuns.length === 4 && instanceLibrary.discoveryRuns[3].status === "Failed", "failed adapter run remains auditable");
            assert(elements["agent-discovery-status"].textContent.indexOf("429") >= 0, "rate-limit failure is explained");

            JSON.stringify({{
              automaticFetches: fetchCalls.length,
              finalSources: instanceLibrary.sourceRecords.length,
              finalInstances: instanceLibrary.instances.length,
              aggregatedEvidence: returned.supportingSources.length,
              decisionCount: reviewDecisions.length,
              discoveryRunCount: instanceLibrary.discoveryRuns.length,
              targetModel: draft.plantTargetProfile.vehicleModel,
              scopeHasVehicle: Object.prototype.hasOwnProperty.call(evidenceScope, "vehicleModel")
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["automaticFetches"], 4)
        self.assertEqual(result["finalSources"], 4)
        self.assertEqual(result["finalInstances"], 1)
        self.assertEqual(result["aggregatedEvidence"], 4)
        self.assertEqual(result["decisionCount"], 2)
        self.assertEqual(result["discoveryRunCount"], 4)
        self.assertEqual(result["targetModel"], "EV9")
        self.assertFalse(result["scopeHasVehicle"])


if __name__ == "__main__":
    unittest.main()
