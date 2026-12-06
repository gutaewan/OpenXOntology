# 운용상황 인스턴스 확장 전략

## 1. 목적과 현재 경계

이 문서는 `OPERATIONAL.md`와 추가 설계 source의 알려진 운용 분류 개념을 ASAM
OpenXOntology의 인스턴스로 정리하고, 온톨로지에 정의된 관계와 규칙으로 상황을
추론하여 사람이 승인·평가하는 기준 전략입니다.

분류체계의 최초 입력은 revision과 SHA-256이 고정된 `OPERATIONAL.md`
`CatalogDesignSource`입니다. 추가 분류 개념은 동일한 계보 계약을 가진 별도
`CatalogDesignSource` classification bundle로만 병합합니다. 이와 별도로 독립
worker가 매일 외부자료 메타데이터를 탐색해 `OntologyCandidateProposal` batch를
만듭니다. 이 artifact는 사용자가 정적 워크벤치로 가져오며, 기존 분류 개념 자체를
자동 추가하거나 변경하지 않습니다.

`OPERATIONAL.md`는 실제 사건의 증거가 아니라 분류 체계와 관계를 설계하는
자료입니다. 따라서 기사·공식 사건 레코드와 같은 E-Level 증거로 승격하지
않습니다. 반대로 외부자료 후보는 분류 설계 source가 아니며 사람의
`ApprovedForTransfer`와 온톨로지 정합성 검사를 통과한 경우에만 기존 관계 추론
입력으로 전달합니다.

## 2. 핵심 모델

```text
CatalogDesignSource
→ OperationalClassificationConcept
→ OntologyRelationAssertion
→ RelationInferenceRule
→ InferredOperationalSituation(reviewStatus=Candidate)
→ ReviewDecision
→ TemporalScenario
→ CombinationAssessment

DailyAgentRun
→ SourceRecord
→ OntologyCandidateProposal
→ OntologyConsistencyCheck
→ ApprovedForTransfer
→ OperationalCandidateTransfer
→ LinkedExistingSituation | NoEligibleRelationSubgraph
```

핵심 원칙은 다음과 같습니다.

1. ASAM OpenXOntology 원본은 읽기 전용 분류·관계 기준입니다.
2. 이미 알고 있는 가속·감속·젖은 노면·선행차 등의 항목을 분류 개념
   인스턴스로 관리합니다.
3. 상황은 사용자가 직접 조립하지 않고, revision이 고정되고 schema/참조 검증을
   통과한 분류 인스턴스·온톨로지 관계와 versioned rule에서 후보로 추론합니다.
4. 가능한 값의 Cartesian product나 무작위 조합은 수행하지 않습니다.
5. 관계 근거가 부족하면 상황을 만들지 않으며 누락 관계를 표시합니다.
6. 시간 전개는 별도 `시간 시나리오`로 유지하고 `OS-L3`라는 명칭은 사용하지
   않습니다.
7. 승인 기록, `OperationalClassificationConcept` 분류 인스턴스, 실제 사건
   occurrence와 플랜트 모델 객체는 서로 다른 인스턴스입니다.
8. 자동화는 추론 후보와 검증 결과를 제시하지만 승인·모델 변경에는 사람의
   명시적 결정이 필요합니다.
9. 자동 위험도·ASIL·책임·근본원인 판정과 모델 파일 자동 변경은 제외합니다.
10. 활성 `PlantModelExtensionCase` 워크플로우는 제공하지 않으며 구버전 사례와
    관련 결정은 읽기 전용 archive로 보존합니다.
11. 외부 후보는 현재 relation profile을 만족하는 기존 subgraph에만 연결합니다.
    관계가 불완전하면 `NoEligibleRelationSubgraph`로 남기고 factor·assertion·상황을
    임의 생성하지 않습니다.

관계 vocabulary의 source of truth는
[`ontology/OpenXApplicationOntology.ttl`](../../ontology/OpenXApplicationOntology.ttl)
Application Ontology v0.2입니다. seed JSON은 이 vocabulary의 IRI·version을 참조하고
closed-world rule profile을 실행하기 위한 snapshot일 뿐, 문자열만으로 class나
property를 새로 정의하지 않습니다. 모든 `intendedPredicateIri`는 Base 또는
Application Ontology에 선언되어야 합니다. 실제 occurrence graph용 SHACL과
materialization은 후속 범위입니다.

## 3. 수준 체계

기존 `OS-L1/OS-L2/OS-L3` 3단계 명칭은 다음 모델로 대체합니다.

| 현재 명칭 | 의미 | legacy 호환 |
|---|---|---|
| 분류 개념 인스턴스 | `OperationalClassificationConcept`로 표현한 알려진 분류 값 | 기존 `OS-L1-*` ID를 alias로 읽을 수 있음 |
| 관계 추론 상황 | 관계·규칙을 만족하는 연결된 상황 graph | 기존 `OS-L2-*` ID를 alias로 읽을 수 있음 |
| 시간 시나리오 | 초기 상황에서 사건·요구·반응·결과로 이어지는 시간 graph | 신규 `TS-*`; 기존 `OS-L3-*`는 import alias만 허용 |

신규 ID 권장 prefix는 분류 개념 `CI-*`, relation assertion `RA-*`, inference rule
`RULE-*`, 관계 추론 상황 `RIS-*`, 시간 시나리오 `TS-*`입니다. 이미 기준선에
포함된 `OS-L1-*` stable ID는 참조 무결성을 위해 opaque legacy key로 보존할 수
있지만 UI label이나 구성 수준 의미로 해석하지 않습니다.

이 구성 단계는 E/O/P-Level과 독립적입니다.

| 체계 | 질문 |
|---|---|
| E-Level | 자료를 어떤 목적으로 사용할 수 있는가? |
| O-Level | 인스턴스·관계·시간·제약이 어느 수준까지 표현됐는가? |
| P-Level | 플랜트 모델이 필요한 물리현상을 어느 깊이까지 표현하는가? |

구성 단계의 이름이나 숫자를 O/P-Level로 자동 변환하지 않습니다.

## 4. 분류 개념 인스턴스

### 4.1 의미

분류 개념 인스턴스는 실제 도로에서 발생한 사건 occurrence가 아니라, 현재 알고
있는 분류 값을 재사용하기 위한 Application Ontology 개체입니다. 예를 들어
`knownDeceleration`, `knownWetRoad`, `knownLeadVehicleRole`을 만들 수 있습니다.

각 인스턴스는 최소한 다음을 가집니다.

- 안정적인 ID, code, label과 revision
- `kind = OperationalClassificationConcept`
- `rdfTypeIri = app:OperationalClassificationConcept`
- `occurrenceStatus = ClassificationOnly`
- 분류 차원과 의미 역할
- 정의와 `OperationalConceptDetail-v1` 상세 profile
- mapping status와 선택적 `denotesClassIri` OpenXOntology/Application Ontology class mapping
- design-source section·revision·checksum
- 검토 상태와 reviewer

OpenXOntology class에 직접 대응할 때는 `Exact`, 일부 조건이 다르면 `Close`, 별도
Application Ontology class/property가 필요하면 `ExtensionNeeded`, 의미가 다르면
`Rejected`로 기록합니다. `Exact/Close`는 `denotesClassIri` 한 개가 필수입니다.
`ExtensionNeeded`는 해당 Application class가 아직 선언되지 않았다면 빈 target과
mapping 사유를 허용하고, class가 선언된 뒤 새 revision에서 mapping합니다.
`Rejected`는 `denotesClassIri`를 만들지 않습니다.

### 4.2 상세 속성 계약

분류 개념의 정의만으로는 플랜트 모델 입력·상태·파라미터와 실제 occurrence의
판정 조건을 연결하기 어렵습니다. 따라서 각 분류 개념은 Application Ontology
v0.2의 `ConceptDetailProfile`과 `ConceptParameterSlot`에 대응하는 다음 구조를
가집니다.

| 속성 | 의미 |
|---|---|
| `conceptKind` | `Activity`, `Condition`, `Role`, `Event`, `Demand`, `Pattern`, `FunctionState` 중 개념의 의미 유형 |
| `category` | 사람이 읽는 분류 영역 |
| `temporalNature` | `Instantaneous`, `Transitional`, `Persistent`, `Repeating` 중 시간 성격 |
| `scopeNote` | 포함 범위와 다른 개념과의 경계 |
| `appliesTo` | 개념이 적용되는 Ego·참여자·도로·환경·기능 등의 대상 |
| `observables` | occurrence 판정이나 모델 검증에서 관찰할 상태·신호 |
| `inclusionCriteria` / `exclusionCriteria` | 이 개념으로 분류하거나 제외하는 조건 |
| `parameterSlots` | 이름·quantity kind·단위·값 상태·설명·출처가 있는 구체화 슬롯 |

초기 seed의 파라미터 슬롯 값 상태는 `RequiredAtMaterialization`입니다. 이는 속도
임계값·마찰계수·경사·거리 등의 **값이 필요하다는 뜻**이지 현재 설계 문서가 그
값을 제공한다는 뜻이 아닙니다. 자료나 모델 revision에 근거한 값이 생기기 전에는
임의 숫자를 채우지 않습니다. 상세 profile은 JSON 가져오기·내보내기와 무결성
검증 대상이며, 승인 fingerprint에도 포함되어 승인 뒤의 변경을 탐지합니다.

### 4.3 prototype과 occurrence의 구분

`knownDeceleration`은 재사용할 분류 prototype이고, 특정 시뮬레이션 시점의
`egoDecelerationAtT4`는 실제 활동 occurrence입니다. 둘을 같은 ID로 만들지
않습니다.

```text
knownDeceleration
  rdf:type app:OperationalClassificationConcept
  occurrenceStatus ClassificationOnly
  app:denotesClass OpenXOntology:Decelerate

egoDecelerationAtT4
  rdf:type app:DomainOccurrence
  rdf:type OpenXOntology:Decelerate
  instantiatesPrototype knownDeceleration
```

`ReviewDecision`은 어느 쪽도 아니며 승인 대상 revision을 기술하는 감사
인스턴스입니다.

### 4.4 금지하는 의미 혼합

- `Decelerate` 실제 속도 감소와 브레이크 요구를 동일시하지 않습니다.
- `Start`·`Stop` 운동 변화와 시동·전원 상태를 동일시하지 않습니다.
- `FollowRoadUser`는 대상 뒤에서 같은 속도로 주행하는 조건을 확인합니다.
- `Parking`을 주차 동작으로, 보행자 활동 `Slide`를 차량 미끄러짐으로 재사용하지
  않습니다.
- `causes`를 단순 동시 발생에 사용하지 않습니다.

### 4.5 추가 CatalogDesignSource와 classification bundle

`OPERATIONAL.md`는 최초 baseline이지만 유일한 분류 source는 아닙니다. 추가
분류는 전체 작업공간을 교체하는 backup JSON과 구분된
`operational-classification-bundle` 1.0.0으로 병합합니다. 각 bundle은 다음을
가집니다.

교환 파일은
[`schemas/operational-classification-bundle.schema.json`](../../schemas/operational-classification-bundle.schema.json)으로
검증하며, 최소 예제는
[`data/operational_classification_bundle.example.json`](../../data/operational_classification_bundle.example.json)입니다.

```text
kind / schemaVersion
CatalogDesignSource stable ID / title / locator
source revision / SHA-256 / description
OperationalClassificationConcept[]
optional OntologyRelationAssertion[]
```

각 개념과 파라미터 슬롯은 source ID·revision·원문 위치를 역참조할 수 있어야
합니다. import 파일의 승인 상태와 `ReviewDecision`은 신뢰하지 않고, 새 개념은
항상 `Candidate`로 정규화합니다. 기존 작업공간과 같은 stable ID·revision·내용,
같은 의미 fingerprint의 다른 ID 또는 같은 relation fingerprint는 이미 있는 중복
항목으로 보고 건너뜁니다. 한 입력 bundle 안의 stable ID·의미 fingerprint·relation
ID/fingerprint 중복은 입력 오류로 전체 거부합니다. 같은 stable ID의 다른 내용,
같은 `CatalogDesignSource` ID의 다른 revision·내용 또는 중복 instance IRI도
충돌이며, 이때 기존 작업공간을 일부만 바꾸지 않고 전체 병합을 원자적으로
거부합니다. 현재 local v1은 stable ID마다 활성 revision 한 건만 유지하므로 새
revision으로 기존 ID를 덮어쓰지 않습니다.

추가 개념에 relation assertion이 없으면 분류 목록·사람 검토에는 나타나지만 관계
추론 graph의 edge가 아닙니다. 이름·차원·OpenX 매핑이 비슷하다는 이유만으로 기존
개념과 임의 연결하거나 관계 추론 상황을 생성하지 않습니다. bundle에 assertion이
있다면 양 endpoint revision, 허용 predicate IRI, 역할과 source revision을 기존
workspace와 합친 snapshot에서 검증한 뒤에만 추론 입력으로 사용합니다.

## 5. 온톨로지 관계 graph

분류 인스턴스의 단순 목록만으로는 상황을 만들지 않습니다. 상황 추론의 입력은
명시된 `OntologyRelationAssertion`입니다. 이는 prototype 사이에 OpenXOntology
base property triple을 직접 assertion하는 것이 아니라 관계 template을 기술하는
reified Application Ontology record입니다.

```text
subjectPrototype instance revision
intendedPredicate IRI
objectPrototype instance revision
relation status: Asserted | Inferred
source revision / rule ID
constraints and review status
```

예를 들어 `hasParticipant`를 prototype 사이의 실제 RDF predicate로 만들면 해당
property의 domain/range 추론에 따라 분류 인스턴스가 `ActivityState` 또는
`Participant` occurrence로 잘못 타입화될 수 있습니다. 따라서 UI의 관계 화살표는
reified record의 표현이며, intended predicate triple은 실제 `DomainOccurrence`
graph를 별도로 materialize할 때만 생성합니다.

우선 재사용하는 OpenXOntology 관계는 `hasSubject`, `hasObject`,
`hasParticipant`, `inFrontOf`, `behind`, `occursBefore`, `occursAfter` 등입니다.
원본에 없는 상황 구성 관계는 Application Ontology에 먼저 정의합니다.

- `hasEgoActivity`
- `hasRoadCondition`
- `hasEnvironmentalCondition`
- `hasParticipantRole`
- `hasVehicleCondition`
- `hasFunctionState`
- `requires`
- `excludes`
- `compatibleWith`
- `precedes`
- `transitionsTo`

UI 내부의 임의 문자열을 predicate로 사용하지 않습니다. 모든 predicate는 알려진
IRI, domain/range, 역관계·대칭성 여부와 revision을 가져야 합니다.

## 6. 관계 기반 상황 추론

### 6.1 추론 입력과 규칙

목표 `RelationInferenceRule` 계약은 최소한 다음을 고정합니다.

- rule ID와 version
- anchor type 또는 anchor relation
- 필수/선택 역할과 cardinality
- 허용 predicate path
- class/property hierarchy 사용 범위
- `requires` closure와 `excludes` 제약
- domain/range·역관계·시간 제약
- 결과 상황 type과 설명 템플릿

현재 local v1 추론은 다음 순서입니다.

1. revision이 고정되고 schema/참조 검증을 통과한 eligible baseline 분류
   인스턴스·reified relation assertion·rule의 snapshot을 입력으로 선택합니다.
2. 단일 `OutgoingRelationStarMatch` rule이 허용 semantic role을 가진 anchor와 그
   anchor의 명시 outgoing assertion 전체를 선택합니다.
3. Application Ontology에 선언된 predicate allow-list와 relation role schema를
   검사합니다.
4. 정확히 하나의 closed-world profile에서 root/object dimension,
   subject/object role, 역할 유일성과 min/max cardinality를 검사합니다.
5. 중복 relation fingerprint, 누락 관계, 잘못된 역할 또는 profile 0개/복수 일치가
   있으면 후보를 억제하고 진단을 남깁니다.
6. 일치한 하나의 연결 star graph만 `reviewStatus=Candidate`인
   `InferredOperationalSituation` 결과 후보로 만듭니다.
7. 사용한 node revision, edge, rule version과 제외 이유를 trace로 저장합니다.

class/property hierarchy와 property path closure, `requires`/`excludes`, 역관계 및
복합 연결 subgraph 추론은 같은 versioned profile 계약의 후속 확장입니다. local
v1이 이 기능을 이미 수행하는 것으로 간주하지 않습니다.

모든 분류 차원의 가능한 값을 곱하는 방식, 관계 없는 인스턴스를 임의로 선택하는
방식, 이름 유사도만으로 관계를 만드는 방식은 금지합니다.

### 6.2 관계 추론 상황

추론 결과의 canonical class와 JSON runtime `kind`는 승인 전후 모두
`InferredOperationalSituation`이고 `reviewStatus`와 별도 `ReviewDecision`으로
후보·승인을 구분합니다.
사용자가 직접 facet을 선택해 상황을 생성하는 폼은 제공하지 않습니다. 사용자는
입력 관계와 규칙, 추론 trace, 결과의 승인 여부를 검토합니다. 후보 생성은 baseline
항목을 자동 승인하지 않습니다. local v1은 참조 분류 인스턴스, 추론 결과, 시간
시나리오와 평가 revision을 사람 승인 gate로 검사하고, relation assertion·rule·
profile은 checksum이 고정된 baseline 구성으로 검증합니다. assertion·rule별
`ReviewDecision` UI와 최종 승인 graph의 전체 의존성 검증은 후속 범위이며,
`REQ-OPS-007`의 목표 계약에는 계속 포함됩니다.

local v1은 이 eligible baseline snapshot의 명시 관계와 역할·cardinality를 판단하는
versioned closed-world rule evaluation입니다. 이는 일반 OWL open-world 추론 전체를
대체하지 않으며 hierarchy/property path와 `requires/excludes` entailment는 아직
적용하지 않습니다.

결정적 fingerprint는 다음의 정규화 결과로 만듭니다.

```text
rule ID@version
+ Base ontology version@checksum
+ Application ontology/schema version@checksum
+ inference engine@version + entailment/closed-world profile@version
+ sorted(node stable ID@revision)
+ sorted(subject@revision, predicate IRI, object@revision)
+ normalized constraints
```

같은 fingerprint는 새 상황을 만들지 않습니다. 인스턴스 집합이 같아도 edge나
rule version이 다르면 다른 결과입니다. 관계 graph가 불완전하면 억지로 상황을
만들지 않고 `NotInferred`와 누락 조건을 표시합니다.

### 6.3 자연어 요약과 기술 상세의 분리

관계 추론 상황 카드는 rule fingerprint나 relation ID 나열보다 사람이 검토하기
쉬운 자연어를 우선 표시합니다. 요약은 anchor 분류 개념의 의미 역할과 현재
`OntologyRelationAssertion`의 predicate·object 역할을 결정적인 템플릿으로
문장화합니다.

자연어는 기존 assertion에 없는 인과, 위험, 빈도, 물리 가능성이나 실제 occurrence
발생을 새로 주장하지 않습니다. 세부 검토가 필요하면 `자세히 보기` dialog에서
다음을 별도로 확인합니다.

- 상황 ID·revision·materialization 상태와 결정적 fingerprint
- factor role과 사용한 relation assertion 전체
- inference rule·compatibility constraint·role schema revision
- inference engine/profile과 Base/Application Ontology version·checksum
- 입력 분류 개념의 검토 snapshot과 source revision

dialog의 표시는 설명 계층이며 추론 graph나 승인 상태를 변경하지 않습니다.

### 6.4 외부 후보의 승인 전달

독립 worker의 `OntologyCandidateProposal`은 분류 개념이나 관계 추론 상황 그
자체가 아닙니다. batch에는 `DiscoveryRun`, 허용된 SourceRecord 메타데이터,
`New/Exact/Similar`, proposed class·relation, restriction check와 ontology·rule·
agent checksum이 포함됩니다. 현재 live GDELT 입력은 title·URL·domain·language·
sourcecountry·seendate만 포함하고 기사 본문·본문 요약·이미지는 수집하지 않습니다.
워크벤치 가져오기는 batch 전체를 검증하며 stale
ontology snapshot이나 잘못된 계보가 하나라도 있으면 아무 항목도 병합하지
않습니다.

제안 class 존재·상속, OWL restriction·disjointness·domain/range·cardinality와
Application relation role를 검사해 `Eligible`, `NeedsMapping`, `Inconsistent`,
`InsufficientEvidence` 중 하나로 판정합니다. `Eligible`이고 현재 fingerprint와
ontology snapshot이 제안 시점과 같을 때만 사람이 `ApprovedForTransfer`를
결정할 수 있습니다. 이때 승인 decision, 후보 fingerprint, SourceRecord,
ontology snapshot, 기존 factor revision, 제안 relation assertion과 일치 추론
상황을 고정한 `OperationalCandidateTransfer`를 생성합니다.

현재 relation profile을 만족하는 기존 subgraph가 있으면 그 관계 추론 상황에
연결합니다. 필요한 assertion·역할·제약이 없으면 `NoEligibleRelationSubgraph`와
결손 진단만 남깁니다. 외부 자료를 근거로 누락 factor나 assertion을 임의 생성하거나
무작위 조합, 자동 위험평가, 플랜트 모델 수정을 수행하지 않습니다.

## 7. 시간 시나리오

시간 시나리오 후보는 revision이 고정된 관계 추론 상황 후보를 초기 장면으로
참조하고 다음 순서를 표현합니다.

```text
InitialScene
→ TriggerEvent
→ ChangedScene
→ EgoDemand / EgoAction
→ ObservedResponse
→ OutcomeScene
```

기존 시간 단계·fingerprint·가능성 평가 기능은 유지합니다. 다만 UI, 문서, 신규
ID에서 `OS-L3` 명칭을 사용하지 않습니다. 신규 ID는 `TS-*`이고 기존
`OS-L3-*`는 schema migration에서 `legacyId`로만 보존합니다.

시간 단계가 참조하는 분류 인스턴스도 revision을 고정합니다. 후보는 검토 전에
표시할 수 있지만, 시간 시나리오를 활성 승인하거나 가능성 평가에
사용하려면 초기 `InferredOperationalSituation`과 모든 상류 분류·assertion·rule의
승인 의존성을 충족해야 합니다. 특정 시험 실행은 별도 `ScenarioExecution`으로
만들고 사용한 시나리오·모델 revision, 입력값·실행환경·결과를 기록합니다.

## 8. 결합 가능성 평가

`CombinationAssessment`는 다음 Gate를 분리해 기록합니다.

1. 추론 계보: 모든 node·edge·rule revision과 필수 역할 존재
2. 구조 완전성: cardinality, 관계 끝점과 참조 무결성
3. 의미 일관성: 역할, 요구/반응 구분, 상호배타 관계
4. 시간 일관성: 전후 장면과 순환 없는 시간 관계
5. 물리 가능성: 속도·거리·경사·마찰·하중·제어 요구
6. 모델 적용성: 필요한 현상·입출력·상태·파라미터 표현 여부
7. 공학 검토: 가정과 근거에 대한 사람 승인

최종 상태는 `Feasible`, `ConditionallyFeasible`, `Infeasible`,
`Undetermined`, `OutOfPlantModelScope` 중 하나입니다. 관계나 값이 없으면
`Infeasible`로 단정하지 않고 `Undetermined`로 둡니다. 이 결과는 위험도·발생
빈도·ASIL·책임 판정이 아닙니다.

## 9. 플랜트 모델 경계와 legacy extension archive

현재 활성 수직 슬라이스는 승인·평가된 운용상황에서 끝납니다. 플랜트 모델 자산,
`PlantModelTargetProfile`, 요소·관계·P-Level과 승인 인스턴스 바인딩은 독립 구성
기능으로 유지하지만, 가능성 평가에서 `PlantModelExtensionCase`를 새로 만들거나
승인·그래프 투영하지 않습니다.

운용상황 작업공간 2.1.0은 활성 `extensionCases` collection을 갖지 않습니다.
구버전 작업공간의 extension case와 해당 `ReviewDecision`은 삭제하지 않고 각각
읽기 전용 `retiredArtifacts.plantModelExtensionCases`와
`retiredArtifacts.reviewDecisions`로 이전합니다. archive 항목은 현재 모델
구성·선택지·검증·승인 상태를 만들지 않으며, 다시 활성화하려면 별도 후속
요구사항과 migration 승인이 필요합니다.

## 10. 구동·제동 골든셋

기존 5개 상황은 더 이상 수동 seed 패턴이 아닙니다. 같은 결과가 다음 입력에서
재현되는지 검증하는 골든셋입니다.

- 분류 개념 인스턴스와 revision
- 명시된 relation assertion
- 적용 rule ID와 version
- 기대 relation trace와 fingerprint
- 제외되어야 하는 무관계·상호배타 조합

시간 시나리오는 조합 가능, 의도적 모순, 정보 부족 사례를 각 1개 이상
유지합니다. 대표 시나리오는 선행차 급제동에 대한 Ego 제동 요구와 관찰된 감속을
분리합니다.

## 11. 승인과 변경 영향

승인 순서는 다음과 같습니다.

```text
OperationalClassificationConcept
→ OntologyRelationAssertion / RelationInferenceRule
→ InferredOperationalSituation
→ TemporalScenario
→ CombinationAssessment
```

이 순서는 후보를 화면에 생성하는 순서가 아니라 승인 graph와 downstream 승격의
의존성입니다. eligible baseline에서 관계 추론 상황·시간 시나리오 후보를 먼저
계산해 검토할 수 있으나, 상류 항목이 승인되지 않은 후보는 가능성 평가의 활성
입력으로 사용할 수 없습니다.

각 `ReviewDecision`은 대상 content fingerprint를 고정합니다. 상류 node, edge 또는
rule revision이 바뀌면 파생 상황을 새로 추론하고 기존 결과·시간 시나리오·평가는
`NeedsRevalidation` 대상이 됩니다. local v1은 stable ID별 현재
revision 한 건만 편집하므로 다중 revision 전환·diff UI는 후속 범위입니다.

승인과 대칭되는 작업 흐름으로 분류 개념, 관계 추론 상황, 시간 시나리오,
가능성 평가에 다음 결정을 사용합니다.

```text
Candidate --Approved--> Approved
Candidate/Approved --Discarded--> Discarded
Discarded/Approved --Reopened--> Candidate
```

`Discarded`는 revision이나 근거를 삭제하는 명령이 아닙니다. 대상 fingerprint,
reviewer, 사유와 시각을 append-only `ReviewDecision`에 보존하고 활성 선택 목록,
승인 graph와 평가 입력에서만 제외합니다. 다시 사용하려면 새
`Reopened` 결정을 추가해야 합니다. 승인된 하류 항목이 상류 revision을 참조하면
하류 승인을 먼저 재검토해야 하므로 기존 dependency guard가 폐기를 차단합니다.
과거 결정은 덮어쓰거나 제거하지 않습니다. 최초 `Reopened`, 같은 결정의 연속
반복과 `Discarded → Approved` 직접 전이는 무결성 오류이며, 반드시
`Discarded → Reopened → Approved` 순서를 지킵니다. 브라우저 저장소 기록에
실패하면 메모리 상태도 변경하지 않아 화면의 상태와 영구 감사 이력이 어긋나지
않게 합니다. 가져온 결정 배열도 결정 시각 순으로 재생하며, 관계 추론 상황은
분류 개념 뒤에, 시간 시나리오는 초기 상황 뒤에, 가능성 평가는 승인된 시간
시나리오 뒤에 승인되어야 합니다. 최종 상태만 맞춘 순서 역전 이력은 허용하지
않습니다. 과거 extension-case 결정은 이 활성 상태 재생과 분리된 archive로만
읽습니다.

## 12. 앱 화면과 migration

워크벤치는 다음을 제공해야 합니다.

- `분류 개념 인스턴스`: 타입/mapping, 역할, 상세 profile·파라미터 슬롯, source
  revision과 승인·폐기·재검토
- `분류 bundle 병합`: 추가 CatalogDesignSource와 개념·선택적 relation assertion,
  Candidate 반입, 중복 skip·충돌 원자적 거부
- `온톨로지 관계`: predicate IRI, 양 끝점, domain/range, 근거와 승인
- `관계 추론 상황`: 자연어 요약, 별도 상세 dialog의 실행 rule·trace·누락/제외
  이유·fingerprint와 승인·폐기·재검토
- `시간 시나리오`: 초기 추론 상황과 시간 단계 구성·검토
- 가능성 평가와 읽기 전용 legacy extension archive
- 독립 일일 탐색 agent의 run·자료원 gate·artifact 가져오기, 신규/정확 중복/유사,
  ontology consistency와 사람 승인 transfer 상태
- node drag, 확대·축소·pan, 전체 보기와 `Auto Layout`
- 노드 더블클릭 시 직접 연결 이웃·간선만 남기는 집중 보기와 `뒤로가기`
- 온톨로지 그래프의 전체 가용 폭과 인스턴스 선택 시 열리는 오른쪽 속성 패널
- 인스턴스 노드 종류의 UML stereotype, compact 노드의 색상 승인 상태와 속성
  패널·접근성 이름의 상태 텍스트

`Auto Layout`은 계층·관계 방향과 연결 컴포넌트를 고려하고, node collision을
제거하며 간선 교차를 줄이는 방향으로 간격을 반복 조정합니다. 사용자가 드래그한
노드는 고정할 수 있고 전체 자동 배치로 다시 해제할 수 있습니다.

schema migration은 다음 원칙을 따릅니다.

- 기존 `factors`/`OS-L1-*`는 분류 개념 인스턴스로 변환합니다. 참조 중인 stable
  ID는 참조 무결성을 위해 opaque key로 유지하거나 `legacyId`로 보존할 수 있으며,
  신규 발급은 `CI-*`를 사용합니다. 어느 경우에도 UI의 구성 수준 명칭으로
  해석하지 않습니다.
- 기존 `situationPatterns`는 relation assertion과 rule trace가 재구성된 경우에만
  `RIS-*` 관계 추론 상황으로 승격합니다. 근거가 없으면
  `LegacyNeedsInference`입니다.
- 기존 `scenarioPatterns`/`OS-L3-*`는 참조하는 legacy 상황의 relation trace가
  재구성되어 활성 `RIS-*`로 승격된 경우에만 시간 시나리오/`TS-*`로 변환하고 원
  ID를 `legacyId`로 보존합니다. 선행 상황의 추론 재구성이 실패하면 시나리오도
  `LegacyNeedsInference`로 남겨 승인·평가에 사용할 수 없습니다.
- schema 2.0의 `extensionCases`와 이를 대상으로 한 review decision은 활성
  collection으로 가져오지 않고 각각 읽기 전용
  `retiredArtifacts.plantModelExtensionCases`와 `retiredArtifacts.reviewDecisions`로
  이동합니다.
- 가져오기는 migration과 전체 참조 검증이 성공한 뒤에만 원자적으로 교체합니다.

## 13. 후속 범위

- v0.2 이후 영구 Application Ontology namespace·release 정책과 SWRL/SHACL rule 배포
- evidence/review/model-bridge 전체 logical schema의 formal TTL 확장
- 실제 활동·참여자·조건 occurrence graph materialization
- reasoner별 추론 결과 일치성 검증
- 다중 revision 보관, `supersedes`, 영향·diff와 `NeedsRevalidation` UI
- NHTSA·Safety Gate·TAAS·CARE adapter의 권리·인증·parser gate 통과와 단계적 live 전환
