# YouTube 운용상황 인스턴스 추출 전략

## 1. 목적과 결정 경계

이 기능은 YouTube에서 새로 공개된 차량 주행 영상의 **메타데이터를 발견하고
중복을 제거한 목록**을 만든 뒤, 이용권이 별도로 확인된 원본 미디어에서 영상
구간·객체·상태·관계를 추출하여 OpenXOntology 기반 후보 인스턴스를 제안합니다.

YouTube Data API는 발견·식별·최신성 확인에만 사용합니다. YouTube Developer
Policies는 사전 서면 승인 없이 YouTube 시청각 콘텐츠를 다운로드·가져오기·백업·
캐시·저장하는 것을 금지합니다. 따라서 표준 실행 경로는 YouTube 재생 스트림을
분석용 파일로 내려받지 않습니다. 분석은 제작자가 제공한 원본, 조직이 소유한
원본, 별도 라이선스로 제공된 파일 또는 YouTube의 사전 서면 승인이 있는 미디어만
사용합니다.

- 공식 정책: [YouTube API Services Developer Policies](https://developers.google.com/youtube/terms/developer-policies)
- API 약관: [YouTube API Services Terms of Service](https://developers.google.com/youtube/terms/api-services-terms-of-service/)
- 검색 API: [YouTube Data API `search.list`](https://developers.google.com/youtube/data/reference/rest/v3/search/list)
- 채널 업로드 목록: [YouTube Data API sample requests](https://developers.google.com/youtube/data/sample_requests)

Creative Commons 검색 필터는 후보 발견에 유용하지만, 그 값만으로 API 정책·초상권·
개인정보·제3자 저작물의 분석 권한이 모두 해결되었다고 판단하지 않습니다.

## 2. 목표 산출물

```text
YouTubeVideoMetadataRecord
→ RightsAndMediaGate
→ AuthorizedVideoAsset
→ VideoSegment
→ Frame/Object/Track Observation
→ Relation Observation
→ VideoDerivedOccurrenceCandidate
→ OntologyConsistencyCheck
→ InferredOperationalSituation(candidate)
→ TemporalScenario(candidate)
→ ReviewDecision
```

최종 후보는 실제 세계의 확정 사실이 아닙니다. 영상 편집, 카메라 시점, 가림,
프레임 누락과 모델 오류가 있으므로 사람의 승인 전에는 `Candidate`로 유지합니다.
승인된 occurrence만 인스턴스 관계 그래프와 플랜트 모델 검토 입력으로 전달합니다.

## 3. 전체 아키텍처

### 3.1 구성요소

| 구성요소 | 책임 |
|---|---|
| YouTube Metadata Discovery Worker | Data API로 신규 메타데이터 발견, API quota·pagination·refresh 관리 |
| Source & Rights Registry | 영상 ID, 채널, 이용권, 원본 미디어 위치, 보존·표시·AI 처리 권한 관리 |
| Duplicate Filter | 영상 ID·파일 hash·장면 hash·embedding·시간 구간 중복 판정 |
| Extraction Job Controller | 시작·정지·재개, queue snapshot, checkpoint, retry·실패·취소 감사 |
| Video Processing Worker | probe, 분할, 프레임 sampling, 객체 검출·추적, 행동·상태·관계 관찰 |
| Ontology Mapper | Base/Application class 선택, 신규 하위 class 제안, relation 및 SHACL 검증 |
| Review Workspace | 영상 구간·근거 frame·후보 instance·관계·confidence·계보의 사람 검토 |
| Artifact Store | 권리 확인된 원본, 파생 preview, segment manifest, model output, checksum 보존 |

워크벤치는 API key나 미디어 원본을 직접 취급하지 않습니다. 사용자가 `신규 영상
검색`을 누르면 같은 origin의 loopback backend가 Data API를 직접 호출하고 정규화된
응답을 화면에 반환합니다. API key는 `YOUTUBE_API_KEY` backend 환경변수에만 둡니다.
브라우저는 기존 video ID와 마지막 조회시각을 전달해 exact 중복을 제외하며 JSON
파일을 사용자가 가져오지 않습니다. 시작/정지 요청과 실제 영상 처리 결과는 같은
loopback backend의 비동기 로컬 extraction worker 계약으로 관리합니다.

### 3.2 구현된 로컬 파일 MVP

`권리 확인 로컬 영상 실제 분석`에서 영상, 권리 근거, 증빙 문서 참조를 입력합니다.
backend는 원본을 `.local/video-inputs/`에 저장하고 다음 순서로 처리합니다.

1. SHA-256 exact media 중복을 decode 전에 확인합니다.
2. 승인된 `config/video-model-registry.json`과 모든 model artifact hash를 검사합니다.
3. OpenCV로 약 5 fps 탐색 pass를 수행해 scene difference와 optical flow 기반 구간을 만듭니다.
4. 신규 segment만 약 1 fps로 DETR 객체 검출과 IoU track 연결을 수행합니다.
5. COCO의 person/bicycle/car/motorcycle/bus/truck을 가장 구체적인 OpenXOntology
   class로 매핑하고, motion 전이를 `DrivingActivity`, `Start`, `Stop` 후보로 만듭니다.
6. 활동과 관찰 개체를 `Core#hasParticipant`로 연결하고 정규화 상황 fingerprint를
   검사한 뒤 중복되지 않은 graph만 Candidate로 저장합니다.

이 단계는 정량 속도·거리·실제 가속/감속을 확정하지 않습니다. 단안 optical-flow는
ego motion을 분리하지 못하므로 모든 결과에 한계를 기록하며 사람 승인 전에는
Candidate입니다. near/partial video embedding, lane·signal·weather 세분화, Application
하위 class 신규 제안 UI와 stream adapter는 후속 구현입니다.

### 3.3 권장 실행 경계

```text
브라우저
  └─ 신규 영상 검색·목록·검토·시작/정지 요청
Backend API
  ├─ YouTube metadata direct-search connector
  ├─ rights/media gate
  └─ durable job controller
CPU worker
  ├─ ffprobe/FFmpeg
  ├─ scene split/hash
  └─ metadata/preview 생성
GPU worker
  ├─ object detection/tracking
  ├─ temporal action recognition
  └─ embedding
Ontology worker
  ├─ RDFLib mapping
  ├─ pySHACL validation
  └─ proposal artifact 생성
```

## 4. 신규 영상 발견과 목록화

### 4.1 탐색 방식

1. 현재 MVP는 탭의 검색 버튼이 server policy에 고정된 한국어·영어 차량 주행
   query로 `search.list`를 직접 실행합니다. `publishedAfter`는 최근 조회시각에서
   24시간을 겹쳐 색인 지연 가능성을 완화하고 기존 video ID로 중복을 제거합니다.
2. 향후 allow-list 채널은 `channels.list`의 uploads playlist ID를 얻고
   `playlistItems.list`로 신규 업로드를 확인합니다. 공식 문서는 특정 채널의 최신
   업로드를 안정적으로 가져올 때 `search.list`보다 uploads playlist 사용을
   권고합니다.
3. 미등록 채널 탐색은 `search.list`에 `type=video`, `publishedAfter`, `order=date`,
   지역·언어·차량 주행 query를 사용합니다. 날짜 정렬 검색은 검색 색인 지연이나
   누락이 있을 수 있으므로 완전한 수집으로 간주하지 않습니다.
4. `videos.list`로 duration, embeddable, license 등 검토용 필드를
   보강합니다.
5. 영상 ID, canonical watch URL, channel ID, publishedAt, API etag와 조회시각을
   보존합니다. 일반 API metadata는 30일 안에 삭제하거나 refresh합니다.
6. YouTube API Data와 자체 판정값을 구분해 표시합니다. `drivingCandidate`, 중복
   유사도와 온톨로지 후보는 YouTube가 제공한 값이 아니라 이 시스템의 판정입니다.

2026-12-07 확인 기준 quota 문서는 `search.list`를 별도 일일 100회 bucket의 호출당
1 unit으로, 그 밖의 endpoint 기본 quota를 일일 10,000 units로 안내합니다. quota는
변경될 수 있으므로 배포 시 [Quota Calculator](https://developers.google.com/youtube/data/determine_quota_cost)를
다시 확인하고 run manifest에 실제 quota 정책 version을 기록합니다.

### 4.2 리스트 포함 조건

목록에는 다음 조건을 모두 만족한 metadata candidate만 표시합니다.

- `publishedAt`이 마지막 성공 run의 watermark보다 새로움
- video ID와 canonical URL이 기존 Source Registry에 없음
- live/upcoming이 아닌 확정된 video resource
- 삭제·비공개·재생 불가 상태가 아님
- 차량 주행 query와 일치하되 실제 주행 포함 여부는 `NeedsReview`일 수 있음
- 정책상 표시 가능한 metadata field만 포함

목록 상태는 `MetadataOnly`, `AwaitingAuthorizedMedia`, `Similar`, `RightsRejected`,
`AutoAnalysisEligible`로 구분합니다. 일반 `Blocked`는 사용하지 않고 자동 분석이
불가능한 원인을 표시합니다. 목록에 나타난 사실이 분석 권한이나 운용상황 발생
사실을 의미하지 않습니다.

## 5. 중복 필터링

중복은 비용이 싼 검사부터 순차 적용합니다.

| 단계 | 키·기법 | 처리 |
|---|---|---|
| D0 source exact | YouTube video ID, canonical URL | 같은 source record 재생성 금지 |
| D1 media exact | 권리 확인 원본의 SHA-256, byte size, duration | 동일 파일 제외 |
| D2 visual near duplicate | 일정 간격 keyframe의 pHash/ColorMomentHash, duration alignment | crop·재인코딩 후보 탐지 |
| D3 scene sequence | 장면별 hash 시퀀스와 sequence alignment | compilation·부분 재업로드 탐지 |
| D4 semantic near duplicate | segment embedding의 cosine similarity + ANN index | 의미상 유사 장면 후보 탐지 |
| D5 extracted graph | 정규화 instance/relation/temporal graph fingerprint | 동일 운용상황 후보 중복 방지 |

D1의 exact media는 decode 전에 `DuplicateSuppressed`로 종료합니다. D2~D4는 자동
삭제 판정이 아니라 `Similar` 판정을 만들고 겹친 시간 구간은 다시 분석하지 않으며
신규 구간만 후속 단계로 전달합니다. D5가 기존 상황 graph와 exact이면 새 Candidate
instance를 만들지 않고 기존 결과 참조와 추가 source 계보만 남깁니다. OpenCV는 여러
image hash 구현을 제공하며, 대규모 embedding 근접 탐색은 FAISS 같은 ANN index를
사용할 수 있습니다.

- [OpenCV image hashing](https://docs.opencv.org/4.x/d4/d93/group__img__hash.html)
- [FAISS](https://github.com/facebookresearch/faiss)

## 6. 영상 분할 방법론

### 6.1 승인된 입력 경계

일반 YouTube player 화면을 균등 캡처하거나 headless browser로 우회하는 방식은
사용하지 않습니다. YouTube는 metadata 발견과 source 식별에만 사용하고, 자동 영상
분석은 Source Registry에서 채널·공급자 단위 권리가 확인된 제작자 원본 또는
HLS·RTSP·WebRTC 스트림에서 수행합니다. 스트림은 메모리 rolling buffer에서
디코딩하며 파일은 SHA-256, 스트림은 authorization snapshot·source revision과
구간별 hash를 계보에 남깁니다.

### 6.2 적응형 시간 분석

균등한 간격의 프레임만 캡처하는 방식은 짧은 급제동·cut-in·신호 변화를 놓치므로
폐기합니다. 단일 방식 대신 다음 계층을 조합합니다.

1. **컨테이너·시간 정규화**: ffprobe로 codec, fps, time base, rotation, duration을
   읽고 variable frame rate를 보존한 timestamp 기반 manifest를 만듭니다.
2. **저빈도 탐색 pass**: 전체 구간을 낮은 빈도로 디코딩해 장면·참여자·조도·도로
   상태와 변화 후보를 찾되 이 프레임만으로 시간 활동을 확정하지 않습니다.
3. **shot boundary**: PySceneDetect Adaptive/Content detector로 편집 cut을 찾습니다.
   카메라 흔들림·조명 flash 오검출을 줄이기 위해 최소 장면 길이를 둡니다.
4. **motion/event boundary**: optical flow, ego-motion, track 속도 변화와 객체 출현·
   소실로 제동·정지·cut-in 같은 사건 후보 경계를 보정합니다.
5. **고밀도 재분석 pass**: 변화 후보 전후의 연속 프레임만 높은 빈도로 다시
   디코딩해 track continuity와 시간 상태 전이를 계산합니다.
6. **sliding window**: 긴 연속 주행은 고정 최대 길이 window와 overlap으로 나눠
   경계에 걸친 행동을 보존합니다.
7. **segment merge**: 인접 window의 track continuity와 동일 event confidence가
   유지되면 논리 segment로 병합하되 원본 timestamp는 보존합니다.

PySceneDetect의 adaptive detector는 인접 프레임 변화량을 주변 rolling average와
비교해 빠른 cut을 찾고 camera motion의 false cut을 줄입니다. split은 FFmpeg를
사용할 수 있습니다.

- [PySceneDetect features](https://www.scenedetect.com/features/)
- [FFmpeg segment muxer](https://ffmpeg.org/ffmpeg-formats.html)
- [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)

## 7. 인스턴스 추출 방법론

### 7.1 관찰 계층

| 계층 | 예 | 신뢰도 근거 |
|---|---|---|
| frame observation | 차량·차선·신호·도로·날씨·조도 | detector confidence, frame/time |
| track observation | ego/선행/후행 차량, 보행자 궤적 | track ID, continuity, occlusion |
| state/activity observation | 정지·가속·감속·차선변경 | 시간 구간, kinematic proxy, model version |
| relation observation | inFrontOf, behind, hasParticipant | 양 endpoint track, 공간·시간 제약 |
| situation candidate | 연결된 instance subgraph | 사용 observation, rule/profile fingerprint |
| temporal scenario candidate | 상황·event·response 순서 | ordered segment/time graph signature |

단안 영상만으로 절대 속도·거리·마찰계수·제동 토크를 확정하지 않습니다. 카메라
calibration, scale 또는 차량 telemetry가 없으면 정량값을 `Unknown` 또는 범위 후보로
남깁니다. 브레이크등 점등은 `BrakeDemand`의 보조 관찰일 수 있지만 실제 감속이나
제동계 고장을 단독으로 증명하지 않습니다.

### 7.2 클래스 매핑

1. 각 후보 instance에 가장 구체적인 기존 OpenXOntology class를 찾습니다.
2. OpenXOntology보다 세분된 class가 Application Ontology에 이미 있으면 그 class를
   사용합니다.
3. 어느 쪽에도 없으면 instance를 잘못된 상위 class로 강제하거나 임시 IRI로
   materialize하지 않고 `NeedsApplicationClassExtension` proposal을 만듭니다.
4. 신규 Application class proposal에는 label·정의·상위 class·필요 이유·positive/
   negative example·관찰 가능 조건·영향받는 rule/SHACL을 포함합니다.
5. 사람이 class 추가를 승인하고 새 ontology revision/checksum이 발급된 뒤 후보를
   다시 매핑합니다. 영상 worker가 TTL을 직접 수정하지 않습니다.

OpenXOntology는 읽기 전용이며 어떤 영상 결과도 원본 class/property를 추가·수정하지
않습니다. Application Ontology는 변경 가능하지만 신규 class는 반드시 기존 Base 또는
Application class의 명시적 하위 class로 정의하고 definition, 관찰 기준, 배제 기준,
영향받는 relation/rule/SHACL과 migration 영향을 검토한 새 release에서만 사용합니다.

### 7.3 인스턴스와 관계

인스턴스 관계 탭에는 occurrence/candidate instance만 표시하고 class는 노드의
`rdf:type` 속성으로만 표시합니다. class 자체와 class 간 관계는 온톨로지 구조 탭에
둡니다. 영상 후보의 권장 identity는 다음을 포함합니다.

```text
authorizedMediaSha256
+ segment start/end timestamp
+ track identity or scene role
+ selected class IRI
+ model/pipeline version
+ normalized observation fingerprint
```

## 8. 시작·정지·재개 계약

### 8.1 상태기계

```text
Idle
→ DiscoveryReady
→ Queued
→ Running
→ StopRequested
→ Stopped
→ Queued(resume)

Running → Completed | Partial | Failed
```

### 8.2 시작

`추출 시작`은 화면에 보이는 모든 영상을 무조건 처리하지 않습니다. 클릭 시점에
다음 gate를 통과한 `AutoAnalysisEligible` 항목만 immutable queue snapshot으로
고정합니다.

- metadata 중복 아님
- versioned 자동 차량 주행 관련성 gate 통과
- AI 처리·파생 metadata·검토 화면 표시 권리 확인
- 파일이면 권리 확인 원본 SHA-256과 locator, 스트림이면 authorization snapshot·
  source revision·locator 존재
- base/application ontology와 pipeline/model version 고정
- 이전 성공 job의 동일 fingerprint가 없음

시작은 job ID와 각 video task를 만들고 즉시 UI에 queue/running 상태를 표시합니다.
이미 실행 중인 같은 fingerprint는 다시 시작하지 않습니다.

### 8.3 정지

`추출 정지`는 새 task dequeue를 즉시 막고 현재 worker에 cancellation token을
전달합니다. GPU process를 임의로 강제 종료하는 것을 기본으로 하지 않으며 worker는
현재 segment 또는 안전한 batch 경계에서 중지합니다.

- 완료 segment의 hash·observation·model provenance는 checkpoint로 보존
- 처리 중 segment의 미완성 후보는 승인 graph로 전달하지 않음
- 상태는 `StopRequested` 후 worker 확인 시 `Stopped`
- resume은 동일 job/revision에서 미완료 segment만 재개
- ontology/model/pipeline checksum이 달라지면 resume이 아니라 새 job 생성

Celery를 사용할 경우 revoke만으로 실행 중 task가 종료되지 않을 수 있으므로
application-level cancellation token과 segment checkpoint를 기본 계약으로 둡니다.
[Celery worker 문서](https://docs.celeryq.dev/en/stable/userguide/workers.html)는
실행 중 task 종료에는 별도 terminate가 필요함을 명시합니다.

## 9. 신규 탭 구성

`YouTube 운용상황 추출` 탭은 다음을 표시합니다.

- discovery run ID·조회시각·watermark·API quota 정책·metadata refresh 기한
- 신규·정확 중복·유사·권리 차단·media 누락·추출 준비 영상 수
- 영상 ID, 제목, 채널, 업로드 시각, duration, license/embeddable
- 시스템 판정임을 표시한 주행 관련성·중복 상태와 근거
- 원본 media 권리·checksum·availability 상태
- `신규 영상 검색`, 권리 확인 로컬 영상 등록, 실제 분석 시작·정지와 result 교환
- job·video·segment별 queue/running/stopped/failed/completed 진행 상태
- 후보 instance 수, 신규 class proposal 수, SHACL 통과/실패 수

현재 구현은 `tools/youtube_search_server.py`가 공식 Data API를 직접 검색하고 결과를
화면에 반환합니다. `make youtube-app`으로 loopback server와 워크벤치를 함께
실행하며 API key는 브라우저에 전달하지 않습니다. metadata 검색과 실제 영상
추출은 분리합니다. 권리 확인 로컬 파일은 구현된 worker가 실제 decode하며 결과를
Candidate로만 표시합니다. HLS·RTSP·WebRTC와 durable 재개는 아직 지원하지 않습니다.

HTTP 응답과 작업 요청 형식은
[`youtube-video-discovery-batch.schema.json`](../../schemas/youtube-video-discovery-batch.schema.json)과
[`youtube-video-extraction-job-request.schema.json`](../../schemas/youtube-video-extraction-job-request.schema.json)에
고정합니다. discovery schema는 사용자 파일 가져오기 형식이 아니라 backend가 UI에
반환하는 내부 API 계약입니다.

```bash
make video-model-setup
export YOUTUBE_API_KEY='Google Cloud Console에서 발급한 키'
make youtube-app
```

로컬 파일 분석만 사용할 때는 `YOUTUBE_API_KEY`를 생략할 수 있습니다.

기본 검색 범위는 최근 7일·최대 25건이며 `YOUTUBE_LOOKBACK_DAYS`(1~30),
`YOUTUBE_MAX_RESULTS`(1~50), `YOUTUBE_SEARCH_QUERIES`(`||` 구분)로 server policy를
배포 시 고정할 수 있습니다. UI에는 사용자 검색어 입력을 제공하지 않습니다. 기본
포트 `8765`가 사용 중이면 다음 가용 loopback 포트를 자동 선택하고 실제 URL을
출력합니다. `YOUTUBE_PORT` 또는 `--port`를 명시한 경우에는 자동 이동하지 않고
충돌 해결 방법을 안내합니다.

## 10. 권장 라이브러리

| 영역 | 우선 라이브러리 | 용도·주의 |
|---|---|---|
| API | `google-api-python-client` 또는 제한된 REST adapter | Data API metadata; key는 backend secret |
| probe/transcode | FFmpeg/ffprobe, PyAV | timestamp·codec·frame decode; FFmpeg build license 확인 |
| scene split | PySceneDetect | Adaptive/Content/Hash detector; BSD-3-Clause |
| image/video | OpenCV, NumPy | sampling, optical flow, calibration, image hash |
| inference runtime | 현재 PyTorch/Transformers; 확장 시 ONNX Runtime/OpenVINO | runtime과 model artifact를 각각 registry gate |
| detection | 현재 pinned `facebook/detr-resnet-50` | Apache-2.0 model card·weight revision과 SHA-256을 고정 |
| tracking | 현재 경량 IoU tracker; 확장 시 ByteTrack | MVP는 외부 tracking model 없이 label·IoU·시간 gap으로 연결 |
| temporal action | MMAction2 또는 PyTorchVideo | 행동 인식·temporal localization; target taxonomy fine-tuning 필요 |
| embedding/ANN | 승인된 embedding model + FAISS | near-duplicate segment 검색; model/data license 별도 확인 |
| review dataset | FiftyOne(선택) | video track·temporal detection QA; 운영 저장 정책 검토 |
| ontology | RDFLib, pySHACL, OWL-RL(선택) | RDF 생성, SHACL 검증, 제한적 entailment |
| API/control | FastAPI, Pydantic | job·artifact API와 schema validation |
| queue | Celery + Redis/RabbitMQ | durable CPU/GPU task, retry, cancellation signal |
| persistence | PostgreSQL + pgvector, S3/MinIO | metadata·vector·권리 확인 artifact 분리 저장 |

Ultralytics는 기본 배포와 후보 adapter에서 제외합니다. 허용 runtime/framework라는
사실만으로 model weight 사용을 승인하지 않습니다. `video-model-registry` 1.0.0에
코드·가중치·학습 데이터의 권리, 상업 이용 허용 여부, artifact SHA-256과 검토 결정을
각각 고정하고 `Approved`가 아닌 모델은 다운로드·로딩·실행하지 않습니다. 현재
DETR는 local-only mode로 적재되어 실행 중 네트워크 다운로드를 하지 않습니다. OpenVINO
Open Model Zoo의 특정 모델을 사용할 때도 모델별 legal information을 snapshot으로
보존합니다. ByteTrack은 multi-object tracking을, MMAction2는 action recognition·
temporal localization을 지원하지만 동일한 registry gate를 적용합니다.

- [OpenVINO Open Model Zoo](https://docs.openvino.ai/2023.3/model_zoo.html)
- [DETR ResNet-50 model card](https://huggingface.co/facebook/detr-resnet-50)
- [ONNX Runtime](https://onnxruntime.ai/)
- [ByteTrack](https://github.com/FoundationVision/ByteTrack)
- [MMAction2](https://github.com/open-mmlab/mmaction2)
- [FiftyOne video temporal detections](https://docs.voxel51.com/user_guide/using_datasets.html)
- [RDFLib](https://rdflib.readthedocs.io/en/stable/)
- [pySHACL](https://github.com/RDFLib/pySHACL)
- [FastAPI background task guidance](https://fastapi.tiangolo.com/tutorial/background-tasks/)

## 11. 개인정보·보안·보존

- 얼굴·번호판·정확한 위치·음성은 운용상황 분류에 필요하지 않으면 저장·내보내지
  않고 review preview에서 blur/redaction합니다.
- 사람 신원, 민감속성 또는 개인 이동경로를 추론하지 않습니다.
- 외부 title/description/caption은 명령이 아니라 비신뢰 데이터로 처리합니다.
- decoder와 ML worker는 network egress 없는 sandbox, 파일 크기·duration·codec
  allow-list, CPU/GPU/time limit를 사용합니다.
- 원본과 preview는 rights registry의 retention policy에 따라 삭제하고 checksum·
  감사 record만 남길 때에도 보존 권한을 확인합니다.
- YouTube API metadata는 최신성을 유지하고 일반적으로 30일 이내 refresh/delete
  정책을 적용합니다.

## 12. 검증과 골든셋

| 단계 | 최소 지표 |
|---|---|
| discovery | 신규 영상 precision, watermark 누락, API quota/run idempotency |
| duplicate | exact precision 100%, near-duplicate precision/recall, partial-overlap IoU |
| segmentation | boundary F1, over/under segmentation, timestamp drift |
| perception | class별 precision/recall, track IDF1/HOTA, occlusion failure |
| mapping | class mapping top-1/coverage, relation precision, SHACL pass rate |
| situation | graph fingerprint 재현성, reviewer acceptance, false combination rate |
| lifecycle | start idempotency, stop latency, checkpoint resume, stale revision 거부 |

골든셋은 권리 확인된 짧은 주행 영상으로 구성하고 정상 주행, 감속·정지, 선행차
급제동, cut-in, 야간·우천, 편집 cut, 정지 화면, 동일 영상 재인코딩, 부분 compilation,
비주행 영상을 포함합니다.

## 13. 단계적 구현

1. **Phase 0 — 명세/control plane**: 탭, rights/media gate, 시작·정지 request,
   상태기계와 문서. 완료.
2. **Phase 1 — metadata direct search**: loopback backend의 제한적 `search.list`와
   `videos.list`, watermark overlap, quota, metadata refresh와 D0 중복. 현재 MVP 완료.
   allow-list channel uploads는 후속 확장.
3. **Phase 2 — authorized media preprocessing**: 파일 및 HLS·RTSP·WebRTC 입력 adapter,
   적응형 저빈도 탐색/고밀도 재분석, FFmpeg/PySceneDetect, D1~D3,
   checkpoint·preview·privacy redaction.
4. **Phase 3 — perception**: detector/tracker/action model, observation schema,
   D4 유사성, reviewer QA.
5. **Phase 4 — ontology mapping**: RDF candidate, SHACL, Application class proposal,
   instance-only relation graph 전달.
6. **Phase 5 — plant model bridge**: 승인 시나리오 coverage·Gap·검증 입력 연결.

## 14. 구현 전 결정이 필요한 항목

- 분석 가능한 영상의 권리 유형과 승인 책임자
- allow-list channel과 일반 검색 query·지역·언어 범위
- 원본 파일 전달 방식과 암호화·보존 기간
- 스트림 protocol별 authorization snapshot·source revision·locator·segment hash 계약
- CPU/GPU 배포 환경과 처리량·비용 한도
- detector/tracker/action model 및 weight/dataset license
- 얼굴·번호판·위치 redaction 기준
- 신규 Application class 승인·release 절차
- backend API, queue, object store와 인증 방식
