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
            let storageFailure = false;
            const localStorage = {{
              getItem: () => null,
              setItem: () => {{ if (storageFailure) throw new Error("storage unavailable"); }}
            }};
            let operationalWorkspace = null;
            function localName(iri) {{
              const value = String(iri || "");
              return value.slice(Math.max(value.lastIndexOf("#"), value.lastIndexOf("/")) + 1);
            }}
            {operational_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            let decisionSequence = 0;
            function explicitDecision(targetKind, target, targetRevision, decision, reason) {{
              decisionSequence += 1;
              return {{
                id: "OP-REVIEW-TEST-" + String(decisionSequence).padStart(3, "0"),
                targetKind,
                targetId: target.id,
                targetRevision,
                decision,
                targetFingerprint: operationalReviewTargetFingerprint(targetKind, target),
                reviewer: "schema2-test",
                reason,
                decidedAt: "2026-12-06T00:00:" + String(decisionSequence).padStart(2, "0") + ".000Z"
              }};
            }}
            function approvalDecision(targetKind, target, targetRevision, reason) {{
              return explicitDecision(targetKind, target, targetRevision, "Approved", reason);
            }}

            assert(operationalImportEnvelopeErrors(operationalSeed).length === 0, "schema2 seed import envelope is valid: " + operationalImportEnvelopeErrors(operationalSeed).join(" | "));
            const base = normalizeOperationalWorkspace(operationalSeed);
            assert(base.situationPatterns.length === 5, "five relation-inferred situations are available");
            assert(base.factors.every(factor => factor.details.profile === "OperationalConceptDetail-v1" && factor.details.parameterSlots.length), "all classification concepts have structured detail profiles");
            const reviewTarget = base.factors[0];
            operationalWorkspace = base;
            storageFailure = true;
            const beforeFailedCommit = JSON.stringify(operationalWorkspace);
            const failedCommit = commitOperationalReviewDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, "Discarded", null, null, "2026-12-06T00:00:00.000Z");
            assert(!failedCommit.ok && JSON.stringify(operationalWorkspace) === beforeFailedCommit, "storage failure leaves the in-memory review state unchanged");
            storageFailure = false;
            const successfulCommit = commitOperationalReviewDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, "Discarded", null, null, "2026-12-06T00:00:00.000Z");
            assert(successfulCommit.ok && operationalWorkspace.factors[0].reviewStatus === "Discarded", "review decision commits only after durable storage succeeds");
            operationalWorkspace = base;
            const discardDecision = explicitDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, reviewTarget.revision, "Discarded", "분류 후보 폐기");
            const discarded = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [discardDecision]}});
            assert(discarded.factors[0].reviewStatus === "Discarded", "discard decision is replayed without deleting the factor");
            assert(validateOperationalWorkspace(discarded).length === 0, "discarded workspace remains valid and auditable");
            const reopenDecision = explicitDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, reviewTarget.revision, "Reopened", "폐기 후보 재검토");
            const reopened = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [discardDecision, reopenDecision]}});
            assert(reopened.factors[0].reviewStatus === "Candidate", "discarded factor can be reopened to candidate");
            const reapproveDecision = approvalDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, reviewTarget.revision, "재검토 후 승인");
            const reapproved = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [discardDecision, reopenDecision, reapproveDecision]}});
            assert(reapproved.factors[0].reviewStatus === "Approved", "reopened factor can be approved through a new append-only decision");
            assert(validateOperationalWorkspace(reapproved).length === 0, "discard/reopen/approve chain validates");
            const rootReopenDecision = explicitDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, reviewTarget.revision, "Reopened", "잘못된 최초 재검토");
            const rootReopen = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [rootReopenDecision]}});
            assert(validateOperationalWorkspace(rootReopen).some(error => error.indexOf("전이할 수 없습니다") >= 0), "root Reopened decision is rejected");
            const repeatedDiscardDecision = explicitDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, reviewTarget.revision, "Discarded", "중복 폐기");
            const repeatedDiscard = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [discardDecision, repeatedDiscardDecision]}});
            assert(validateOperationalWorkspace(repeatedDiscard).some(error => error.indexOf("전이할 수 없습니다") >= 0), "repeated Discarded decision is rejected");
            const directApprovalDecision = approvalDecision(OPERATIONAL_REVIEW_KINDS.factor, reviewTarget, reviewTarget.revision, "재검토 없는 직접 승인");
            const directApproval = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [discardDecision, directApprovalDecision]}});
            assert(validateOperationalWorkspace(directApproval).some(error => error.indexOf("전이할 수 없습니다") >= 0), "Discarded to Approved without Reopened is rejected");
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
            assert(situationPatternFingerprint(inferredAfterFactors) === situationPatternFingerprint(initial), "review snapshot changes do not change relation-inferred situation identity");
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
            const invalidApprovalOrder = [situationDecision, ...factorDecisions, scenarioDecision, assessmentDecision].map((decision, index) => ({{
              ...decision,
              decidedAt: "2026-12-06T00:01:" + String(index).padStart(2, "0") + ".000Z"
            }}));
            const orderBrokenWorkspace = normalizeOperationalWorkspace({{...approvedRaw, reviewDecisions: invalidApprovalOrder}});
            assert(validateOperationalWorkspace(orderBrokenWorkspace).some(error => error.indexOf("승인 시점") >= 0), "append-only approval history rejects a situation approved before its factor dependencies");
            const approvedDependencyFactorRef = approvedInitial.factorRoles[0];
            const approvedDependencyFactor = approvedWorkspace.factors.find(item => item.id === approvedDependencyFactorRef.factorId && item.revision === approvedDependencyFactorRef.factorRevision);
            const factorReopenBehindDownstream = explicitDecision(OPERATIONAL_REVIEW_KINDS.factor, approvedDependencyFactor, approvedDependencyFactor.revision, "Reopened", "하류 승인 뒤 잘못된 재검토");
            const factorReapproveBehindDownstream = approvalDecision(OPERATIONAL_REVIEW_KINDS.factor, approvedDependencyFactor, approvedDependencyFactor.revision, "최종 상태만 복구");
            const transientFactorBreak = normalizeOperationalWorkspace({{...approvedWorkspace, reviewDecisions: [...approvedWorkspace.reviewDecisions, factorReopenBehindDownstream, factorReapproveBehindDownstream]}});
            assert(validateOperationalWorkspace(transientFactorBreak).some(error => error.indexOf("먼저 재검토할 수 없습니다") >= 0), "final factor reapproval cannot hide an earlier downstream dependency break");
            const situationReopenBehindScenario = explicitDecision(OPERATIONAL_REVIEW_KINDS.situation, approvedInitial, approvedInitial.revision, "Reopened", "승인 시나리오보다 먼저 재검토");
            const situationReapproveBehindScenario = approvalDecision(OPERATIONAL_REVIEW_KINDS.situation, approvedInitial, approvedInitial.revision, "최종 상황 상태 복구");
            const transientSituationBreak = normalizeOperationalWorkspace({{...approvedWorkspace, reviewDecisions: [...approvedWorkspace.reviewDecisions, situationReopenBehindScenario, situationReapproveBehindScenario]}});
            assert(validateOperationalWorkspace(transientSituationBreak).some(error => error.indexOf("먼저 재검토할 수 없습니다") >= 0), "final situation reapproval cannot hide an approved scenario dependency break");
            const scenarioReopenBehindAssessment = explicitDecision(OPERATIONAL_REVIEW_KINDS.scenario, approvedScenario, approvedScenario.revision, "Reopened", "승인 평가보다 먼저 재검토");
            const scenarioReapproveBehindAssessment = approvalDecision(OPERATIONAL_REVIEW_KINDS.scenario, approvedScenario, approvedScenario.revision, "최종 시나리오 상태 복구");
            const transientScenarioBreak = normalizeOperationalWorkspace({{...approvedWorkspace, reviewDecisions: [...approvedWorkspace.reviewDecisions, scenarioReopenBehindAssessment, scenarioReapproveBehindAssessment]}});
            assert(validateOperationalWorkspace(transientScenarioBreak).some(error => error.indexOf("먼저 재검토할 수 없습니다") >= 0), "final scenario reapproval cannot hide an approved assessment dependency break");
            const situationDiscard = explicitDecision(OPERATIONAL_REVIEW_KINDS.situation, approvedInitial, approvedInitial.revision, "Discarded", "하류 승인 전 재검토 필요");
            const blockedSituationDiscard = normalizeOperationalWorkspace({{...approvedWorkspace, reviewDecisions: [...approvedWorkspace.reviewDecisions, situationDiscard]}});
            assert(validateOperationalWorkspace(blockedSituationDiscard).some(error => error.indexOf("승인") >= 0), "approved temporal scenario blocks discarding its inferred initial situation");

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
            const detailMutation = {{
              ...approvedWorkspace,
              factors: approvedWorkspace.factors.map(item => item.id === fingerprintedFactor.id ? {{...item, details: {{...item.details, scopeNote: item.details.scopeNote + " changed"}}}} : item)
            }};
            assert(validateOperationalWorkspace(detailMutation).some(error => error.indexOf("fingerprint") >= 0), "structured concept detail changes invalidate an approval fingerprint");

            const ontologyClassIndex = new Map(approvedWorkspace.factors
              .filter(item => new Set(["Exact", "Close"]).has(item.mappingStatus) && item.openXClassIri)
              .map(item => [item.openXClassIri, {{id: item.openXClassIri}}]));
            const extended = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [extension]}});
            assert(validateOperationalWorkspace(extended, plantDraft, ontologyClassIndex).length === 0, "extension target revision, profile, element, and ontology mappings validate");
            const earlyExtension = {{...extension, id: "PMX-BEFORE-APPROVAL", createdAt: "2026-12-06T00:00:00.000Z"}};
            const earlyExtensionWorkspace = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [earlyExtension]}});
            assert(validateOperationalWorkspace(earlyExtensionWorkspace, plantDraft, ontologyClassIndex).some(error => error.indexOf("생성 시점") >= 0), "extension creation before its approval chain is rejected");
            const assessmentReopenBeforeCreation = {{...explicitDecision("Assessment", approvedAssessment, approvedAssessment.scenarioRevision, "Reopened", "확장 사례 생성 전 평가 재검토"), decidedAt: "2026-12-06T00:05:00.000Z"}};
            const assessmentReapproveAfterCreation = {{...approvalDecision("Assessment", approvedAssessment, approvedAssessment.scenarioRevision, "확장 사례 생성 뒤 평가 재승인"), decidedAt: "2026-12-06T00:15:00.000Z"}};
            const extensionDuringReopen = {{...extension, id: "PMX-DURING-REOPEN", createdAt: "2026-12-06T00:10:00.000Z"}};
            const extensionDuringReopenWorkspace = normalizeOperationalWorkspace({{
              ...approvedWorkspace,
              extensionCases: [extensionDuringReopen],
              reviewDecisions: [...approvedWorkspace.reviewDecisions, assessmentReopenBeforeCreation, assessmentReapproveAfterCreation]
            }});
            assert(validateOperationalWorkspace(extensionDuringReopenWorkspace, plantDraft, ontologyClassIndex).some(error => error.indexOf("생성 시점") >= 0), "final assessment reapproval cannot legalize an extension created during the reopened interval");
            const assessmentReopenAfterExtension = {{...explicitDecision("Assessment", approvedAssessment, approvedAssessment.scenarioRevision, "Reopened", "확장 사례 생성 뒤 잘못된 재검토"), decidedAt: "2026-12-06T00:11:00.000Z"}};
            const assessmentReapproveAfterExtension = {{...approvalDecision("Assessment", approvedAssessment, approvedAssessment.scenarioRevision, "최종 평가 상태 복구"), decidedAt: "2026-12-06T00:11:01.000Z"}};
            const transientAssessmentBreak = normalizeOperationalWorkspace({{...extended, reviewDecisions: [...extended.reviewDecisions, assessmentReopenAfterExtension, assessmentReapproveAfterExtension]}});
            assert(validateOperationalWorkspace(transientAssessmentBreak, plantDraft, ontologyClassIndex).some(error => error.indexOf("먼저 재검토할 수 없습니다") >= 0), "final assessment reapproval cannot hide an existing extension dependency break");
            const extensionTarget = extended.extensionCases[0];
            const extensionDiscard = {{...explicitDecision("PlantModelExtensionCase", extensionTarget, extensionTarget.targetModelRevision, "Discarded", "확장 사례 폐기"), decidedAt: "2026-12-06T00:12:00.000Z"}};
            const discardedExtension = normalizeOperationalWorkspace({{...extended, reviewDecisions: [...extended.reviewDecisions, extensionDiscard]}});
            assert(discardedExtension.extensionCases[0].reviewStatus === "Discarded" && validateOperationalWorkspace(discardedExtension, plantDraft, ontologyClassIndex).length === 0, "leaf extension case can be discarded without deleting it");
            const extensionReopen = {{...explicitDecision("PlantModelExtensionCase", extensionTarget, extensionTarget.targetModelRevision, "Reopened", "확장 사례 재검토"), decidedAt: "2026-12-06T00:12:01.000Z"}};
            const reopenedExtension = normalizeOperationalWorkspace({{...extended, reviewDecisions: [...extended.reviewDecisions, extensionDiscard, extensionReopen]}});
            assert(reopenedExtension.extensionCases[0].reviewStatus === "Candidate" && validateOperationalWorkspace(reopenedExtension, plantDraft, ontologyClassIndex).length === 0, "discarded extension case can be reopened through an append-only decision");
            const wrongRevision = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [{{...extension, targetModelRevision: "draft-02"}}]}});
            assert(validateOperationalWorkspace(wrongRevision, plantDraft, ontologyClassIndex).some(error => error.indexOf("revision") >= 0), "wrong model revision is rejected");
            const wrongProfile = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [{{...extension, targetProfileSnapshot: {{...extension.targetProfileSnapshot, jurisdiction: "US"}}}}]}});
            assert(validateOperationalWorkspace(wrongProfile, plantDraft, ontologyClassIndex).some(error => error.indexOf("snapshot") >= 0), "wrong target profile snapshot is rejected");
            const wrongElement = normalizeOperationalWorkspace({{...approvedWorkspace, extensionCases: [{{...extension, relatedModelElementIds: ["missing.element"]}}]}});
            assert(validateOperationalWorkspace(wrongElement, plantDraft, ontologyClassIndex).some(error => error.indexOf("현재 모델 초안") >= 0), "missing target model element is rejected");

            JSON.stringify({{
              inferred: base.situationPatterns.length,
              discardLifecycle: [discarded.factors[0].reviewStatus, reopened.factors[0].reviewStatus, reapproved.factors[0].reviewStatus],
              atomicCommit: successfulCommit.ok && !failedCommit.ok,
              requiredFactors: requiredFactorKeys.size,
              extensionAllowed: canCreatePlantExtensionCase(approvedAssessment, extension, approvedWorkspace),
              extendedValid: validateOperationalWorkspace(extended, plantDraft, ontologyClassIndex).length === 0
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["inferred"], 5)
        self.assertEqual(result["discardLifecycle"], ["Discarded", "Candidate", "Approved"])
        self.assertTrue(result["atomicCommit"])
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
