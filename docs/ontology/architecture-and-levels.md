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

원본을 import하고 다음 영역을 확장합니다.

- 탐색·출처·권리: `EvidenceDiscoveryScope`, `DiscoveryRun`,
  `SourceRegistryEntry`, `SourceArtifact`, `SourceRecord`, `NewsArticleMetadata`, `SourceFragment`,
  `UsageRights`
- 증거: `Claim`, `ReportedClaim`, `OfficialEvidence`, `StatisticalObservation`
- 사례·상황: `IncidentCase`, `SituationCandidate`, `DefectMechanismCandidate`,
  `ApprovedOperationalSituation`, `ApprovedOntologyInstance`
- 운용상황 확장: `CatalogDesignSource`, `OperationalFactorConcept`,
  `OperationalSituationPattern`, `OperationalScenarioPattern`, `SceneSnapshot`,
  `ScenarioStep`, `CombinationAssessment`
- 제어·반응: `BrakeDemand`, `PropulsionDemand`, `BrakingResponse`,
  `PropulsionResponse`, `InsufficientResponse`
- 검토: `MappingProposal`, `ReviewDecision`, `ReviewStatus`, `ChangeSet`
- 영향: `ImpactTrace`, `AffectedCandidate`, `AffectedExport`

### Plant Model Ontology

- `PlantModelAsset`, `PlantModelRevision`, `PlantModelTargetProfile`,
  `PlantModelElement`, `ModelInterface`, `ModelParameter`, `ModelElementBinding`
- `PhysicalPhenomenon`, `PlantModelRequirement`, `ModelCoverageAssessment`
- `ModelGap`, `ModelChangeRequest`, `ModelRevision`
- `PlantModelExtensionCase`, `ModelAssessmentCase`
- `AcceptanceCriterion`, `ValidationSpecification`, `ValidationRun`,
  `ValidationResult`

```text
ApprovedOperationalSituation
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

ReviewDecision(Approved)
→ approves ApprovedOperationalSituationRevision / ApprovedOntologyInstanceRevision
→ describesDomainGraph OperationalSituationPattern / OperationalScenarioPattern

OperationalSituationPattern / OperationalScenarioPattern
→ containsDomainInstance Activity / Participant / Condition
Domain instance
→ rdf:type OpenXOntologyClass
SourceRecord
→ supportsApproved ApprovedOperationalSituation / ApprovedOntologyInstance

PlantModelRevision
→ targetsVehicleConfiguration PlantModelTargetProfile
ApprovedOperationalSituation / ApprovedOntologyInstance
→ hasModelBinding ModelElementBinding
→ bindsTo PlantModelElement
```

위 `containsDomainInstance`와 domain-instance `rdf:type`은 승인된 목표
아키텍처입니다. 현재 로컬 앱은 `OperationalFactorConcept`,
`OperationalSituationPattern`, `OperationalScenarioPattern`, step과 검토 revision을
JSON 작업공간/가시화에 표현하지만, 별도 Activity·Participant·Condition 노드와
그 OWL assertion은 생성하지 않습니다. 이 materialization이 구현·검증되기 전까지
`REQ-OPS-005`는 `Approved` 상태를 유지합니다.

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

자동화는 Candidate graph에 `SituationCandidate` 또는
`DefectMechanismCandidate` 개체를 만들 수 있습니다. 이 개체는 Application
Ontology 후보 클래스의 인스턴스이고 OpenXOntology 클래스에는 승인 전
`proposedType`으로 연결됩니다. 사람 승인 뒤 별도 불변 revision의
`ApprovedOperationalSituation` 또는 `ApprovedOntologyInstance`를 생성할 때만
선택한 OpenXOntology 클래스의 승인된 `rdf:type`을 사용합니다.

승인 revision과 실제 도메인 인스턴스는 별도 노드입니다. 승인 revision은 대상
graph, 결정, reviewer와 계보를 기술하고 `Decelerate`, `Vehicle`, `Road` 같은
OpenXOntology `rdf:type`은 실제 활동·참여자·조건 노드에만 부여합니다. 승인
기록 자체를 활동이나 물리 객체로 타입화하지 않습니다.

현재 인터넷·공개자료 자동 탐색의 실행 모드는 `Paused`입니다. 기존
DiscoveryRun·SourceRecord·후보·승인 revision은 삭제하거나 무효화하지 않으며,
1차 인스턴스 확장 입력은 revision이 고정된 `OPERATIONAL.md` 설계 자료입니다.

현재 GDELT E0 `NewsArticleMetadata` SourceRecord의 `ontologyLevel`은 O1
discovery이고, 이 메타데이터로 생성된 `SituationCandidate`는 O2 candidate입니다.
O1 discovery는 기사 제목·URL을 발견했다는 의미일 뿐 기사 본문 Claim이나 사건
사실을 승인했다는 의미가 아닙니다. 따라서 보존된 live adapter 경로는 E0 SourceRecord에서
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
- 제목·문장 유사도만으로 동일 사건·패턴으로 자동 병합하지 않는다. 참여자 역할·
  환경·시간·적용조건은 OS-L2/OS-L3 frame schema version에서 추가하며 구
  `SituationFrame-v1`과 암묵적으로 병합하지 않는다.

## OS-Level: 운용상황 구성 수준

OS-Level은 E/O/P-Level과 독립적으로 상황이 분류·조합·시간 전개 중 어디까지
구성됐는지를 나타냅니다. 상세 기준과 구현 순서는
[운용상황 인스턴스 확장 전략](instance-extension-strategy.md)을 따릅니다.

| 수준 | 의미 | 권장 엔티티 |
|---|---|---|
| `OS-L1` | 행동·도로·환경·참여자·차량 상태·사건 등의 통제어휘 | `OperationalFactorConcept` |
| `OS-L2` | 역할·제약이 있는 차량 독립 상황 조합 | `OperationalSituationPattern` |
| `OS-L3` | 초기 Scene→사건→반응→결과의 시간적 전개 | `OperationalScenarioPattern` |

OS-L1 항목은 `Exact`, `Close`, `ExtensionNeeded`, `Rejected` 중 하나의 상태로
OpenXOntology와 매핑합니다. OS-L2 identity는 정렬된 factor revision·역할·제약의
fingerprint이고, OS-L3 identity는 순서가 있는 Scene/Event/Transition graph
signature입니다. 패턴과 실제 사고 occurrence, 시나리오와 시험·시뮬레이션
`ScenarioExecution`은 각각 분리합니다.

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
