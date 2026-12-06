import json
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "tools" / "templates" / "openxontology_workbench.html"
SEED = ROOT / "data" / "operational_instance_seed.json"


def section(source: str, start: str, end: str) -> str:
    start_index = source.index(start)
    return source[start_index : source.index(end, start_index)]


def run_javascript(source: str) -> dict:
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
            "JavaScriptCore relation inference probe failed:\n{}\n{}".format(
                completed.stdout, completed.stderr
            )
        )
    return json.loads(completed.stdout)


class RelationInferenceRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TEMPLATE.read_text(encoding="utf-8")
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))

    def test_seed_uses_generic_relation_matcher_not_manual_patterns(self):
        self.assertEqual(self.seed["schemaVersion"], "2.2.0")
        self.assertEqual(self.seed["operationalCandidateTransfers"], [])
        self.assertEqual(len(self.seed["catalogSources"]), 1)
        self.assertIn("plantModelExtensionCases", self.seed["retiredArtifacts"])
        self.assertNotIn("extensionCases", self.seed)
        self.assertEqual(self.seed["situationPatterns"], [])
        self.assertEqual(len(self.seed["relationInferenceRules"]), 1)
        rule = self.seed["relationInferenceRules"][0]
        self.assertEqual(rule["kind"], "OutgoingRelationStarMatch")
        self.assertNotIn("requiredAssertionIds", rule)
        self.assertNotIn("outputId", rule)
        self.assertTrue(all("requiredDimensions" not in item for item in self.seed["compatibilityConstraints"]))
        self.assertNotIn('id="situation-pattern-form"', self.source)
        self.assertNotIn('getElementById("situation-pattern-form")', self.source)
        self.assertNotIn("OS-L3", self.source)

    def test_deterministic_inference_suppression_provenance_and_migration(self):
        operational_functions = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeApprovedMapping(raw)",
        )
        predicate_block = section(
            self.source,
            "    const APPLICATION_RELATION_PREDICATES",
            "    function svgElement(name, attrs = {})",
        )
        seed_json = json.dumps(self.seed, ensure_ascii=False)
        script = textwrap.dedent(
            f"""
            const OPERATIONAL_SCHEMA_VERSION = "2.2.0";
            const CLASSIFICATION_BUNDLE_SCHEMA_VERSION = "1.0.0";
            const OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v2";
            const LEGACY_OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v1";
            const OPERATIONAL_REVIEW_KINDS = Object.freeze({{factor: "ClassificationConcept", situation: "InferredSituation", scenario: "TemporalScenario"}});
            const OPERATIONAL_MAPPING_STATUSES = new Set(["Exact", "Close", "ExtensionNeeded", "Rejected"]);
            const OPERATIONAL_REVIEW_STATUSES = new Set(["Candidate", "Approved", "Discarded"]);
            const CONCEPT_KINDS = new Set(["Activity", "Condition", "Role", "Event", "Demand", "Pattern", "FunctionState"]);
            const TEMPORAL_NATURES = new Set(["Instantaneous", "Transitional", "Persistent", "Repeating"]);
            const PARAMETER_VALUE_STATUSES = new Set(["Known", "Unknown", "RequiredAtMaterialization"]);
            const FEASIBILITY_STATUSES = new Set(["Feasible", "ConditionallyFeasible", "Infeasible", "Undetermined", "OutOfPlantModelScope"]);
            const COVERAGE_STATUSES = new Set(["Covered", "Partial", "NotCovered", "NotAssessable"]);
            const GATE_RESULTS = new Set(["Pass", "Fail", "Unknown", "NotAssessed"]);
            const P_LEVELS = new Set(["P0", "P1", "P2", "P3", "P4", "P5", "P6"]);
            {predicate_block}
            const operationalSeed = {seed_json};
            let currentSaved = null;
            let legacySaved = null;
            const localStorage = {{getItem: key => key === OPERATIONAL_STORAGE_KEY ? currentSaved : key === LEGACY_OPERATIONAL_STORAGE_KEY ? legacySaved : null, setItem: () => {{}}}};
            let operationalWorkspace = null;
            function localName(iri) {{ const value = String(iri || ""); return value.slice(Math.max(value.lastIndexOf("#"), value.lastIndexOf("/")) + 1); }}
            {operational_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const workspace = normalizeOperationalWorkspace(operationalSeed);
            assert(validateOperationalWorkspace(workspace).length === 0, "seed workspace validates: " + validateOperationalWorkspace(workspace).join(" | "));
            assert(workspace.situationPatterns.length === 5, "five outgoing relation stars inferred");
            assert(workspace.situationPatterns.every(item => item.kind === "InferredOperationalSituation" && item.materializationStatus === "NotMaterialized"), "inference remains distinct from occurrence materialization");
            assert(workspace.factors.every(item => item.kind === "OperationalClassificationConcept" && item.occurrenceStatus === "ClassificationOnly" && item.rdfTypeIri.indexOf("OperationalClassificationConcept") >= 0), "classification concepts are prototypes");
            assert(workspace.factors.every(item => item.details.profile === "OperationalConceptDetail-v1" && item.details.parameterSlots.length), "classification concepts retain structured detail profiles");
            assert(workspace.factors.every(item => item.denotesClassIri === item.openXClassIri), "denotesClass mapping is explicit");
            assert(workspace.situationPatterns.every(item => item.provenance.ruleId === "RULE-OUTGOING-RELATION-STAR" && item.provenance.relationAssertionRefs.length && item.provenance.relationRoleSchemaRefs.length && item.provenance.compatibilityConstraintRefs.length), "rule match provenance is complete");
            assert(workspace.situationPatterns.every(item => item.provenance.inferenceProfileSnapshot.baseOntologySha256.length === 64 && item.provenance.inferenceProfileSnapshot.applicationOntologySha256.length === 64), "ontology snapshots are fixed");
            assert(workspace.situationPatterns.every(item => item.inputReviewSnapshot.every(ref => ref.reviewStatus === "Candidate")), "candidate baseline inputs are recorded without implying approval");
            assert(workspace.scenarioPatterns.every(item => workspace.situationPatterns.some(situation => situation.id === item.initialSituationId)), "temporal scenarios resolve inferred initial situations");

            const injected = normalizeOperationalWorkspace({{...operationalSeed, situationPatterns: [{{id: "MANUAL", revision: "1", reviewStatus: "Approved"}}]}});
            assert(injected.situationPatterns.length === 5 && !injected.situationPatterns.some(item => item.id === "MANUAL"), "manual active situation injection is ignored");

            const removed = normalizeOperationalWorkspace({{...operationalSeed, relationAssertions: operationalSeed.relationAssertions.filter(item => item.id !== "RA-0005")}});
            assert(removed.situationPatterns.length === 4 && !removed.situationPatterns.some(item => item.id === "RIS-V04-CONSTANT-SPEED"), "required relation removal suppresses its inferred candidate");
            assert(removed.inferenceDiagnostics.some(item => item.indexOf("profile 미일치") >= 0), "relation suppression has an exclusion diagnostic");

            const duplicatedAssertions = [...operationalSeed.relationAssertions, {{...operationalSeed.relationAssertions[0], id: "RA-DUPLICATE"}}];
            const duplicate = normalizeOperationalWorkspace({{...operationalSeed, relationAssertions: duplicatedAssertions}});
            assert(duplicate.situationPatterns.length === 4, "duplicate relation fingerprint suppresses the affected candidate");
            assert(duplicate.inferenceDiagnostics.some(item => item.indexOf("duplicate relation assertion") >= 0), "duplicate suppression is diagnosed");
            assert(validateOperationalWorkspace({{...operationalSeed, relationAssertions: duplicatedAssertions}}).some(item => item.indexOf("fingerprint") >= 0), "duplicate assertion is invalid");

            const roleTamper = operationalSeed.relationAssertions.map(item => item.id === "RA-0008" ? {{...item, objectRole: "leadParticipant"}} : item);
            const wrongRole = normalizeOperationalWorkspace({{...operationalSeed, relationAssertions: roleTamper}});
            assert(!wrongRole.situationPatterns.some(item => item.id === "RIS-V04-CONSTANT-SPEED"), "invalid repeated participant role is suppressed");

            const duplicateRules = normalizeOperationalWorkspace({{...operationalSeed, relationInferenceRules: [...operationalSeed.relationInferenceRules, {{...operationalSeed.relationInferenceRules[0], id: "RULE-DUPLICATE"}}]}});
            assert(duplicateRules.situationPatterns.length === 5 && duplicateRules.inferenceDiagnostics.some(item => item.indexOf("duplicate inferred situation") >= 0), "duplicate inferred fingerprints are suppressed and diagnosed");

            const originalFingerprint = situationPatternFingerprint(workspace.situationPatterns[0]);
            const profileChanged = normalizeOperationalWorkspace({{...operationalSeed, inferenceProfile: {{...operationalSeed.inferenceProfile, engineVersion: "1.0.1"}}}});
            assert(originalFingerprint !== situationPatternFingerprint(profileChanged.situationPatterns[0]), "engine/profile snapshot participates in fingerprint");

            const legacy = {{kind: "operational-instance-workspace", schemaVersion: "1.0.0", designSource: operationalSeed.designSource, factors: operationalSeed.factors, situationPatterns: [{{id: "OS-L2-MANUAL", revision: "1", reviewStatus: "Approved"}}], scenarioPatterns: [{{id: "OS-L3-MANUAL", revision: "1"}}], assessments: [], reviewDecisions: [{{targetKind: "OS-L2", decision: "Approved"}}], extensionCases: []}};
            const migrated = migrateLegacyOperationalWorkspace(legacy, operationalSeed);
            assert(migrated.legacyArchive.active === false && migrated.legacyArchive.approvalTransfer === "None", "legacy content is inactive and transfers no approval");
            assert(migrated.legacyArchive.manualSituationPatterns.length === 1 && migrated.legacyArchive.temporalScenarios.length === 1, "legacy manual artifacts are preserved for audit");
            assert(migrated.situationPatterns.length === 5 && migrated.situationPatterns.every(item => item.reviewStatus === "Candidate"), "legacy approvals cannot become inferred approvals");
            assert(!migrated.reviewDecisions.some(item => item.targetKind === "OS-L2" || item.targetKind === "OS-L3"), "legacy review decisions remain archive-only");

            legacySaved = JSON.stringify(legacy);
            const loadedLegacy = loadOperationalWorkspace();
            assert(loadedLegacy.migration.status === "LegacyWorkspaceArchived", "legacy storage key is migrated safely");

            JSON.stringify({{
              inferred: workspace.situationPatterns.length,
              relationRemovalCount: removed.situationPatterns.length,
              duplicateCount: duplicate.situationPatterns.length,
              legacyArchived: migrated.legacyArchive.manualSituationPatterns.length,
              profileBound: originalFingerprint !== situationPatternFingerprint(profileChanged.situationPatterns[0])
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["inferred"], 5)
        self.assertEqual(result["relationRemovalCount"], 4)
        self.assertEqual(result["duplicateCount"], 4)
        self.assertEqual(result["legacyArchived"], 1)
        self.assertTrue(result["profileBound"])

    def test_relation_derived_natural_language_and_detail_dialog_contract(self):
        natural_language_functions = section(
            self.source,
            "    function koreanList(values)",
            "    function appendDialogDefinitionList(",
        )
        seed_json = json.dumps(self.seed, ensure_ascii=False)
        script = textwrap.dedent(
            f"""
            const operationalSeed = {seed_json};
            const operationalWorkspace = {{factors: operationalSeed.factors}};
            function textValue(value) {{ return typeof value === "string" ? value : ""; }}
            function textArray(value) {{ return Array.isArray(value) ? value.map(textValue).map(item => item.trim()).filter(Boolean) : []; }}
            function uniqueSorted(values) {{ return [...new Set(values)].sort((a, b) => a.localeCompare(b)); }}
            function localName(iri) {{ const value = String(iri || ""); return value.slice(Math.max(value.lastIndexOf("#"), value.lastIndexOf("/")) + 1); }}
            {natural_language_functions}
            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const roots = [
              "OS-L1-V04-CONSTANT-SPEED", "OS-L1-V05-BRAKE-DEMAND", "OS-L1-V03-START",
              "OS-L1-V04-ACCELERATE", "OS-L1-T11-STOP-AND-GO"
            ];
            const summaries = roots.map(rootId => inferredSituationNaturalLanguage({{
              relationAssertions: operationalSeed.relationAssertions.filter(assertion => assertion.subjectFactorId === rootId)
            }}));
            assert(summaries.every(summary => summary.length > 30), "each inferred situation has a readable summary");
            assert(summaries.every(summary => !/assertion|closed-world|urn:|http:/i.test(summary)), "card summaries contain no implementation trace");
            assert(summaries.every(summary => summary.indexOf("상태을") < 0), "Korean summaries avoid malformed object particles");
            assert(summaries[0].indexOf("정속 주행") >= 0 && summaries[0].indexOf("고속도로") >= 0 && summaries[0].indexOf("젖은 노면") >= 0, "persistent driving summary covers relation objects");
            assert(summaries[1].indexOf("제동 요구") >= 0 && summaries[1].indexOf("감속") >= 0, "brake demand summary covers expected response");
            assert(summaries[4].indexOf("Stop-and-Go") >= 0 && summaries[4].indexOf("완전 정지") >= 0, "temporal traffic pattern is verbalized");
            JSON.stringify({{count: summaries.length, first: summaries[0]}});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["count"], 5)
        self.assertIn("정속 주행", result["first"])
        for token in (
            'id="operational-detail-dialog"',
            'id="operational-detail-close"',
            'detailButton.textContent = "자세히 보기"',
            "function openOperationalSituationDetail(",
        ):
            self.assertIn(token, self.source)


if __name__ == "__main__":
    unittest.main()
