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

    def test_workspace_fingerprints_validation_and_extension_gate_execute(self):
        operational_functions = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeApprovedMapping(raw)",
        )
        review_helpers = section(
            self.source,
            "    function nextOperationalId(prefix, items)",
            "    function reviewActionButton(item, targetKind)",
        )
        seed_json = json.dumps(self.seed, ensure_ascii=False)
        script = textwrap.dedent(
            f"""
            const OPERATIONAL_SCHEMA_VERSION = "1.0.0";
            const OPERATIONAL_MAPPING_STATUSES = new Set(["Exact", "Close", "ExtensionNeeded", "Rejected"]);
            const OPERATIONAL_REVIEW_STATUSES = new Set(["Candidate", "Approved", "Rejected"]);
            const FEASIBILITY_STATUSES = new Set(["Feasible", "ConditionallyFeasible", "Infeasible", "Undetermined", "OutOfPlantModelScope"]);
            const COVERAGE_STATUSES = new Set(["Covered", "Partial", "NotCovered", "NotAssessable"]);
            const GATE_RESULTS = new Set(["Pass", "Fail", "Unknown", "NotAssessed"]);
            const P_LEVELS = new Set(["P0", "P1", "P2", "P3", "P4", "P5", "P6"]);
            const OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v1";
            const operationalSeed = {seed_json};
            let storedOperationalJson = null;
            const localStorage = {{getItem: () => storedOperationalJson, setItem: () => {{}}}};
            let operationalWorkspace = null;
            {operational_functions}
            {review_helpers}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            assert(operationalImportEnvelopeErrors(operationalSeed).length === 0, "curated seed is an explicit import envelope");
            const incompleteEnvelope = JSON.parse(JSON.stringify(operationalSeed));
            delete incompleteEnvelope.kind;
            delete incompleteEnvelope.schemaVersion;
            incompleteEnvelope.factors[0].revision = "";
            incompleteEnvelope.situationPatterns[0].factorRoles[0].factorRevision = "";
            incompleteEnvelope.scenarioPatterns[0].initialSituationRevision = "";
            incompleteEnvelope.scenarioPatterns[0].steps[0].factorRefs[0].factorRevision = "";
            incompleteEnvelope.assessments[0].scenarioRevision = "";
            incompleteEnvelope.reviewDecisions.push({{targetRevision: "1", targetFingerprint: ""}});
            incompleteEnvelope.extensionCases.push({{scenarioRevision: "1", targetModelRevision: "draft-01", targetProfileRef: ""}});
            const envelopeErrors = operationalImportEnvelopeErrors(incompleteEnvelope);
            assert(envelopeErrors.some(error => error.indexOf("kind") >= 0 && error.indexOf("schemaVersion") >= 0), "import envelope fixes kind and schema");
            assert(envelopeErrors.some(error => error.indexOf("OS-L1") >= 0), "import envelope fixes L1 revision");
            assert(envelopeErrors.some(error => error.indexOf("OS-L2") >= 0), "import envelope fixes L2 reference revisions");
            assert(envelopeErrors.some(error => error.indexOf("OS-L3") >= 0), "import envelope fixes L3 reference revisions");
            assert(envelopeErrors.some(error => error.indexOf("검토 결정") >= 0), "import envelope fixes review target fingerprints");
            assert(envelopeErrors.some(error => error.indexOf("확장 사례") >= 0), "import envelope fixes target profile revision context");

            storedOperationalJson = JSON.stringify({{...operationalSeed, kind: "invalid-saved-workspace"}});
            const invalidSavedWorkspace = loadOperationalWorkspace();
            assert(invalidSavedWorkspace.kind === "invalid-saved-workspace", "invalid saved workspace is preserved for diagnosis instead of reset to seed");
            assert(validateOperationalWorkspace(invalidSavedWorkspace).some(error => error.indexOf("kind") >= 0), "invalid saved workspace remains visibly invalid");
            storedOperationalJson = null;

            const workspace = normalizeOperationalWorkspace(operationalSeed);
            operationalWorkspace = workspace;
            assert(validateOperationalWorkspace(workspace).length === 0, "curated workspace validates");

            const factor = workspace.factors[0];
            assert(
              operationalFactorFingerprint(factor) === operationalFactorFingerprint({{...factor, id: "another-id", revision: "9"}}),
              "L1 identity excludes storage ID and revision"
            );
            const situation = workspace.situationPatterns[0];
            assert(
              situationPatternFingerprint(situation) === situationPatternFingerprint({{
                ...situation,
                factorRoles: [...situation.factorRoles].reverse(),
                constraints: [...situation.constraints].reverse(),
                assumptions: [...situation.assumptions].reverse()
              }}),
              "L2 identity is order independent for facets and constraints"
            );
            const changedFactorRevision = {{
              ...situation,
              factorRoles: situation.factorRoles.map((role, index) => index ? role : {{...role, factorRevision: "2"}})
            }};
            assert(situationPatternFingerprint(situation) !== situationPatternFingerprint(changedFactorRevision), "L2 identity fixes every L1 revision");
            const scenario = workspace.scenarioPatterns[0];
            assert(
              scenarioPatternFingerprint(scenario) === scenarioPatternFingerprint({{...scenario, steps: [...scenario.steps].reverse()}}),
              "L3 identity follows explicit step order, not array order"
            );
            assert(
              scenarioPatternFingerprint(scenario) !== scenarioPatternFingerprint({{...scenario, initialSituationRevision: "2"}}),
              "L3 identity fixes the initial L2 revision"
            );
            const changedScenarioFactorRevision = {{
              ...scenario,
              steps: scenario.steps.map((step, index) => index ? step : {{...step, factorRefs: step.factorRefs.map((ref, refIndex) => refIndex ? ref : {{...ref, factorRevision: "2"}})}})
            }};
            assert(scenarioPatternFingerprint(scenario) !== scenarioPatternFingerprint(changedScenarioFactorRevision), "L3 identity fixes referenced L1 revisions");

            const duplicateL1 = normalizeOperationalWorkspace({{...workspace, factors: [...workspace.factors, {{...factor, id: "OS-L1-DUPLICATE"}}]}});
            assert(validateOperationalWorkspace(duplicateL1).some(error => error.indexOf("fingerprint") >= 0), "duplicate L1 meaning is rejected");
            const duplicateL2 = normalizeOperationalWorkspace({{...workspace, situationPatterns: [...workspace.situationPatterns, {{...situation, id: "OS-L2-DUPLICATE"}}]}});
            assert(validateOperationalWorkspace(duplicateL2).some(error => error.indexOf("fingerprint") >= 0), "duplicate L2 meaning is rejected");
            const duplicateL3 = normalizeOperationalWorkspace({{...workspace, scenarioPatterns: [...workspace.scenarioPatterns, {{...scenario, id: "OS-L3-DUPLICATE"}}]}});
            assert(validateOperationalWorkspace(duplicateL3).some(error => error.indexOf("fingerprint") >= 0), "duplicate L3 meaning is rejected");

            const plausibleShape = assessOperationalCombination(workspace.scenarioPatterns.find(item => item.id === "OS-L3-0001"), workspace);
            assert(plausibleShape.status === "Undetermined", "missing physical values stay undetermined");
            assert(plausibleShape.gateResults.structure === "Pass" && plausibleShape.gateResults.semantic === "Pass" && plausibleShape.gateResults.physical === "Unknown", "logical and physical gates remain distinct");
            const contradictoryScenario = workspace.scenarioPatterns.find(item => item.id === "OS-L3-0003");
            const contradictionFactorIds = contradictoryScenario.steps[0].factorRefs.map(ref => ref.factorId);
            assert(contradictionFactorIds.indexOf("OS-L1-V05-STOP") >= 0 && contradictionFactorIds.indexOf("OS-L1-V04-ACCELERATE") >= 0, "golden contradiction factors retained: " + JSON.stringify(contradictoryScenario.steps));
            const contradictory = assessOperationalCombination(contradictoryScenario, workspace);
            assert(contradictory.status === "Infeasible" && contradictory.gateResults.semantic === "Fail", "contradictory same-step activity is infeasible: " + JSON.stringify(contradictory));

            const approvedAssessment = {{
              id: "ASSESS-APPROVED-1", scenarioId: "OS-L3-0001", scenarioRevision: "1",
              status: "ConditionallyFeasible",
              gateResults: {{structure: "Pass", semantic: "Pass", temporal: "Pass", physical: "Pass", modelApplicability: "Pass"}},
              rationale: "명시한 물리 범위에서 가능", assumptions: ["속도·마찰 범위 고정"],
              reviewStatus: "Approved", decidedAt: "2026-12-06T00:00:00.000Z"
            }};
            const plantDraft = {{
              asset: {{id: "PM-LONG-001", revision: "draft-01"}},
              plantTargetProfile: {{
                jurisdiction: "KR", vehicleYear: "", vehicleMake: "", vehicleModel: "",
                powertrain: "EV", brakeSystem: "brake-by-wire"
              }},
              elements: [{{id: "brake.actuator"}}]
            }};
            const extension = {{
              id: "PMX-1", scenarioId: "OS-L3-0001", scenarioRevision: "1", assessmentId: approvedAssessment.id,
              targetAssetId: "PM-LONG-001", targetModelRevision: "draft-01",
              targetProfileRef: plantTargetProfileIdentity(plantDraft), targetProfileSnapshot: plantTargetProfileSnapshot(plantDraft),
              coverageStatus: "Partial",
              requiredPhenomena: ["tire-road friction", "brake actuator dynamics"], currentPLevel: "P1", targetPLevel: "P3",
              modelRequirement: "제동 요구부터 실제 감속까지의 종방향 응답을 표현",
              requiredInputs: ["brakeDemand"], requiredOutputs: ["vehicleSpeed"], requiredStates: ["wheelSpeed"],
              requiredParameters: ["roadFriction", "vehicleMass"], requiredTransitions: ["brakeApplied -> decelerating"],
              relatedModelElementIds: ["brake.actuator"],
              gapSummary: "마찰 및 액추에이터 지연 미표현", modelChangeRequest: "P3 동역학 추가",
              acceptanceCriterion: "정의된 조건에서 감속 응답 오차 기준 충족", validationSpecification: "golden scenario regression",
              status: "Draft", reviewStatus: "Candidate", createdAt: "2026-12-06T00:00:00.000Z"
            }};
            const initialSituation = workspace.situationPatterns.find(item => item.id === scenario.initialSituationId && item.revision === scenario.initialSituationRevision);
            const requiredFactorKeys = new Set([
              ...initialSituation.factorRoles.map(ref => ref.factorId + "@" + ref.factorRevision),
              ...scenario.steps.flatMap(step => step.factorRefs).map(ref => ref.factorId + "@" + ref.factorRevision)
            ]);
            const approvedFactors = workspace.factors.map(item => requiredFactorKeys.has(item.id + "@" + item.revision) ? {{...item, reviewStatus: "Approved"}} : item);
            const approvedSituationPatterns = workspace.situationPatterns.map(item => item.id === scenario.initialSituationId ? {{...item, reviewStatus: "Approved"}} : item);
            const approvedScenarioPatterns = workspace.scenarioPatterns.map(item => item.id === scenario.id ? {{...item, reviewStatus: "Approved"}} : item);
            const approvedInitialSituation = approvedSituationPatterns.find(item => item.id === scenario.initialSituationId && item.revision === scenario.initialSituationRevision);
            const approvedScenario = approvedScenarioPatterns.find(item => item.id === scenario.id && item.revision === scenario.revision);
            const factorDecisions = approvedFactors.filter(item => item.reviewStatus === "Approved").map((item, index) => ({{
              id: "OP-REVIEW-F-" + index, targetKind: "OS-L1", targetId: item.id, targetRevision: item.revision,
              decision: "Approved", targetFingerprint: operationalReviewTargetFingerprint("OS-L1", item),
              reviewer: "test-user", reason: "L1 승인", decidedAt: "2026-12-06T00:00:" + String(index).padStart(2, "0") + ".000Z"
            }}));
            const approvedWorkspace = normalizeOperationalWorkspace({{
              ...workspace,
              factors: approvedFactors,
              situationPatterns: approvedSituationPatterns,
              scenarioPatterns: approvedScenarioPatterns,
              reviewDecisions: [
                ...factorDecisions,
                {{id: "OP-REVIEW-00001", targetKind: "OS-L2", targetId: scenario.initialSituationId, targetRevision: scenario.initialSituationRevision, decision: "Approved", targetFingerprint: operationalReviewTargetFingerprint("OS-L2", approvedInitialSituation), reviewer: "test-user", reason: "L2 승인", decidedAt: "2026-12-06T00:00:00.000Z"}},
                {{id: "OP-REVIEW-00002", targetKind: "OS-L3", targetId: scenario.id, targetRevision: scenario.revision, decision: "Approved", targetFingerprint: operationalReviewTargetFingerprint("OS-L3", approvedScenario), reviewer: "test-user", reason: "L3 승인", decidedAt: "2026-12-06T00:00:01.000Z"}}
              ]
            }});
            assert(validateOperationalWorkspace(approvedWorkspace).length === 0, "approved revisions retain append-only decisions");
            const fingerprintedFactor = approvedFactors.find(item => item.reviewStatus === "Approved");
            const fingerprintMutation = normalizeOperationalWorkspace({{
              ...approvedWorkspace,
              factors: approvedWorkspace.factors.map(item => item.id === fingerprintedFactor.id ? {{...item, definition: item.definition + " changed"}} : item)
            }});
            assert(validateOperationalWorkspace(fingerprintMutation).some(error => error.indexOf("fingerprint") >= 0), "approved target content cannot mutate behind an append-only decision");
            const approvalWithoutDecision = normalizeOperationalWorkspace({{...approvedWorkspace, reviewDecisions: []}});
            assert(validateOperationalWorkspace(approvalWithoutDecision).some(error => error.indexOf("append-only Approved") >= 0), "approved state without a decision is rejected");
            const assessmentDecision = {{
              id: "OP-REVIEW-00003", targetKind: "Assessment", targetId: approvedAssessment.id,
              targetRevision: approvedAssessment.scenarioRevision, decision: "Approved",
              targetFingerprint: operationalReviewTargetFingerprint("Assessment", approvedAssessment),
              reviewer: "test-user", reason: "평가 승인", decidedAt: "2026-12-06T00:00:02.000Z"
            }};
            const assessmentWorkspace = normalizeOperationalWorkspace({{
              ...approvedWorkspace,
              assessments: [...approvedWorkspace.assessments, approvedAssessment],
              reviewDecisions: [...approvedWorkspace.reviewDecisions, assessmentDecision]
            }});
            assert(validateOperationalWorkspace(assessmentWorkspace).length === 0, "approved assessment is revision-bound and auditable");
            assert(canCreatePlantExtensionCase(approvedAssessment, extension, assessmentWorkspace), "approved L2/L3 and conditional assessment with a model gap can create an extension case");
            assert(!canCreatePlantExtensionCase({{...approvedAssessment, reviewStatus: "Candidate"}}, extension, assessmentWorkspace), "candidate assessment cannot create an extension case");
            assert(!canCreatePlantExtensionCase({{...approvedAssessment, status: "Undetermined"}}, extension, assessmentWorkspace), "undetermined assessment cannot create an extension case");
            assert(!canCreatePlantExtensionCase(approvedAssessment, {{...extension, coverageStatus: "Covered"}}, assessmentWorkspace), "covered behavior does not create an extension case");
            assert(!canCreatePlantExtensionCase(approvedAssessment, {{...extension, targetModelRevision: ""}}, assessmentWorkspace), "target model revision is mandatory");
            const candidateScenarioWorkspace = normalizeOperationalWorkspace({{
              ...assessmentWorkspace,
              reviewDecisions: [...assessmentWorkspace.reviewDecisions, {{id: "OP-REVIEW-REOPEN-L3", targetKind: "OS-L3", targetId: scenario.id, targetRevision: scenario.revision, decision: "Reopened", targetFingerprint: operationalReviewTargetFingerprint("OS-L3", approvedScenario), reviewer: "test-user", reason: "L3 재검토", decidedAt: "2026-12-06T00:01:00.000Z"}}]
            }});
            assert(!canCreatePlantExtensionCase(approvedAssessment, extension, candidateScenarioWorkspace), "candidate OS-L3 blocks extension even when assessment is approved");
            const candidateSituationWorkspace = normalizeOperationalWorkspace({{
              ...assessmentWorkspace,
              reviewDecisions: [...assessmentWorkspace.reviewDecisions, {{id: "OP-REVIEW-REOPEN-L2", targetKind: "OS-L2", targetId: scenario.initialSituationId, targetRevision: scenario.initialSituationRevision, decision: "Reopened", targetFingerprint: operationalReviewTargetFingerprint("OS-L2", approvedInitialSituation), reviewer: "test-user", reason: "L2 재검토", decidedAt: "2026-12-06T00:01:01.000Z"}}]
            }});
            assert(!canCreatePlantExtensionCase(approvedAssessment, extension, candidateSituationWorkspace), "candidate initial OS-L2 blocks extension even when assessment is approved");
            const firstRequiredFactor = approvedWorkspace.factors.find(item => requiredFactorKeys.has(item.id + "@" + item.revision));
            const candidateFactorWorkspace = normalizeOperationalWorkspace({{
              ...assessmentWorkspace,
              reviewDecisions: [...assessmentWorkspace.reviewDecisions, {{id: "OP-REVIEW-REOPEN-L1", targetKind: "OS-L1", targetId: firstRequiredFactor.id, targetRevision: firstRequiredFactor.revision, decision: "Reopened", targetFingerprint: operationalReviewTargetFingerprint("OS-L1", firstRequiredFactor), reviewer: "test-user", reason: "L1 재검토", decidedAt: "2026-12-06T00:01:02.000Z"}}]
            }});
            assert(!canCreatePlantExtensionCase(approvedAssessment, extension, candidateFactorWorkspace), "candidate referenced OS-L1 blocks extension even when L2/L3 and assessment are approved");
            assert(validateOperationalWorkspace(candidateFactorWorkspace).some(error => error.indexOf("승인된 OS-L2") >= 0 || error.indexOf("승인된 OS-L3") >= 0), "validator enforces L1-to-L2/L3 approval dependencies");

            const extended = normalizeOperationalWorkspace({{
              ...assessmentWorkspace,
              extensionCases: [extension]
            }});
            const ontologyClassIndex = new Map(workspace.factors
              .filter(item => new Set(["Exact", "Close"]).has(item.mappingStatus) && item.openXClassIri)
              .map(item => [item.openXClassIri, {{id: item.openXClassIri}}]));
            assert(validateOperationalWorkspace(extended, plantDraft, ontologyClassIndex).length === 0, "valid extension case matches the current plant revision, profile, model elements, and ontology classes");
            const wrongPlantTarget = normalizeOperationalWorkspace({{...extended, extensionCases: [{{...extension, targetAssetId: "PM-OTHER"}}]}});
            assert(validateOperationalWorkspace(wrongPlantTarget, plantDraft, ontologyClassIndex).some(error => error.indexOf("대상 자산") >= 0), "extension target asset and revision are cross-checked");
            const wrongPlantRevision = normalizeOperationalWorkspace({{...extended, extensionCases: [{{...extension, targetModelRevision: "draft-02"}}]}});
            assert(validateOperationalWorkspace(wrongPlantRevision, plantDraft, ontologyClassIndex).some(error => error.indexOf("revision") >= 0), "extension target model revision is cross-checked");
            const wrongProfile = normalizeOperationalWorkspace({{...extended, extensionCases: [{{...extension, targetProfileSnapshot: {{...extension.targetProfileSnapshot, jurisdiction: "US"}}}}]}});
            assert(validateOperationalWorkspace(wrongProfile, plantDraft, ontologyClassIndex).some(error => error.indexOf("snapshot") >= 0), "extension TargetProfile snapshot is cross-checked");
            const wrongElement = normalizeOperationalWorkspace({{...extended, extensionCases: [{{...extension, relatedModelElementIds: ["missing.element"]}}]}});
            assert(validateOperationalWorkspace(wrongElement, plantDraft, ontologyClassIndex).some(error => error.indexOf("현재 모델 초안") >= 0), "extension model element references are cross-checked");
            const mappedFactor = extended.factors.find(item => new Set(["Exact", "Close"]).has(item.mappingStatus));
            const wrongClass = normalizeOperationalWorkspace({{
              ...extended,
              factors: extended.factors.map(item => item.id === mappedFactor.id ? {{...item, openXClassIri: "urn:missing:ontology-class"}} : item)
            }});
            assert(validateOperationalWorkspace(wrongClass, plantDraft, ontologyClassIndex).some(error => error.indexOf("현재 TTL") >= 0), "Exact and Close mappings must resolve in the active ontology class index");
            const assessmentWithReopenedScenario = normalizeOperationalWorkspace({{
              ...extended,
              reviewDecisions: [...extended.reviewDecisions, {{id: "OP-REVIEW-REOPEN-L3-AFTER-ASSESSMENT", targetKind: "OS-L3", targetId: scenario.id, targetRevision: scenario.revision, decision: "Reopened", targetFingerprint: operationalReviewTargetFingerprint("OS-L3", approvedScenario), reviewer: "test-user", reason: "평가 후 L3 재검토", decidedAt: "2026-12-06T00:02:00.000Z"}}]
            }});
            assert(validateOperationalWorkspace(assessmentWithReopenedScenario).some(error => error.indexOf("승인된 평가는 승인된 OS-L3") >= 0), "approved assessment cannot outlive an approved OS-L3 dependency");
            operationalWorkspace = extended;
            assert(operationalReopenBlockReason("OS-L1", firstRequiredFactor), "approved downstream L2/L3 block reopening an upstream L1 revision");
            assert(operationalReopenBlockReason("OS-L2", approvedInitialSituation), "approved downstream L3 blocks reopening an upstream L2 revision");
            assert(operationalReopenBlockReason("OS-L3", approvedScenario), "approved downstream assessment blocks reopening an upstream L3 revision");
            assert(operationalReopenBlockReason("Assessment", approvedAssessment), "an existing extension case blocks reopening its assessment");
            assert(nextOperationalId("ASSESS", [{{id: "ASSESS-0001"}}, {{id: "ASSESS-0003"}}]) === "ASSESS-0004", "assessment IDs advance from the maximum instead of array length");
            operationalWorkspace = {{reviewDecisions: [{{id: "OP-REVIEW-00001"}}, {{id: "OP-REVIEW-00003"}}]}};
            appendOperationalReviewDecision("OS-L1", factor, "Approved");
            assert(operationalWorkspace.reviewDecisions[2].id === "OP-REVIEW-00004", "review IDs advance safely across non-contiguous history");
            operationalWorkspace = extended;
            const duplicateExtension = normalizeOperationalWorkspace({{...extended, extensionCases: [extension, {{...extension, id: "PMX-2"}}]}});
            assert(validateOperationalWorkspace(duplicateExtension).some(error => error.indexOf("시나리오×모델 revision") >= 0), "scenario and model revision deduplicate extension cases");
            const badSource = normalizeOperationalWorkspace({{...workspace, designSource: {{...workspace.designSource, sha256: "bad"}}}});
            assert(validateOperationalWorkspace(badSource).some(error => error.indexOf("SHA-256") >= 0), "invalid source checksum is rejected");

            JSON.stringify({{
              factors: workspace.factors.length,
              situations: workspace.situationPatterns.length,
              scenarios: workspace.scenarioPatterns.length,
              plausibleStatus: plausibleShape.status,
              contradictoryStatus: contradictory.status,
              extensionAllowed: canCreatePlantExtensionCase(approvedAssessment, extension, assessmentWorkspace)
            }});
            """
        )
        result = run_javascript(script)
        self.assertGreaterEqual(result["factors"], 20)
        self.assertEqual(result["situations"], 5)
        self.assertEqual(result["scenarios"], 3)
        self.assertEqual(result["plausibleStatus"], "Undetermined")
        self.assertEqual(result["contradictoryStatus"], "Infeasible")
        self.assertTrue(result["extensionAllowed"])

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
