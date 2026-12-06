# 명세 변경 이력

## 1.2.0 — 2026-12-07

- 권리 근거와 증빙 참조가 있는 로컬 영상 파일을 실제 decode하는
  `tools/video_analysis_worker.py`와 비동기 시작·상태·협력적 정지 API를 구현
- OpenCV 기반 저비용 scene/motion pass 뒤 신규 구간만 pinned DETR로 검출하고,
  IoU track과 OpenXOntology 객체·활동 class 및 `hasParticipant` 관계 Candidate 생성
- media SHA-256은 decode 전, segment fingerprint는 검출 전, 정규화 상황 graph는
  Candidate 생성 전에 exact 중복을 억제하고 기존 결과 참조를 보존
- Apache-2.0 DETR 가중치 revision과 개별 artifact SHA-256을 model registry에 고정하고,
  승인·라이선스·상업 이용·해시 gate를 모두 통과해야 실행하도록 제한
- YouTube 탭에 권리 확인 로컬 영상 등록·진행률·정지·결과 내보내기와 후보 목록을
  추가하고, 결과 인스턴스·관계를 `인스턴스 관계` 동적 graph에 Candidate로 투영
- Ultralytics는 사용하지 않으며, 자동 승인·자동 위험평가·OpenXOntology 변경은 하지 않음

## 1.1.0 — 2026-12-07

- `REQ-VID-008`~`014`로 YouTube metadata와 허가 영상 입력을 분리하고 실제 영상
  worker, 분석 결과 graph, 파일 이후 stream adapter, model license gate, media·구간·
  상황 중복 억제와 OpenXOntology 우선/Application Ontology 보완 매핑을 기준선화
- `authorized-video-source`, `video-model-registry`, `video-analysis-result` 1.0.0
  schema를 추가. OpenXOntology는 불변으로 유지하고 Application class 확장은 별도
  제안·승인·revision·release 후에만 instance mapping에 사용하도록 정의
- Ultralytics를 기본 구성에서 제외하고 코드·가중치·학습 데이터의 상업 이용 권리와
  artifact checksum이 승인된 OpenVINO/ONNX adapter만 실행 가능한 정책을 추가
- `REQ-VID-007`로 균등 프레임 캡처만 사용하는 방식을 폐기. 권리 확인 원본·스트림의
  저빈도 탐색 pass에서 scene/motion/track 변화 구간을 찾고 해당 구간만 고밀도
  연속 프레임으로 재분석하는 적응형 시간 분석을 승인된 기준선으로 추가
- YouTube 후보 카드의 일반 `Blocked`를 제거하고 `MetadataOnly`,
  `AwaitingAuthorizedMedia`, `Similar`, `RightsRejected`, `AutoAnalysisEligible`로
  자동 분석 가능 상태와 원인을 구분
- 동일 높이 운용 분류 클래스·관계 추론 상황·시간 시나리오 패널을 세로 flex로
  정렬하고 내부 목록에 안정적인 scrollbar gutter, 오른쪽·아래 여백과 독립 세로
  overflow를 적용해 스크롤바와 마지막 카드가 패널 경계에서 잘리는 문제를 수정
- 기본 loopback 포트 `8765`가 다른 앱에 의해 사용 중일 때 traceback으로 종료하지
  않고 다음 가용 포트를 자동 선택해 실제 workbench URL을 출력하도록 개선. 사용자가
  `YOUTUBE_PORT`나 `--port`를 명시한 충돌은 대체 포트 지정 방법과 함께 종료
- YouTube 신규 영상 목록의 사용자 JSON 가져오기를 제거하고 `신규 영상 검색`
  버튼과 loopback `tools/youtube_search_server.py`를 추가. backend가 공식
  `search.list`·`videos.list`를 직접 호출하고 기존 video ID·최근 조회시각을 이용해
  신규·exact 중복 제외 결과를 화면에 바로 누적하도록 `REQ-VID-001`, `006`을 개정
- API key는 `YOUTUBE_API_KEY` 환경변수로만 주입하고 server를 `127.0.0.1`에 bind.
  Google HTTPS endpoint allow-list, redirect host·timeout·응답 크기·요청 크기 검증과
  제목·설명 metadata 기반 비주행 필터를 추가
- `REQ-VID-001`~`006`, `REQ-SEC-002`, `REQ-VAL-005`를 발급해 YouTube 신규 차량
  주행 metadata 발견, 권리 확인 원본 gate, 다단계 영상/구간/graph 중복 필터,
  OpenXOntology/Application class mapping, 시작·협력적 정지·재개와 영상 골든셋
  계약을 기준선화
- `YouTube 운용상황 추출` 탭에 `youtube-video-discovery-batch` 1.0.0 응답 계약을
  적용하고 exact source 중복을 제외한 신규·유사 영상, 주행·권리·원본 상태와
  자동 분석 가능 수를 표시
- 준비 영상만 고정한 `youtube-video-extraction-job-request`를 생성하고, 실행 중
  작업에는 `StopRequested`를 기록하는 로컬 control plane 구현. 실제 영상 처리는
  권리 확인 원본과 별도 backend worker가 필요하며 연결 전 성공 상태를 표시하지 않음
- 영상 ID/URL·SHA-256·image hash·scene sequence·embedding·추출 graph fingerprint의
  계층적 중복 검사, FFmpeg/PySceneDetect 분할, 객체 검출·추적·시간 행동·관계
  observation, SHACL과 신규 Application 하위 class 제안 방법론을 문서화
- YouTube API metadata와 시청각 미디어 권리를 분리하고, 사전 승인 없는 다운로드·
  캐시를 금지하며 얼굴·번호판·위치·음성 최소화와 decoder/ML sandbox 경계를 명시

## 1.0.0 — 2026-12-06

- `REQ-VIS-014`로 운용 분류 클래스·관계 추론 상황·시간 시나리오의 세 패널을
  반응형 열 수와 관계없이 가장 긴 패널 높이에 맞추도록 grid row sizing을 통일
- `REQ-VIS-013`으로 중앙 온톨로지·인스턴스 그래프의 수동 노드 drag에서 자동
  레이아웃 경계 clamp를 제거. 음수 좌표와 초기 배치 범위 밖 좌표를 허용하고 같은
  graph signature 재렌더링에서도 수동 위치를 보존
- `REQ-ONT-002`로 운용 분류체계를 OpenXOntology/Application 하위 클래스 직접 참조로
  전환. `OperationalClassificationConcept`, `denotesClass`, detail/parameter wrapper
  vocabulary를 Application Ontology v0.3에서 제거하고 실제 상황이 구체화될 때만
  선택 클래스의 인스턴스를 생성하도록 경계를 단순화
- OpenXOntology에 없는 제동 요구, Stop-and-Go 흐름, 차량 하중, 타이어 상태,
  구동 출력 제한, ACC 활성 상태를 Application Ontology의 정식 하위 클래스로 선언.
  관계 assertion endpoint도 prototype 인스턴스가 아니라 `owl:Class`를 참조하도록 변경
- 운용 작업공간 schema 3.0과 `OperationalClassReference`를 도입하고 2.2 브라우저
  저장 데이터를 직접 클래스 참조로 마이그레이션. 온톨로지 구조 탭에 Application
  계층을 함께 표시해 Base–Application `rdfs:subClassOf` 관계를 탐색 가능하게 함

- `REQ-VIS-012`로 인스턴스 관계의 compact 노드와 우측 속성 패널에 실제 OWL
  타입을 표시. 운용 분류는 OWL 클래스 노드 자체를 사용하고 관계 추론 상황과 시간
  시나리오만 Application Ontology의 `InferredOperationalSituation`,
  `TemporalScenario` 인스턴스로 표시. `proposedType`·`semanticClass`는 비타입
  매핑으로 분리하고 정식 OWL 타입이 없는 작업 객체에는 그 사실을 표시

- `REQ-VIS-011`로 온톨로지 구조 화면을 좌측 클래스 계층·중앙 관계 그래프·우측
  선택 클래스 속성의 3패널로 전환. 다중 상속은 대표 계층 경로와 추가 상위 수로
  단순화하고 우측에서 전체 직접 상위를 보존하며, property domain/range·OWL
  restriction·원본/분류/후보/승인 인스턴스와 모델 의미 바인딩을 구분해 표시.
  기존 전체 폭 온톨로지 그래프 계약 `REQ-VIS-008`은 이 요구사항으로 대체

- `REQ-SRC-006`과 `REQ-EVD-009`를 추가해 정적 워크벤치와 분리된 독립 worker가
  매일 08:00(Asia/Seoul, GitHub cron 23:00 UTC)에 외부자료를 탐색하도록 전환.
  cron 지연 가능성을 명시하고 `scopeSignature + localDate + policyVersion`으로
  현지 날짜별 한 번 실행하며 수동 실행에도 같은 idempotency를 적용
- worker는 immutable `ontology-discovery-proposal-batch` JSON artifact만 생성하고
  사용자가 이를 정적 UI로 가져오도록 `REQ-EVD-012`과 `REQ-APP-005`를 추가. UI는
  외부 endpoint를 직접 호출하지 않으며 기존 `REQ-SRC-005`와 `REQ-APP-004`는
  `Superseded`로 이력 보존
- 현재 live adapter를 GDELT DOC 2.0 ArtList의 title·URL·domain·language·
  sourcecountry·seendate 메타데이터로 제한. 기사 본문·본문 요약·이미지는
  수집하지 않음. NHTSA, EU Safety Gate, TAAS·한국 공공데이터와 CARE는 권리·
  인증·parser gate 전까지 Planned/Blocked와 제외 사유로 관리
- `REQ-EVD-010`으로 canonical URL/source key 중복, exact semantic fingerprint와
  `Similar` 후보를 구분. exact는 새 후보를 만들지 않고 근거를 집약하며 Similar는
  class·frame·factor 차이와 관련 인스턴스를 보존하고 자동 병합하지 않음
- `REQ-EVD-011`로 class 존재·상속, OWL restriction·disjointness·domain/range·
  cardinality와 Application relation role를 검사하고 결과를
  `Eligible/NeedsMapping/Inconsistent/InsufficientEvidence`로 제한. `Unknown`은
  통과로 승격하지 않음
- `REQ-REV-005`와 `REQ-OPS-012`로 `Eligible` 후보의 사람
  `ApprovedForTransfer`만 `OperationalCandidateTransfer`로 원자적 전달. 현재
  relation profile을 만족하는 기존 상황에만 연결하고 불완전하면
  `NoEligibleRelationSubgraph`를 기록하며 임의 조합·자동 위험평가·모델 수정 금지
- `REQ-SEC-001`로 allowlist HTTPS egress, redirect·응답 크기·시간·빈도·허용 필드,
  CI secret과 외부 콘텐츠 비실행 경계를 정의. worker가 main branch·온톨로지·
  승인 graph·플랜트 모델을 자동 수정하지 않도록 제한
- `REQ-VAL-004`로 schedule idempotency, 권리 gate, 부분 실패, 중복·유사,
  ontology restriction, stale 승인, transfer 원자성,
  `NoEligibleRelationSubgraph`와 외부 콘텐츠 비실행 end-to-end 골든 테스트를 추가
- GDELT 429·timeout은 제한된 backoff 뒤에도 실패하면 빈 결과로 숨기지 않고
  `Failed` DiscoveryRun artifact와 실패 사유를 남기며 수동 재시도를 지원. 제안만
  했던 fingerprint는 승인된 기존 인스턴스로 간주하지 않고, 워크벤치 검토
  라이브러리를 명시한 경우에만 exact 기존 인스턴스 기준으로 사용
- `owl:AllDisjointClasses`는 제안 class 상속 closure가 서로 다른 두 member를 동시에
  포함할 때만 충돌로 판정하도록 수정하고 회귀 테스트를 추가
- 요구사항 카탈로그, 논리 아키텍처, 자료원 정책, 온톨로지 수준·인스턴스 확장
  전략, 워크벤치 명세와 ADR을 일일 agent→artifact import→정합성→사람 승인
  transfer 흐름으로 동기화

## 0.9.0 — 2026-12-06

- `REQ-OPS-011`을 추가해 내장 `OPERATIONAL.md` baseline뿐 아니라 별도
  `CatalogDesignSource`의 revision·SHA-256·원문 위치가 고정된
  `operational-classification-bundle` 1.0.0을 현재 작업공간에 원자적으로 병합
- bundle의 분류 개념은 외부 승인 상태를 신뢰하지 않고 모두 `Candidate`로
  반입. 기존 작업공간과 같은 ID·revision·내용, 의미 fingerprint 또는 relation
  fingerprint는 건너뛰되, 입력 bundle 내부 중복과 동일 stable ID의 다른 내용·
  동일 CatalogDesignSource ID의 다른 revision/내용·instance IRI 충돌은 전체
  병합을 거부. relation assertion이 없는 개념으로 관계 추론 상황을 임의 생성하지
  않음
- 운용상황 작업공간을 schema 2.1.0으로 올리고 활성 `extensionCases` collection을
  제거. 2.0.0 작업공간의 사례와 해당 결정은 `retiredArtifacts`로 이전
- `REQ-VIS-009`를 추가해 인스턴스 그래프 노드 선택 시 오른쪽 속성 패널을 열고,
  UML stereotype으로 노드 종류를 구분. compact 노드 면의 승인 상태 텍스트는
  색으로 축약하되 상태 문자열은 속성 패널과 노드 `aria-label`에 계속 보존
- 활성 `PlantModelExtensionCase` 생성·승인·목록·그래프 투영을 종료하는
  `REQ-MDL-007`을 추가하고 기존 `REQ-MDL-006`을 `Superseded` 처리. 구버전 확장
  사례와 결정은 삭제하지 않고 읽기 전용 legacy archive로 이전
- 플랜트 모델 자산·대상 profile·요소·관계·P-Level과 승인 인스턴스 바인딩은
  유지하되 현재 수직 슬라이스의 종점을 승인·평가된 운용상황으로 재정의한
  `REQ-APP-004`를 추가하고 `REQ-APP-003`을 `Superseded` 처리
- 확장 사례를 제외한 분류 개념·관계 추론 상황·시간 시나리오·가능성 평가의
  승인·폐기·재검토 계약을 `REQ-REV-004`로 승계하고 `REQ-REV-003`은 이력으로 보존

## 0.8.0 — 2026-12-06

- 온톨로지 구조와 인스턴스 관계 그래프의 노드를 더블클릭하면 선택 노드, 직접
  연결된 이웃과 선택 노드에 직접 연결된 간선만 남기는 집중 보기를 추가하고,
  중첩 집중 범위를 직전 상태로 복원하는 `뒤로가기`를 `REQ-VIS-007`로 기준선화
- 두 관계 그래프가 상시 우측 상세 열에 폭을 빼앗기지 않고 탭의 전체 가용 폭을
  사용하도록 재배치하고 선택 상세는 아래 영역, 관계 추론 기술 상세는 dialog로
  분리하는 `REQ-VIS-008` 추가
- Application Ontology를 v0.2로 올려 `ConceptDetailProfile`과
  `ConceptParameterSlot`을 정식 선언하고, 22개 분류 개념에 종류·분류·시간 성격·
  범위, 적용 대상, 관찰값, 포함/제외 기준과 출처가 있는 파라미터 슬롯을 추가.
  실제 값은 추정하지 않고 occurrence materialization 시 필요한 슬롯으로 유지하는
  `REQ-OPS-009` 추가
- 관계 추론 상황 카드는 ontology relation의 anchor와 역할만으로 만든 자연어
  요약을 우선 표시하고, ID/revision·relation assertion·rule·constraint·engine/
  profile·ontology checksum·fingerprint·입력 검토 snapshot은 `자세히 보기`
  dialog에서 제공하도록 `REQ-OPS-010` 추가
- 분류 개념·관계 추론 상황·시간 시나리오·가능성 평가·플랜트 모델 확장 사례에
  `Discarded`와 `Reopened`를 추가하는 `REQ-REV-003` 기준선화. 폐기는 데이터를
  삭제하지 않는 append-only `ReviewDecision`이며 활성 선택·승인·평가·확장
  흐름에서만 제외하고, 다시 사용하려면 명시적으로 검토를 재개하도록 함
- 상세 속성을 승인 fingerprint·가져오기/내보내기·무결성 검증과 인스턴스 그래프
  상세에 포함하고, 폐기된 항목은 별도 색상과 텍스트로 구분
- 검토 결정의 허용 상태 전이를 검증하고 저장소 기록이 성공한 뒤에만 메모리
  상태를 교체하도록 원자화. 분류 개념 상태 변경 시 관계 상황의 입력 검토
  snapshot을 재추론하되 관계 graph 자체의 의미 fingerprint는 안정적으로 유지.
  가져온 append-only 결정과 확장 사례 생성 시각을 함께 재생해 승인·생성 시점별
  상류 의존성도 검증

## 0.7.0 — 2026-12-06

- 이미 알고 있는 운용 분류 개념을 `rdf:type app:OperationalClassificationConcept`,
  `occurrenceStatus=ClassificationOnly`, mapping status와 조건부 `denotesClass`를
  가진 분류 개념 인스턴스로 관리하도록 `REQ-OPS-006`을 추가. 실제
  `DomainOccurrence`와 분리하고
  기존 `OS-L1-*` ID는 opaque 호환 key로만 읽으며 UI의 주 명칭으로 사용하지 않음
- 사용자가 OS-L2 상황 패턴을 직접 만들거나 개념을 무작위·Cartesian product로
  조합하는 방식을 폐지하고, 명시 관계와 versioned rule/profile을 만족하는 연결
  subgraph만 결정적으로 도출하도록 `REQ-OPS-007` 추가. local v1은 outgoing star의
  predicate·endpoint dimension·역할·유일성·cardinality를 검사하며 hierarchy,
  property path와 `requires/excludes` closure는 후속 profile로 추적
- prototype 관계를 base predicate triple이 아닌 reified
  `OntologyRelationAssertion`으로 저장하여 OpenXOntology domain/range가 분류 개념을
  occurrence로 오인하지 않도록 함
- `ontology/OpenXApplicationOntology.ttl`을 Application vocabulary의 source of
  truth로 확정하고 JSON의 `app:*` IRI는 이 TTL을 참조하도록 경계를 명시. 실제
  occurrence materialization SHACL과 evidence/review/model-bridge 전체 formalization은
  후속 범위로 유지하고 operational core `REQ-ONT-001`은 구현 완료
- 관계 추론 상황마다 입력 개체 revision, 사용 relation과 rule version, 충족 제약,
  누락·제외 이유, Base/Application Ontology checksum과 engine/entailment/closed-world
  profile version을 포함한 결정적 fingerprint를 보존하도록 추론 설명 계약을 확정
- 관계 추론 결과의 canonical class는 승인 전후 모두
  `InferredOperationalSituation`으로 두고 `reviewStatus`와 별도 `ReviewDecision`으로
  후보/승인을 구분하며 JSON runtime `kind`도 동일하게 통일
- 시간 전개와 graph signature 동작은 `시간 시나리오`로 유지하되 UI·문서·신규
  ID에서 `OS-L3` 명칭을 폐지하도록 `REQ-OPS-008` 추가. 신규 ID는 `TS-*`, 기존
  `OS-L3-*`는 import migration의 `legacyId` alias로만 보존
- 기존 `REQ-OPS-002`~`003`은 이력과 ID를 보존한 채 `REQ-OPS-006`~`008`로
  대체하여 `Superseded` 처리하고, 플랜트 모델 확장·골든셋·수직 슬라이스를 새
  관계 추론 모델에 맞게 revision
- `ReviewDecision`, `OperationalClassificationConcept`, 실제 사건 occurrence 인스턴스의
  타입과 identity를 분리하도록 `REQ-OPS-005`를 명확히 함. 승인 기록 자체에는
  활동·참여자·조건 타입을 부여하지 않음
- 관계 그래프 노드를 직접 drag하고 노드 겹침·컴포넌트/계층 간격·간선 교차를
  고려하는 결정적 `Auto Layout`을 제공하도록 `REQ-VIS-006` 추가
- 인터넷·공개자료 자동 탐색은 계속 `Paused`로 유지하며 기존 계보와 재활성화
  capability만 보존
- 운용상황 인스턴스 확장 전략, 온톨로지 수준, MVP 아키텍처, ADR, README와
  시각화 명세를 분류 개념→관계 추론 상황→시간 시나리오→플랜트 모델 확장 사례
  흐름으로 동기화

## 0.6.0 — 2026-12-06

- 인터넷·공개자료 자동 탐색을 삭제하지 않는 `Paused` 운영 모드로 전환하고
  기존 DiscoveryRun·SourceRecord·후보·승인 revision을 보존하도록 `REQ-SRC-005`
  추가
- `OPERATIONAL.md`를 사건 증거가 아닌 revision이 고정된
  `CatalogDesignSource`로 사용하고 설계 source에서 생성된 모든 개념·패턴·
  시나리오의 section·checksum·revision 계보를 보존하도록 `REQ-OPS-001` 추가
- OS-L1 통제어휘, OS-L2 차량 독립 상황 패턴, OS-L3 시간적 시나리오 패턴을
  O-Level·P-Level과 구분하고 OpenXOntology 매핑 상태와 versioned fingerprint를
  정의하는 `REQ-OPS-002`~`003` 추가
- 구조·의미·시간·물리·모델 적용성 Gate와
  `Feasible/ConditionallyFeasible/Infeasible/Undetermined/OutOfPlantModelScope`
  판정을 정의하는 `REQ-OPS-004` 추가. 가능성 판정은 위험도·ASIL·책임 판단과
  구분
- 승인 기록과 실제 도메인 인스턴스를 분리하여 OpenXOntology `rdf:type`은 실제
  활동·참여자·조건 노드에만 부여하도록 `REQ-OPS-005` 추가
- 승인된 OS-L2/OS-L3에서 특정 PlantModelRevision의 커버리지와 Gap을 평가해
  `PlantModelExtensionCase`·변경 요청·수용 기준·검증 명세로 연결하는
  `REQ-MDL-006` 추가. 실제 모델 파일·파라미터·release 자동 변경은 계속 제외
- 구동·제동 골든셋을 OS-L2 5개와 OS-L3 가능·모순·정보 부족 각 1개로 확정하고,
  첫 수직 슬라이스를 `OPERATIONAL.md`에서 플랜트 모델 확장 사례까지의 계보로
  전환하는 `REQ-APP-003` 추가
- [운용상황 인스턴스 확장 전략](ontology/instance-extension-strategy.md)을 새
  기준 문서로 추가하고 OS-Level, 조합 평가, revision·영향 관리와 앱 화면
  요구사항을 통합 정리
- 자료원 정책·MVP 아키텍처·워크벤치 명세를 `Paused` 공개자료 capability와
  `Operational Situation Workspace` 중심 흐름으로 revision하고, 기존 탐색
  adapter·계보·재활성화 조건은 삭제하지 않고 보존
- 현재 로컬 구현은 OS-L1/2/3 패턴·검토 revision·평가·확장 사례 초안까지이며,
  별도 활동·참여자·조건 도메인 인스턴스와 OpenXOntology `rdf:type`
  materialization은 `REQ-OPS-005`의 승인된 후속 범위임을 명시

## 0.5.0 — 2026-12-06

- `REQ-SRC-004`를 추가하고 `REQ-SIT-002`~`REQ-SIT-003`, `REQ-SRC-002`~`REQ-SRC-003`,
  `REQ-EVD-004`~`REQ-EVD-008`을 revision하여 일반 신문기사·공개 웹 자료의
  허용된 메타데이터로 차량 비종속 운용상황 후보를 생성하도록 변경
- `EvidenceDiscoveryScope`를 관할(`ALL/KR/US/EU`), 언어(`ALL/KO/EN`),
  최근 조회일수(1~90), 온톨로지 초점과 `PublicSourceRegistry-v2`로 정의하고
  연식·제조사·모델을 완전히 제거. 차량 구성은 `PlantModelTargetProfile`에만 유지
- GDELT DOC 2.0 `ArtList` 메타데이터를 E0 유일 live adapter로 채택하고
  title·URL·domain·language·sourcecountry·seendate만 저장. 기사 원문·본문 요약·
  이미지는 수집·저장·표시·내보내지 않으며 화면과 JSON에 GDELT 출처를 표시
- GDELT SourceRecord를 E0/O1 discovery, 여기서 생성된 `SituationCandidate`를
  O2 candidate로 구분
- `REQ-APP-002`의 첫 수직 슬라이스를 E0 SourceRecord→O2 candidate→사람 승인→
  ModelGap·ChangeRequest로 revision하고 E0에서 Claim을 자동 생성하지 않도록 명시
- GDELT `sourcecountry` 기반 `매체 관할`은 발행처 범위의 근사치일 뿐 사건
  발생지역·관할 확정값이 아님을 명시
- 사용자가 자료원이나 검색어를 고르지 않고 `OntologyInstanceDiscovery-v3`가
  구동·제동 온톨로지 용어로 질의를 생성. 제목에 정책 용어가 있는 레코드만
  `SituationCandidate` 근거로 보존
- GDELT DOC 요청은 최근 90일·최대 250건으로 제한하고 API 가용성·rate limit·
  CORS를 known limitation으로 기록
- NHTSA `byVehicle` 어댑터는 차량 필터를 요구하므로 Planned로 전환하고,
  GDELT Context·계약 뉴스·일반 웹 검색 backend는 권리·backend가 확정될 때까지
  Planned/Blocked로 관리

## 0.4.0 — 2026-12-06

- `REQ-EVD-005`, `REQ-MDL-004`, `REQ-REV-002`를 revision하여 공개자료 검색
  범위와 플랜트 모델 대상 차량 구성을 분리하고 후보 자동 생성과 승인 승격의
  경계를 명확히 함
- `EvidenceDiscoveryScope`를 플랜트 모델과 독립된 검색 설정으로, 모델의 차량
  정보는 독립 `PlantModelTargetProfile`로 정의하며 어느 쪽도 다른 쪽을 자동
  변경하지 않도록 함
- 탐색 정책을 `OntologyInstanceDiscovery-v2`로 올리고 scope 변경 시 진행 중
  요청만 중단하며 기존 SourceRecord·후보 라이브러리는 보존·누적하도록 변경
- `REQ-SRC-003`을 추가해 Source Registry에서 enabled이며 권리·기술 gate를
  통과한 모든 자료원을 자동 실행하고 포함·제외 사유를 표시하도록 함. 현재
  live registry는 NHTSA Complaint·Recall 두 자료원만 포함. AI 처리·표시·
  메타데이터 내보내기·보존 네 권리가 모두 허용된 entry만 실행
- Complete·Partial·Failed 탐색의 범위·정책·계획·성공·제외·실패 자료원과
  raw·정규화·정규화 제외·응답 중복·정책 관련·정책 제외·신규·라이브러리 중복·
  승인제외 건수를 `DiscoveryRun` manifest로 보존하고
  SourceRecord·후보·승인 이력과 함께 JSON 교환하도록 함
- `REQ-EVD-007`, `REQ-SIT-003`을 추가해 Complaint에서 `SituationCandidate`,
  Recall에서 `DefectMechanismCandidate`를 플랜트 모델과 독립적으로 자동 생성.
  구동·제동 정책 용어와 일치한 관련 레코드만 SourceRecord·후보로 보존
- 후보는 승인 전 `proposedType`만 가지며 사람 승인 뒤에만 OpenXOntology
  클래스의 승인된 `rdf:type`, `ApprovedOperationalSituation` 또는
  `ApprovedOntologyInstance`로 승격
- `REQ-EVD-008`, `REQ-SIT-004`를 추가해 source key·canonical URI·결정적 후보
  fingerprint 중복을 제거하고 exact semantic fingerprint가 같은 패턴은 새
  노드 대신 근거를 집약. 서로 다른 공식 ID는 별도 SourceRecord로 보존하며
  유사 문장만으로 개별 사건을 자동 병합하지 않음
- `REQ-VIS-005`를 추가해 SourceRecord→후보→승인 인스턴스→PlantModelElement
  계보를 상태별로 가시화
- `REQ-MDL-005`를 추가해 모델 대상 차량 구성과 승인 인스턴스–모델 요소
  바인딩을 관리하고 검색 범위가 플랜트 모델을 암묵적으로 고정하지 않도록 함

## 0.3.0 — 2026-12-06

- `REQ-EVD-005`를 추가해 사용자가 자료원·검색어·결과 수를 입력하는 검색 UI를
  플랜트 모델 차량 범위 기반 자동 탐색 에이전트로 대체
- 추천 화면 첫 진입 시 유효한 프로필마다 한 번 NHTSA Complaint(E1)와
  Recall(E4)을 순차 조회하고 같은 프로필은 명시적 재탐색 전까지 반복하지 않음
- `DeterministicOntologyAwarePlanner`와 `OntologyAwareDiscovery-v1` 정책,
  탐색 실행 ID·프로필 서명·자료 추천 이유를 후보와 승인 매핑에 보존
- `REQ-EVD-006`을 추가해 중복 질의, 중복 `sourceKey`, canonical 공식 상세 URI,
  활성 승인 자료를 단계별로 제외하고 각 제외 건수를 표시
- `REQ-MDL-004`를 추가해 미국 관할과 차량 연식·제조사·모델을 플랜트 모델의
  discovery profile로 저장·검증·JSON 교환
- 차량 또는 온톨로지 의미 범위가 바뀌면 진행 중 탐색과 이전 후보를 즉시
  무효화하고 승인 직전에 후보 프로필 서명을 재검사
- 현재 에이전트는 생성형 AI나 웹 전체 검색이 아닌 로컬 결정정책 기반임을
  명시하고, 보안 backend planner와 한국·유럽 자료원은 후속 확장으로 유지
- 후보 추천만 자동화하며 사용자 승인, 사실·원인 판단, 위험평가와 모델 변경은
  자동화하지 않는 기존 경계를 유지

## 0.2.1 — 2026-12-06

- `REQ-EVD-004` 공개 공식자료 기반 인스턴스 매핑 추천 요구사항을 추가하고 구현
- NHTSA Complaint(E1)와 Recall(E4)의 차종별 공식 API 검색을 연결
- 안정적인 `sourceKey`, 출처 URL·레코드 ID·검색시각, 요약, 추천 클래스와
  추천 이유를 후보에 보존
- 신고 응답의 VIN 필드를 후보·지속 저장·표시·내보내기에서 제외하고 공개 요약의 VIN·이메일·미국 전화번호
  패턴을 마스킹하며 제동 요구와 실제 감속을 구분하는 보수적 추천을 적용
- `REQ-REV-002` 명시적 사용자 승인과 검색·승인 시점 이중 중복 방지를 추가
- 승인된 매핑 아티팩트를 원본·플랜트 모델 초안과 구분하고 클래스와
  `mapsToClass`로 연결해 `rdf:type` 사실 주장과 분리
- 승인·취소·재승인을 고유 매핑 revision과 append-only `ReviewDecision` 사슬로
  보존하고, JSON 가져오기는 연결 무결성을 검증한 뒤 원자적으로 병합
- 승인은 매핑 후보에 대한 결정이며 신고를 사실이나 승인 운용상황으로
  자동 승격하지 않는 경계를 명시

## 0.2.0 — 2026-12-06

- 제품 화면 명칭을 `OpenXOntology 기반 플랜트 모델 워크벤치`로 확장
- `REQ-VIS-004` 원본·초안 인스턴스 관계 가시화 요구사항을 추가하고 구현
- 현재 OpenXOntology 기준본에 명명 인스턴스가 0개임을 확인하고 정직한 빈
  상태와 초안 작성 경로를 제공
- `REQ-MDL-003` 온톨로지 기반 플랜트 모델 초안 구성 요구사항을 추가하고 구현
- Draft 모델 자산, 안정적 요소 ID, OpenXOntology 클래스 바인딩, 요소별
  P-Level, 모델 경로·인터페이스와 타입 관계를 구성하도록 추가
- 중복 ID, 없는 클래스·관계 끝점, 잘못된 P-Level, 자기·중복 관계 검증과
  JSON 가져오기·내보내기를 추가
- 원본 TTL, 실제 플랜트 모델 파일, 파라미터 및 release를 자동 변경하지 않는
  경계를 유지

## 0.1.1 — 2026-12-06

- `REQ-VIS-003` 동적 관계 그래프 탐색 요구사항을 추가
- 포인터 위치 기준 마우스 휠 확대·축소와 안전한 배율 제한을 구현
- 빈 공간 드래그 이동, 전체 보기, 선택 중심, 현재 배율 표시를 구현
- 깊이·노드 범위 또는 선택 변경 시 새 그래프를 전체 보기에 맞추도록 정의

## 0.1.0 — 2026-12-06

- 승인된 MVP 준비 요구사항을 안정적인 ID와 상태로 기준선화
- 최종 목적을 운용상황 기반 플랜트 모델 변경·검증으로 명시
- 구동·제동 MVP와 한국·미국·유럽 범위를 기록
- E/O/P 수준과 승격·금지 규칙을 기록
- 자료원·증거 역할과 권리 통제를 기록
- Application Ontology와 그래프 분리 원칙을 기록
- 온톨로지 가시화의 현재 범위와 목표 뷰를 추가
- 현재 TTL에서 재생성 가능한 자체 포함형 클래스 탐색기를 추가
- Core/Domain/Other 필터, 다중 상속, 관계 깊이, 상세 정의 탐색을 구현
- 자동 위험평가·자동 모델 수정 등 MVP 비목표를 기록
