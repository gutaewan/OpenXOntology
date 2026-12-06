# MVP 논리 아키텍처

## 제품 정의

제품은 자동 판단기가 아니라 **차량 운용상황 인스턴스 구성·검토 및 플랜트
모델 구성·바인딩 워크벤치**입니다.

```text
OPERATIONAL.md 및 추가 CatalogDesignSource revision 고정
→ 알려진 분류 개념의 온톨로지 인스턴스화
→ ontology relation assertion + versioned inference rule
→ 관계 추론 상황
→ 시간 시나리오의 Scene/Event/Transition
→ 구조·의미·시간·물리·모델 적용성 Gate
→ 사람 검토·승인

독립 PlantModelAsset/TargetProfile/Element 구성
→ 승인 인스턴스–PlantModelElement 명시적 binding
```

## 주요 모듈

| 모듈 | 책임 |
|---|---|
| Design Source Registry | `OPERATIONAL.md`와 추가 설계 기준의 stable ID·revision·checksum·locator/sourceRef, bundle 반입과 파생 인스턴스 계보 |
| Source Registry | 자료원·계약·권리·snapshot·보존 정책 |
| Autonomous Evidence Discovery | 현재 `Paused`; 재활성화 시 독립 `EvidenceDiscoveryScope`에서 registry gate를 통과한 자료원의 질의 계획·실행 |
| Ingestion | 허용된 자료만 공통 SourceRecord로 변환 |
| Claim & Incident | 본문 이용권과 근거가 있을 때만 원문 위치를 가진 주장과 동일 사건 묶음 관리 |
| Candidate Instance Generation | SourceRecord에서 `SituationCandidate`/`DefectMechanismCandidate`를 결정적 ID로 자동 생성하고 exact fingerprint 중복을 제거 |
| Ontology Mapping | 기존 엔티티 재사용·신설·제안 클래스·관계 후보와 배치 이유 제안 |
| Situation Review | 후보의 승인·수정·보류·병합·분리와 append-only 폐기·재검토 |
| Operational Situation Workspace | 내장 baseline과 추가 classification bundle의 상세 profile 분류 개념, ontology relation·rule, 자연어 관계 추론 상황, 시간 시나리오 revision을 검토 |
| Relation Inference | 연결된 상황 graph를 결정적으로 생성. local v1은 명시 assertion의 predicate·끝점 차원·역할·cardinality를 closed-world로 검사하고, hierarchy/property path와 `requires/excludes` closure는 후속 profile로 확장 |
| Combination Assessment | 구조·의미·시간·물리·모델 적용성 Gate와 가정·판정 근거 관리 |
| Ontology & Model Workbench | 전체 폭 그래프에서 온톨로지 구조·원본 인스턴스·플랜트 모델 초안과 의미 바인딩을 탐색하고, 더블클릭한 노드의 직접 연결 관계에 집중하며 선택 인스턴스의 UML stereotype·속성을 오른쪽 패널에서 검토 |
| Impact Explorer | 논리·증거·규칙·모델·검증·출력 영향 표시 |
| Plant Model Registry | 모델 asset·revision·독립 `PlantModelTargetProfile`·요소·파라미터·유효영역 관리 |
| Validation | 상황에서 파생된 시험 명세와 revision 고정 결과 관리 |

## 그래프 경계

- Base graph: ASAM OpenXOntology, 읽기 전용
- Application vocabulary graph: `ontology/OpenXApplicationOntology.ttl` v0.2의
  versioned class/property 정의. seed JSON의 `app:*` 문자열은 이 graph를 참조하며
  대체하지 않음
- Design graph: 내장·추가 `CatalogDesignSource`, 상세 `ConceptDetailProfile`과
  파라미터 슬롯이 연결된 `OperationalClassificationConcept`, source revision 계보
- Relation graph: revision이 고정된 reified ontology relation assertion, inference rule, 검토 상태와 derivation trace
- Source graph: 자료 메타데이터, snapshot, 이용권
- Claim graph: 자료가 주장한 내용과 상충 관계
- Incident graph: 동일 사건으로 제안된 Claim 묶음
- Candidate graph: 자동 생성된 후보 인스턴스와 승인 전 제안 assertion
- Review graph: 사람의 결정과 변경 이력
- Approved graph: 불변 revision의 승인 상황
- Scenario graph: 관계 추론 상황과 시간 시나리오 Event/Transition 인스턴스(목표
  경계; 실제 occurrence materialization은 후속 범위)
- Statistics graph: TAAS·CRSS·CARE 등의 통계 맥락
- Model graph: 모델 자산·대상 profile·요소·P-Level·관계와 승인 인스턴스 바인딩
- Legacy archive: 활성 워크플로우에서 제외된 과거 `PlantModelExtensionCase`와
  관련 결정의 읽기 전용 감사 데이터
- Audit graph: 규칙·모델·사용자·출력 이력

자동화 모듈은 Approved graph나 모델 release를 직접 변경할 수 없습니다.

현재 인터넷·공개자료 자동 탐색 실행 모드는 `Paused`입니다. 화면 진입으로
네트워크 요청을 시작하지 않으며 기존 DiscoveryRun·SourceRecord·후보·승인
revision은 보존합니다. 재활성화 가능한 구현 adapter는 GDELT DOC 2.0 `ArtList`
메타데이터 하나이고, NHTSA `byVehicle`은 Planned, GDELT Context·계약 뉴스·일반
웹 검색은 권리·backend 확정 전까지 Blocked입니다. 아래 흐름은 삭제하지 않은
legacy capability와 기존 데이터의 의미를 설명합니다.

## 보존된 공개자료 자동 탐색·후보 생성 흐름 (`Paused`)

`REQ-SRC-003`~`REQ-SRC-004`, `REQ-EVD-004`~`REQ-EVD-008`, `REQ-SIT-003`~`REQ-SIT-004`,
`REQ-REV-002`의 보존된 구현은 재활성화 시 플랜트 모델과 독립된
`EvidenceDiscoveryScope`에서 eligible registry entries를 자동 실행하고 출처가 고정된 후보 온톨로지
인스턴스를 생성합니다. 사용자는 자료원·검색어·결과 수를 직접 고르지 않습니다.
scope의 관할은 GDELT `sourcecountry`에 적용되는 매체·출처 국가 필터입니다.
이는 발행처 범위의 근사치이며 기사 제목만으로 사건 발생지역이나 사건 관할을
확정하지 않습니다.

```text
EvidenceDiscoveryScope: 관할 + 언어 + 최근 조회일수 + 온톨로지 초점
                        + PublicSourceRegistry-v2
→ 추천 화면 첫 진입 또는 명시적 재탐색
→ enabled + rights/technical gate 통과 registry entries 전체 선택
→ 온톨로지 용어로 GDELT DOC 2.0 query 자동 생성
→ 최근 1~90일·최대 250건의 ArtList 메타데이터 조회
→ title·URL·domain·language·sourcecountry·seendate만 SourceRecord로 정규화
→ 기사 원문·본문 요약·이미지·social image 제외
→ query·sourceKey·canonical article URL 중복 제거와 제목 정책 용어 관련성 판정
→ 관련 NewsArticleMetadata(E0/O1 discovery) → SituationCandidate(O2 candidate) 자동 생성
→ candidate key·exact semantic fingerprint 중복 제거/근거 집약
→ OpenXOntology proposedType과 추천 이유 표시
→ 사용자가 클래스 확인·수정 후 명시적 승인
→ ApprovedOperationalSituation/ApprovedOntologyInstance 불변 승인 revision 생성
→ 후속 domain-graph materialization에서 revision이 기술하는 실제 domain
  instance에만 선택 OpenXOntology rdf:type 생성
→ 승인 인스턴스와 PlantModelElement의 명시적 binding
```

UI의 보존된 `AI` 자동 탐색 capability는 생성형 모델이나 웹 전체 검색이 아닙니다.
`DeterministicOntologyAwarePlanner`가 `OntologyInstanceDiscovery-v3` 정책으로
Source Registry, 독립 검색 범위와 구동·제동 용어를 조합하는 로컬 결정정책입니다.
탐색 실행 ID, 상태·시각, planner 종류·version, scope snapshot·서명,
계획·포함·제외·실패 자료원과 사유, query URI, raw·정규화·정규화 제외·응답
중복·정책 관련·정책 제외·신규·라이브러리 중복·승인제외
건수, candidate key와 semantic fingerprint를 `DiscoveryRun`과 연결된 계보에
보존합니다. 생성형 query
planner 또는 추가 자료원은 API 키와 권리 검사를 브라우저 밖 보안 backend에서
수행하고 gate를 통과한 계획만 동일 adapter 계약에 전달하는 후속 확장입니다.

`Paused` 중에는 추천 탭 진입이나 scope 변경으로 탐색을 실행하지 않습니다.
재활성화된 추천 탭은 유효한 scope 서명마다 첫 진입 시 한 번 자동 실행합니다. 같은
`EvidenceDiscoveryScope`는 명시적 `AI 다시 탐색` 전까지 반복하지 않습니다.
scope가 바뀌면 진행 중 요청만 `AbortController`와 실행 sequence로 중단하고,
이미 생성한 SourceRecord와 후보 인스턴스 라이브러리는 독립적으로 보존합니다.
새 범위의 중복 없는 근거와 후보를 누적하며, 한 자료원이 실패하면 성공한
자료의 SourceRecord와 후보를 유지하고 포함·제외·실패 사유를 표시합니다.
모든 자료원이 실패한 실행도 `Failed` manifest로 남기며, 성공·부분 성공·실패
manifest는 후보·승인 이력과 함께 JSON으로 교환합니다.

검색 결과 중 제목에 구동·제동 정책 용어가 일치한 관련 레코드는 자동으로 Candidate
graph의 Application Ontology 인스턴스가 됩니다. 비관련 원시 레코드는
SourceRecord나 후보로 저장하지 않고 `DiscoveryRun.counts`의
`normalizationExcludedRecords`, `responseDuplicateRecords`,
`policyExcludedRecords`로 구분해 감사합니다. 관련 E0 기사 메타데이터
SourceRecord는 O1 discovery이고, 여기서 생성된 `SituationCandidate`는 O2
candidate입니다. 선택한 OpenXOntology 클래스와의 관계는 승인 전
`proposedType`입니다.
자동 생성은 자료의 사실성·원인·결함을 확정하지 않으며 승인된 `rdf:type`,
`ApprovedOperationalSituation` 또는 `ApprovedOntologyInstance`를 만들지 않습니다.

현재 안정적 source key는 GDELT registry ID와 canonical article URL의 결정적
hash로 만듭니다. MVP candidate key는
`SituationFrame-v1`의 후보 종류·제안 클래스·상황·요구·반응·구성품 계열로 만든
결정적 semantic fingerprint입니다. 이 구조화 값이 모두 같은 패턴만 기존 후보에
근거를 집약하고 각 canonical URL과 SourceRecord는 별도로 보존합니다. 안전하게
구조화하지 못한 frame은 source key를 포함한 source-bound
후보로 유지합니다. 이 fingerprint는 차량 독립 `OperationalSituationPattern`
동일성이지 개별 사고 occurrence 동일성이 아닙니다. 기사 제목에 차종명이 있어도
SourceRecord 문자열의 일부일 뿐 후보의 고유 차량 속성이나 플랜트 모델 대상이
되지 않습니다. 따라서 제목 유사도만으로 서로 다른 기사·사건을 합치지 않습니다.

승인할 때마다 고유한 `approvalDecisionId`로 불변 승인 revision과 `Approved`
`ReviewDecision`을 연결합니다. 취소는 기존 기록을 삭제하지 않고 `Revoked`
결정을 추가하며 재승인은 그 결정을 잇는 새 revision을 만듭니다. 결정 이력,
후보·승인 revision과 `DiscoveryRun` manifest는 브라우저 로컬 저장소 및 JSON으로
교환하고 가져오기는 실행–SourceRecord–후보 계보, 결정 사슬·fingerprint·후보–
승인 연결을 먼저 검증한 뒤 일괄 병합합니다. 두 로컬
저장 key 중 하나가 실패하면 기존값 복원을 시도하는 best-effort rollback이며
브라우저 저장소 수준의 트랜잭션은 아닙니다.
현재 로컬 저장 구현은 단일 탭 편집 경계이며 다중 탭 동시 쓰기 조정이나 CAS를
제공하지 않습니다.

운용상황 작업공간 local v1은 각 stable ID의 현재 revision 한 건만 편집·보관하는
구조입니다. 모든 상·하류 참조에는 revision을 고정하지만, 같은 stable ID의 여러
revision을 동시에 보관·전환하거나 `supersedes` 사슬을 작성하는 UI는 아직
제공하지 않습니다. 다중 revision 수명주기와 영향·diff/`NeedsRevalidation` 처리는
후속 범위이며, 현재 승인된 내용은 fingerprint로 변조를 탐지하고 하류 승인 항목이
있는 상류 revision의 재검토 재개를 차단합니다.

운용상황 작업 항목의 폐기는 삭제가 아니라 `Discarded` append-only
`ReviewDecision`입니다. 폐기된 revision과 fingerprint는 감사 graph와 JSON에
남고 활성 승인·평가 입력에서만 제외됩니다. 다시 사용하려면 새
`Reopened` 결정을 추가하며, 승인된 하류 항목이 있는 상류 revision은 하류 승인을
먼저 재검토해야 합니다. 공개자료 승인 취소의 `Revoked`와 운용상황 후보 폐기의
`Discarded`는 서로 다른 수명주기입니다. 잘못된 최초 `Reopened`, 동일 결정 반복,
`Discarded → Approved` 직접 전이는 가져오기와 저장 시 거부하며, 브라우저 저장이
실패하면 메모리 변경도 적용하지 않는 원자적 commit으로 감사 상태를 보존합니다.
가져온 이력은 결정 시각 순서로 재생해 각 `Approved` 시점에 필요한 상류 분류
개념·추론 상황과 시간 시나리오가 이미 승인되었는지도 검증합니다. 구버전의
extension case와 관련 결정은 이 활성 재생 graph에서 제외하고 읽기 전용 legacy
archive에 보존합니다.

클래스 추천은 의미 매핑 보조이며 위험도 평가가 아닙니다. E0 기사 제목만으로
실제 차량 행동·원인·사건을 확정하지 않고 `VehicleActivity`를 보수적으로
우선합니다. 자동 용어 일치 수와 기사 seendate는 검토 순서일 뿐 위험도·발생
빈도·ASIL 점수가 아닙니다.

## 운용상황 워크스페이스

현재 주 작업 화면은 `Operational Situation Workspace`입니다. 인터넷 결과를
검색하거나 사용자가 상황 facet을 직접 조립하는 대신 고정된 `OPERATIONAL.md`
baseline과 검증된 추가 `CatalogDesignSource`에서 다음 계층을 검토합니다.

| 영역 | 책임 |
|---|---|
| Design source | 내장·추가 source의 stable ID·revision·checksum·locator/sourceRef와 가져오기 상태 표시 |
| 분류 bundle 병합 | 별도 source와 분류 개념·선택적 relation assertion 검증, 내용·의미·관계 중복 skip, stable ID·source·instance IRI 충돌 전체 거부, Candidate 반입 |
| 분류 개념 인스턴스 | code·역할·정의, 개념 종류·시간 성격·적용 대상·관찰값·포함/제외 기준·파라미터 슬롯, `ClassificationOnly` 상태, `Exact/Close/ExtensionNeeded/Rejected` 매핑과 사람 승인·폐기 |
| 온톨로지 관계 | reified subject prototype/predicate IRI/object prototype revision, predicate별 허용 차원·역할·cardinality, 근거와 승인 |
| 관계 추론 상황 | relation assertion 기반 자연어 요약과 별도 상세 dialog의 rule version, node·edge trace, 누락·제외 사유와 graph fingerprint |
| 시간 시나리오 | InitialScene·TriggerEvent·Demand/Action·ObservedResponse·Outcome의 순서 graph |
| 가능성 평가 | Gate별 상태·가정·근거와 `Feasible/ConditionallyFeasible/Infeasible/Undetermined/OutOfPlantModelScope` 판정 |
| Legacy archive | 활성 기능에서 제외된 과거 `PlantModelExtensionCase`와 관련 결정을 읽기 전용으로 보존 |

분류 개념은 `rdf:type app:OperationalClassificationConcept`와
`occurrenceStatus=ClassificationOnly`를 가진, 실제 사건 occurrence가 아닌 분류
prototype 인스턴스입니다.
각 prototype은 Application Ontology v0.2의 `ConceptDetailProfile`을 하나 가지며,
개념 종류·분류·시간 성격·범위, 적용 대상, 관찰값, 포함/제외 기준과 하나 이상의
`ConceptParameterSlot`을 표현합니다. 슬롯의 실제 값이 없으면
`RequiredAtMaterialization`로 두고 임의 값을 추정하지 않습니다. 이 상세 구조는
승인 fingerprint와 import 검증에 포함됩니다.
승인 revision은 reviewer와 결정 이력을 가진 별도 감사 기록입니다. 특정 실행의
실제 활동·참여자·조건 노드는 `DomainOccurrence`로 별도 생성하고 prototype과
`instantiatesPrototype`으로 연결합니다.

추가 분류 개념은 전체 작업공간 복원 파일이 아닌
`operational-classification-bundle` 1.0.0으로 병합합니다. bundle은 하나의
`CatalogDesignSource`와 그 source를 참조하는 분류 개념, 선택적 relation assertion만
가집니다. 외부 파일의 승인 상태와 `ReviewDecision`은 반입하지 않고 모든 새 개념을
`Candidate`로 정규화합니다. 기존 작업공간과 같은 ID·revision·내용, 같은 의미
fingerprint의 다른 ID 또는 같은 relation fingerprint는 중복으로 건너뜁니다. 한
입력 bundle 안의 stable ID·의미 fingerprint·relation ID/fingerprint 중복은 입력
오류로 전체 거부합니다. 동일 stable ID의 다른 내용, 같은 CatalogDesignSource ID의
다른 revision·내용 또는 instance IRI 충돌도 기존 작업공간을 바꾸지 않고 전체
병합을 거부합니다. relation assertion이 없는 개념은 검토·승인할 수 있지만 추론
입력 edge가 없으므로 관계 추론 상황을 생성하지 않습니다.

관계 추론 엔진은 revision이 고정되고 schema/참조 검증을 통과한 eligible baseline
분류 인스턴스·reified relation assertion·rule snapshot을 입력으로 사용해 후보를
생성합니다. prototype 사이에 intended OpenXOntology
predicate triple을 직접 만들지 않으며, 해당 triple은 실제 occurrence
materialization 단계에서만 생성합니다. local v1은 하나의 versioned
`OutgoingRelationStarMatch` 규칙과 closed-world profile로 anchor의 모든 outgoing
assertion을 읽고, predicate 허용 목록, root/object dimension, subject/object role,
역할 유일성과 min/max cardinality를 검사합니다. 정확히 하나의 profile과 일치한
연결 star graph만 후보로 만들며 관계 없는 개체의 Cartesian product, 무작위 조합,
사용자 직접 상황 생성은 허용하지 않습니다. class/property hierarchy·property
path와 `requires/excludes` closure는 후속 inference profile 범위입니다. 결과
fingerprint는 Base/Application Ontology version·checksum, rule·engine·closed-world
profile version, node revision, predicate IRI와 제약을 포함합니다. 후보 생성은
입력을 자동 승인하지 않습니다. local v1의 사람 승인 gate는 참조 분류 개념,
추론 결과, 시간 시나리오와 평가 revision에 적용되고, relation assertion·rule·
profile은 checksum이 고정된 baseline 구성으로 검증됩니다. assertion·rule별 별도
`ReviewDecision` UI는 후속 범위이며, 최종 승인 graph에서는 `REQ-OPS-007`의 전체
승인 의존성을 충족해야 합니다.

관계 추론 상황 목록은 anchor의 semantic role과 현재 relation assertion만으로
결정적으로 만든 한국어 요약을 우선 표시합니다. 이 요약은 인과·위험·가능성 또는
실제 occurrence를 추가로 주장하지 않습니다. ID/revision, factor role, assertion,
rule·constraint·engine/profile, ontology checksum, fingerprint와 입력 검토 snapshot은
`자세히 보기` modal dialog에서 확인합니다.

시간 시나리오 후보는 revision이 고정된 관계 추론 상황 후보를 초기 장면으로
사용합니다. 활성 승인·평가에는 참조 상황과 상류 입력의 승인 의존성을
모두 요구합니다. 기존 시간 단계와
graph signature 동작은 유지하지만 UI와 신규 ID에서 `OS-L3` 명칭을 사용하지
않습니다. 신규 ID는 `TS-*`이며 legacy `OS-L3-*`는 import alias로만 보존합니다.
legacy 시나리오는 참조 상황의 relation trace가 재구성되어 활성 `RIS-*`로 승격된
경우에만 활성 `TS-*`로 변환합니다. 실패한 시나리오는
`LegacyNeedsInference`로 격리하고 승인·평가에 사용하지 않습니다.

온톨로지 구조 SVG는 탭의 전체 가용 폭을 사용합니다. 인스턴스 관계 SVG는
선택 전 가용 폭을 사용하고 노드를 선택하면 오른쪽 속성 패널을 열어 UML
stereotype, 계보·revision과 검토 상태를 표시합니다. compact 노드 면의 승인
상태는 색으로 축약하지만 동일 상태 문자열은 속성 패널과 노드 `aria-label`에
남깁니다. 노드를 더블클릭하면 해당 노드와 직접 연결된 이웃 및
선택 노드에 직접 연결된 간선만 남기며, `뒤로가기`는 직전 집중 범위와 선택을
복원합니다. 이 동작은 노드 drag, Auto Layout, pan과 확대·축소의 계약을 바꾸지
않습니다.

## 현재 플랜트 모델 구성 UI

`REQ-MDL-003`의 현재 구현은 실제 모델 편집기가 아니라 검토 가능한
`Draft` 구성기입니다. 하나의 화면 흐름에서 다음을 관리합니다.

| 영역 | 현재 필드·동작 |
|---|---|
| 모델 자산 | 자산 ID, 이름, revision, 대상 도구·저장소, 설명, 독립 `PlantModelTargetProfile`, 고정 상태 `Draft` |
| 모델 요소 | 안정적 요소 ID, 이름, OpenXOntology 클래스, 역할·종류, 요소별 P0–P6, 모델 경로, 인터페이스, 검토 메모 |
| 요소 관계 | 출발·도착 요소, 초안 관계 종류, 도입 이유·영향 메모 |
| 승인 인스턴스 바인딩 | 승인 상황·메커니즘 인스턴스와 모델 요소의 명시적 연결, 연결 근거 |
| 무결성 | 필수 자산 참조, 중복 요소 ID, 현재 온톨로지에 없는 클래스, P-Level 범위, 없는 관계 끝점, 자기·중복 관계 검사 |
| 교환 | 브라우저 로컬 임시 저장, 검증된 JSON 내보내기, JSON 초안 가져오기 |

`PlantModelTargetProfile`의 차량 연식·제조사·모델과 향후 파워트레인·제동 구성은
모델 revision의 적용 대상을 설명합니다. 이 값은 `EvidenceDiscoveryScope`와
독립적이며 검색 질의·후보 생성·중복 판정에 영향을 주지 않습니다. 검색 필터를
모델 대상으로 복사하거나 반대로 모델 대상을 검색에 사용하는 동작도 사용자의
명시적 별도 결정 없이는 수행하지 않습니다.

현재 관계 종류(`contains`, `feeds`, `dependsOn`, `coupledWith`,
`representsPhenomenon`, `exposesInterface`)는 앱 초안 vocabulary입니다. 이를 ASAM
OpenXOntology의 공식 object property 또는 승인된 Application Ontology 관계로
간주하지 않습니다. 관계 승격은 별도 매핑·검토가 필요합니다.

구성된 모델 요소는 인스턴스 관계 화면에서 `PlantModelAsset` 초안, 요소
인스턴스, OpenXOntology 클래스 바인딩 및 요소 관계로 즉시 확인할 수 있습니다.
원본 TTL 인스턴스와 초안 인스턴스는 병합하거나 혼동하지 않습니다.

활성 `PlantModelExtensionCase` 생성 폼·목록·검토 동작·그래프 투영은 제공하지
않습니다. 운용상황 작업공간 2.1.0은 활성 `extensionCases` collection을 갖지
않습니다. 구버전 운용상황 작업공간에 있던 extension case와 관련 결정은 import
migration에서 각각 읽기 전용 `retiredArtifacts.plantModelExtensionCases`와
`retiredArtifacts.reviewDecisions`로 옮기며, 이를 현재 플랜트 모델 구성이나 승인
상태로 되살리지 않습니다.

## 현재 수직 슬라이스

```text
고정된 OPERATIONAL.md 또는 추가 CatalogDesignSource
→ 구동·제동 분류 개념 인스턴스와 OpenXOntology 매핑
→ checksum 고정 ontology relation assertion + inference rule/profile
→ 관계 추론 상황과 derivation trace
→ 고속도로 선행차 급제동 시간 시나리오
→ 구조·의미·시간·물리·모델 적용성 평가
→ 사람 승인과 불변 revision

독립 PlantModelAsset/TargetProfile/Element 구성
→ 승인 인스턴스–PlantModelElement 명시적 binding
```

속도·경사·곡률·마찰계수·하중·초기거리·제동 요구 등 필수 값이 없으면
`Undetermined`로 유지하고 값을 추정하지 않습니다. 실제 모델이 준비되기 전에는
안정적인 요소 ID를 가진 종방향 mock model revision을 사용할 수 있습니다.
가능성 평가만으로 위험도·ASIL을 만들거나 모델 파일·파라미터·release를 자동
변경하지 않습니다. 현재 수직 슬라이스는 승인·평가된 운용상황에서 끝나며,
플랜트 모델 구성·바인딩은 이를 자동 확장 사례로 승격하지 않는 독립 기능입니다.

## 역할

- 자료 관리자: 권리·자료원·snapshot
- 자료 분석가: Claim·사건 군집
- 온톨로지 검토자: 클래스·관계·수준
- 운용상황 검토자: 분류 개념 역할, ontology relation/rule, 추론 trace와 시간 전개
- 차량동역학 검토자: 구동·제동 입력과 반응
- 모델 소유자: 모델 자산·대상 profile·요소·바인딩·release
- 감사자: 전체 계보와 변경 이력

신규 클래스, 인과 주장 또는 여러 승인 상황에 영향을 주는 변경에는 독립적인
두 번째 검토를 권장합니다.
