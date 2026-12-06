# MVP 논리 아키텍처

## 제품 정의

제품은 자동 판단기가 아니라 **차량 운용상황 인스턴스 구성·검토 및 플랜트
모델 구성·바인딩 워크벤치**입니다.

```text
OPERATIONAL.md 및 추가 CatalogDesignSource revision 고정
→ OpenXOntology/Application 하위 클래스의 직접 참조
→ ontology relation assertion + versioned inference rule
→ 관계 추론 상황
→ 시간 시나리오의 Scene/Event/Transition
→ 구조·의미·시간·물리·모델 적용성 Gate
→ 사람 검토·승인

독립 PlantModelAsset/TargetProfile/Element 구성
→ 승인 인스턴스–PlantModelElement 명시적 binding

YouTube Data API metadata discovery
→ 신규·중복 제외 차량 주행 후보 목록
→ 권리 확인 원본·SHA-256 gate
→ segment/observation/relation 추출
→ OpenXOntology/Application class mapping
→ 사람 검토 Candidate occurrence
```

## 주요 모듈

| 모듈 | 책임 |
|---|---|
| Design Source Registry | `OPERATIONAL.md`와 추가 설계 기준의 stable ID·revision·checksum·locator/sourceRef, bundle 반입과 파생 인스턴스 계보 |
| Source Registry | 자료원·계약·권리·snapshot·보존 정책 |
| Autonomous Evidence Discovery | 매일 08:00(Asia/Seoul)에 정적 UI 밖의 worker가 독립 `EvidenceDiscoveryScope`와 Source Registry gate를 적용하고 검토용 proposal batch artifact를 생성 |
| YouTube Metadata Discovery | localhost backend가 공식 Data API를 직접 호출해 신규 metadata를 발견하고 watermark·quota·refresh 기한과 video ID/URL exact 중복을 관리. UI는 사용자가 JSON을 반입하지 않고 같은 origin API 응답을 표시 |
| Video Extraction Control | 권리·원본·중복 gate를 통과한 immutable 작업 snapshot의 시작·협력적 정지·checkpoint·재개 요청 관리 |
| Video Processing & Duplicate Filter | 권리 확인 원본·HLS/RTSP/WebRTC 스트림을 메모리에서 디코딩하고 저빈도 탐색→scene/motion/track 변화 감지→변화 구간 고밀도 재분석을 수행. image/scene/embedding 중복 검사와 객체·track·행동·관계 observation 생성 |
| Ingestion | 허용된 자료만 공통 SourceRecord로 변환 |
| Claim & Incident | 본문 이용권과 근거가 있을 때만 원문 위치를 가진 주장과 동일 사건 묶음 관리 |
| Candidate Instance Generation | SourceRecord에서 `SituationCandidate`/`DefectMechanismCandidate`를 결정적 ID로 자동 생성하고 exact fingerprint 중복을 제거 |
| Ontology Mapping | 기존 엔티티 재사용·신설·제안 클래스·관계 후보와 배치 이유 제안 |
| Situation Review | 후보의 승인·수정·보류·병합·분리와 append-only 폐기·재검토 |
| Operational Situation Workspace | 내장 baseline과 추가 classification bundle의 상세 profile 분류 개념, ontology relation·rule, 자연어 관계 추론 상황, 시간 시나리오 revision을 검토 |
| Relation Inference | 연결된 상황 graph를 결정적으로 생성. local v1은 명시 assertion의 predicate·끝점 차원·역할·cardinality를 closed-world로 검사하고, hierarchy/property path와 `requires/excludes` closure는 후속 profile로 확장 |
| Combination Assessment | 구조·의미·시간·물리·모델 적용성 Gate와 가정·판정 근거 관리 |
| Ontology & Model Workbench | 온톨로지 구조는 클래스 계층·관계 그래프·선택 클래스 속성의 3패널에서 상속·property·OWL restriction·연결 인스턴스를 탐색하고, 인스턴스 관계 그래프에서는 원본 인스턴스·플랜트 모델 초안과 의미 바인딩을 탐색하며 더블클릭한 노드의 직접 연결 관계와 선택 속성을 검토 |
| Impact Explorer | 논리·증거·규칙·모델·검증·출력 영향 표시 |
| Plant Model Registry | 모델 asset·revision·독립 `PlantModelTargetProfile`·요소·파라미터·유효영역 관리 |
| Validation | 상황에서 파생된 시험 명세와 revision 고정 결과 관리 |

## 그래프 경계

- Base graph: ASAM OpenXOntology, 읽기 전용
- Application vocabulary graph: `ontology/OpenXApplicationOntology.ttl` v0.3의
  세부 분류 하위 클래스, 추론 상황·시간 시나리오, 규칙·계보, 출처·검토·revision
  class/property 정의
- Design graph: 내장·추가 `CatalogDesignSource`, 직접 참조하는 Base/Application
  class IRI, 검토용 상세 profile과 source revision 계보
- Relation graph: revision이 고정된 class-to-class reified ontology relation
  assertion, inference rule, 검토 상태와 derivation trace
- Source graph: 자료 메타데이터, snapshot, 이용권
- Proposal exchange graph: worker의 immutable DiscoveryRun·SourceRecord·신규성·
  정합성 검사와 checksum을 담은 `ontology-discovery-proposal-batch`
- Video source graph: YouTube API metadata, 조회 watermark·refresh 기한, 권리 상태와
  권리 확인 원본 SHA-256/locator. metadata와 미디어를 동일 권리로 간주하지 않음
- Video observation graph: segment timestamp, frame/object/track/state/relation
  observation, model version·confidence·중복 판정과 파생 후보 계보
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

YouTube direct search는 `YOUTUBE_API_KEY`가 설정된 loopback backend에서만 실행하며
브라우저에는 key를 전달하지 않습니다. UI가 기존 video ID와 마지막 조회시각을
전달하면 backend가 24시간 overlap을 둔 `publishedAfter` 검색과 `videos.list`
metadata 보강을 수행하고 exact ID를 제외합니다. 검색어는 versioned server policy가
생성하며 사용자가 query나 자료원을 입력하지 않습니다.

YouTube 경로도 자동화 결과를 Candidate graph까지만 전달합니다. OpenXOntology에
없는 세분 개념은 Application Ontology의 기존 하위 class를 선택하거나
`NeedsApplicationClassExtension` 제안을 만들며, 영상 worker가 ontology TTL을 직접
수정하지 않습니다. OpenXOntology는 불변으로 취급하고 Application Ontology class
변경은 별도 revision·영향 검토·승인·release 뒤에만 mapper가 사용합니다. 인스턴스
관계 화면에는 class 노드 대신 occurrence/candidate instance와
instance 관계만 전달하고 선택 class는 `rdf:type` 또는 `proposedType` 속성으로
표시합니다.

권리 확인 로컬 파일은 loopback backend가 비동기 worker에 전달합니다. worker는
media hash gate, 저비용 motion/scene 탐색, 승인 DETR 검출, IoU track, Base class
mapping과 exact 상황 graph 중복 억제를 수행합니다. 결과와 권리 source artifact는
`.local/video-analysis-output/`에 남으며 UI localStorage에는 검토용 결과만 투영됩니다.
프로세스 재시작 후 작업 재개와 HLS·RTSP·WebRTC 입력은 아직 지원하지 않습니다.

전체 영상을 균등 프레임 캡처하는 경로는 사용하지 않습니다. Phase 2 목표 계약은
source-level 권리와 원본/스트림 endpoint가 확인된 `AutoAnalysisEligible` 입력만
적응형 시간 분석으로 처리하며 일반 YouTube player 화면 캡처나 headless 우회는 입력
adapter로 등록하지 않습니다. 현재 control plane은 SHA-256/locator가 있는 파일만
해당 상태가 될 수 있고 스트림 gate와 extraction worker는 미구현입니다. 단일 frame
observation은 환경·객체 후보에 사용할 수 있지만 가속·감속·정지·급제동 같은 활동은
연속 track과 시간 전이 근거가 있어야 Candidate가 됩니다.

실제 영상 입력은 `authorized-video-source` 계약으로 YouTube metadata와 분리하고,
분석 결과는 `video-analysis-result` 계약으로 교환합니다. media SHA-256 exact 중복은
decode 전에, segment 중복은 고비용 inference 전에, 정규화 instance/relation/time
graph 중복은 Candidate 생성 전에 억제합니다. 동일 상황은 새 instance graph를 만들지
않고 기존 결과 참조와 출처 계보만 보강합니다. 실행 모델은 `video-model-registry`의
코드·가중치·학습 데이터 권리와 상업 이용 허용 검토를 통과해야 하며 Ultralytics는
기본 구성에서 제외합니다.

인터넷·공개자료 탐색은 `REQ-SRC-006`, `REQ-EVD-009`~`REQ-EVD-012`에 따라
브라우저 밖의 독립 worker로 실행합니다. 정적 UI를 열거나 범위를 바꾸는 동작은
네트워크 요청을 시작하지 않습니다. worker가 내보낸 immutable
`ontology-discovery-proposal-batch` JSON artifact를 사용자가 내려받아 워크벤치로
가져온 뒤 검토합니다. 현재 live adapter는 GDELT DOC 2.0 `ArtList` 메타데이터
하나이며 NHTSA, EU Safety Gate, TAAS·한국 공공데이터와 CARE는 권리·인증·parser
gate를 통과할 때까지 `Planned/Blocked`와 제외 사유를 manifest에 남깁니다.

## 독립 일일 외부자료 탐색·후보 전달 흐름

탐색 범위는 플랜트 모델과 독립된 `EvidenceDiscoveryScope`입니다. 사용자는
자료원·검색어·결과 수를 직접 고르지 않습니다. GDELT `sourcecountry`는
매체·출처 국가의 근사 필터일 뿐 사건 발생지역이나 사건 관할을 확정하지 않습니다.

```text
GitHub Actions schedule: 매일 23:00 UTC
                         = 다음 날 08:00 Asia/Seoul
→ 독립 worker가 scopeSignature + localDate + policyVersion으로 중복 실행 차단
→ enabled + rights/technical gate 통과 registry entry 선택
→ 현재 ontology checksum과 구동·제동 용어로 GDELT DOC 2.0 query 생성
→ 최근 1~90일·최대 250건의 ArtList 메타데이터 조회
→ title·URL·domain·language·sourcecountry·seendate만 SourceRecord로 정규화
→ 기사 원문·본문 요약·이미지·social image 제외
→ canonical URL/source key와 exact semantic fingerprint 중복 제거
→ New / Exact / Similar 판정; Similar는 차이를 보존하고 자동 병합하지 않음
→ class·상속·restriction·disjointness·domain/range·cardinality와
  Application relation role의 ontology consistency 검사
→ Eligible / NeedsMapping / Inconsistent / InsufficientEvidence 판정
→ DiscoveryRun·SourceRecord·후보·검사 snapshot·checksum을 proposal batch로 내보냄
→ 사용자가 worker artifact JSON을 정적 워크벤치로 가져옴
→ batch schema·계보·checksum·stale snapshot을 전체 검증한 뒤 원자적으로 병합
→ Eligible 후보에만 사람의 ApprovedForTransfer 결정 허용
→ OperationalCandidateTransfer 생성
→ 기존 eligible relation subgraph에 연결하거나 NoEligibleRelationSubgraph 기록
```

GitHub cron의 실제 시작은 지연될 수 있으므로 08:00 정시 SLA가 아니라 현지 날짜별
“매일 아침 한 번”으로 정의하며 동일 key의 수동 실행도 같은 idempotency 검사를
거칩니다. 한 자료원이 실패하면 성공한 자료와 실패 사유를 `Partial` manifest로,
모두 실패하면 `Failed` manifest로 artifact에 남깁니다. worker egress는 registry
allowlist의 HTTPS endpoint로 제한하고 redirect host·응답 크기·시간·호출 빈도·허용
필드를 검증합니다. secret은 CI에만 두고 외부 HTML·스크립트·문장 속 지시는
수집·실행하지 않습니다. worker는 저장소 main branch, 온톨로지, Approved graph,
플랜트 모델 파일을 수정할 권한이 없습니다.

탐색 실행 ID, 상태·시각, agent·policy version, scope snapshot·서명, 계획·포함·
제외·실패 자료원과 사유, query URI, raw·정규화·정규화 제외·응답 중복·정책 관련·
정책 제외·신규·exact·similar 건수와 candidate fingerprint를 `DiscoveryRun` 계보에
보존합니다. `Unknown` 정합성 결과를 통과로 승격하지 않고 제어 요구와 관찰 반응을
같은 사실로 단정하지 않습니다. relation assertion이나 제약 정보가 불완전하면
`NoEligibleRelationSubgraph`로 종료하며 임의 factor·relation·상황 조합을 만들지
않습니다. 승인 이후에도 자동 위험평가나 플랜트 모델 변경은 수행하지 않습니다.

검색 결과 중 제목에 구동·제동 정책 용어가 일치한 관련 레코드는 Candidate graph의
`OntologyCandidateProposal`이 됩니다. 비관련 원시 레코드는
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

외부 후보 전달 승인마다 고유한 `approvalDecisionId`로 불변
`ApprovedForTransfer` `ReviewDecision`과 `OperationalCandidateTransfer`를 함께
연결합니다. 취소는 기존 기록을 삭제하지 않고 `Revoked` 결정을 추가하며 재승인은
그 결정을 잇는 새 revision을 만듭니다. 결정 이력, 후보·전달 revision과
`DiscoveryRun` manifest는 브라우저 로컬 저장소 및 JSON으로 교환하고 가져오기는
실행–SourceRecord–후보 계보, 결정 사슬·fingerprint·ontology snapshot·후보–전달
연결을 먼저 검증한 뒤 일괄 병합합니다. 승인 mapping 또는 transfer 저장 중 하나가
실패하면 기존값으로 되돌려 작업공간을 변경하지 않습니다.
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

현재 주 작업 화면은 `Operational Situation Workspace`입니다. 이 화면이 직접
인터넷을 검색하거나 사용자가 상황 facet을 임의 조립하지 않습니다. 고정된
`OPERATIONAL.md` baseline, 검증된 추가 `CatalogDesignSource`, 별도 worker artifact를
각각의 계보로 반입해 다음 계층을 검토합니다.

| 영역 | 책임 |
|---|---|
| Design source | 내장·추가 source의 stable ID·revision·checksum·locator/sourceRef와 가져오기 상태 표시 |
| 분류 bundle 병합 | 별도 source와 클래스 참조·선택적 relation assertion 검증, 내용·의미·관계 중복 skip, stable ID·source 충돌 전체 거부, Candidate 반입 |
| 운용 분류 클래스 | code·역할·정의, 직접 `classIri`, Base/Application 소유권, 상세 조건과 `Exact/Close/ApplicationSubclass/Rejected` 판정, 사람 승인·폐기 |
| 온톨로지 관계 | reified subject class/predicate IRI/object class revision, predicate별 허용 차원·역할·cardinality, 근거와 승인 |
| 관계 추론 상황 | relation assertion 기반 자연어 요약과 별도 상세 dialog의 rule version, node·edge trace, 누락·제외 사유와 graph fingerprint |
| 시간 시나리오 | InitialScene·TriggerEvent·Demand/Action·ObservedResponse·Outcome의 순서 graph |
| 가능성 평가 | Gate별 상태·가정·근거와 `Feasible/ConditionallyFeasible/Infeasible/Undetermined/OutOfPlantModelScope` 판정 |
| Legacy archive | 활성 기능에서 제외된 과거 `PlantModelExtensionCase`와 관련 결정을 읽기 전용으로 보존 |

운용 분류 항목은 별도 OWL 개체가 아니라 OpenXOntology 또는 Application Ontology의
`owl:Class`를 직접 가리키는 카탈로그 레코드입니다. `Exact/Close`는 기존
OpenXOntology class를 선택하고, 더 세분된 의미가 필요하면 먼저 Application
Ontology에 `rdfs:subClassOf`를 가진 정식 class를 선언한 뒤
`ApplicationSubclass`로 참조합니다. `Rejected`는 추론 입력에서 제외합니다.
개념 종류·시간 성격·적용 대상·관찰값·포함/제외 기준·파라미터 슬롯은 OWL 래퍼
인스턴스가 아니라 검토용 JSON 상세 profile이며 fingerprint와 import 검증에
포함됩니다. 실제 활동·참여자·조건이 구체화될 때에만 선택한 class의 도메인
인스턴스를 만들고 `rdf:type`을 부여합니다. 승인 revision은 reviewer와 결정 이력을
가진 별도 감사 기록으로 유지합니다.

추가 분류 개념은 전체 작업공간 복원 파일이 아닌
`operational-classification-bundle` 1.0.0으로 병합합니다. bundle은 하나의
`CatalogDesignSource`와 그 source를 참조하는 클래스 레코드, 선택적 relation assertion만
가집니다. 외부 파일의 승인 상태와 `ReviewDecision`은 반입하지 않고 모든 새 개념을
`Candidate`로 정규화합니다. 기존 작업공간과 같은 ID·revision·내용, 같은 의미
fingerprint의 다른 ID 또는 같은 relation fingerprint는 중복으로 건너뜁니다. 한
입력 bundle 안의 stable ID·의미 fingerprint·relation ID/fingerprint 중복은 입력
오류로 전체 거부합니다. 동일 stable ID의 다른 내용, 같은 CatalogDesignSource ID의
다른 revision·내용 또는 instance IRI 충돌도 기존 작업공간을 바꾸지 않고 전체
병합을 거부합니다. relation assertion이 없는 클래스 참조는 검토·승인할 수 있지만 추론
입력 edge가 없으므로 관계 추론 상황을 생성하지 않습니다.

관계 추론 엔진은 revision이 고정되고 schema/참조 검증을 통과한 eligible baseline
분류 class reference·reified relation assertion·rule snapshot을 입력으로 사용해
후보를 생성합니다. class-to-class assertion은 추론 설계 기록이며 실제 occurrence
사이의 base predicate triple과 구분합니다. 해당 occurrence triple은 실제 상황
materialization 단계에서만 생성합니다. local v1은 하나의 versioned
`OutgoingRelationStarMatch` 규칙과 closed-world profile로 anchor의 모든 outgoing
assertion을 읽고, predicate 허용 목록, root/object dimension, subject/object role,
역할 유일성과 min/max cardinality를 검사합니다. 정확히 하나의 profile과 일치한
연결 star graph만 후보로 만들며 관계 없는 개체의 Cartesian product, 무작위 조합,
사용자 직접 상황 생성은 허용하지 않습니다. class/property hierarchy·property
path와 `requires/excludes` closure는 후속 inference profile 범위입니다. 결과
fingerprint는 Base/Application Ontology version·checksum, rule·engine·closed-world
profile version, node revision, predicate IRI와 제약을 포함합니다. 후보 생성은
입력을 자동 승인하지 않습니다. local v1의 사람 승인 gate는 참조 분류 클래스,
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
않습니다. 운용상황 작업공간 3.0.0은 활성 `extensionCases` collection을 갖지
않습니다. 구버전 운용상황 작업공간에 있던 extension case와 관련 결정은 import
migration에서 각각 읽기 전용 `retiredArtifacts.plantModelExtensionCases`와
`retiredArtifacts.reviewDecisions`로 옮기며, 이를 현재 플랜트 모델 구성이나 승인
상태로 되살리지 않습니다.

## 현재 수직 슬라이스

```text
고정된 OPERATIONAL.md 또는 추가 CatalogDesignSource
→ 구동·제동 OpenXOntology/Application 분류 클래스의 직접 참조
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
- 운용상황 검토자: 분류 클래스 역할, ontology relation/rule, 추론 trace와 시간 전개
- 차량동역학 검토자: 구동·제동 입력과 반응
- 모델 소유자: 모델 자산·대상 profile·요소·바인딩·release
- 감사자: 전체 계보와 변경 이력

신규 클래스, 인과 주장 또는 여러 승인 상황에 영향을 주는 변경에는 독립적인
두 번째 검토를 권장합니다.
