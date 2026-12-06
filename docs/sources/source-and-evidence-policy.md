# 자료원과 증거 정책

## 현재 실행 모드

인터넷·공개자료 자동 탐색은 `REQ-SRC-006`에 따라 정적 UI와 분리한 독립 worker가
담당합니다. 기본 실행은 매일 08:00(Asia/Seoul), GitHub Actions cron으로는 전날
23:00 UTC입니다. 실제 시작은 플랫폼 사정으로 늦어질 수 있으므로 정시 SLA가
아닌 현지 날짜별 “매일 아침 한 번”으로 정의합니다. 정적 UI는 외부 endpoint를
직접 호출하지 않고 worker가 만든 immutable `ontology-discovery-proposal-batch`
JSON artifact를 사용자가 내려받아 가져옵니다.

revision과 checksum을 고정한 `OPERATIONAL.md` 및 추가 `CatalogDesignSource`는
분류체계 설계 입력이고, 일일 탐색 artifact는 외부 occurrence·상황 후보 입력입니다.
두 계보를 섞지 않습니다. 기존 DiscoveryRun·SourceRecord·후보·승인 revision도
삭제하지 않고 새 batch와 중복·유사성을 비교하는 감사 기준으로 보존합니다.

## MVP 자료원

| 자료원 | 역할 | 온톨로지 배치 | 제한 |
|---|---|---|---|
| GDELT DOC 2.0 기사 메타데이터 | 희귀·신규 상황 발굴 | `NewsArticleMetadata → OntologyCandidateProposal` | **Live**; E0 6개 메타데이터만 저장, 원문·본문 요약·이미지 제외, GDELT 출처 표시 |
| 계약 기사·요약 | 상황 후보 보강 | `LicensedNewsArticle → Claim` | 계약 범위만 저장·처리·표시·내보내기, 현재 Blocked |
| TAAS | 한국 사고 분포·도로·기상 맥락 | `StatisticalObservation` | **Planned**; 인증·권리·parser gate 전 실행 금지, 집계로 개별 사건·인과 생성 금지 |
| 자동차리콜센터 | 국내 결함·부품·시정조치 | `RecallNotice` | 특정 사고의 원인을 자동 입증하지 않음 |
| NHTSA Complaint | 반복 주장 발굴 | `ReportedClaim` | **Planned**; 차량 독립 adapter gate 전 실행 금지, 공식 사이트 수록과 사실 확정을 구분 |
| NHTSA FARS | 치명 사고 사건 레코드 | `OfficialCrashRecord` | 비치명·물적 사고로 일반화 금지 |
| NHTSA CRSS | 미국 경찰보고 사고 표본 맥락 | `WeightedStatisticalObservation` | 가중치·설계정보 없이 원건수 비교 금지 |
| NHTSA Investigation/Recall | 조사·결함·시정 근거 | `Investigation`, `RecallNotice` | 조사 개시와 결함 확정을 구분 |
| EU CARE | 유럽 사망·부상 사고 통계 | `StatisticalObservation` | **Planned**; 집계 dashboard/API gate 필요, 물적 피해만 있는 사고는 범위 밖 |
| EU Safety Gate | 차량 결함·안전경보·조치 | `OfficialRecallAlert` | **Planned**; weekly XML parser·식별자 gate 필요, 사고 빈도 자료로 사용 금지 |

BIGKinds는 별도 계약이나 서면 동의 전 자동 수집·AI 처리 연결 대상에서
제외합니다. 해외 뉴스 검색 메타데이터도 원 언론사 본문 이용권을 대신하지
않습니다.

## YouTube metadata와 미디어 권리

YouTube는 기존 일일 뉴스 탐색과 분리된 direct-search 자료원으로 관리합니다.
사용자가 JSON 파일을 반입하지 않고 UI에서 검색을 실행하면 loopback backend가
공식 Data API를 호출하고 `youtube-video-discovery-batch` 형식의 HTTP 응답을 UI에
직접 전달합니다. metadata는 신규 후보의 식별·목록화에만 사용하며,
시청각 콘텐츠를 분석 파일로 다운로드·가져오기·백업·캐시하지 않습니다. 실제
프레임 처리는 제작자 제공·조직 소유·별도 라이선스 또는 YouTube 사전 서면 승인이
확인된 원본에 한정합니다. Creative Commons metadata나 embeddable 상태만으로
분석·파생물·개인정보 처리 권리가 모두 확보됐다고 보지 않습니다.

다음 두 레코드는 분리합니다.

- `YouTubeVideoMetadataRecord`: video/channel ID, 제목, 업로드 시각, duration,
  license/embeddable, API etag·조회시각·watermark·refresh 기한
- `AuthorizedVideoAsset`: 권리 유형·승인자·허용 처리·보존 정책, 원본 locator,
  SHA-256, byte size·duration과 연결 metadata ID

검색 응답의 description은 주행·비주행 metadata 후보 판정 중 메모리에서만 사용하고
UI 응답·로컬 저장소·job request에는 보존하지 않습니다.

metadata-only 후보는 신규·유사 목록에 표시할 수 있지만 영상 추출을 시작할 수
없습니다. video ID·canonical URL exact 중복은 자동 제외하고 image/scene/embedding
유사성은 `Similar`로만 표시합니다. 일반 API metadata는 정책에 맞춰 30일 이내
refresh/delete하며 원본·preview·observation은 별도 rights registry 보존 정책을
따릅니다. 상세 계약은 [YouTube 운용상황 추출 전략](../video/youtube-operational-instance-extraction.md)에
정의합니다.

자동 분석 source는 제작자 원본 파일 또는 권리 확인 HLS·RTSP·WebRTC endpoint로
제한합니다. 일반 YouTube player의 화면 캡처·headless browser·비공식 download는
등록하지 않습니다. 파일은 SHA-256을, live/on-demand stream은 권리 snapshot·source
revision·endpoint와 처리한 구간별 hash를 남깁니다. source-level 권리가 유효한
동안에는 영상별 사람 검토 없이 Candidate 추출을 실행할 수 있지만 Approved graph와
플랜트 모델을 자동 변경하지 않습니다.

허가 media는 `authorized-video-source` 1.0.0으로 등록하고 실제 URL·credential 대신
보호된 locator 참조만 교환 artifact에 기록합니다. 분석 모델은 별도
`video-model-registry`에서 코드·가중치·학습 데이터 권리와 상업 이용 가능 여부를
검증합니다. Ultralytics와 검토되지 않은 AGPL/GPL·상용 전용 구성요소는 기본 배포에
포함하지 않으며, 승인되지 않은 모델 artifact는 자동 다운로드하지 않습니다.

API key는 `YOUTUBE_API_KEY` backend 환경변수로만 주입합니다. 검색어는 versioned
server policy가 생성하며 UI에 검색어 입력란을 두지 않습니다. backend는
`127.0.0.1`에만 bind하고 허용된 `youtube.googleapis.com` HTTPS endpoint로만
접속하며 redirect host, 응답 크기와 timeout을 검증합니다.

## 독립 일일 탐색 capability

“모든 공개자료”는 웹 전체를 무제한 수집한다는 뜻이 아니라 **Source Registry에서
`enabled`이고 AI 처리·표시·메타데이터 내보내기·보존 권리와 기술 gate를 통과한
모든 자료원**을 뜻합니다. 현재 live registry entry는 인증 키 없이 메타데이터를
조회하는 GDELT DOC 2.0 하나입니다. 매 실행은 상태·시각, 범위 snapshot·서명,
agent·정책·registry·ontology version, 계획·성공·실패 자료원, 제외 자료원과 사유,
raw·정규화·정규화 제외·응답 중복·정책 관련·정책 제외·신규·exact·similar 건수를
`DiscoveryRun` manifest에 보존합니다.

| live registry entry | 공식 API | 안정적인 자료 키 | E-Level | 자동 생성 후보 |
|---|---|---|---|---|
| GDELT DOC 2.0 ArtList | `api/v2/doc/doc` | `gdelt:article:{canonical URL hash}` | E0 | `OntologyCandidateProposal` |

| 비-live registry entry | 상태 | 실행 제외 이유 |
|---|---|---|
| NHTSA Complaint/Recall 및 datasets | Planned | 차량 독립 식별·field mapping·rate/usage gate 미완료 |
| EU Safety Gate weekly alerts | Planned | product alert와 실제 occurrence의 분리, 안정 식별자·XML parser gate 미완료 |
| TAAS·한국 공공데이터 | Planned | 인증 key, 이용조건, 집계 단위·field version gate 미완료 |
| EU CARE | Planned | 집계·dashboard 자료의 안정적 export와 통계 역할 mapping gate 미완료 |
| GDELT Context 2.0 | Planned / execution Blocked | snippet 권리와 backend 계약 미확정 |
| 계약 뉴스 | Blocked | 공급자·기사 본문 권리·backend 미확정 |
| 일반 공개 웹 검색 | Blocked | 검색 계약·robots·rate limit·표시 권리 backend gate 미확정 |

검색 조건은 플랜트 모델과 독립된 `EvidenceDiscoveryScope`에 저장합니다. scope는
관할 `ALL/KR/US/EU`, 언어 `ALL/KO/EN`, `lookbackDays` 1~90, 구동·제동
온톨로지 초점과 registry version만 가지며 차량 연식·제조사·모델을 포함하지
않습니다. worker는 `scopeSignature + Asia/Seoul localDate + policyVersion`을
idempotency key로 사용해 같은 날 같은 정책의 중복 실행을 차단하고 수동 실행에도
동일 규칙을 적용합니다.
관할은 GDELT `sourcecountry`에 적용하는 매체·출처 국가 필터로, 발행처 범위의
근사치일 뿐 사건 발생지역이나 사건 관할이 아닙니다. 제목만으로 사건 관할
assertion을 생성하지 않습니다. `KR`은 `southkorea`, `US`는 `unitedstates`,
`EU`는 `PublicSourceRegistry-v2`에 고정한 EU-27 회원국의 OR 필터로 확장하고
UK는 제외하며, `ALL`은 국가 필터를 추가하지 않습니다. GDELT country token이
바뀔 수 있다는 점은 known limitation으로 두고 token 목록은 registry query
version과 함께 검토·갱신합니다.
scope가 바뀌어도 이전 scope에서 만든 SourceRecord와 후보 라이브러리는 보존하고
중복 없는 결과를 누적합니다.
기사 제목에 차종명이 있더라도 SourceRecord의 title 문자열로만 남고 차량 독립
상황 패턴 후보의 고유 속성으로 복사하거나 플랜트 모델 대상으로 해석하지
않습니다. 조회한 원시 응답 중 제목에 구동·제동 정책 용어가 일치한 레코드만 SourceRecord와
후보로 보존합니다. 제외된 응답 본문은 보존하지 않고 `DiscoveryRun`의
`normalizationExcludedRecords`, `responseDuplicateRecords`,
`policyExcludedRecords`로 제외 원인을 구분해 감사합니다.

live adapter는 `api.gdeltproject.org/api/v2/doc/doc`의 HTTPS endpoint만 허용하며
`mode=ArtList`, `format=json`, `sort=datedesc`, `maxrecords<=250`을 사용합니다.
탐색 policy는 registry gate, 독립 검색 범위와 구동·제동 온톨로지 용어를 적용하며
사용자는 검색어·자료원·결과 수를 직접 고르지 않습니다.

한 실행은 scope에 맞춘 GDELT DOC 요청을 수행하며 최근 90일과 최대 250건을
넘지 않습니다. GDELT의 rate limit, API 가용성·응답 필드·운영 정책 변경은 known
limitation입니다. HTTP 429와 timeout은 제한된 backoff 뒤 manifest의 실패 사유로
남깁니다. registry entry는 `rightsStatus=Allowed`이고
`usageRights.aiProcessing`, `displayMetadata`, `exportMetadata`, `retention` 네 값이
모두 true일 때만 실행합니다. 실제 배포 전에는 이 gate와 함께 policy
version·reviewDate·소유자·만료일을 운영 Source Registry 레코드로 고정해야
합니다. API key가 필요한 자료원을 추가해도 key는 CI secret으로만 주입하고 HTML,
로그, artifact, 저장소에는 기록하지 않습니다.

worker egress는 registry allowlist의 HTTPS endpoint로 제한합니다. redirect host,
응답 크기·시간·호출 빈도와 허용 필드를 검증하고, 외부 HTML·스크립트·명령·문장
속 지시는 데이터로만 취급하여 실행하지 않습니다. worker는 main branch,
온톨로지·승인 graph·플랜트 모델 파일을 수정하지 않고 proposal artifact만 생성합니다.
에이전트 자체가 전날 제안했다는 사실만으로 semantic fingerprint를 승인된 기존
인스턴스로 취급하지 않습니다. 정확 중복 판정은 워크벤치에서 내보낸 검토 라이브러리를
`--known-library`로 명시한 경우에만 그 승인·보존 인스턴스를 기준으로 수행합니다.
그 피드백이 없더라도 결정적 candidate ID와 UI 병합이 같은 후보 노드에 새
SourceRecord를 연결하므로, 내려받지 않은 전날 artifact 때문에 이후 근거가 영구
억제되지 않습니다.

공식 근거: [GDELT Project](https://www.gdeltproject.org/),
[GDELT DOC 2.0 API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/),
[GDELT DOC endpoint](https://api.gdeltproject.org/api/v2/doc/doc),
[GDELT Context 2.0 API](https://blog.gdeltproject.org/announcing-the-gdelt-context-2-0-api/)

Planned NHTSA 어댑터의 공식 참조는
[NHTSA Datasets and APIs](https://www.nhtsa.gov/nhtsa-datasets-and-apis)와
[NHTSA API](https://api.nhtsa.gov/)입니다.

Planned 한국·유럽 어댑터의 공식 참조는
[TAAS 연계 도로교통공단 교통사고 API](https://www.data.go.kr/data/15124959/openapi.do),
[공공데이터포털 교통사고 정보 API](https://www.data.go.kr/data/15058087/openapi.do),
[EU Safety Gate](https://ec.europa.eu/safety-gate/),
[Safety Gate Alerts](https://ec.europa.eu/safety-gate-alerts/screen/home),
[Safety Gate weekly XML](https://ec.europa.eu/safety-gate-alerts/api/download/weeklyReport/list/xml/en),
[EU CARE database](https://road-safety.transport.ec.europa.eu/european-road-safety-observatory/methodology-and-research/care-database_en)입니다.
공식 링크가 있다는 사실만으로 live gate를 통과한 것으로 보지 않습니다.

`SourceRecord`에는 provider(GDELT), canonical article URL, query URI, 검색시각,
title, domain, language, sourcecountry, seendate,
`discoveryRunId`, planner 종류·정책, `EvidenceDiscoveryScope` 서명, 레코드별
일치 용어와 후보 포함 이유를 보존합니다. 연결된 자동 후보에는 집계된 정책
용어, 제안 클래스와
매핑 이유, candidate key, semantic fingerprint, 생성 정책과 생성 이유를
보존합니다. GDELT 응답의 허용 6개 필드 외 값(예: `socialimage`)과 원 출판사의
기사 원문·본문 요약·이미지는 추출·저장·표시·내보내지 않습니다. article URL은
원 출판사 페이지로 연결하되 해당 출판사의 본문 이용권을 GDELT 메타데이터 이용권으로
간주하지 않습니다. 화면과 JSON에는 GDELT 제공 사실을 표시합니다.
공개 API라도 호출 빈도·가용성·응답 형식과 이용 조건은 Source Registry gate에서
관리해야 합니다.

GDELT 레코드는 기사 제목·URL과 발행 메타데이터를 발견한 E0/O1 discovery
`NewsArticleMetadata`입니다. 자동화는 제목에 구동·제동 정책 용어가 일치한
레코드를 근거로 O2 `OntologyCandidateProposal(candidateKind=SituationCandidate)`을 만들고 OpenXOntology
클래스에는 승인 전 `proposedType`으로 연결합니다. 제목만으로 기사 내용·사건
발생·원인·결함을 입증하거나 모델 파라미터를 결정하지 않습니다.

이 후보들은 Candidate graph의 `OntologyCandidateProposal`입니다. worker는 기존
SourceRecord·후보·승인 인스턴스와 비교해 `New`, `Exact`, `Similar`를 구분합니다.
canonical URL/source key 중복은 새 SourceRecord를 만들지 않고 exact semantic
fingerprint는 새 후보를 만들지 않고 기존 후보에 근거만 연결합니다. `Similar`는
동일하지 않은 class·frame·factor 차이와 관련 인스턴스를 보존하며 자동 병합하지
않습니다.

제안 전에는 현재 Base/Application Ontology checksum에서 class 존재·상속 경로,
OWL restriction·disjointness·domain/range·cardinality, Application relation role와
closed-world profile compatibility를 검사합니다. 결과는 `Eligible`, `NeedsMapping`,
`Inconsistent`, `InsufficientEvidence` 중 하나이며 `Unknown`을 통과로 바꾸지
않습니다. 제어 요구와 관찰된 반응을 같은 사실로 단정하지 않고 불가 제한과 결손
정보를 제안에 함께 표시합니다.

proposal batch는 DiscoveryRun, 허용 필드의 SourceRecord, 신규성·유사성,
제안 class·relation, restriction check, ontology·rule·agent checksum과 transfer
진단을 포함합니다. 사용자가 artifact JSON을 정적 워크벤치로 가져오면 batch 전체의
schema·계보·checksum·stale snapshot을 검증한 뒤 원자적으로 병합합니다. 하나라도
유효하지 않으면 기존 라이브러리를 바꾸지 않습니다.

사용자 승인 전에는 승인 revision이나 승인 대상 domain graph를 만들지 않습니다.
`Eligible`이며 fingerprint와 ontology snapshot이 그대로인 후보에만
`ApprovedForTransfer`를 허용하고 승인 mapping과 `OperationalCandidateTransfer`를
함께 저장합니다. 기존 relation profile을 만족하는 subgraph가 있을 때만 기존 관계
추론 상황에 연결하며, 관계 assertion이나 제약이 불충분하면
`NoEligibleRelationSubgraph`를 기록합니다. 자동 factor·relation·상황 조합,
위험평가와 플랜트 모델 변경은 금지합니다. 승인 뒤에도 OpenXOntology `rdf:type`은
승인 기록이 아니라 별도로 생성된 실제 활동·참여자·조건 인스턴스에만 부여합니다.

기사 제목에 제동·가속 용어가 있어도 실제 운동학적 반응을 확정하지 않습니다.
구체적 활동이 명시되지 않으면 `VehicleActivity`를 보수적으로 추천하고, 사용자가
현재 OpenXOntology 클래스 중에서 수정한 뒤 승인할 수 있습니다. 위험점수·ASIL·
책임·근본원인은 추천하지 않습니다.

한국 TAAS·자동차리콜센터와 EU CARE·Safety Gate는 승인된 MVP 자료원으로
유지하지만 현재 live 자동 탐색 adapter 목록에는 아직 포함하지 않습니다. 각 공식 서비스의
API 키·이용 신청, 안정적인 레코드 식별자, 필드 version과 표시·보존 조건을
Source Registry에서 확정한 뒤 동일한 어댑터 계약으로 추가합니다.

## 소스·후보 중복 방지와 승인 이력

- 동일한 query URI의 탐색 계획은 한 실행에서 한 번만 수행한다.
- API 응답과 모든 eligible registry entry 작업에서 같은 `sourceKey`는 한 번만
  `SourceRecord`로 만든다.
- `sourceKey`가 다르더라도 canonical article URL이 같으면 중복 소스로
  제외한다.
- MVP candidate key는 versioned `SituationFrame-v1`의 후보 종류·제안 클래스·
  상황·요구·반응·구성품 계열로 만든 결정적 fingerprint이다. 같은 key는 다시
  만들지 않는다.
- 이 구조화 frame이 모두 같은 상황 패턴이면 새 패턴 노드 대신 새
  SourceRecord에서 기존 후보로 `supportsCandidate` 근거를 추가하되, 서로 다른
  canonical article URL과 SourceRecord는 각각 보존한다.
- 완전히 같지는 않지만 class·frame·factor가 유사한 후보는 `Similar`로 별도
  보존하고 차이와 관련 기존 인스턴스를 표시하며 자동 병합하지 않는다.
- 이 fingerprint는 차량 독립 `OperationalSituationPattern`을 식별하며 서로 다른
  개별 사고 occurrence가 같다고 판정하거나 병합하는 키가 아니다.
- 제목만으로 안전하게 구조화하지 못한 frame은 source key를 fingerprint에
  포함한 source-bound 후보로 유지한다.
- 제목·문장 유사도만으로 서로 다른 출처 레코드나 개별 사건을 병합하지 않는다.
- 사용자가 승인 버튼을 누르는 시점에 candidate key, semantic fingerprint,
  ontology snapshot과 활성 transfer 중복을 다시 검사한다.
- 승인 시 고유한 `approvalDecisionId`로 `ApprovedForTransfer` `ReviewDecision`과
  불변 `OperationalCandidateTransfer`를 연결하고 승인시각, 선택 클래스와 승인
  이유를 보존한다. 두 record는 함께 검증·저장하며 한쪽이 실패하면 둘 다
  무변경으로 되돌린다.
- 취소는 기존 기록을 삭제하지 않고 이전 결정을 참조하는 `Revoked` 결정을
  추가한다. 재승인은 새 `ApprovedForTransfer` 결정과 매핑 revision을 만든다.
- 최신 결정이 `ApprovedForTransfer`인 인스턴스만 활성 상태로 계산한다. 최신 결정이
  `Revoked`이면 후보 근거는 보존하되 승인 graph에서 제외한다.
- `DiscoveryRun`, SourceRecord, 후보, consistency check, 결정 이력과 transfer revision을 JSON으로
  내보낸다. 가져오기는 실행–SourceRecord–후보 계보, 실행 ID 충돌, 결정 ID 충돌,
  승인·취소 교대 사슬, 후보–transfer 연결과 fingerprint 중복을 검증한 뒤 전체를
  일괄 병합한다. proposal batch 검증이나 transfer 저장이 실패하면 기존 작업공간을
  변경하지 않는다.

## Source Registry 필수 항목

```text
sourceId
name / agency / jurisdiction
enabled / adapterStatus / inclusionOrExclusionReason
accessMethod
datasetVersion / snapshotDate / contentHash
unitOfAnalysis / observationPeriod / coverage
usageRights
fullTextStorage / AIProcessing / display / export / retention
knownLimitations
evidenceRole / E-Level
owner / reviewDate / expiryDate
```

## 공통 계보

```text
DailyAgentRun
→ SourceRecord
→ OntologyCandidateProposal
→ OntologyConsistencyCheck
→ ApprovedForTransfer ReviewDecision
→ OperationalCandidateTransfer
→ LinkedExistingSituation | NoEligibleRelationSubgraph
```

현재 일일 탐색 수직 계보입니다. 별도의 장기 확장 계보인
`SourceArtifact → Claim → IncidentCase → ApprovedOperationalSituation →
ModelElementBinding`은 본문 이용권과 사건 확인 근거를 갖춘 후속 단계로 남습니다.
각 단계에는 `wasDerivedFrom`, 생성 규칙·모델 버전, 생성시각, 검토상태와 상·하류
ID를 보존합니다. 정정·철회된 출처는 삭제하지 않고 관련 후보와 transfer를
`NeedsRevalidation`으로 표시합니다.

## 증거 역할 분리

- `SituationDiscoveryEvidence`: 기사·신고로 상황 후보 발굴
- `IncidentEvidence`: 공식 사건 레코드로 기록된 상태 보강
- `StatisticalContextEvidence`: 집계·표본으로 분포와 맥락 설명
- `DefectMechanismEvidence`: 조사·리콜로 메커니즘 후보 지지
- `CalibrationEvidence`: 시험·측정으로 파라미터 결정
- `ValidationEvidence`: 특정 모델 revision의 적합성 검증

`supportsNeedForRepresentation`, `supportsParameterValue`,
`supportsValidationResult`는 서로 다른 관계로 관리합니다.
