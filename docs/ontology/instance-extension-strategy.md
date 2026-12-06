# 운용상황 인스턴스 확장 전략

## 1. 목적과 현재 전환

이 문서는 `OPERATIONAL.md`의 차량 중심 운용상황 분류를 ASAM
OpenXOntology와 결합하고, 검토된 상황을 플랜트 모델 확장 사례까지 연결하는
기준 전략입니다.

현재 인스턴스 생성의 1차 입력은 인터넷 검색 결과가 아니라
[`OPERATIONAL.md`](../../OPERATIONAL.md)입니다. 인터넷·공개자료 자동 탐색은
삭제하지 않고 `Paused` 상태로 전환하며, 기존 SourceRecord, 후보, 승인 revision과
감사 이력은 보존합니다. 탐색을 다시 활성화하려면 별도 사용자 승인과 Source
Registry gate 재검토가 필요합니다.

`OPERATIONAL.md`는 실제 사건의 발생을 입증하는 증거가 아니라 분류·조합 규칙을
제안하는 설계 자료입니다. 따라서 기사 메타데이터나 공식 사건 레코드와 동일한
E-Level 증거로 취급하지 않고 `CatalogDesignSource` 또는
`SpecificationArtifact`로 관리합니다.

인스턴스 생성의 최초 기준으로 사용하기 전에 `OPERATIONAL.md`를 기준 commit에
포함하고 checksum과 문서 revision을 고정해야 합니다. revision을 고정한 뒤
내용이 바뀌면 기존 승인 인스턴스를 덮어쓰지 않고 영향받는 매핑을
`Stale/ReviewRequired`로 표시합니다.

## 2. 핵심 원칙

1. ASAM OpenXOntology 원본은 읽기 전용 기준 모델로 유지합니다.
2. Level 1·2·3을 같은 종류의 인스턴스로 평면화하지 않습니다.
3. Level 1은 분류 개념, Level 2는 차량 독립 상황 패턴, Level 3은 시간적
   시나리오 패턴입니다.
4. 실제 사고 occurrence와 재사용 가능한 상황·시나리오 패턴을 구분합니다.
5. 승인 기록과 실제 도메인 인스턴스를 별도 노드로 표현합니다.
6. 제어 요구와 관찰된 차량 반응, 관찰 상태와 원인, 사건과 고장 메커니즘을
   구분합니다.
7. OWL 일관성은 물리적 가능성의 충분조건이 아닙니다.
8. 가능성, 위험도, 발생 빈도, ASIL과 사고 책임은 서로 다른 판단입니다.
9. 자동화는 후보와 검증 결과를 제시할 수 있지만 승인과 모델 변경에는 사람의
   명시적 결정이 필요합니다.
10. 플랜트 모델 파일·파라미터·release를 자동으로 변경하지 않습니다.

## 3. OS-Level과 E/O/P-Level

`OPERATIONAL.md`의 Level 1·2·3은 기존 O-Level·P-Level과 의미가 다르므로
`OS-Level` 접두사를 사용합니다.

| 체계 | 질문 | 단위 |
|---|---|---|
| OS-Level | 상황이 분류·조합·시간 전개 중 어디까지 구성됐는가? | `OS-L1`~`OS-L3` |
| E-Level | 자료를 어떤 목적으로 사용할 수 있는가? | `E0`~`E6` |
| O-Level | 온톨로지 의미가 어느 수준까지 표현됐는가? | `O0`~`O7` |
| P-Level | 플랜트 모델이 현상을 어느 깊이까지 표현하는가? | `P0`~`P6` |

하나의 `OS-L3` 시나리오는 참여자·환경·시간·입력·반응이 표현되면 O3일 수
있고, 그 시나리오가 요구하는 브레이크 액추에이터·휠·차체 동역학은 P3,
포화·ABS·열화는 P4일 수 있습니다. OS-Level 숫자를 O/P-Level로 자동 변환하지
않습니다.

## 4. OS-L1: 운용상황 분류 개념

### 4.1 의미와 배치

OS-L1은 현실에서 발생한 개별 운용상황이 아니라 재사용 가능한 분류 축과
허용 값입니다. Application Ontology의 `OperationalFactorConcept` 통제어휘
인스턴스로 관리하고 다음 속성을 가집니다.

- 안정적인 code와 label
- 분류 차원과 의미 역할
- 정의와 포함·제외 기준
- 상·하위 개념
- 원문 section과 design-source revision
- 적용 단위·임계값·version
- 검토 상태와 reviewer

의미 역할은 최소한 `EgoActivity`, `PersistentCondition`, `ParticipantRole`,
`ParticipantBehavior`, `ChangeEvent`, `VehicleInternalCondition`,
`FunctionState`를 구분합니다. 같은 표현이라도 역할이 다르면 동일 개념으로
병합하지 않습니다.

### 4.2 OpenXOntology 매핑 상태

각 OS-L1 항목은 다음 중 하나의 매핑 상태를 가집니다.

| 상태 | 의미 |
|---|---|
| `Exact` | 정의와 사용 조건이 동일하여 직접 재사용 가능 |
| `Close` | 일부 조건이 추가되거나 누락되어 제한 조건과 함께 사용 |
| `ExtensionNeeded` | 원본에 대응 개념이 없어 Application Ontology 확장 필요 |
| `Rejected` | 이름은 비슷하지만 의미가 달라 매핑하면 안 됨 |

직접·부분 재사용 범위는 다음과 같습니다.

- 차량 행동: `Accelerate`, `Decelerate`, `Start`, `Stop`, `ChangeLane`,
  `FollowRoadUser`, `CloseUp` 등
- 참여자와 역할: `Vehicle`, `Car`, `Truck`, `Bus`, `Pedestrian`,
  `Bicycle`, `Motorcycle`, `Animal`, `hasSubject`, `hasObject`,
  `hasParticipant`
- 상대 위치와 시간: `inFrontOf`, `behind`, `occursBefore`, `occursAfter`,
  `ActivityState`, `State`, `Event`
- 도로·환경: `Road`, `Lane`, `Motorway`, 교차로·교량·터널·노면·날씨·조명·
  가시성 개념

Application Ontology 확장이 필요한 대표 영역은 다음과 같습니다.

- 전원·READY·기어·주차브레이크와 운행 단계
- ACC/ADAS 활성화, takeover, fallback과 기능 상태
- 하중·타이어·에너지·열·센서 상태
- 운전자 주의·졸음·오조작·반응 지연
- 제어 요구와 실제 반응
- Scenario/Scene 컨테이너, 조합 판정과 모델 확장 사례

다음 오매핑을 금지합니다.

- `Decelerate`는 실제 속도 감소이며 브레이크 요구가 아닙니다.
- `Start`·`Stop`은 시동/전원 상태가 아니라 속도 0과 비0 사이의 운동 변화입니다.
- `FollowRoadUser`는 대상 뒤에서 같은 속도로 주행하는 조건이 확인될 때만
  사용합니다.
- `Parking`을 주차 동작으로, 보행자 활동인 `Slide`를 차량 미끄러짐으로
  사용하지 않습니다.
- `causes`를 단순 동시 발생이나 검토되지 않은 고장 원인으로 사용하지 않습니다.

## 5. OS-L2: 운용상황 패턴

OS-L2는 역할이 명시된 여러 OS-L1 개념을 결합한 차량 독립
`OperationalSituationPattern`입니다. 특정 차종, 특정 사고 occurrence 또는
플랜트 모델 revision을 ID에 포함하지 않습니다.

최소 facet은 다음과 같습니다.

- Ego 활동 또는 상태
- 도로·시설과 노면
- 외부 환경
- 참여자, 역할, 상대 위치·운동
- 차량 내부 조건과 기능 상태
- 기준 Scene 또는 적용 시간
- 가정, 제약과 완전성
- 사용한 OS-L1 revision과 provenance

권장 관계는 `hasEgoActivity`, `hasRoadCondition`,
`hasEnvironmentalCondition`, `hasParticipantRole`,
`hasParticipantBehavior`, `hasRelativeRelation`,
`hasVehicleCondition`, `hasFunctionState`, `usesFactor`입니다.

OS-L2의 결정적 fingerprint는 정렬된 `factor ID + revision + semantic role +
constraint`로 만듭니다. 같은 fingerprint는 새 패턴을 만들지 않고 기존 후보를
재사용합니다. `SituationFrame-v1`과는 암묵적으로 병합하지 않으며, 참여자·환경·
시간·적용조건을 포함하는 새 frame version으로 관리합니다.

## 6. OS-L3: 시간적 운용 시나리오

OS-L3는 하나 이상의 OS-L2 Scene을 시간 순서로 연결한
`OperationalScenarioPattern`입니다.

```text
InitialScene
→ TriggerEvent
→ ChangedScene
→ EgoDemand / EgoAction
→ ObservedResponse
→ OutcomeScene
```

최소 관계는 `hasInitialScene`, `hasTrigger`, `occursBefore/After`,
`hasDemand`, `hasObservedResponse`, `transitionsTo`, `hasOutcome`입니다.

시나리오 패턴과 특정 시험·시뮬레이션 실행은 분리합니다. 실행 결과는 별도
`ScenarioExecution`으로 만들고 사용한 시나리오 revision, 플랜트 모델 revision,
입력값, 실행환경과 결과를 고정합니다. `PossibleWorld`는 모든 시나리오의 기본
타입으로 사용하지 않고, 대안 미래나 과거를 명시적으로 비교할 때만 사용합니다.

OS-L3 fingerprint는 Scene/Event/Transition의 순서가 있는 graph signature로
만듭니다. 동일 요소라도 시간 순서가 다르면 다른 시나리오입니다.

## 7. 승인 기록과 도메인 인스턴스

검토·승인 기록과 도메인 인스턴스를 하나의 노드로 만들지 않습니다.

이 절은 목표 domain-graph 모델입니다. 현재 로컬 앱은 OS-L1 통제어휘,
OS-L2/OS-L3 패턴, 검토 결정과 가능성 평가를 JSON 작업공간에 보존하지만,
`egoDeceleration` 같은 별도 활동·참여자·조건 노드나 그 노드의 OWL `rdf:type`을
아직 materialize하지 않습니다. 따라서 `REQ-OPS-005`는 승인된 요구사항이며
구현 완료로 간주하지 않습니다.

```text
ReviewDecision
→ approves ApprovedOperationalSituationRevision
→ describesDomainGraph OperationalSituationPattern / OperationalScenarioPattern

OperationalScenarioPattern
→ containsActivity egoDeceleration

egoDeceleration
→ rdf:type OpenXOntology:Decelerate
```

`ApprovedOperationalSituationRevision` 자체를 `Decelerate`, `Vehicle`, `Road` 등으로
타입화하지 않습니다. OpenXOntology `rdf:type`은 실제 활동·참여자·조건 노드에만
부여합니다. 승인 revision은 승인 대상 graph, reviewer, 결정 시각, 근거,
이전 revision과의 관계를 기술합니다.

## 8. 결합 가능성 평가

`CombinationAssessment`는 단일 OWL 추론 결과가 아니라 다음 Gate의 결과를
집약합니다.

1. 구조 완전성: 필수 facet, cardinality, 참조 revision과 관계 끝점
2. 의미 일관성: 동일 Scene의 상호배타 상태, 역할, 요구/반응 구분
3. 시간 일관성: 전후 Scene, 순환 없는 시간 관계, 도달 가능한 전이
4. 물리 가능성: 속도·거리·경사·곡률·마찰·하중·제어 요구와 모델 제약
5. 운영영역 적용성: 정의된 domain과 조건 범위
6. 모델 적용성: 필요한 현상·상태·입출력·파라미터의 표현 여부
7. 공학 검토: 가정과 판정 근거에 대한 사람의 승인

최종 판정 상태는 다음과 같습니다.

| 상태 | 의미 |
|---|---|
| `Feasible` | 필수 Gate를 통과함 |
| `ConditionallyFeasible` | 명시된 값 범위·가정 아래에서 가능함 |
| `Infeasible` | 의미·시간·물리 모순의 명시적 근거가 있음 |
| `Undetermined` | 판단에 필요한 값이나 관계가 부족함 |
| `OutOfPlantModelScope` | 상황은 유효할 수 있으나 선택한 모델의 책임 범위 밖임 |

SHACL은 구조와 필수 provenance를, OWL reasoner와 조합 규칙은 의미 모순을,
시간 규칙은 전이 구조를, 계산·시뮬레이션은 물리 제약을 검증합니다. 값이 없으면
`Infeasible`로 단정하지 않고 `Undetermined`로 유지합니다.

가능성 판정은 위험도·발생 빈도·ASIL·책임·근본원인 판정이 아닙니다. 자동
위험평가 제외 원칙을 유지합니다.

## 9. 플랜트 모델 확장 사례

다음 조건을 만족할 때 `PlantModelExtensionCase`를 생성합니다.

```text
승인된 OS-L2 또는 OS-L3 revision
+ Feasible 또는 ConditionallyFeasible
+ 고정된 PlantModelRevision
+ 식별된 PhysicalPhenomenon과 PlantModelRequirement
+ ModelCoverageAssessment = Partial 또는 NotCovered
→ PlantModelExtensionCase
```

`Undetermined`는 추가 정보나 모델 평가가 필요한 `ModelAssessmentCase`로
유지합니다. `Infeasible`는 확장 사례로 승격하지 않습니다.
`OutOfPlantModelScope`는 해당 모델의 Gap으로 만들지 않고 책임 모델 또는 시스템
경계를 재검토합니다.

확장 사례의 최소 필드는 다음과 같습니다.

- 승인 OS-L2/OS-L3와 모든 OS-L1 revision
- `CombinationAssessment`, 근거와 가정
- 대상 `PlantModelAsset`, `PlantModelRevision`, `PlantModelTargetProfile`
- 필요한 `PhysicalPhenomenon`
- 입력·출력·상태·파라미터·전이
- 관련 `PlantModelElement`, 현재/목표 P-Level
- `Covered`, `Partial`, `NotCovered`, `NotAssessable` 커버리지
- 하나 이상의 `ModelGap`
- `ModelChangeRequest`
- `AcceptanceCriterion`, `ValidationSpecification`과 검토 결정

확장 사례 identity는 `approved scenario revision + target model revision + case
revision`입니다. 하나의 사례에 여러 Gap을 연결할 수 있지만 모델 소유자나 목표
revision이 다르면 사례를 분리합니다. 실제 모델 변경은 별도 승인·도구 연결·검증
절차를 거칩니다.

## 10. 최초 구동·제동 골든셋

전체 OS-L1 분류 구조는 후보로 등록하되 구동·제동 관련 항목부터 상세 매핑합니다.

- OS-L2 정상·경계 상황 패턴 5개
- OS-L3 조합 가능 후보 1개
- OS-L3 의도적 의미·시간 모순 1개
- OS-L3 정보 부족 1개

첫 대표 시나리오는 `OPERATIONAL.md`의 고속도로 선행차 급제동 예시입니다.

```text
InitialScene
- Ego가 야간의 젖은 고속도로 내리막 곡선에서 선행차를 추종
- 선행차와 후행차 존재
- ACC 활성은 기능 상태 또는 제어 경계조건

TriggerEvent
- 선행차의 실제 Decelerate 시작

Transition
- 상대 거리 감소
- Ego에 BrakeDemand 발생
- Ego의 실제 Decelerate 반응을 별도 관찰

Outcome
- 안전거리 유지 / 거리 부족 / 정보 부족을 값과 근거에 따라 구분
```

속도·경사·곡률·마찰계수·하중·초기거리·제동 요구가 없으면 판정은
`Undetermined`입니다. 명시적 범위와 가정이 추가돼 검증되면
`ConditionallyFeasible` 또는 `Feasible`이 될 수 있습니다. ACC 판단 로직이
플랜트 모델 범위 밖이면 제동 요구를 제공하는 경계조건으로 둡니다.

## 11. 구현 순서와 승인 Gate

1. 인터넷 탐색 실행을 `Paused`로 전환하고 기존 이력을 보존합니다.
2. `OPERATIONAL.md` 최초 revision과 checksum을 고정합니다.
3. OS-L1 통제어휘와 OpenXOntology 매핑 상태 후보를 생성합니다.
4. 사용자가 OS-L1 정의와 매핑을 승인합니다.
5. OS-L2 frame과 결정적 fingerprint를 생성합니다.
6. OS-L3 Scene/Event/Transition graph와 fingerprint를 생성합니다.
7. 골든셋으로 구조·의미·시간·결측 검증을 수행합니다.
8. 실제 모델이 없으면 안정적 요소 ID를 가진 종방향 mock model revision을
   사용합니다.
9. 가능성·커버리지 검토 후 첫 `PlantModelExtensionCase`를 생성합니다.
10. AcceptanceCriterion과 ValidationSpecification까지 양방향 추적성을
    확인합니다.

승인된 revision은 수정하지 않고 새 revision과 `supersedes` 관계를 만듭니다.
상류 design-source 또는 OS-L1 revision 변경 시 영향을 받는 OS-L2, OS-L3,
평가, 확장 사례와 검증 결과를 `NeedsRevalidation`로 표시합니다.

## 12. 앱에 필요한 화면과 상태

앱은 최소한 다음을 구분해 보여야 합니다.

- `OPERATIONAL.md` design-source revision과 가져오기 상태
- OS-L1 분류·역할·OpenXOntology 매핑 상태 및 승인
- OS-L2 facet 조합과 중복 fingerprint
- OS-L3 시간선과 Scene/Event/Transition 관계
- Gate별 결과, 가정과 최종 가능성 판정
- 승인 기록과 실제 도메인 인스턴스 graph(후속 구현; 현재는 패턴·검토 revision
  graph까지만 제공)
- 대상 PlantModelRevision, 커버리지, Gap과 확장 사례
- 상류 revision 변경에 따른 영향과 재검토 필요 상태
- 인터넷 탐색 `Paused` 상태와 보존된 기존 기록

원본 온톨로지, 후보, 승인 revision, 실제 도메인 인스턴스, 플랜트 모델 초안을
시각적으로 구분하고 모든 graph에서 선택·확대·축소·이동을 지원하는 것이 목표입니다.
현재 앱은 실제 도메인 인스턴스를 제외한 패턴·revision·모델 초안 범위를
가시화하며, domain graph materialization은 별도 구현·검증 뒤 추가합니다.
