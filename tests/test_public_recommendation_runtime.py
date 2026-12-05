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
            assert(recallSuggestion.classIri === "urn:class:VehicleActivity", "recall must not assert an observed action");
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
            "    function normalizePublicRecord(sourceType, raw, searchUri, query, retrievedAt)",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const APPROVED_STORAGE_KEY = "openxontology-approved-instance-mappings-v1";
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyAwareDiscovery-v1",
              focus: "longitudinal-drive-brake",
              jurisdiction: "US",
              maxCandidates: 40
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

    def test_autonomous_plan_and_source_deduplication_execute_in_javascript(self):
        discovery_functions = section(
            self.source,
            "    function compactPublicText(value)",
            "    function makeTextElement(tag, text, className = \"\")",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyAwareDiscovery-v1",
              focus: "longitudinal-drive-brake",
              jurisdiction: "US",
              maxCandidates: 40
            }});
            const DISCOVERY_TERMS = Object.freeze(["brake", "braking", "stop", "decelerate", "accelerate", "acceleration", "propulsion", "power train", "engine", "stall", "throttle", "transmission", "torque", "pedal"]);
            const DISCOVERY_ADAPTERS = Object.freeze([
              {{id: "nhtsa-complaint", sourceType: "complaint", label: "NHTSA Complaint · E1", endpoint: "https://api.nhtsa.gov/complaints/complaintsByVehicle"}},
              {{id: "nhtsa-recall", sourceType: "recall", label: "NHTSA Recall · E4", endpoint: "https://api.nhtsa.gov/recalls/recallsByVehicle"}}
            ]);
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity"}},
              {{id: "urn:class:Decelerate", label: "Decelerate"}}
            ];
            const orderedClasses = classes;
            const byId = new Map(classes.map(item => [item.id, item]));
            const classIriByLabel = new Map(classes.map(item => [item.label, item.id]));
            const draft = {{
              discoveryProfile: {{jurisdiction: "US", vehicleYear: " 2022 ", vehicleMake: " hyundai ", vehicleModel: " tucson "}},
              elements: [{{semanticClassIri: "urn:class:Decelerate"}}]
            }};
            let approvedMappings = [];
            {discovery_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const profile = discoveryProfileFromDraft();
            assert(profile.vehicleYear === "2022" && profile.vehicleMake === "HYUNDAI" && profile.vehicleModel === "TUCSON", "profile normalization");
            assert(discoveryProfileErrors(profile).length === 0, "valid profile");
            assert(discoveryProfileErrors({{jurisdiction: "US", vehicleYear: "", vehicleMake: "", vehicleModel: ""}}).length === 3, "missing profile fields");
            const plan = buildAutonomousDiscoveryPlan(profile);
            assert(plan.length === 2, "complaint and recall planned automatically");
            assert(plan[0].sourceType === "complaint" && plan[1].sourceType === "recall", "official source order");
            assert(plan.every(task => task.searchUri.indexOf("make=HYUNDAI") >= 0 && task.searchUri.indexOf("model=TUCSON") >= 0 && task.searchUri.indexOf("modelYear=2022") >= 0), "profile drives both queries");
            assert(plan.every(task => task.terms.indexOf("brake") >= 0 && task.terms.indexOf("propulsion") >= 0), "policy chooses drive and brake terms");
            assert(ontologyDiscoveryFocus().indexOf("Decelerate") >= 0, "ontology scope contributes to plan");
            const canonicalComplaint = canonicalSourceUri("https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001");
            const canonicalComplaintVariant = canonicalSourceUri("https://api.nhtsa.gov/complaints/odinumber?ignored=1&odinumber=10000001");
            assert(canonicalComplaint === canonicalComplaintVariant, "canonical source ignores unrelated query parameters and order");

            function record(sourceKey, sourceUri, excerpt) {{
              return {{
                sourceKey, sourceUri, sourceType: "complaint", sourceId: sourceKey.split(":").pop(),
                component: "SERVICE BRAKES", excerpt: excerpt || "same public summary", recordDate: "2025-01-01"
              }};
            }}
            const records = [
              record("nhtsa:complaint:10000001", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001"),
              record("nhtsa:complaint:10000001", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001"),
              record("nhtsa:complaint:10000002", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000001"),
              record("nhtsa:complaint:10000003", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000003"),
              record("nhtsa:complaint:10000004", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000004"),
              record("nhtsa:complaint:10000006", "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000005")
            ];
            const active = [
              {{sourceKey: "nhtsa:complaint:10000004", sourceUri: "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000004"}},
              {{sourceKey: "nhtsa:complaint:10000005", sourceUri: "https://api.nhtsa.gov/complaints/odinumber?odinumber=10000005"}}
            ];
            const deduped = dedupeDiscoveryRecords(records, active);
            assert(deduped.duplicateResults === 1, "duplicate result key counted");
            assert(deduped.duplicateSources === 1, "duplicate canonical source counted");
            assert(deduped.activeExcluded === 2, "active key and active URI excluded");
            assert(deduped.records.length === 2, "independent official records remain");
            assert(deduped.records.some(item => item.sourceKey === "nhtsa:complaint:10000001") && deduped.records.some(item => item.sourceKey === "nhtsa:complaint:10000003"), "same summary alone is not collapsed");
            const built = buildDiscoveryCandidates(deduped.records, plan, "urn:openxontology:discovery-run:test-run");
            assert(built.candidates.length === 2, "unique relevant records become candidates");
            assert(built.candidates.every(item => item.discoveryPolicy === DISCOVERY_POLICY.version && item.discoveryReason), "agent provenance retained");
            JSON.stringify({{
              planCount: plan.length,
              duplicateResults: deduped.duplicateResults,
              duplicateSources: deduped.duplicateSources,
              activeExcluded: deduped.activeExcluded,
              candidateCount: built.candidates.length
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["planCount"], 2)
        self.assertEqual(result["duplicateResults"], 1)
        self.assertEqual(result["duplicateSources"], 1)
        self.assertEqual(result["activeExcluded"], 2)
        self.assertEqual(result["candidateCount"], 2)

    def test_autonomous_discovery_approval_and_recovery_execute_in_javascript(self):
        approval_functions = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeDraft(raw)",
        )
        public_functions = section(
            self.source,
            "    function compactPublicText(value)",
            "    function makeTextElement(tag, text, className = \"\")",
        )
        approve_function = section(
            self.source,
            "    function approvePublicCandidate(candidate, classIri)",
            "    function renderRecommendationList()",
        )
        revoke_function = section(
            self.source,
            "    function removeApprovedMapping(sourceKey)",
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
        import_registration = section(
            self.source,
            '    document.getElementById("approved-import-file").addEventListener("change",',
            '    const instanceGraph = document.getElementById("instance-graph");',
        )
        graph_function = section(
            self.source,
            "    function buildInstanceGraph()",
            "    function updateInstanceDetails(node)",
        )
        script = textwrap.dedent(
            f"""
            {URL_POLYFILL}
            const MAX_PUBLIC_EXCERPT = 900;
            const APPROVED_STORAGE_KEY = "openxontology-approved-instance-mappings-v1";
            const DISCOVERY_POLICY = Object.freeze({{
              kind: "DeterministicOntologyAwarePlanner",
              version: "OntologyAwareDiscovery-v1",
              focus: "longitudinal-drive-brake",
              jurisdiction: "US",
              maxCandidates: 40
            }});
            const DISCOVERY_TERMS = Object.freeze(["brake", "braking", "stop", "decelerate", "accelerate", "acceleration", "propulsion", "power train", "engine", "stall", "throttle", "transmission", "torque", "pedal"]);
            const DISCOVERY_ADAPTERS = Object.freeze([
              {{id: "nhtsa-complaint", sourceType: "complaint", label: "NHTSA Complaint · E1", endpoint: "https://api.nhtsa.gov/complaints/complaintsByVehicle"}},
              {{id: "nhtsa-recall", sourceType: "recall", label: "NHTSA Recall · E4", endpoint: "https://api.nhtsa.gov/recalls/recallsByVehicle"}}
            ]);
            const classes = [
              {{id: "urn:class:VehicleActivity", label: "VehicleActivity", layer: "Domain", comment: "Activity"}},
              {{id: "urn:class:Vehicle", label: "Vehicle", layer: "Domain", comment: "Vehicle"}},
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
            {public_functions}
            {approval_functions}

            function makeElement(value) {{
              return {{
                value: value || "", textContent: "", className: "", disabled: false, files: [], handlers: {{}},
                addEventListener: function(type, handler) {{ this.handlers[type] = handler; }}
              }};
            }}
            const elements = {{
              "agent-discovery-status": makeElement(),
              "agent-discovery-start": makeElement(),
              "agent-discovery-scope": makeElement(),
              "agent-discovery-sources": makeElement(),
              "agent-discovery-focus": makeElement(),
              "agent-discovery-policy": makeElement(),
              "approved-import-file": makeElement()
            }};
            const document = {{getElementById: id => elements[id] || (elements[id] = makeElement())}};
            const window = {{confirm: () => true}};
            const panels = new Map([
              ["ontology", {{hidden: false}}],
              ["instances", {{hidden: true}}],
              ["recommendations", {{hidden: true}}],
              ["composer", {{hidden: true}}]
            ]);
            const tabs = ["ontology", "instances", "recommendations", "composer"].map(name => ({{
              id: "tab-" + name,
              selected: "false",
              setAttribute: function(key, value) {{ if (key === "aria-selected") this.selected = value; }}
            }}));
            let renderCount = 0;
            function renderRecommendationWorkspace() {{ renderCount += 1; }}
            function updateSummary() {{}}
            function drawInstanceGraph() {{}}
            function localName(value) {{ return String(value).split(/[\/#]/).pop(); }}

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
            const complaintRow = {{
              odiNumber: 12345678,
              summary: "The service brakes failed to stop the vehicle.",
              components: "SERVICE BRAKES",
              products: [{{productYear: 2022, productMake: "HYUNDAI", productModel: "TUCSON"}}],
              dateOfIncident: "2025-02-03"
            }};
            const recallRow = {{
              NHTSACampaignNumber: "24V123456",
              Summary: "The engine may stall while driving.",
              Consequence: "A loss of drive power may increase crash risk.",
              Component: "POWER TRAIN",
              ModelYear: "2022", Make: "HYUNDAI", Model: "TUCSON",
              ReportReceivedDate: "2024-03-04"
            }};
            let fetchMode = "success";
            let fetchCalls = [];
            function fetch(uri) {{
              fetchCalls.push(String(uri));
              if (fetchMode === "abort") throw {{name: "AbortError"}};
              const complaint = String(uri).indexOf("/complaints/") >= 0;
              if (fetchMode === "all-error" || (fetchMode === "partial" && !complaint)) return {{ok: false, status: 503, json: () => ({{results: []}})}};
              return complaint
                ? {{ok: true, status: 200, json: () => ({{results: [complaintRow, Object.assign({{}}, complaintRow)]}})}}
                : {{ok: true, status: 200, json: () => ({{results: [recallRow]}})}};
            }}

            function FileReader() {{ this.result = ""; this.handlers = {{}}; }}
            FileReader.prototype.addEventListener = function(type, handler) {{ this.handlers[type] = handler; }};
            FileReader.prototype.readAsText = function(file) {{ this.result = file.text; this.handlers.load(); }};

            const data = {{instances: [], instanceEdges: []}};
            const draft = {{
              asset: {{id: "", name: ""}},
              discoveryProfile: {{jurisdiction: "US", vehicleYear: "", vehicleMake: "", vehicleModel: ""}},
              elements: [{{semanticClassIri: "urn:class:Decelerate"}}],
              relations: []
            }};
            const instanceFilter = {{value: "approved"}};
            {approve_function}
            {revoke_function}
            {agent_functions}
            {activate_function}
            {import_registration}
            {graph_function}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            activateTab("recommendations");
            assert(fetchCalls.length === 0, "missing model profile must not fetch");
            assert(elements["agent-discovery-status"].textContent.indexOf("설정") >= 0, "missing profile guidance");

            draft.discoveryProfile.vehicleYear = "2022";
            draft.discoveryProfile.vehicleMake = "HYUNDAI";
            draft.discoveryProfile.vehicleModel = "TUCSON";
            activateTab("recommendations");
            assert(fetchCalls.length === 2, "complaint and recall queried automatically");
            assert(fetchCalls[0].indexOf("/complaints/") >= 0 && fetchCalls[1].indexOf("/recalls/") >= 0, "official adapters execute in planned order");
            assert(publicCandidates.length === 2, "unique complaint and recall become candidates");
            assert(approvedMappings.length === 0, "autonomous discovery must not approve a candidate");
            assert(buildInstanceGraph().nodes.filter(node => node.kind === "approved").length === 0, "candidate absent from graph before approval");
            assert(elements["agent-discovery-status"].textContent.indexOf("중복 결과 1건") >= 0, "duplicate result count is reported");
            assert(elements["agent-discovery-start"].disabled === false, "button recovers after success");
            activateTab("recommendations");
            assert(fetchCalls.length === 2, "same profile signature is not queried twice on tab re-entry");

            fetchMode = "partial";
            assert(startAutonomousDiscovery({{force: true}}), "one successful adapter yields a partial run");
            assert(publicCandidates.length === 1 && publicCandidates[0].sourceType === "complaint", "partial failure preserves successful candidates");
            assert(elements["agent-discovery-status"].textContent.indexOf("자료원 1/2") >= 0, "partial status reports source success count");
            fetchMode = "all-error";
            assert(!startAutonomousDiscovery({{force: true}}), "all adapter failures reject the run");
            assert(publicCandidates.length === 0, "all-source failure clears stale recommendations");
            assert(elements["agent-discovery-start"].disabled === false, "button recovers after total error");

            discoveryController = {{abort: function() {{ abortCount += 1; }}}};
            fetchMode = "abort";
            assert(!startAutonomousDiscovery({{force: true}}), "aborted discovery returns false");
            assert(abortCount === 1 && discoveryController === null, "previous controller is aborted and released");
            assert(elements["agent-discovery-start"].disabled === false, "button recovers after abort");

            fetchMode = "success";
            assert(startAutonomousDiscovery({{force: true}}), "forced retry succeeds");
            assert(publicCandidates.length === 2, "forced retry restores unique candidates");

            const invalidatedCandidate = publicCandidates.find(item => item.sourceType === "complaint");
            const abortsBeforeInvalidation = abortCount;
            discoveryController = {{abort: function() {{ abortCount += 1; }}}};
            discoveryPhase = "running";
            lastDiscoverySignature = invalidatedCandidate.discoveryProfileSignature;
            elements["agent-discovery-start"].textContent = "AI 탐색 중…";
            invalidateAutonomousDiscovery();
            assert(abortCount === abortsBeforeInvalidation + 1, "scope invalidation aborts the running request");
            assert(publicCandidates.length === 0 && lastDiscoverySignature === "" && discoveryPhase === "idle", "scope invalidation clears candidates and signature");
            assert(elements["agent-discovery-start"].textContent === "AI 다시 탐색", "scope invalidation restores the button label");
            assert(startAutonomousDiscovery({{force: true}}), "discovery restarts after scope invalidation");

            const staleCandidate = publicCandidates.find(item => item.sourceType === "complaint");
            draft.discoveryProfile.vehicleModel = "SONATA";
            approvePublicCandidate(staleCandidate, "urn:class:Vehicle");
            assert(approvedMappings.length === 0 && publicCandidates.length === 0, "candidate from a stale profile signature cannot be approved");
            assert(elements["agent-discovery-status"].textContent.indexOf("이전 추천을 승인하지 않았습니다") >= 0, "stale approval is explained");
            draft.discoveryProfile.vehicleModel = "TUCSON";
            assert(startAutonomousDiscovery({{force: true}}), "current-profile discovery succeeds after stale approval rejection");

            const candidate = publicCandidates.find(item => item.sourceType === "complaint");
            assert(candidate.suggestedClassIri === "urn:class:VehicleActivity", "failure claim uses conservative class");
            assert(candidate.discoveryRunId && candidate.discoveryPolicy === DISCOVERY_POLICY.version && candidate.discoveryReason, "agent provenance retained on candidate");
            storageFails = true;
            approvePublicCandidate(candidate, "urn:class:Vehicle");
            assert(approvedMappings.length === 0 && reviewDecisions.length === 0 && publicCandidates.length === 2, "failed persistence must not approve in memory");
            assert(elements["agent-discovery-status"].className === "error-text", "storage failure is reported");
            storageFails = false;
            approvePublicCandidate(candidate, "urn:class:Vehicle");
            assert(approvedMappings.length === 1, "one mapping approved");
            assert(approvedMappings[0].typeIri === "urn:class:Vehicle", "reviewer class override retained");
            assert(approvedMappings[0].mappingReason.indexOf("Vehicle로 변경") >= 0, "override reason retained");
            assert(reviewDecisions.length === 1 && reviewDecisions[0].decision === "Approved", "approval decision appended");
            assert(approvedMappingRecords.length === 1, "approved mapping record retained");
            const graphAfterApproval = buildInstanceGraph();
            assert(graphAfterApproval.nodes.filter(node => node.kind === "approved").length === 1, "approved mapping visible in graph");
            assert(graphAfterApproval.edges.some(edge => edge.label === "mapsToClass"), "mapping edge is not an rdf:type assertion");
            const saved = JSON.parse(storage[APPROVED_STORAGE_KEY]);
            assert(saved.instances.length === 1 && saved.decisions.length === 1, "mapping and decision history stored together");
            assert(saved.instances[0].discoveryRunId && saved.instances[0].discoveryPolicy === DISCOVERY_POLICY.version, "agent provenance retained after approval");

            assert(startAutonomousDiscovery({{force: true}}), "forced discovery after approval succeeds");
            assert(publicCandidates.length === 1 && publicCandidates[0].sourceType === "recall", "active approved source suppressed on repeat discovery");
            assert(elements["agent-discovery-status"].textContent.indexOf("활성 승인 제외 1건") >= 0, "active suppression is reported");

            storageFails = true;
            removeApprovedMapping("nhtsa:complaint:12345678");
            assert(approvedMappings.length === 1 && reviewDecisions.length === 1, "failed persistence must not revoke in memory");
            storageFails = false;
            removeApprovedMapping("nhtsa:complaint:12345678");
            assert(approvedMappings.length === 0, "revocation deactivates mapping");
            assert(approvedMappingRecords.length === 1, "revocation preserves mapping record");
            assert(reviewDecisions.length === 2 && reviewDecisions[1].decision === "Revoked", "revocation decision appended");

            const importMapping = normalizeApprovedMapping({{
              id: "urn:openxontology:approved-mapping:nhtsa:recall:24v123456:import",
              sourceKey: "nhtsa:recall:24v123456",
              sourceType: "recall",
              sourceId: "24V123456",
              sourceUri: "https://api.nhtsa.gov/recalls/campaignNumber?campaignNumber=24V123456",
              searchUri: "https://api.nhtsa.gov/recalls/recallsByVehicle?make=HYUNDAI&model=TUCSON&modelYear=2022",
              provider: "NHTSA", jurisdiction: "US", evidenceLevel: "E4", ontologyLevel: "O2 candidate",
              evidenceRole: "DefectMechanismEvidence", label: "Imported recall mapping", excerpt: "Fuel pump may fail.",
              typeIri: "urn:class:VehicleActivity", mappingReason: "Imported human review.", decision: "ApprovedMapping",
              approvalDecisionId: "urn:openxontology:review-decision:import-1",
              approvedAt: "2026-12-06T05:00:00.000Z", retrievedAt: "2026-12-06T04:00:00.000Z"
            }});
            const importDecision = normalizeReviewDecision({{
              decisionId: "urn:openxontology:review-decision:import-1", sourceKey: "nhtsa:recall:24v123456",
              decision: "Approved", decidedAt: "2026-12-06T05:00:00.000Z", typeIri: "urn:class:VehicleActivity",
              reason: "Imported human review.", actor: "User", supersedesDecisionId: ""
            }});
            const importPayload = {{
              schemaVersion: "0.3.0", kind: "approved-instance-mappings",
              instances: [importMapping], decisions: [importDecision]
            }};
            elements["approved-import-file"].files = [{{text: JSON.stringify(importPayload)}}];
            elements["approved-import-file"].handlers.change({{target: elements["approved-import-file"]}});
            assert(approvedMappings.length === 1 && approvedMappings[0].sourceKey === "nhtsa:recall:24v123456", "valid import merged and activated");
            assert(reviewDecisions.length === 3, "imported decision appended to preserved history");

            const recordCountBeforeBadImport = approvedMappingRecords.length;
            const badImport = JSON.parse(JSON.stringify(importPayload));
            badImport.instances[0].sourceUri = "https://example.com/tampered";
            elements["approved-import-file"].files = [{{text: JSON.stringify(badImport)}}];
            elements["approved-import-file"].handlers.change({{target: elements["approved-import-file"]}});
            assert(approvedMappingRecords.length === recordCountBeforeBadImport, "invalid import is atomic");
            assert(elements["agent-discovery-status"].className === "error-text", "invalid import reports error");

            JSON.stringify({{
              automaticFetches: 2,
              forcedFetches: fetchCalls.length,
              activeAfterImport: approvedMappings.length,
              decisionCount: reviewDecisions.length,
              graphEdge: graphAfterApproval.edges.filter(edge => edge.label === "mapsToClass").length,
              buttonRecovered: !elements["agent-discovery-start"].disabled
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["automaticFetches"], 2)
        self.assertGreaterEqual(result["forcedFetches"], 10)
        self.assertEqual(result["activeAfterImport"], 1)
        self.assertEqual(result["decisionCount"], 3)
        self.assertEqual(result["graphEdge"], 1)
        self.assertTrue(result["buttonRecovered"])


if __name__ == "__main__":
    unittest.main()
