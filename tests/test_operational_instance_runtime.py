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
    end_index = source.index(end, start_index)
    return source[start_index:end_index]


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
            "JavaScriptCore operational contract probe failed:\n{}\n{}".format(
                completed.stdout, completed.stderr
            )
        )
    return json.loads(completed.stdout)


class OperationalInstanceRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TEMPLATE.read_text(encoding="utf-8")
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))

    def test_schema2_approval_chain_and_extension_gate_execute(self):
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
            const OPERATIONAL_SCHEMA_VERSION = "2.0.0";
            const OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v2";
            const LEGACY_OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v1";
            const OPERATIONAL_REVIEW_KINDS = Object.freeze({{factor: "ClassificationConcept", situation: "InferredSituation", scenario: "TemporalScenario"}});
            const OPERATIONAL_MAPPING_STATUSES = new Set(["Exact", "Close", "ExtensionNeeded", "Rejected"]);
            const OPERATIONAL_REVIEW_STATUSES = new Set(["Candidate", "Approved", "Rejected"]);
            const FEASIBILITY_STATUSES = new Set(["Feasible", "ConditionallyFeasible", "Infeasible", "Undetermined", "OutOfPlantModelScope"]);
            const COVERAGE_STATUSES = new Set(["Covered", "Partial", "NotCovered", "NotAssessable"]);
            const GATE_RESULTS = new Set(["Pass", "Fail", "Unknown", "NotAssessed"]);
            const P_LEVELS = new Set(["P0", "P1", "P2", "P3", "P4", "P5", "P6"]);
            {predicate_block}
            const operationalSeed = {seed_json};
            const localStorage = {{getItem: () => null, setItem: () => {{}}}};
            let operationalWorkspace = null;
            function localName(iri) {{
              const value = String(iri || "");
              return value.slice(Math.max(value.lastIndexOf("#"), value.lastIndexOf("/")) + 1);
            }}
            {operational_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            let decisionSequence = 0;
            function approvalDecision(targetKind, target, targetRevision, reason) {{
              decisionSequence += 1;
              return {{
                id: "OP-REVIEW-TEST-" + String(decisionSequence).padStart(3, "0"),
                targetKind,
                targetId: target.id,
                targetRevision,
                decision: "Approved",
                targetFingerprint: operationalReviewTargetFingerprint(targetKind, target),
                reviewer: "schema2-test",
                reason,
                decidedAt: "2026-12-06T00:00:" + String(decisionSequence).padStart(2, "0") + ".000Z"
              }};
            }}

            assert(operationalImportEnvelopeErrors(operationalSeed).length === 0, "schema2 seed import envelope is valid: " + operationalImportEnvelopeErrors(operationalSeed).join(" | "));
            const base = normalizeOperationalWorkspace(operationalSeed);
            assert(base.situationPatterns.length === 5, "five relation-inferred situations are available");
            const scenario = base.scenarioPatterns.find(item => item.id === "TS-0001");
            const initial = base.situationPatterns.find(item => item.id === scenario.initialSituationId && item.revision === scenario.initialSituationRevision);
            assert(initial && initial.id === "RIS-V04-CONSTANT-SPEED", "temporal scenario resolves a relation-inferred initial situation");

            const requiredFactorKeys = new Set([
              ...initial.factorRoles.map(ref => ref.factorId + "@" + ref.factorRevision),
              ...scenario.steps.flatMap(step => step.factorRefs).map(ref => ref.factorId + "@" + ref.factorRevision)
            ]);
            const factorDecisions = base.factors
              .filter(factor => requiredFactorKeys.has(factor.id + "@" + factor.revision))
              .map(factor => approvalDecision(OPERATIONAL_REVIEW_KINDS.factor, factor, factor.revision, "필수 분류 개념 승인"));
            const factorApproved = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: factorDecisions}});
            const inferredAfterFactors = factorApproved.situationPatterns.find(item => item.id === initial.id);
            assert(inferredAfterFactors.inputReviewSnapshot.every(ref => ref.reviewStatus === "Approved"), "inference records the approved input snapshot");
            const scenarioAfterFactors = factorApproved.scenarioPatterns.find(item => item.id === scenario.id);
            const situationDecision = approvalDecision(OPERATIONAL_REVIEW_KINDS.situation, inferredAfterFactors, inferredAfterFactors.revision, "관계 추론 결과 승인");
            const scenarioDecision = approvalDecision(OPERATIONAL_REVIEW_KINDS.scenario, scenarioAfterFactors, scenarioAfterFactors.revision, "시간 시나리오 승인");

            const assessment = {{
              id: "ASSESS-SCHEMA2-TEST",
              scenarioId: scenario.id,
              scenarioRevision: scenario.revision,
              status: "ConditionallyFeasible",
              gateResults: {{structure: "Pass", semantic: "Pass", temporal: "Pass", physical: "Unknown", modelApplicability: "Unknown"}},
              rationale: "구조·의미·시간은 통과하고 정량 물리값은 모델 확장 시 검증",
              assumptions: ["마찰·질량·응답 지연 범위를 모델 revision에서 고정"],
              reviewStatus: "Candidate",
              decidedAt: ""
            }};
            const assessmentDecision = approvalDecision("Assessment", assessment, assessment.scenarioRevision, "조건부 가능성 평가 승인");
            const reviewDecisions = [...factorDecisions, situationDecision, scenarioDecision, assessmentDecision];
            const approvedRaw = {{
              ...operationalSeed,
              assessments: [...operationalSeed.assessments, assessment],
              reviewDecisions
            }};
            const approvedWorkspace = normalizeOperationalWorkspace(approvedRaw);
            const approvedAssessment = approvedWorkspace.assessments.find(item => item.id === assessment.id);
            const approvedScenario = approvedWorkspace.scenarioPatterns.find(item => item.id === scenario.id);
            const approvedInitial = approvedWorkspace.situationPatterns.find(item => item.id === initial.id);
            assert(approvedAssessment.reviewStatus === "Approved" && approvedScenario.reviewStatus === "Approved" && approvedInitial.reviewStatus === "Approved", "RIS, temporal scenario, and assessment approval decisions are applied");
            assert(validateOperationalWorkspace(approvedWorkspace).length === 0, "approved schema2 workspace validates: " + validateOperationalWorkspace(approvedWorkspace).join(" | "));

            const plantDraft = {{
              asset: {{id: "PM-LONG-001", revision: "draft-01"}},
              plantTargetProfile: {{jurisdiction: "KR", vehicleYear: "", vehicleMake: "", vehicleModel: "", powertrain: "EV", brakeSystem: "electro-hydraulic"}},
              elements: [{{id: "brake.actuator"}}]
            }};
            const extension = {{
              id: "PMX-SCHEMA2-TEST",
              scenarioId: assessment.scenarioId,
              scenarioRevision: assessment.scenarioRevision,
              assessmentId: assessment.id,
              targetAssetId: plantDraft.asset.id,
              targetModelRevision: plantDraft.asset.revision,
              targetProfileRef: plantTargetProfileIdentity(plantDraft),
              targetProfileSnapshot: plantTargetProfileSnapshot(plantDraft),
              coverageStatus: "Partial",
              requiredPhenomena: ["tire-road friction", "brake actuator dynamics"],
              modelRequirement: "제동 요구에서 실제 감속까지의 종방향 응답 표현",
              requiredInputs: ["brakeDemand"],
              requiredOutputs: ["vehicleSpeed"],
              requiredStates: ["wheelSpeed"],
              requiredParameters: ["roadFriction", "vehicleMass"],
              requiredTransitions: ["brakeApplied -> decelerating"],
              relatedModelElementIds: ["brake.actuator"],
              currentPLevel: "P1",
              targetPLevel: "P3",
              gapSummary: "마찰과 액추에이터 지연 미표현",
              modelChangeRequest: "P3 종방향 동역학 추가",
              acceptanceCriterion: "정의 조건에서 감속 응답 오차 기준 충족",
              validationSpecification: "golden temporal scenario regression",
              status: "Draft",
              reviewStatus: "Candidate",
              createdAt: "2026-12-06T00:10:00.000Z"
            }};
            assert(canCreatePlantExtensionCase(approvedAssessment, extension, approvedWorkspace), "fully approved dependency chain permits an extension case");
            assert(!canCreatePlantExtensionCase({{...approvedAssessment, reviewStatus: "Candidate"}}, extension, approvedWorkspace), "candidate assessment blocks extension");
            assert(!canCreatePlantExtensionCase({{...approvedAssessment, status: "Undetermined"}}, extension, approvedWorkspace), "undetermined assessment blocks extension");
            assert(!canCreatePlantExtensionCase(approvedAssessment, {{...extension, coverageStatus: "Covered"}}, approvedWorkspace), "covered model behavior does not create a gap case");

            const withoutOneFactorDecision = normalizeOperationalWorkspace({{
              ...approvedRaw,
              reviewDecisions: reviewDecisions.filter(decision => decision.id !== factorDecisions[0].id)
            }});
            assert(!canCreatePlantExtensionCase(approvedAssessment, extension, withoutOneFactorDecision), "a missing classification approval blocks extension");
            assert(validateOperationalWorkspace(withoutOneFactorDecision).some(error => error.indexOf("승인") >= 0 || error.indexOf("fingerprint") >= 0), "approval dependency break is diagnosed");

            const fingerprintedFactor = approvedWorkspace.factors.find(item => requiredFactorKeys.has(item.id + "@" + item.revision));
            const mutatedBehindDecision = {{
              ...approvedWorkspace,
              factors: approvedWorkspace.factors.map(item => item.id === fingerprintedFactor.id ? {{...item, definition: item.definition + " changed"}} : item)
            }};
            assert(validateOperationalWorkspace(mutatedBehindDecision).some(error => error.indexOf("fingerprint") >= 0), "append-only approval fingerprint detects mutation");

            const ontologyClassIndex = new Map(approvedWorkspace.factors
              .filter(item => new Set(["Exact", "Close"]).has(item.mappingStatus) && item.openXClassIri)
              .map(item => [item.openXClassIri, {{id: item.openXClassIri}}]));
            const extended = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [extension]}});
            assert(validateOperationalWorkspace(extended, plantDraft, ontologyClassIndex).length === 0, "extension target revision, profile, element, and ontology mappings validate");
            const wrongRevision = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [{{...extension, targetModelRevision: "draft-02"}}]}});
            assert(validateOperationalWorkspace(wrongRevision, plantDraft, ontologyClassIndex).some(error => error.indexOf("revision") >= 0), "wrong model revision is rejected");
            const wrongProfile = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [{{...extension, targetProfileSnapshot: {{...extension.targetProfileSnapshot, jurisdiction: "US"}}}}]}});
            assert(validateOperationalWorkspace(wrongProfile, plantDraft, ontologyClassIndex).some(error => error.indexOf("snapshot") >= 0), "wrong target profile snapshot is rejected");
            const wrongElement = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [{{...extension, relatedModelElementIds: ["missing.element"]}}]}});
            assert(validateOperationalWorkspace(wrongElement, plantDraft, ontologyClassIndex).some(error => error.indexOf("현재 모델 초안") >= 0), "missing target model element is rejected");

            JSON.stringify({{
              inferred: base.situationPatterns.length,
              requiredFactors: requiredFactorKeys.size,
              extensionAllowed: canCreatePlantExtensionCase(approvedAssessment, extension, approvedWorkspace),
              extendedValid: validateOperationalWorkspace(extended, plantDraft, ontologyClassIndex).length === 0
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["inferred"], 5)
        self.assertGreater(result["requiredFactors"], 0)
        self.assertTrue(result["extensionAllowed"])
        self.assertTrue(result["extendedValid"])

    def test_manual_and_automatic_discovery_are_paused_before_fetch(self):
        agent_functions = section(
            self.source,
            "    function invalidateAutonomousDiscovery()",
            '    document.getElementById("agent-discovery-start").addEventListener("click",',
        )
        agent_functions = (
            agent_functions.replace(
                "async function startAutonomousDiscovery",
                "function startAutonomousDiscovery",
            )
            .replace("await fetch(", "fetch(")
            .replace("await response.json()", "response.json()")
        )
        script = textwrap.dedent(
            f"""
            const DISCOVERY_MODE = "Paused";
            const PUBLIC_SOURCE_REGISTRY = [{{id: "gdelt-doc-news", label: "GDELT"}}];
            const DISCOVERY_POLICY = {{version: "OntologyInstanceDiscovery-v3", focus: "longitudinal-drive-brake"}};
            let evidenceScope = {{jurisdiction: "ALL", language: "ALL", lookbackDays: 30}};
            let discoveryController = null;
            let discoverySequence = 0;
            let lastDiscoverySignature = "";
            let discoveryPhase = "idle";
            function normalizeEvidenceDiscoveryScope(value) {{ return value; }}
            function evidenceScopeErrors() {{ return []; }}
            function discoveryRegistryCoverage() {{ return {{eligible: PUBLIC_SOURCE_REGISTRY, excluded: []}}; }}
            function ontologyDiscoveryFocus() {{ return "구동·제동"; }}
            function refreshPendingCandidates() {{}}
            function renderRecommendationWorkspace() {{}}

            function element() {{
              return {{disabled: false, textContent: "", className: "", value: "", addEventListener: function() {{}}, focus: function() {{}}, scrollIntoView: function() {{}}}};
            }}
            const elements = {{
              "agent-discovery-start": element(),
              "agent-discovery-configure": element(),
              "agent-discovery-status": element(),
              "agent-discovery-scope": element(),
              "agent-discovery-sources": element(),
              "agent-discovery-focus": element(),
              "agent-discovery-policy": element(),
              "agent-source-coverage": element(),
              "evidence-scope-fields": element()
            }};
            const document = {{getElementById: id => elements[id] || (elements[id] = element())}};
            let fetchCalls = 0;
            function fetch() {{ fetchCalls += 1; throw new Error("network must remain unreachable"); }}

            {agent_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const manualResult = startAutonomousDiscovery({{force: true}});
            assert(manualResult === false, "manual discovery exits synchronously while paused");
            assert(fetchCalls === 0, "manual path performs no fetch");
            assert(elements["agent-discovery-start"].disabled, "manual start button remains disabled");
            assert(elements["agent-discovery-status"].textContent.indexOf("Paused") >= 0, "manual pause reason is visible");

            const automaticResult = maybeStartAutonomousDiscovery();
            assert(automaticResult === false, "automatic discovery exits while paused");
            assert(fetchCalls === 0, "automatic path performs no fetch");
            assert(elements["agent-discovery-start"].disabled, "automatic state disables start");
            assert(elements["agent-discovery-configure"].disabled, "paused state disables configuration");
            assert(elements["evidence-scope-fields"].disabled, "paused state disables scope fields");

            JSON.stringify({{
              fetchCalls,
              manualResult,
              automaticResult,
              startDisabled: elements["agent-discovery-start"].disabled,
              configureDisabled: elements["agent-discovery-configure"].disabled,
              status: elements["agent-discovery-status"].textContent
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["fetchCalls"], 0)
        self.assertFalse(result["manualResult"])
        self.assertFalse(result["automaticResult"])
        self.assertTrue(result["startDisabled"])
        self.assertTrue(result["configureDisabled"])
        self.assertIn("Paused", result["status"])


if __name__ == "__main__":
    unittest.main()
