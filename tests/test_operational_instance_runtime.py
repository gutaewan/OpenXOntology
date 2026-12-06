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

    def test_schema21_approval_chain_and_retired_extension_migration_execute(self):
        operational_functions = section(
            self.source,
            "    function textValue(value)",
            "    function normalizeApprovedMapping(raw)",
        )
        workflow_functions = section(
            self.source,
            "    function operationalReviewLabel(status)",
            "    function operationalReopenBlockReason(targetKind, item)",
        )
        predicate_block = section(
            self.source,
            "    const APPLICATION_RELATION_PREDICATES",
            "    function svgElement(name, attrs = {})",
        )
        seed_json = json.dumps(self.seed, ensure_ascii=False)
        script = textwrap.dedent(
            f"""
            const OPERATIONAL_SCHEMA_VERSION = "3.0.0";
            const CLASSIFICATION_BUNDLE_SCHEMA_VERSION = "1.0.0";
            const OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v3";
            const PREVIOUS_OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v2";
            const LEGACY_OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v1";
            const OPERATIONAL_REVIEW_KINDS = Object.freeze({{factor: "OperationalClass", situation: "InferredSituation", scenario: "TemporalScenario"}});
            const OPERATIONAL_MAPPING_STATUSES = new Set(["Exact", "Close", "ApplicationSubclass", "Rejected"]);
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
            {workflow_functions}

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
                reviewer: "schema21-test",
                reason,
                decidedAt: "2026-12-06T00:00:" + String(decisionSequence).padStart(2, "0") + ".000Z"
              }};
            }}
            function approvalDecision(targetKind, target, targetRevision, reason) {{
              return explicitDecision(targetKind, target, targetRevision, "Approved", reason);
            }}

            assert(operationalImportEnvelopeErrors(operationalSeed).length === 0, "schema 2.2 seed import envelope is valid: " + operationalImportEnvelopeErrors(operationalSeed).join(" | "));
            const base = normalizeOperationalWorkspace(operationalSeed);
            assert(base.schemaVersion === "3.0.0", "normalized workspace remains schema 3.0");
            assert(Array.isArray(base.operationalCandidateTransfers) && base.operationalCandidateTransfers.length === 0, "schema 2.2 initializes candidate transfer receipts");
            assert(base.catalogSources.length >= 1, "workspace has a catalog source registry");
            const baselineCatalogSource = base.catalogSources[0];
            assert(baselineCatalogSource.id === base.designSource.id && baselineCatalogSource.revision === base.designSource.revision, "baseline catalog source aliases designSource identity");
            assert(base.factors.every(factor => factor.catalogSourceId === baselineCatalogSource.id && factor.catalogSourceRevision === baselineCatalogSource.revision && factor.sourceRef), "every baseline factor retains a resolvable catalog source and sourceRef");
            assert(base.relationAssertions.every(assertion => assertion.catalogSourceId === baselineCatalogSource.id && assertion.catalogSourceRevision === baselineCatalogSource.revision && assertion.sourceRef), "every baseline assertion retains a resolvable catalog source and sourceRef");
            assert(Array.isArray(base.retiredArtifacts.plantModelExtensionCases), "retired extension cases have an explicit archive collection");
            assert(!Object.prototype.hasOwnProperty.call(base, "extensionCases"), "schema 2.2 has no active extension-case collection");
            assert(base.situationPatterns.length === 5, "five relation-inferred situations are available");
            assert(base.factors.every(factor => factor.details.profile === "OperationalConceptDetail-v1" && factor.details.parameterSlots.length), "all classification concepts have structured detail profiles");
            const initialWorkflow = operationalWorkflowSummary(base);
            assert(initialWorkflow.find(stage => stage.key === "classification").ready === base.factors.length, "all candidate classification concepts are immediately reviewable");
            assert(initialWorkflow.find(stage => stage.key === "situation").ready === 0, "inferred situations remain blocked before their factor inputs are approved");
            const linkedSituation = base.situationPatterns[0];
            const transferReceipt = {{
              id: "urn:openxontology:operational-candidate-transfer:test", idempotencyKey: "candidate|fingerprint|decision",
              candidateId: "urn:candidate:test", approvedInstanceId: "urn:approved:test", approvalDecisionId: "urn:decision:test", decision: "Approved",
              sourceRefs: ["gdelt:article:test"], factorRefs: [{{factorId: base.factors[0].id, factorRevision: base.factors[0].revision, role: "evidenceContext"}}],
              proposedRelationAssertionsSnapshot: [], matchedSituationRefs: [{{id: linkedSituation.id, revision: linkedSituation.revision}}],
              ontologySnapshot: {{baseOntologyVersion: base.inferenceProfile.baseOntologyVersion, baseOntologySha256: base.inferenceProfile.baseOntologySha256, applicationOntologyVersion: base.inferenceProfile.applicationOntologyVersion, applicationOntologySha256: base.inferenceProfile.applicationOntologySha256}},
              status: "LinkedExistingSituation", diagnostic: "기존 관계 추론 상황에 근거만 연결하고 새 factor·assertion·situation은 만들지 않았습니다.", transferredAt: "2026-12-06T00:00:00.000Z"
            }};
            const transferred = normalizeOperationalWorkspace({{...operationalSeed, operationalCandidateTransfers: [transferReceipt]}});
            assert(validateOperationalWorkspace(transferred).length === 0, "linked operational candidate transfer receipt validates");
            assert(transferred.factors.length === base.factors.length && transferred.relationAssertions.length === base.relationAssertions.length && transferred.situationPatterns.length === base.situationPatterns.length, "transfer receipt creates no arbitrary operational entity");
            const duplicateTransfer = normalizeOperationalWorkspace({{...operationalSeed, operationalCandidateTransfers: [transferReceipt, {{...transferReceipt, id: transferReceipt.id + ":duplicate"}}]}});
            assert(validateOperationalWorkspace(duplicateTransfer).some(error => error.indexOf("멱등키") >= 0), "duplicate transfer idempotency key is rejected");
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
            assert(operationalReviewReadiness(OPERATIONAL_REVIEW_KINDS.situation, inferredAfterFactors, factorApproved).ready, "an inferred situation becomes explicitly reviewable when every input factor is approved");
            assert(operationalApprovalBlockReason(OPERATIONAL_REVIEW_KINDS.situation, inferredAfterFactors, factorApproved) === "", "reviewable inferred situation has no approval blocker");
            assert(operationalWorkflowSummary(factorApproved).find(stage => stage.key === "situation").ready >= 1, "workflow summary exposes the newly reviewable downstream situation");
            assert(operationalNextWorkflowAction(operationalWorkflowSummary(factorApproved)).stage.key === "situation", "next action prioritizes the deepest reviewable downstream stage over unrelated candidate factors");
            assert(situationPatternFingerprint(inferredAfterFactors) === situationPatternFingerprint(initial), "review snapshot changes do not change relation-inferred situation identity");
            const scenarioAfterFactors = factorApproved.scenarioPatterns.find(item => item.id === scenario.id);
            const situationDecision = approvalDecision(OPERATIONAL_REVIEW_KINDS.situation, inferredAfterFactors, inferredAfterFactors.revision, "관계 추론 결과 승인");
            const scenarioDecision = approvalDecision(OPERATIONAL_REVIEW_KINDS.scenario, scenarioAfterFactors, scenarioAfterFactors.revision, "시간 시나리오 승인");
            const situationApprovedWorkspace = normalizeOperationalWorkspace({{...operationalSeed, reviewDecisions: [...factorDecisions, situationDecision]}});
            const reviewableScenario = situationApprovedWorkspace.scenarioPatterns.find(item => item.id === scenario.id);
            assert(operationalReviewReadiness(OPERATIONAL_REVIEW_KINDS.scenario, reviewableScenario, situationApprovedWorkspace).ready, "temporal scenario becomes reviewable after its initial situation and step factors are approved");
            assert(operationalNextWorkflowAction(operationalWorkflowSummary(situationApprovedWorkspace)).stage.key === "scenario", "next action advances to the reviewable temporal scenario stage");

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
            assert(validateOperationalWorkspace(approvedWorkspace).length === 0, "approved schema 2.2 workspace validates: " + validateOperationalWorkspace(approvedWorkspace).join(" | "));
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

            const legacy21 = JSON.parse(JSON.stringify(operationalSeed));
            legacy21.schemaVersion = "2.1.0";
            delete legacy21.operationalCandidateTransfers;
            assert(operationalImportEnvelopeErrors(legacy21).length === 0, "schema 2.1 workspace is accepted as a migration input");
            const migrated21 = migrateOperationalWorkspaceV21(legacy21);
            assert(migrated21.schemaVersion === "3.0.0" && migrated21.operationalCandidateTransfers.length === 0, "schema 2.1 migrates to empty 2.2 transfer receipts");
            assert(validateOperationalWorkspace(migrated21).length === 0, "migrated schema 2.1 workspace validates as schema 2.2");

            const legacy20 = JSON.parse(JSON.stringify(operationalSeed));
            legacy20.schemaVersion = "2.0.0";
            delete legacy20.catalogSources;
            delete legacy20.retiredArtifacts;
            legacy20.factors.forEach(factor => {{ delete factor.catalogSourceId; delete factor.catalogSourceRevision; }});
            legacy20.relationAssertions.forEach(assertion => {{ delete assertion.catalogSourceId; delete assertion.catalogSourceRevision; }});
            legacy20.extensionCases = [{{
              id: "PMX-LEGACY-001",
              scenarioId: "TS-0001",
              scenarioRevision: "1",
              targetModelRevision: "draft-legacy",
              targetProfileRef: "legacy-target",
              reviewStatus: "Approved"
            }}];
            legacy20.reviewDecisions.push({{
              id: "OP-REVIEW-LEGACY-EXTENSION",
              targetKind: "PlantModelExtensionCase",
              targetId: "PMX-LEGACY-001",
              targetRevision: "draft-legacy",
              decision: "Approved",
              targetFingerprint: "legacy-extension-fingerprint",
              reviewer: "legacy-reviewer",
              reason: "archive-only legacy decision",
              decidedAt: "2026-12-05T00:00:00.000Z"
            }});
            assert(operationalImportEnvelopeErrors(legacy20).length === 0, "schema 2.0 workspace is accepted only as a migration input: " + operationalImportEnvelopeErrors(legacy20).join(" | "));
            const migrated20 = migrateOperationalWorkspaceV2(legacy20);
            assert(migrated20.schemaVersion === "3.0.0", "schema 2.0 workspace migrates to schema 2.2");
            assert(!Object.prototype.hasOwnProperty.call(migrated20, "extensionCases"), "migration does not revive the removed active extension-case collection");
            assert(migrated20.retiredArtifacts.plantModelExtensionCases.some(item => item.id === "PMX-LEGACY-001"), "legacy extension case is archived without loss");
            assert(migrated20.retiredArtifacts.reviewDecisions.some(item => item.id === "OP-REVIEW-LEGACY-EXTENSION"), "legacy extension review history is archived with its target");
            assert(migrated20.factors.length === base.factors.length && migrated20.relationAssertions.length === base.relationAssertions.length, "migration preserves active classification content");
            assert(migrated20.factors.every(factor => factor.catalogSourceId === baselineCatalogSource.id && factor.catalogSourceRevision === baselineCatalogSource.revision && factor.sourceRef), "migration backfills factor catalog provenance without losing sourceRef");
            assert(migrated20.relationAssertions.every(assertion => assertion.catalogSourceId === baselineCatalogSource.id && assertion.catalogSourceRevision === baselineCatalogSource.revision && assertion.sourceRef), "migration backfills assertion catalog provenance without losing sourceRef");
            assert(validateOperationalWorkspace(migrated20).length === 0, "migrated schema 2.0 workspace validates as schema 2.2: " + validateOperationalWorkspace(migrated20).join(" | "));

            JSON.stringify({{
              inferred: base.situationPatterns.length,
              discardLifecycle: [discarded.factors[0].reviewStatus, reopened.factors[0].reviewStatus, reapproved.factors[0].reviewStatus],
              atomicCommit: successfulCommit.ok && !failedCommit.ok,
              requiredFactors: requiredFactorKeys.size,
              migratedExtensionCases: migrated20.retiredArtifacts.plantModelExtensionCases.length,
              migratedExtensionDecisions: migrated20.retiredArtifacts.reviewDecisions.length
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["inferred"], 5)
        self.assertEqual(result["discardLifecycle"], ["Discarded", "Candidate", "Approved"])
        self.assertTrue(result["atomicCommit"])
        self.assertGreater(result["requiredFactors"], 0)
        self.assertEqual(result["migratedExtensionCases"], 1)
        self.assertEqual(result["migratedExtensionDecisions"], 1)

    def test_classification_bundle_normalization_and_atomic_merge_execute(self):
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
            const OPERATIONAL_SCHEMA_VERSION = "3.0.0";
            const CLASSIFICATION_BUNDLE_SCHEMA_VERSION = "1.0.0";
            const OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v3";
            const PREVIOUS_OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v2";
            const LEGACY_OPERATIONAL_STORAGE_KEY = "openxontology-operational-workspace-v1";
            const OPERATIONAL_REVIEW_KINDS = Object.freeze({{factor: "OperationalClass", situation: "InferredSituation", scenario: "TemporalScenario"}});
            const OPERATIONAL_MAPPING_STATUSES = new Set(["Exact", "Close", "ApplicationSubclass", "Rejected"]);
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
            const localStorage = {{getItem: () => null, setItem: () => {{}}}};
            let operationalWorkspace = null;
            function localName(iri) {{
              const value = String(iri || "");
              return value.slice(Math.max(value.lastIndexOf("#"), value.lastIndexOf("/")) + 1);
            }}
            {operational_functions}

            function assert(condition, message) {{ if (!condition) throw new Error(message); }}
            const base = normalizeOperationalWorkspace(operationalSeed);
            const source = {{
              id: "urn:openxontology:catalog-source:bundle-test",
              kind: "CatalogDesignSource",
              title: "Brake classification bundle test",
              locator: "bundle-test.json",
              revision: "bundle-test-v1",
              status: "Imported",
              sha256: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
              description: "Runtime contract fixture for an externally curated classification catalog."
            }};
            const newFactor = {{
              id: "OCC-BUNDLE-BRAKE-FADE",
              revision: "1",
              code: "BUNDLE-BRAKE-FADE",
              label: "제동 페이드 조건",
              dimension: "VehicleCondition",
              semanticRole: "vehicle-condition",
              definition: "반복 제동으로 마찰 제동 성능이 저하될 수 있는 차량 조건.",
              details: {{
                profile: "OperationalConceptDetail-v1",
                conceptKind: "Condition",
                category: "차량 내부 조건",
                temporalNature: "Persistent",
                scopeNote: "제동계 열 상태가 제동 응답에 영향을 줄 수 있는 구간을 분류한다.",
                appliesTo: ["EgoVehicle"],
                observables: ["brakeTemperature"],
                inclusionCriteria: ["반복 제동 뒤 제동계 온도가 상승함"],
                exclusionCriteria: ["상온 단일 제동"],
                parameterSlots: [{{
                  name: "brakeTemperature",
                  quantityKind: "Temperature",
                  unit: "degC",
                  valueStatus: "RequiredAtMaterialization",
                  description: "제동 페이드 조건을 구체화할 제동계 온도",
                  sourceRef: "bundle-test.json#factor-1"
                }}]
              }},
              mappingStatus: "ApplicationSubclass",
              classIri: "urn:openxontology:application#BrakeFadeCondition",
              mappingReason: "Application Ontology 분류 개념 확장 검토가 필요합니다.",
              sourceRef: "bundle-test.json#factor-1",
              reviewStatus: "Approved"
            }};
            const bundle = {{
              kind: "operational-classification-bundle",
              schemaVersion: "1.0.0",
              catalogSource: source,
              factors: [newFactor]
            }};

            const normalizedBundle = normalizeClassificationBundle(bundle);
            assert(Array.isArray(normalizedBundle.relationAssertions) && normalizedBundle.relationAssertions.length === 0, "relationAssertions is optional and normalizes to an empty array");
            assert(normalizedBundle.factors[0].catalogSourceId === source.id && normalizedBundle.factors[0].catalogSourceRevision === source.revision, "normalization binds every factor to the bundle catalog source");
            assert(classificationBundleErrors(normalizedBundle, base).length === 0, "valid classification bundle passes validation: " + classificationBundleErrors(normalizedBundle, base).join(" | "));
            const statuslessBundle = JSON.parse(JSON.stringify(bundle));
            delete statuslessBundle.factors[0].reviewStatus;
            assert(classificationBundleErrors(statuslessBundle, base).length === 0, "reviewStatus is optional because imports are always normalized to Candidate");
            const invalidStatusBundle = JSON.parse(JSON.stringify(bundle));
            invalidStatusBundle.factors[0].reviewStatus = "TrustedWithoutReview";
            assert(classificationBundleErrors(invalidStatusBundle, base).length > 0, "unknown upstream review status is rejected");
            const untouchedBase = JSON.stringify(base);
            const merged = mergeClassificationBundle(base, bundle);
            assert(merged.ok, "valid bundle merges successfully: " + merged.errors.join(" | "));
            assert(JSON.stringify(base) === untouchedBase, "merge helper does not mutate the caller workspace");
            assert(merged.addedFactors === 1 && merged.skippedFactors === 0 && merged.addedAssertions === 0 && merged.skippedAssertions === 0, "merge reports exact addition and skip counts");
            const imported = merged.workspace.factors.find(factor => factor.id === newFactor.id && factor.revision === newFactor.revision);
            assert(imported && imported.reviewStatus === "Candidate", "import cannot smuggle an Approved review state");
            assert(imported.catalogSourceId === source.id && imported.catalogSourceRevision === source.revision && imported.sourceRef === newFactor.sourceRef, "imported factor retains catalog and source-location provenance");
            assert(merged.workspace.catalogSources.filter(item => item.id === source.id && item.revision === source.revision).length === 1, "catalog source is registered exactly once");
            assert(merged.workspace.reviewDecisions.length === base.reviewDecisions.length, "bundle import never creates approval decisions");
            assert(merged.workspace.situationPatterns.length === base.situationPatterns.length, "factor-only bundle does not fabricate inferred situations");
            assert(validateOperationalWorkspace(merged.workspace).length === 0, "merged workspace remains valid: " + validateOperationalWorkspace(merged.workspace).join(" | "));

            const duplicate = mergeClassificationBundle(merged.workspace, bundle);
            assert(duplicate.ok && duplicate.addedFactors === 0 && duplicate.skippedFactors === 1, "exact repeated factor import is idempotently skipped");
            assert(duplicate.workspace.factors.length === merged.workspace.factors.length && duplicate.workspace.catalogSources.length === merged.workspace.catalogSources.length, "exact repeated import changes no workspace collection");

            const baselineDuplicateBundle = {{
              kind: "operational-classification-bundle",
              schemaVersion: "1.0.0",
              catalogSource: base.catalogSources[0],
              factors: [base.factors[0]],
              relationAssertions: [base.relationAssertions[0]]
            }};
            const baselineDuplicate = mergeClassificationBundle(base, baselineDuplicateBundle);
            assert(baselineDuplicate.ok && baselineDuplicate.skippedFactors === 1 && baselineDuplicate.skippedAssertions === 1, "exact existing factor and relation assertion are both skipped");
            assert(baselineDuplicate.addedFactors === 0 && baselineDuplicate.addedAssertions === 0, "duplicate-only bundle adds no content");

            const secondFactor = JSON.parse(JSON.stringify(newFactor));
            secondFactor.id = "OCC-BUNDLE-BRAKE-THERMAL-LOAD";
            secondFactor.code = "BUNDLE-BRAKE-THERMAL-LOAD";
            secondFactor.label = "제동 열 부하";
            secondFactor.definition = "제동계에 열 부하가 축적되는 차량 조건.";
            secondFactor.sourceRef = "bundle-test.json#factor-2";
            secondFactor.details.scopeNote = "제동계 열 부하 축적 구간을 분류한다.";
            secondFactor.details.parameterSlots[0].name = "thermalLoad";
            secondFactor.details.parameterSlots[0].sourceRef = "bundle-test.json#factor-2";
            const conflictingFactor = JSON.parse(JSON.stringify(newFactor));
            conflictingFactor.definition += " 충돌하는 재정의.";
            const conflictBundle = {{...bundle, factors: [secondFactor, conflictingFactor]}};
            const beforeConflict = JSON.stringify(merged.workspace);
            const conflict = mergeClassificationBundle(merged.workspace, conflictBundle);
            assert(!conflict.ok && conflict.errors.length > 0, "same ID and revision with different content is rejected");
            assert(JSON.stringify(conflict.workspace) === beforeConflict && JSON.stringify(merged.workspace) === beforeConflict, "a conflict rejects the whole bundle without a partial valid-factor merge");
            assert(!conflict.workspace.factors.some(factor => factor.id === secondFactor.id), "valid items adjacent to a conflict are not partially committed");

            const wrongKind = normalizeClassificationBundle({{...bundle, kind: "operational-instance-workspace"}});
            const wrongSchema = normalizeClassificationBundle({{...bundle, schemaVersion: "2.0.0"}});
            assert(classificationBundleErrors(wrongKind, base).length > 0, "wrong bundle kind is rejected");
            assert(classificationBundleErrors(wrongSchema, base).length > 0, "wrong bundle schema is rejected");

            JSON.stringify({{
              addedFactors: merged.addedFactors,
              skippedFactors: duplicate.skippedFactors,
              skippedAssertions: baselineDuplicate.skippedAssertions,
              candidateStatus: imported.reviewStatus,
              conflictRejected: !conflict.ok,
              atomicConflict: !conflict.workspace.factors.some(factor => factor.id === secondFactor.id)
            }});
            """
        )
        result = run_javascript(script)
        self.assertEqual(result["addedFactors"], 1)
        self.assertEqual(result["skippedFactors"], 1)
        self.assertEqual(result["skippedAssertions"], 1)
        self.assertEqual(result["candidateStatus"], "Candidate")
        self.assertTrue(result["conflictRejected"])
        self.assertTrue(result["atomicConflict"])

    def test_browser_discovery_is_disabled_before_fetch(self):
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
            const DISCOVERY_MODE = "ExternalDailyAgent";
            const PUBLIC_SOURCE_REGISTRY = [{{id: "gdelt-doc-news", label: "GDELT"}}];
            const DISCOVERY_POLICY = {{version: "OntologyInstanceDiscovery-v3", focus: "longitudinal-drive-brake"}};
            const DAILY_AGENT_POLICY = {{version: "OntologyInstanceDiscovery-v4", kind: "IndependentDailyDiscoveryAgent", schedule: "08:00", timezone: "Asia/Seoul"}};
            let evidenceScope = {{jurisdiction: "ALL", language: "ALL", lookbackDays: 30}};
            let discoveryController = null;
            let discoverySequence = 0;
            let lastDiscoverySignature = "";
            let discoveryPhase = "idle";
            let lastImportedAgentRun = null;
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
            assert(manualResult === false, "browser discovery exits synchronously in external-agent mode");
            assert(fetchCalls === 0, "manual path performs no fetch");
            assert(elements["agent-discovery-start"].disabled, "manual start button remains disabled");
            assert(elements["agent-discovery-status"].textContent.indexOf("외부 독립 에이전트") >= 0, "external-agent boundary is visible");

            const automaticResult = maybeStartAutonomousDiscovery();
            assert(automaticResult === false, "automatic browser discovery exits in external-agent mode");
            assert(fetchCalls === 0, "automatic path performs no fetch");
            assert(elements["agent-discovery-start"].disabled, "automatic state disables start");
            assert(elements["agent-discovery-configure"].disabled, "external-agent state disables browser configuration");
            assert(elements["evidence-scope-fields"].disabled, "external-agent state disables browser scope fields");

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
        self.assertIn("외부 독립 에이전트", result["status"])


if __name__ == "__main__":
    unittest.main()
