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
SimpleSearchParams.prototype.get = function(key) {
  return Object.prototype.hasOwnProperty.call(this.values, key) ? this.values[key] : null;
};
SimpleSearchParams.prototype.toString = function() {
  return Object.keys(this.values).map(key => encodeURIComponent(key) + "=" + encodeURIComponent(this.values[key])).join("&");
};

function URLSearchParams(initial) { return new SimpleSearchParams(initial); }
function URL(value) {
  const match = String(value).match(/^(https?):\/\/([^\/?#]+)([^?#]*)(?:\?([^#]*))?/);
  if (!match) throw new Error("Invalid URL");
  this.protocol = match[1] + ":";
  this.hostname = match[2];
  this.pathname = match[3] || "/";
  this.searchParams = new SimpleSearchParams(match[4] || "");
}
Object.defineProperty(URL.prototype, "search", {
  set: function(value) { this.searchParams = new SimpleSearchParams(value); },
  get: function() { const query = this.searchParams.toString(); return query ? "?" + query : ""; }
});
URL.prototype.toString = function() {
  return this.protocol + "//" + this.hostname + this.pathname + this.search;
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
            const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v1";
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
            assert(nextDraft.schemaVersion === "0.4.0", "draft schema migrated");
            assert(!Object.prototype.hasOwnProperty.call(nextDraft, "discoveryProfile"), "combined discovery profile removed from draft");
            assert(nextDraft.plantTargetProfile.vehicleYear.trim() === "2022", "legacy target value retained");
            assert(evidenceScope.vehicleYear === "2022" && evidenceScope.vehicleMake === "HYUNDAI" && evidenceScope.vehicleModel === "TUCSON", "legacy evidence scope normalized");
            assert(evidenceScope.migratedFrom === "draft.discoveryProfile-v0.3", "migration provenance retained");
            saveEvidenceDiscoveryScope(evidenceScope);
            storage[STORAGE_KEY] = JSON.stringify({{...legacy, discoveryProfile: {{jurisdiction: "US", vehicleYear: "2024", vehicleMake: "KIA", vehicleModel: "EV9"}}}});
            legacyEvidenceScopeSeed = null;
            loadDraft();
            const persistedEvidence = loadEvidenceDiscoveryScope(legacyEvidenceScopeSeed);
            assert(persistedEvidence.vehicleModel === "TUCSON", "stored evidence scope makes legacy migration a one-time copy");
            nextDraft.plantTargetProfile.vehicleModel = "IONIQ 5";
            assert(persistedEvidence.vehicleModel === "TUCSON", "plant target and evidence scope are independent objects");
            assert(Array.isArray(nextDraft.situationBindings), "new plant situation bindings initialized");
            JSON.stringify({{
              draftVersion: nextDraft.schemaVersion,
              evidenceModel: persistedEvidence.vehicleModel,
              targetModel: nextDraft.plantTargetProfile.vehicleModel,
              migratedFrom: persistedEvidence.migratedFrom
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["draftVersion"], "0.4.0")
        self.assertEqual(result["evidenceModel"], "TUCSON")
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
            assert(complaint.sourceKey === "nhtsa:complaint:12345678", "complaint source key");
            assert(complaint.evidenceLevel === "E1" && complaint.evidenceRole === "SituationDiscoveryEvidence", "complaint evidence boundary");
            assert(recall.sourceKey === "nhtsa:recall:24v123456", "recall source key");
            assert(recall.evidenceLevel === "E4" && recall.evidenceRole === "DefectMechanismEvidence", "recall evidence boundary");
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
        self.assertEqual(result["explicitClass"], "urn:class:Stop")

    def test_approval_decision_chain_and_import_validation_execute_in_javascript(self):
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
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const FINGERPRINT_VERSION = "SituationFrame-v1";
            const SITUATION_PATTERN_SCOPE = "OperationalSituationPattern";
            const MECHANISM_PATTERN_SCOPE = "DefectMechanismPattern";
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "Partial", "Failed"]);
            const APPROVED_STORAGE_KEY = "openxontology-approved-instance-mappings-v1";
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyAwareDiscovery-v1",
              focus: "longitudinal-drive-brake",
              jurisdiction: "US",
              batchMode: "all-relevant-records"
            }});
            const DISCOVERY_TERMS = Object.freeze(["brake", "braking", "stop", "decelerate", "accelerate", "acceleration", "propulsion", "power train", "engine", "stall", "throttle", "transmission", "torque", "pedal"]);
            const DISCOVERY_ADAPTERS = Object.freeze([
              {{id: "nhtsa-complaint", sourceType: "complaint", label: "NHTSA Complaint · E1", endpoint: "https://api.nhtsa.gov/complaints/complaintsByVehicle"}},
              {{id: "nhtsa-recall", sourceType: "recall", label: "NHTSA Recall · E4", endpoint: "https://api.nhtsa.gov/recalls/recallsByVehicle"}}
            ]);
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity"}},
              {{id: "urn:class:Vehicle", label: "Vehicle"}}
            ];
            const byId = new Map(classes.map(item => [item.id, item]));
            const localStorage = {{getItem: function() {{ return null; }}, setItem: function() {{}}}};
            {privacy_functions}
            {library_functions}
            {identity_functions}
            {fingerprint_function}
            {canonical_function}
            {approval_functions}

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

            JSON.stringify({{
              activeBeforeRevoke: deriveActiveApprovedMappings([mapping], [approval]).length,
              activeAfterRevoke: deriveActiveApprovedMappings([mapping], [approval, revocation]).length,
              activeAfterReapproval: deriveActiveApprovedMappings(reapprovalMappings, reapprovalHistory).length,
              mergedActive: deriveActiveApprovedMappings([mapping, recallMapping], [approval, recallApproval]).length
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["activeBeforeRevoke"], 1)
        self.assertEqual(result["activeAfterRevoke"], 0)
        self.assertEqual(result["activeAfterReapproval"], 1)
        self.assertEqual(result["mergedActive"], 2)

    def test_separated_discovery_plan_source_and_instance_deduplication_execute_in_javascript(self):
        source_contract = section(
            self.source,
            "    function isValidOfficialSourceContract(source)",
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
            "    function makeTextElement(tag, text, className = \"\")",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const FINGERPRINT_VERSION = "SituationFrame-v1";
            const SITUATION_PATTERN_SCOPE = "OperationalSituationPattern";
            const MECHANISM_PATTERN_SCOPE = "DefectMechanismPattern";
            const DISCOVERY_RUN_STATUSES = new Set(["Complete", "Partial", "Failed"]);
            const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v1";
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyInstanceDiscovery-v2",
              focus: "longitudinal-drive-brake",
              batchMode: "all-relevant-records"
            }});
            const DISCOVERY_TERMS = Object.freeze(["brake", "braking", "stop", "decelerate", "accelerate", "acceleration", "propulsion", "power train", "engine", "stall", "throttle", "transmission", "torque", "pedal"]);
            const PUBLIC_SOURCE_REGISTRY = Object.freeze([
              {{id: "nhtsa-complaint", label: "NHTSA Complaint", jurisdiction: "US", sourceType: "complaint", evidenceLevel: "E1", enabled: true, rightsStatus: "Allowed", usageRights: {{aiProcessing: true, displaySummary: true, exportMetadata: true, retention: true}}, adapterStatus: "Live", requiresVehicleFilter: true, endpoint: "https://api.nhtsa.gov/complaints/complaintsByVehicle", exclusionReason: ""}},
              {{id: "nhtsa-recall", label: "NHTSA Recall", jurisdiction: "US", sourceType: "recall", evidenceLevel: "E4", enabled: true, rightsStatus: "Allowed", usageRights: {{aiProcessing: true, displaySummary: true, exportMetadata: true, retention: true}}, adapterStatus: "Live", requiresVehicleFilter: true, endpoint: "https://api.nhtsa.gov/recalls/recallsByVehicle", exclusionReason: ""}},
              {{id: "taas", label: "TAAS", jurisdiction: "KR", sourceType: "statistics", evidenceLevel: "E3", enabled: false, rightsStatus: "ReviewRequired", usageRights: {{aiProcessing: false, displaySummary: false, exportMetadata: false, retention: false}}, adapterStatus: "Planned", requiresVehicleFilter: false, endpoint: "", exclusionReason: "gate 필요"}}
            ]);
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
              jurisdiction: "US", vehicleYear: " 2022 ", vehicleMake: " hyundai ", vehicleModel: " tucson "
            }});
            assert(scope.vehicleYear === "2022" && scope.vehicleMake === "HYUNDAI" && scope.vehicleModel === "TUCSON", "evidence scope normalization");
            const signature = evidenceScopeSignature(scope);
            const targetA = {{vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON"}};
            const targetB = {{vehicleYear: "2025", vehicleMake: "KIA", vehicleModel: "EV9"}};
            assert(signature === evidenceScopeSignature(scope), "evidence signature is deterministic");
            assert(JSON.stringify(targetA) !== JSON.stringify(targetB) && signature === evidenceScopeSignature(scope), "plant target cannot affect evidence signature");
            const eligible = eligibleDiscoveryAdapters(scope);
            assert(eligible.length === 2 && eligible.every(adapter => adapter.enabled && adapter.rightsStatus === "Allowed" && adapter.adapterStatus === "Live"), "all and only eligible registry sources selected");
            assert(!sourceRightsGatePassed(Object.assign({{}}, eligible[0], {{usageRights: Object.assign({{}}, eligible[0].usageRights, {{retention: false}})}})), "every explicit usage-right dimension is a hard gate");
            const plan = buildAutonomousDiscoveryPlan(scope);
            assert(plan.length === 2, "complaint and recall planned automatically");
            assert(plan[0].sourceType === "complaint" && plan[1].sourceType === "recall", "official source order");
            assert(plan.every(task => task.searchUri.indexOf("make=HYUNDAI") >= 0 && task.searchUri.indexOf("model=TUCSON") >= 0 && task.searchUri.indexOf("modelYear=2022") >= 0), "independent evidence scope drives both queries");
            assert(plan.every(task => task.scopeSignature === signature && task.registrySourceId), "scope and registry provenance retained");
            const canonicalComplaint = canonicalSourceUri("https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001");
            const canonicalComplaintVariant = canonicalSourceUri("https://api.nhtsa.gov/complaints/odinumber?ignored=1&odinumber=10000001");
            assert(canonicalComplaint === canonicalComplaintVariant, "canonical source ignores unrelated query parameters and order");

            function record(sourceKey, sourceUri, excerpt, sourceType = "complaint") {{
              return {{
                sourceKey, sourceUri, sourceType, sourceId: sourceKey.split(":").pop(), sourceLabel: sourceKey,
                searchUri: sourceType === "complaint"
                  ? "https://api.nhtsa.gov/complaints/complaintsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022"
                  : "https://api.nhtsa.gov/recalls/recallsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
                provider: "NHTSA", jurisdiction: "US", evidenceLevel: sourceType === "complaint" ? "E1" : "E4",
                ontologyLevel: "O2 candidate", evidenceRole: sourceType === "complaint" ? "SituationDiscoveryEvidence" : "DefectMechanismEvidence",
                component: sourceType === "complaint" ? "SERVICE BRAKES" : "POWER TRAIN",
                excerpt: excerpt || "The brake pedal was depressed but the vehicle failed to stop.", recordDate: "2025-01-01",
                retrievedAt: "2026-12-06T01:00:00.000Z", discoveryRunId: "urn:openxontology:discovery-run:test",
                discoveryScopeSignature: signature, registrySourceId: sourceType === "complaint" ? "nhtsa-complaint" : "nhtsa-recall"
              }};
            }}
            const records = [
              record("nhtsa:complaint:10000001", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001"),
              record("nhtsa:complaint:10000001", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001"),
              record("nhtsa:complaint:10000002", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001"),
              record("nhtsa:complaint:10000003", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000003"),
              record("nhtsa:recall:24v123456", "https://api.nhtsa.gov/recalls/campaignNumber?campaignNumber=24V123456", "The engine may stall and cause a loss of drive power.", "recall")
            ];
            const deduped = dedupeDiscoveryRecords(records, []);
            assert(deduped.duplicateSources === 2, "duplicate source key and canonical URI counted");
            assert(deduped.records.length === 3, "independent official sources remain after exact source dedupe");

            const complaintA = deduped.records.find(item => item.sourceKey === "nhtsa:complaint:10000001");
            const complaintB = deduped.records.find(item => item.sourceKey === "nhtsa:complaint:10000003");
            const recall = deduped.records.find(item => item.sourceType === "recall");
            const complaintFrameA = inferCandidateFrame(complaintA, suggestOntologyClass(complaintA));
            const complaintFrameB = inferCandidateFrame(complaintB, suggestOntologyClass(complaintB));
            const recallFrame = inferCandidateFrame(recall, suggestOntologyClass(recall));
            const complaintFingerprint = semanticFingerprint(complaintFrameA, complaintA);
            assert(complaintFrameA.candidateKind === "SituationCandidate" && complaintFrameA.mergeable, "structured complaint creates a mergeable situation candidate");
            assert(recallFrame.candidateKind === "DefectMechanismCandidate", "recall cannot become an observed situation candidate");
            assert(complaintFingerprint === semanticFingerprint(complaintFrameB, complaintB), "exact semantic frames share a fingerprint across sources");
            assert(complaintFingerprint !== semanticFingerprint(recallFrame, recall), "different candidate kinds cannot merge");
            const complaintToken = stableFingerprintToken(complaintFingerprint);
            assert(/^[a-f0-9]{{32}}$/.test(complaintToken), "stable fingerprint token is a 128-bit lowercase hex identifier");
            assert(complaintToken === stableFingerprintToken(complaintFingerprint), "candidate token is deterministic");

            const merged = mergeDiscoveredInstances(deduped.records, plan, [], [], []);
            assert(merged.sources.length === 3, "all unique sources retained as provenance");
            assert(merged.instances.length === 2, "two equivalent complaints merge while recall remains separate");
            assert(merged.duplicateInstances === 1 && merged.mergedEvidence === 1, "semantic instance merge is counted");
            const situation = merged.instances.find(item => item.candidateKind === "SituationCandidate");
            assert(situation.id === "urn:openxontology:situation-candidate:" + complaintToken, "candidate ID is derived from the stable semantic fingerprint");
            assert(situation.instanceKey === "openxontology:situation:" + complaintToken, "instance key is stable across evidence sources");
            assert(situation.supportingSources.length === 2, "merged situation retains both evidence sources");
            assert(merged.pending.length === 2, "unapproved unique instances enter the review queue automatically");
            const tamperedSource = normalizeLibrarySource(Object.assign({{}}, merged.sources[0], {{sourceUri: "https://example.com/not-nhtsa"}}));
            assert(!isValidLibrarySource(tamperedSource), "candidate library rejects a non-official source locator");
            const excluded = refreshPendingCandidates(merged.instances, [{{semanticFingerprint: situation.semanticFingerprint, decision: "ApprovedInstance"}}]);
            assert(excluded.length === 1 && excluded[0].candidateKind === "DefectMechanismCandidate", "approved fingerprint is excluded from pending candidates");
            JSON.stringify({{
              planCount: plan.length,
              duplicateSources: deduped.duplicateSources,
              instanceCount: merged.instances.length,
              supportingSourceCount: situation.supportingSources.length,
              duplicateInstances: merged.duplicateInstances,
              pendingAfterApproval: excluded.length
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["planCount"], 2)
        self.assertEqual(result["duplicateSources"], 2)
        self.assertEqual(result["instanceCount"], 2)
        self.assertEqual(result["supportingSourceCount"], 2)
        self.assertEqual(result["duplicateInstances"], 1)
        self.assertEqual(result["pendingAfterApproval"], 1)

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

            instanceFilter.value = "candidate";
            const candidateGraph = buildInstanceGraph();
            assert(candidateGraph.nodes.some(node => node.kind === "candidate") && candidateGraph.nodes.some(node => node.kind === "evidence"), "candidate view retains evidence lineage");
            assert(!candidateGraph.nodes.some(node => node.kind === "approved" || node.kind === "draft"), "candidate view excludes approval and model nodes");

            instanceFilter.value = "draft";
            const draftGraph = buildInstanceGraph();
            assert(draftGraph.nodes.some(node => node.kind === "approved") && draftGraph.nodes.some(node => node.kind === "draft"), "model view includes the bound approved instance");
            assert(draftGraph.edges.some(edge => edge.label === "coversSituation"), "model binding remains visible");
            assert(!draftGraph.nodes.some(node => node.kind === "evidence" || node.kind === "candidate"), "model view avoids unrelated evidence clutter");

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

    def test_autonomous_instance_generation_approval_and_scope_independence_execute_in_javascript(self):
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
            "    function makeTextElement(tag, text, className = \"\")",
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
            const PUBLIC_SOURCE_REGISTRY_VERSION = "PublicSourceRegistry-v1";
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyInstanceDiscovery-v2",
              focus: "longitudinal-drive-brake",
              batchMode: "all-relevant-records"
            }});
            const DISCOVERY_TERMS = Object.freeze(["brake", "braking", "stop", "decelerate", "accelerate", "acceleration", "propulsion", "power train", "engine", "stall", "throttle", "transmission", "torque", "pedal"]);
            const PUBLIC_SOURCE_REGISTRY = Object.freeze([
              {{id: "nhtsa-complaint", label: "NHTSA Complaint", jurisdiction: "US", sourceType: "complaint", evidenceLevel: "E1", enabled: true, rightsStatus: "Allowed", usageRights: {{aiProcessing: true, displaySummary: true, exportMetadata: true, retention: true}}, adapterStatus: "Live", requiresVehicleFilter: true, endpoint: "https://api.nhtsa.gov/complaints/complaintsByVehicle", exclusionReason: ""}},
              {{id: "nhtsa-recall", label: "NHTSA Recall", jurisdiction: "US", sourceType: "recall", evidenceLevel: "E4", enabled: true, rightsStatus: "Allowed", usageRights: {{aiProcessing: true, displaySummary: true, exportMetadata: true, retention: true}}, adapterStatus: "Live", requiresVehicleFilter: true, endpoint: "https://api.nhtsa.gov/recalls/recallsByVehicle", exclusionReason: ""}},
              {{id: "taas", label: "TAAS", jurisdiction: "KR", sourceType: "statistics", evidenceLevel: "E3", enabled: false, rightsStatus: "ReviewRequired", usageRights: {{aiProcessing: false, displaySummary: false, exportMetadata: false, retention: false}}, adapterStatus: "Planned", requiresVehicleFilter: false, endpoint: "", exclusionReason: "gate 필요"}}
            ]);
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
              schemaVersion: "0.4.0", status: "Draft",
              asset: {{id: "PM-1", name: "Brake model", revision: "r1", target: "", description: ""}},
              plantTargetProfile: {{jurisdiction: "US", vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON", powertrain: "ICE", brakeSystem: "ABS"}},
              elements: [], relations: [], situationBindings: []
            }};
            let evidenceScope = normalizeEvidenceDiscoveryScope(null);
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
            let fetchCalls = [];
            function complaintRow() {{
              return {{
                odiNumber: recordSet === "base" ? 12345678 : recordSet === "new" ? 22345678 : 32345678,
                summary: "The service brakes failed to stop the vehicle.", components: "SERVICE BRAKES",
                products: [{{productYear: 2022, productMake: "HYUNDAI", productModel: "TUCSON"}}], dateOfIncident: "2025-02-03"
              }};
            }}
            function recallRow() {{
              return {{
                NHTSACampaignNumber: recordSet === "base" ? "24V123456" : "25V654321",
                Summary: "The engine may stall while driving.", Consequence: "A loss of drive power may increase crash risk.",
                Component: "POWER TRAIN", ModelYear: "2022", Make: "HYUNDAI", Model: "TUCSON", ReportReceivedDate: "2024-03-04"
              }};
            }}
            function unrelatedComplaintRow() {{
              return {{
                odiNumber: 99900001,
                summary: "The seat trim became loose during normal use.", components: "SEATS",
                products: [{{productYear: 2022, productMake: "HYUNDAI", productModel: "TUCSON"}}], dateOfIncident: "2025-02-04"
              }};
            }}
            function fetch(uri) {{
              fetchCalls.push(String(uri));
              const complaint = String(uri).indexOf("/complaints/") >= 0;
              if (fetchMode === "abort") throw {{name: "AbortError"}};
              if (fetchMode === "all-error" || (fetchMode === "partial" && !complaint)) return {{ok: false, status: 503, json: () => ({{results: []}})}};
              return complaint
                ? {{ok: true, status: 200, json: () => ({{results: [complaintRow(), complaintRow(), unrelatedComplaintRow()]}})}}
                : {{ok: true, status: 200, json: () => ({{results: [recallRow()]}})}};
            }}

            {approve_function}
            {revoke_function}
            {agent_functions}
            {activate_function}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            activateTab("recommendations");
            assert(fetchCalls.length === 0, "missing independent evidence scope must not fetch");
            assert(instanceLibrary.instances.length === 0 && approvedMappings.length === 0, "missing scope creates no instance");

            evidenceScope = normalizeEvidenceDiscoveryScope({{jurisdiction: "US", vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "TUCSON"}});
            activateTab("recommendations");
            assert(fetchCalls.length === 2, "all eligible live registry adapters execute automatically");
            assert(instanceLibrary.sourceRecords.length === 2, "duplicate source response is stored once; status=" + elements["agent-discovery-status"].textContent);
            assert(instanceLibrary.instances.length === 2 && publicCandidates.length === 2, "situation and mechanism candidates are generated automatically");
            assert(instanceLibrary.instances.some(item => item.candidateKind === "SituationCandidate"), "complaint creates situation candidate");
            assert(instanceLibrary.instances.some(item => item.candidateKind === "DefectMechanismCandidate"), "recall creates mechanism candidate");
            assert(approvedMappings.length === 0, "automatic generation never auto-approves");
            assert(instanceLibrary.discoveryRuns.length === 1 && instanceLibrary.discoveryRuns[0].status === "Complete", "complete discovery manifest is persisted");
            assert(instanceLibrary.discoveryRuns[0].plannedSources.length === 2 && instanceLibrary.discoveryRuns[0].successfulSourceIds.length === 2, "complete manifest records the full eligible plan");
            assert(instanceLibrary.discoveryRuns[0].excludedSources.length === 1 && instanceLibrary.discoveryRuns[0].counts.rawRecords === 4 && instanceLibrary.discoveryRuns[0].counts.normalizedRecords === 4, "manifest preserves exclusions and raw/normalized counts");
            assert(instanceLibrary.discoveryRuns[0].counts.responseDuplicateRecords === 1 && instanceLibrary.discoveryRuns[0].counts.relevantRecords === 2 && instanceLibrary.discoveryRuns[0].counts.policyExcludedRecords === 1, "manifest separates response duplicates, relevant records, and policy exclusions");
            assert(instanceLibrary.sourceRecords.every(source => source.matchedTerms.length && source.candidateInclusionReason), "each retained SourceRecord explains its record-specific inclusion");
            const tamperedRun = normalizeDiscoveryRun(Object.assign({{}}, instanceLibrary.discoveryRuns[0], {{scope: Object.assign({{}}, instanceLibrary.discoveryRuns[0].scope, {{vehicleModel: "OTHER"}})}}));
            assert(!isValidDiscoveryRun(tamperedRun), "scope snapshot tampering invalidates the run signature");
            const unlinkedLibrary = normalizeInstanceLibrary(Object.assign({{}}, instanceLibrary, {{sourceRecords: instanceLibrary.sourceRecords.map((source, index) => index ? source : Object.assign({{}}, source, {{discoveryRunId: "urn:openxontology:discovery-run:missing"}}))}}));
            assert(unlinkedLibrary.sourceRecords.length === 0 && unlinkedLibrary.instances.length === 0, "source records cannot reference a missing current-policy run");
            activateTab("recommendations");
            assert(fetchCalls.length === 2, "same evidence scope does not repeat");

            draft.plantTargetProfile.vehicleYear = "2025";
            draft.plantTargetProfile.vehicleMake = "KIA";
            draft.plantTargetProfile.vehicleModel = "EV9";
            draft.elements.push({{id: "brake", semanticClassIri: "urn:class:Decelerate"}});
            activateTab("ontology");
            activateTab("recommendations");
            assert(fetchCalls.length === 2, "plant target and model elements cannot invalidate or change evidence discovery");

            fetchMode = "partial";
            assert(startAutonomousDiscovery({{force: true}}), "one successful source yields a partial run");
            assert(instanceLibrary.instances.length === 2, "partial repeat preserves the independent instance library");
            assert(elements["agent-discovery-status"].textContent.indexOf("자료원 1/2") >= 0, "partial status reports registry coverage");
            assert(instanceLibrary.discoveryRuns.length === 2 && instanceLibrary.discoveryRuns[1].status === "Partial", "partial run manifest is persisted");
            assert(instanceLibrary.discoveryRuns[1].successfulSourceIds.length === 1 && instanceLibrary.discoveryRuns[1].failedSources.length === 1, "partial manifest partitions successful and failed sources");
            fetchMode = "all-error";
            assert(!startAutonomousDiscovery({{force: true}}), "all source failures reject the run");
            assert(instanceLibrary.instances.length === 2 && publicCandidates.length === 2, "all-source failure preserves generated instances");
            assert(instanceLibrary.discoveryRuns.length === 3 && instanceLibrary.discoveryRuns[2].status === "Failed", "failed run manifest is persisted without candidates");
            assert(instanceLibrary.discoveryRuns[2].successfulSourceIds.length === 0 && instanceLibrary.discoveryRuns[2].failedSources.length === 2, "failed manifest records every planned source failure");

            evidenceScope = normalizeEvidenceDiscoveryScope({{jurisdiction: "US", vehicleYear: "2022", vehicleMake: "HYUNDAI", vehicleModel: "SONATA"}});
            const sequenceBeforeInvalidation = discoverySequence;
            discoveryController = new AbortController();
            discoveryPhase = "running";
            lastDiscoverySignature = "stale-scope-signature";
            invalidateAutonomousDiscovery();
            assert(abortCount === 1, "evidence scope invalidation aborts the in-flight request");
            assert(discoverySequence === sequenceBeforeInvalidation + 1 && discoveryController === null, "invalidated async responses cannot win the request sequence race");
            assert(lastDiscoverySignature === "" && discoveryPhase === "idle", "evidence scope invalidation resets only discovery execution state");
            assert(instanceLibrary.instances.length === 2 && publicCandidates.length === 2, "scope invalidation retains the independent candidate library");
            recordSet = "new";
            fetchMode = "success";
            storageFails = true;
            assert(!startAutonomousDiscovery({{force: true}}), "instance library persistence failure rejects the run");
            assert(instanceLibrary.sourceRecords.length === 2 && instanceLibrary.instances.length === 2, "failed persistence is atomic in memory");
            assert(instanceLibrary.discoveryRuns.length === 3, "persistence failure cannot append an in-memory audit run");
            storageFails = false;
            assert(startAutonomousDiscovery({{force: true}}), "scope retry succeeds after storage recovery");
            assert(instanceLibrary.sourceRecords.length === 4, "new official sources are retained");
            assert(instanceLibrary.instances.length === 3, "equivalent complaint merges while source-bound recall remains distinct");
            assert(publicCandidates.length === 3, "all unique unapproved instances remain reviewable across scopes");
            assert(instanceLibrary.discoveryRuns.length === 4 && instanceLibrary.discoveryRuns[3].scope.vehicleModel === "SONATA", "retry appends a run with its independent evidence scope snapshot");

            const situation = publicCandidates.find(item => item.candidateKind === "SituationCandidate");
            assert(situation.supportingSources.length === 2, "same exact situation fingerprint aggregates both source records");
            storageFails = true;
            approvePublicCandidate(situation, "urn:class:Vehicle");
            assert(approvedMappings.length === 0 && reviewDecisions.length === 0, "failed approval persistence changes no state");
            storageFails = false;
            approvePublicCandidate(situation, "urn:class:Vehicle");
            assert(approvedMappings.length === 1 && approvedMappings[0].decision === "ApprovedOperationalSituation", "user approval creates an approved operational situation");
            assert(approvedMappings[0].candidateId === situation.id && approvedMappings[0].semanticFingerprint === situation.semanticFingerprint, "approved instance retains candidate identity");
            assert(approvedMappings[0].supportingSources.length === 2, "approved instance retains all evidence provenance");
            assert(reviewDecisions.length === 1 && reviewDecisions[0].reviewSubjectId === situation.id, "review decision is keyed by candidate rather than source");
            assert(publicCandidates.every(item => item.semanticFingerprint !== situation.semanticFingerprint), "approved fingerprint is removed from pending instances");
            const recoveredCandidate = candidateFromApprovedMapping(approvedMappings[0]);
            assert(recoveredCandidate && isValidCandidateInstance(recoveredCandidate), "approved revision preserves enough candidate frame data for exact lineage recovery");

            recordSet = "approved-extra";
            fetchMode = "partial";
            assert(startAutonomousDiscovery({{force: true}}), "new evidence can be discovered while the matching pattern is approved");
            assert(instanceLibrary.discoveryRuns.length === 5 && instanceLibrary.discoveryRuns[4].status === "Partial", "post-approval evidence discovery retains its run manifest");
            const enrichedSituation = instanceLibrary.instances.find(item => item.semanticFingerprint === situation.semanticFingerprint);
            assert(enrichedSituation.supportingSources.length === 3, "approved pattern keeps newly discovered evidence on its candidate lineage");
            assert(publicCandidates.every(item => item.semanticFingerprint !== situation.semanticFingerprint), "new evidence does not duplicate an active approved instance");

            const approvedId = approvedMappings[0].id;
            removeApprovedMapping(approvedId);
            assert(approvedMappings.length === 0, "revocation deactivates the approved instance");
            assert(reviewDecisions.length === 2 && reviewDecisions[1].decision === "Revoked", "revocation remains append-only");
            const returnedSituation = publicCandidates.find(item => item.semanticFingerprint === situation.semanticFingerprint);
            assert(returnedSituation && returnedSituation.supportingSources.length === 3, "revoked situation returns with evidence discovered during approval");

            JSON.stringify({{
              automaticFetches: 2,
              finalSources: instanceLibrary.sourceRecords.length,
              finalInstances: instanceLibrary.instances.length,
              aggregatedEvidence: returnedSituation.supportingSources.length,
              decisionCount: reviewDecisions.length,
              discoveryRunCount: instanceLibrary.discoveryRuns.length,
              targetModel: draft.plantTargetProfile.vehicleModel,
              scopeModel: evidenceScope.vehicleModel
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["automaticFetches"], 2)
        self.assertEqual(result["finalSources"], 5)
        self.assertEqual(result["finalInstances"], 3)
        self.assertEqual(result["aggregatedEvidence"], 3)
        self.assertEqual(result["decisionCount"], 2)
        self.assertEqual(result["discoveryRunCount"], 5)
        self.assertEqual(result["targetModel"], "EV9")
        self.assertEqual(result["scopeModel"], "SONATA")


if __name__ == "__main__":
    unittest.main()
