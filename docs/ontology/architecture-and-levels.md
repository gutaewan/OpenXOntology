# 온톨로지 아키텍처와 표현 수준

## 계층 구조

### ASAM OpenXOntology

원본은 읽기 전용 기준 모델로 유지합니다. 주요 재사용 대상은 다음과 같습니다.

- `Vehicle`, `Car`, `Road`, `Lane`, 환경·노면 조건
- `Accelerate`, `Decelerate`, `Start`, `Stop`, `CloseUp`, `FollowRoadUser`
- `hasSubject`, `hasObject`, `hasParticipant`, `hasSpeed`
- `inFrontOf/behind`, `occursBefore/After`, 시간 상태와 물리량

`Decelerate`는 실제 속도 감소이며 브레이크 입력과 동일하지 않습니다.

### Application Ontology

[`ontology/OpenXApplicationOntology.ttl`](../../ontology/OpenXApplicationOntology.ttl)은
원본을 읽기 전용으로 import/reuse합니다. v0.2 TTL은 현재 수직 슬라이스의
`OperationalClassificationConcept`, reified `OntologyRelationAssertion`, 관계
rule/profile, `InferredOperationalSituation`, `TemporalScenario`를 formalize합니다.
이 operational core class/property vocabulary의 source of truth는 TTL이며 seed
JSON은 그 IRI·version·checksum과 versioned closed-world constraint profile을
참조합니다.

Application architecture의 전체 논리 영역은 다음과 같습니다. operational core
밖의 evidence/review/model-bridge 항목은 현재 JSON·문서 계약이며 이후 TTL release에서
formalize합니다.

- 탐색·출처·권리: `EvidenceDiscoveryScope`, `DiscoveryRun`,
  `SourceRegistryEntry`, `SourceArtifact`, `SourceRecord`, `NewsArticleMetadata`, `SourceFragment`,
  `OntologyDiscoveryProposalBatch`, `UsageRights`
- 증거: `Claim`, `ReportedClaim`, `OfficialEvidence`, `StatisticalObservation`
- 사례·상황: `IncidentCase`, `SituationCandidate`, `DefectMechanismCandidate`,
  `OntologyCandidateProposal`, `OntologyConsistencyCheck`, `OperationalCandidateTransfer`,
  `ApprovedOperationalSituation`, `ApprovedOntologyInstance`
- 운용상황 확장: `CatalogDesignSource`, `OperationalClassificationConcept`,
  `DomainOccurrence`, `OntologyRelationAssertion`,
  `RelationInferenceRule`, `InferredOperationalSituation`, `TemporalScenario`,
  `SceneSnapshot`, `ScenarioStep`, `CombinationAssessment`
- 제어·반응: `BrakeDemand`, `PropulsionDemand`, `BrakingResponse`,
  `PropulsionResponse`, `InsufficientResponse`
- 검토: `MappingProposal`, `ReviewDecision`, `ReviewStatus`, `ChangeSet`
- 영향: `ImpactTrace`, `AffectedCandidate`, `AffectedExport`

### Plant Model Ontology

- `PlantModelAsset`, `PlantModelRevision`, `PlantModelTargetProfile`,
  `PlantModelElement`, `ModelInterface`, `ModelParameter`, `ModelElementBinding`
- `PhysicalPhenomenon`, `PlantModelRequirement`, `ModelCoverageAssessment`
- `ModelGap`, `ModelChangeRequest`, `ModelRevision`
- `PlantModelExtensionCase`(legacy archive only), `ModelAssessmentCase`(후속 범위)
- `AcceptanceCriterion`, `ValidationSpecification`, `ValidationRun`,
  `ValidationResult`

```text
ReviewDecision-approved InferredOperationalSituation / TemporalScenario
→ requiresRepresentationOf PhysicalPhenomenon
→ PlantModelRequirement
→ ModelCoverageAssessment
→ ModelGap
→ ModelChangeRequest
→ ModelRevision
→ ValidationResult
```

## 검색·사례·상황·모델 경계

```text
EvidenceDiscoveryScope
← usedScope — DiscoveryRun
→ usesRegistryEntry SourceRegistryEntry
→ produced SourceRecord

SourceRecord
→ describes IncidentCase
→ supportsCandidate SituationCandidate / DefectMechanismCandidate
IncidentCase
→ involvedVehicle VehicleOccurrence

SituationCandidate / DefectMechanismCandidate
→ proposedType OpenXOntologyClass

DailyAgentRun / DiscoveryRun
→ emits OntologyDiscoveryProposalBatch
OntologyDiscoveryProposalBatch
→ contains SourceRecord / OntologyCandidateProposal / OntologyConsistencyCheck
ReviewDecision(ApprovedForTransfer)
→ authorizes OperationalCandidateTransfer
OperationalCandidateTransfer
→ linksExistingSituation InferredOperationalSituation
  | transferStatus NoEligibleRelationSubgraph

ReviewDecision(Approved)
→ approves immutable Classification / Relation / Situation / Scenario revision

OperationalClassificationConcept
→ occurrenceStatus ClassificationOnly
→ denotesClass OpenXOntologyClass
OntologyRelationAssertion
→ subjectPrototype / intendedPredicate IRI / objectPrototype
RelationInferenceRule + OntologyRelationAssertion
→ derives InferredOperationalSituation(reviewStatus Candidate)
ReviewDecision(Approved)
→ approves InferredOperationalSituation revision
TemporalScenario(candidate)
→ hasInitialSituation InferredOperationalSituation
→ hasStep ScenarioStep / SceneSnapshot

ApprovedOperationalSituation / ApprovedOntologyInstance
→ mayBindTo PlantModelElement
InferredOperationalSituation / TemporalScenario
→ mayMaterializeDomainGraph Activity / Participant / Condition
Domain instance
→ rdf:type OpenXOntologyClass
→ instantiatesPrototype OperationalClassificationConcept
SourceRecord
→ supportsApproved ApprovedOperationalSituation / ApprovedOntologyInstance

PlantModelRevision
→ targetsVehicleConfiguration PlantModelTargetProfile
ApprovedOperationalSituation / ApprovedOntologyInstance
→ hasModelBinding ModelElementBinding
→ bindsTo PlantModelElement
```

현재 수직 슬라이스는 `CombinationAssessment`까지이며 활성
`PlantModelExtensionCase`를 생성하지 않습니다. 플랜트 모델 자산·대상 profile·
요소·관계·P-Level과 승인 인스턴스 바인딩은 별도 구성 기능으로 유지합니다.
구버전 확장 사례와 해당 결정은 운용상황 작업공간 2.1.0의 읽기 전용
`retiredArtifacts`에만 보존합니다.

위 `mayMaterializeDomainGraph`와 domain-instance `rdf:type`은 승인된 목표
아키텍처입니다. `OperationalClassificationConcept`와 관계 추론 결과는 실제 사건
occurrence가 아니므로 그 자체를 `Activity`·`Participant`·`Condition`으로
타입화하지 않습니다. `OntologyRelationAssertion`도 prototype 참조와 intended
predicate IRI를 담은 reified template이며 OpenXOntology base predicate triple이
아닙니다. intended predicate는 Base 또는 Application Ontology TTL에 선언되어야
하며, base triple은 실제 occurrence graph를 materialize할 때만 생성합니다.
별도 occurrence graph materialization과 정식 OWL assertion 내보내기는 후속
범위이며, 구현·검증되기 전까지 `REQ-OPS-005`는 `Approved` 상태를 유지합니다.
legacy JSON의 `OperationalFactorConcept`, `OperationalSituationPattern`,
`OperationalScenarioPattern`은 import migration 입력일 뿐 신규 엔티티 이름으로
사용하지 않습니다.

`EvidenceDiscoveryScope`와 `PlantModelTargetProfile`은 독립 객체입니다.
`EvidenceDiscoveryScope`는 관할·언어·최근 조회일수·온톨로지 초점과
`PublicSourceRegistry-v2`만 가지며 차량 연식·제조사·모델을 포함하지 않습니다.
차량·파워트레인·제동 구성은 `PlantModelTargetProfile`에만 있고 검색 계획이나
후보 인스턴스를 제한하지 않습니다.
관할 필드는 GDELT `sourcecountry`에 대응하는 매체·출처 국가 필터이며 사건
발생지역 속성이 아닙니다. 기사 제목만으로 사건 관할을 생성하거나 승인하지
않습니다.

`DiscoveryRun`은 scope snapshot·결정적 서명, 정책·registry version, 계획·성공·
제외·실패 자료원과 사유, 처리 건수를 보존합니다. 현재 정책에서는 구동·제동
용어와 일치한 관련 레코드만 SourceRecord·후보로 남기며, 정규화 제외·응답
중복·정책 제외 건수를 분리해 처리 경계를 감사합니다. SourceRecord의 run ID·scope 서명·query
URI와 후보의 run ID 집합은 이 manifest에 연결되어야 합니다.

자동화는 Candidate graph에 `OntologyCandidateProposal`을 만들 수 있습니다. 이
개체는 승인 사실이나 실제 occurrence가 아니며 OpenXOntology 클래스에는 승인 전
`proposedType`으로만 연결됩니다. class·상속·restriction·disjointness·domain/range·
cardinality와 Application relation role 검사 결과가 `Eligible`이고 snapshot이
최신일 때만 사람이 `ApprovedForTransfer`를 결정할 수 있습니다. 그 결정은
`OperationalCandidateTransfer`를 만들지만 `ApprovedOperationalSituation`이나
실제 domain occurrence를 자동 생성하지 않습니다.

승인 revision과 실제 도메인 인스턴스는 별도 노드입니다. 승인 revision은 대상
graph, 결정, reviewer와 계보를 기술하고 `Decelerate`, `Vehicle`, `Road` 같은
OpenXOntology `rdf:type`은 실제 활동·참여자·조건 노드에만 부여합니다. 승인
기록 자체를 활동이나 물리 객체로 타입화하지 않습니다.

인터넷·공개자료 탐색은 매일 08:00(Asia/Seoul)에 정적 UI 밖의 worker가 실행하고
immutable proposal batch artifact를 만듭니다. 사용자가 artifact JSON을 워크벤치로
가져오며 UI 자체는 외부 endpoint를 호출하지 않습니다. 현재 live 자료원은 GDELT
DOC 2.0의 title·URL·domain·language·sourcecountry·seendate E0 메타데이터뿐이고
기사 본문은 수집하지 않습니다. NHTSA, Safety Gate, TAAS와 CARE는 Source Registry
gate 전까지 Planned/Blocked입니다. 기존 DiscoveryRun·SourceRecord·후보·승인
revision은 삭제하지 않고 중복·유사성 비교 기준으로 보존합니다.

분류체계의 최초 입력은 revision이 고정된 `OPERATIONAL.md` 설계 자료이며, 추가
입력은 `operational-classification-bundle` 1.0.0의 revision·SHA-256이 고정된 별도
`CatalogDesignSource`입니다. 반입 개념은 항상 `Candidate`이고 명시 relation
assertion이 없으면 관계 추론 상황을 만들지 않습니다. 외부 proposal도 relation
profile을 만족하는 기존 subgraph가 없으면 `NoEligibleRelationSubgraph`를 남기고
임의 relation이나 상황을 생성하지 않습니다.

현재 GDELT E0 `NewsArticleMetadata` SourceRecord의 `ontologyLevel`은 O1
discovery이고, 이 메타데이터로 생성된 `SituationCandidate`는 O2 candidate입니다.
O1 discovery는 기사 제목·URL을 발견했다는 의미일 뿐 기사 본문 Claim이나 사건
사실을 승인했다는 의미가 아닙니다. 따라서 live adapter 경로는 E0 SourceRecord에서
Claim·IncidentCase를 자동 생성하지 않고 `supportsCandidate`로 후보에 직접
연결합니다.

### 후보 식별과 근거 집약

- SourceRecord identity: `registryEntryId + canonical article URL hash`이며
  canonical URL도 중복 키로 검증한다.
- Legacy candidate pattern identity: MVP `SituationFrame-v1`의 후보 종류·제안 클래스·
  상황·제어 요구·관찰 반응·구성품 계열로 만든 결정적 fingerprint이다.
- 이 identity는 차량 독립 `OperationalSituationPattern` 수준이며 개별 사고
  occurrence 동일성이나 특정 차종 귀속을 뜻하지 않는다. 기사 제목의 차종명은
  SourceRecord 문자열일 뿐 후보 facet이나 플랜트 모델 대상으로 승격하지 않는다.
- Source-bound identity: 위 frame을 안전하게 채우지 못하거나 메커니즘 후보인
  경우 source key를 fingerprint에 포함한다.
- 같은 pattern fingerprint는 다시 만들지 않고 새 SourceRecord에서 기존 후보로
  `supportsCandidate` 근거를 연결한다. 각 source identity와 SourceRecord 자체는 보존한다.
- 완전히 같지는 않지만 class·frame·factor가 유사한 결과는 `Similar`로 별도
  보존하고 차이와 관련 인스턴스를 표시하며 자동 병합하지 않는다.
- 제목·문장 유사도만으로 동일 사건·패턴으로 자동 병합하지 않는다. 공개자료
  후보 schema와 관계 추론 상황 schema는 서로 다른 provenance와
  fingerprint version을 사용하며 암묵적으로 병합하지 않는다.

## 분류 인스턴스·관계 추론·시간 시나리오

운용상황 구성 단계는 E/O/P-Level과 독립적입니다. 기존 OS-L1/2/3 명칭은
호환용 legacy ID에서만 보존하고, 상세 기준과 구현 순서는
[운용상황 인스턴스 확장 전략](instance-extension-strategy.md)을 따릅니다.

| 단계 | 의미 | 권장 엔티티 |
|---|---|---|
| 분류 개념 인스턴스 | 행동·도로·환경·참여자·차량 상태·사건의 알려진 분류 값 | `OperationalClassificationConcept` |
| 관계 추론 상황 | ontology relation assertion과 rule을 만족하는 연결된 subgraph; 후보/승인은 review status와 결정으로 구분 | `InferredOperationalSituation` |
| 시간 시나리오 | 초기 Scene→사건→반응→결과의 시간적 전개 | `TemporalScenario` |

분류 개념 인스턴스는 `rdf:type app:OperationalClassificationConcept`,
`occurrenceStatus=ClassificationOnly`를 가지며 `Exact`, `Close`,
`ExtensionNeeded`, `Rejected` 중 하나의 상태로 OpenXOntology class에
`denotesClass` mapping합니다. `Exact/Close`에는 target 한 개가 필수이고,
`ExtensionNeeded`는 Application class 선언 전 target 없이 사유만 가질 수 있으며
`Rejected`는 mapping을 만들지 않습니다. OpenXOntology domain class의 `rdf:type`은
실제 `DomainOccurrence`에만 사용합니다.
관계 추론 상황 identity는 rule version, node revision, predicate IRI와 제약을
정렬하고 Base/Application Ontology checksum, inference engine과 entailment/
closed-world profile version을 포함한 graph fingerprint입니다. 시간 시나리오 identity는 순서가 있는
Scene/Event/Transition graph signature입니다. `OperationalClassificationConcept`와 실제 사고
occurrence, 시간 시나리오와 시험·시뮬레이션 `ScenarioExecution`은 각각
분리합니다.

관계 추론 후보는 revision이 고정되고 schema/참조 검증을 통과한 eligible baseline
node와 reified assertion snapshot에만 적용합니다.
local v1은 일반 OWL open-world 추론이 아니라 versioned closed-world rule
evaluation입니다. 현재 profile은 anchor의 명시 outgoing assertion에 대해 predicate
허용 목록, root/object dimension, subject/object role, 역할 유일성과 min/max
cardinality를 검사합니다. class/property hierarchy, property path entailment와
`requires`/`excludes` closure는 후속 profile 범위입니다. 관계 없는 값의 Cartesian
product나 무작위 조합은 허용하지 않습니다.

결합 결과는 구조·의미·시간·물리·운영영역·모델 적용성 Gate를 거쳐
`Feasible`, `ConditionallyFeasible`, `Infeasible`, `Undetermined`,
`OutOfPlantModelScope`로 판정합니다. 이 상태는 위험도·발생 빈도·ASIL 판정이
아닙니다.

## E-Level: 외부 자료 이용 수준

E-Level은 신뢰도 순위가 아니라 **허용되는 최대 사용 목적**입니다.

| 수준 | 의미 | 허용 용도 |
|---|---|---|
| `E0` | 제목·URL·검색 메타데이터 | 자료 발견 |
| `E1` | 기사·소비자 신고 등 서술 Claim | 상황 후보 발굴 |
| `E2` | 구조화된 공식 사건 레코드 | 기록된 사건·상태 보강 |
| `E3` | 집계·표본 통계 | 분포·맥락·분류 정렬 |
| `E4` | 조사·리콜·기술보고서 | 부품·고장 메커니즘 검토 |
| `E5` | 시험차·벤치·HIL·사양·식별 결과 | 파라미터 값·범위·불확실성 |
| `E6` | 특정 revision의 검증 결과 | 모델 적합성·release 판단 |

## O-Level: 온톨로지 의미 표현 수준

| 수준 | 의미 | 결과 |
|---|---|---|
| `O0` | 자료·출처·권리 | 수집 가능성 |
| `O1` | 출처가 고정된 발견 레코드 또는 자료가 주장한 내용 | `NewsArticleMetadata` discovery / Claim(역할 구분) |
| `O2` | 정규화된 객체·상태·사건 | Candidate graph의 후보 사실 |
| `O3` | 참여자·환경·시간·입력·반응을 갖는 상황 | 승인 운용상황 |
| `O4` | 물리 현상·고장 메커니즘 | 메커니즘 후보 |
| `O5` | 모델 요구와 실제 요소 연결 | ModelGap |
| `O6` | 값·범위·단위·불확실성·유효영역 | 정량 명세 |
| `O7` | 특정 revision과 검증 결과 | 검증된 모델 변경 |

## P-Level: 플랜트 모델 표현 수준

| 수준 | 모델 능력 | 구동·제동 예 |
|---|---|---|
| `P0` | 현상 미표현 | 브레이크 열화 모드 없음 |
| `P1` | 경계·입출력 | 브레이크 요구 입력, 속도 출력 |
| `P2` | 정적·준정적 관계 | 요구–제동토크 맵 |
| `P3` | 상태·시간응답·지연 | 액추에이터·휠·차체 동역학 |
| `P4` | 비선형·하이브리드·열화 | 포화, ABS, fade, 기능상실 |
| `P5` | 보정·불확실성·유효영역 | 하중·온도·마찰별 범위 |
| `P6` | 상황·회귀시험 통과 | 승인 모델 release |

P-Level은 모델 전체가 아니라 `PhysicalPhenomenon` 또는
`PlantModelElement`별로 부여합니다.

현재 워크벤치에서는 이 원칙에 따라 각 플랜트 모델 초안 요소가 하나의 안정적
요소 ID, OpenXOntology 의미 클래스, 현재 P-Level, 모델 경로·인터페이스와
검토 메모를 가집니다. 이 바인딩은 `Draft` 후보이며 원본 클래스의 인스턴스나
승인된 Plant Model Ontology assertion으로 자동 승격되지 않습니다.

## 승격·금지 규칙

- `O0 → O1 discovery`: 이용권, query URI, 검색시각·snapshot과 메타데이터 필드
  출처가 필요하다.
- `O1 discovery → O1 Claim`: 기사 본문 이용권과 SourceFragment 위치가 필요하며
  E0 제목만으로 Claim을 만들지 않는다.
- `O1 discovery/Claim → O2 candidate`: 출처 계보, 가능한 범위의 엔티티·시간·단위
  정규화와 결정적 생성 규칙이 있으면 자동 후보 생성이 가능하다. E0에서 만든
  O2는 승인 사실이 아니라 discovery candidate로 유지한다.
- `O2 candidate → approved O2/O3`: 사람 검토가 필요하며 O3에는 참여자·환경·
  시간 순서·입력과 반응의 구분이 추가로 필요하다.
- `O3 → O4`: 조사·리콜·기술자료 또는 공학적 분석이 필요하다.
- `O4 → O5`: 대상 모델 revision과 요소 ID, 모델 소유자 검토가 필요하다.
- `O5 → O6`: 반드시 `E5 CalibrationEvidence`가 필요하다.
- `O6 → O7`: 정확한 revision과 조건에 고정된 `E6` 결과가 필요하다.

```text
E0 메타데이터로 사건 사실을 만들 수 없다.
E1 기사·신고만으로 원인·결함·파라미터를 확정할 수 없다.
E3 통계로 개별 사건을 만들 수 없다.
E4 리콜로 특정 사건 원인을 자동 확정할 수 없다.
O3 상황 증거만으로 O6 물리 파라미터를 만들 수 없다.
```

## 전체 도메인 커버리지

MVP는 구동·제동을 우선하지만 다음 영역을 동일한 기준으로 관리합니다.

- 차량 구성·상태
- 종방향 운동·구동·제동
- 조향·횡방향 운동
- 타이어·노면·수직·차체 동역학
- 동력·에너지·열
- 운전자·탑승자와 다른 교통참여자
- 센서·인지·ADAS·자동화
- 도로·교통시설·환경
- 통신·V2X
- 고장·열화·정비
- 충돌·사고 후 상태

각 영역에는 현재·목표 O-Level, 사용 가능한 E-Level, 현재·목표 P-Level,
Gap, 담당자, 상태와 마지막 revision을 기록합니다.
