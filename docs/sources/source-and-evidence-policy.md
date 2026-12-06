# 자료원과 증거 정책

## 현재 실행 모드

인터넷·공개자료 자동 탐색은 현재 `Paused`입니다. 앱은 GDELT 등 외부 endpoint에
새 요청을 보내거나 화면 진입만으로 탐색을 시작하지 않습니다. 기존
DiscoveryRun·SourceRecord·후보·승인 revision과 Source Registry 설정은 삭제하거나
무효화하지 않고 감사·가져오기·내보내기·향후 재검토를 위해 보존합니다.

현재 인스턴스 확장의 1차 입력은 revision과 checksum을 고정한
`OPERATIONAL.md` `CatalogDesignSource`입니다. 인터넷 탐색을 재활성화하려면
사용자의 명시적 승인, Source Registry 권리·기술 gate, adapter와 정책 version의
재검토가 필요합니다. 아래 공개자료 adapter 설명은 삭제된 기능이 아니라
재활성화 가능한 보존 capability와 기존 데이터의 의미를 정의합니다.

## MVP 자료원

| 자료원 | 역할 | 온톨로지 배치 | 제한 |
|---|---|---|---|
| GDELT DOC 2.0 기사 메타데이터 | 희귀·신규 상황 발굴 | `NewsArticleMetadata → SituationCandidate` | E0 메타데이터만 저장, 원문·본문 요약·이미지 제외, GDELT 출처 표시 |
| 계약 기사·요약 | 상황 후보 보강 | `LicensedNewsArticle → Claim` | 계약 범위만 저장·처리·표시·내보내기, 현재 Blocked |
| TAAS | 한국 사고 분포·도로·기상 맥락 | `StatisticalObservation` | 집계로 개별 사건·인과 생성 금지 |
| 자동차리콜센터 | 국내 결함·부품·시정조치 | `RecallNotice` | 특정 사고의 원인을 자동 입증하지 않음 |
| NHTSA Complaint | 반복 주장 발굴 | `ReportedClaim` | 공식 사이트 수록과 사실 확정을 구분 |
| NHTSA FARS | 치명 사고 사건 레코드 | `OfficialCrashRecord` | 비치명·물적 사고로 일반화 금지 |
| NHTSA CRSS | 미국 경찰보고 사고 표본 맥락 | `WeightedStatisticalObservation` | 가중치·설계정보 없이 원건수 비교 금지 |
| NHTSA Investigation/Recall | 조사·결함·시정 근거 | `Investigation`, `RecallNotice` | 조사 개시와 결함 확정을 구분 |
| EU CARE | 유럽 사망·부상 사고 통계 | `StatisticalObservation` | 물적 피해만 있는 사고는 범위 밖 |
| EU Safety Gate | 차량 결함·안전경보·조치 | `OfficialRecallAlert` | 사고 빈도 자료로 사용 금지 |

BIGKinds는 별도 계약이나 서면 동의 전 자동 수집·AI 처리 연결 대상에서
제외합니다. 해외 뉴스 검색 메타데이터도 원 언론사 본문 이용권을 대신하지
않습니다.

## 보존된 공개자료 탐색 capability (`Paused`)

`REQ-SRC-003`~`REQ-SRC-004`, `REQ-EVD-004`~`REQ-EVD-008`의 보존된 구현은
재활성화될 경우 Source Registry에서 `enabled`이고 AI 처리·표시·내보내기·보존
권리와 기술 gate를 통과한 모든 자료원을 실행합니다. `Paused` 중에는 eligibility를
표시할 수 있지만 adapter를 실행하지 않습니다. “모든 공개자료”는 웹 전체를 무제한 수집한다는 뜻이
아니라 **registry gate를 통과한 모든 자료원**을 뜻합니다. 매 실행은 상태·시각,
범위 snapshot·서명, 정책·registry version, 계획·성공·실패 자료원, 비활성·권리
미확인·adapter 미구현 등으로 제외된 자료원과 사유, raw·정규화·정규화 제외·
응답 중복·정책 관련·정책 제외·신규·라이브러리 중복·승인제외 건수를
`DiscoveryRun` manifest에 함께 보존합니다.

재활성화 가능한 registry entry 중 adapter가 구현된 것은 인증 키 없이 조회할 수
있는 GDELT DOC 2.0 기사 메타데이터 한 자료원뿐입니다. NHTSA `byVehicle`은 차종 필터를 요구하므로
Planned입니다. GDELT Context·계약 뉴스·일반 웹 검색 backend는 설계상
Planned이지만 권리·backend가 미확정되어 실행이 Blocked됩니다. 한국·유럽 공식
자료원도 권리·식별자·backend가 확정되기 전에는 실행 목록에 포함하지 않습니다.

| 재활성화 가능 registry entry | 공식 API | 안정적인 자료 키 | E-Level | 자동 생성 후보 |
|---|---|---|---|---|
| GDELT DOC 2.0 ArtList | `api/v2/doc/doc` | `gdelt:article:{canonical URL hash}` | E0 | `SituationCandidate` |

| 비-live registry entry | 상태 | 실행 제외 이유 |
|---|---|---|
| NHTSA Complaint/Recall `byVehicle` | Planned | 연식·제조사·모델이 필요한 차종 API이므로 차량 독립 탐색에서 제외 |
| GDELT Context 2.0 | Planned / execution Blocked | snippet 권리와 backend 계약 미확정 |
| 계약 뉴스 | Blocked | 공급자·기사 본문 권리·backend 미확정 |
| 일반 공개 웹 검색 | Blocked | 검색 계약·robots·rate limit·표시 권리 backend gate 미확정 |

재활성화 시 검색 조건은 플랜트 모델과 독립된 `EvidenceDiscoveryScope`에 저장합니다. scope는
관할 `ALL/KR/US/EU`, 언어 `ALL/KO/EN`, `lookbackDays` 1~90, 구동·제동
온톨로지 초점과 `PublicSourceRegistry-v2`만 가지며 차량 연식·제조사·모델을
포함하지 않습니다. 탐색이 활성화된 추천 화면의 첫 진입 때만 로컬 결정정책
에이전트가 온톨로지 용어로 query를 만들고 eligible registry entries를 순차 조회하며,
같은 `EvidenceDiscoveryScope`는 명시적 재탐색 전까지 반복 조회하지 않습니다.
관할은 GDELT `sourcecountry`에 적용하는 매체·출처 국가 필터로, 발행처 범위의
근사치일 뿐 사건 발생지역이나 사건 관할이 아닙니다. 제목만으로 사건 관할
assertion을 생성하지 않습니다. `KR`은 `southkorea`, `US`는 `unitedstates`,
`EU`는 `PublicSourceRegistry-v2`에 고정한 EU-27 회원국의 OR 필터로 확장하고
UK는 제외하며, `ALL`은 국가 필터를 추가하지 않습니다. GDELT country token이
바뀔 수 있다는 점은 known limitation으로 두고 token 목록은 registry query
version과 함께 검토·갱신합니다.
scope가 바뀌면 진행 중 요청과 반복 실행 서명만 무효화하며, 이전 scope에서 만든
SourceRecord와 후보 인스턴스 라이브러리는 보존하고 중복 없는 결과를 누적합니다.
기사 제목에 차종명이 있더라도 SourceRecord의 title 문자열로만 남고 차량 독립
상황 패턴 후보의 고유 속성으로 복사하거나 플랜트 모델 대상으로 해석하지
않습니다. 조회한 원시 응답 중 제목에 구동·제동 정책 용어가 일치한 레코드만 SourceRecord와
후보로 보존합니다. 제외된 응답 본문은 보존하지 않고 `DiscoveryRun`의
`normalizationExcludedRecords`, `responseDuplicateRecords`,
`policyExcludedRecords`로 제외 원인을 구분해 감사합니다.

보존된 adapter 코드는 `api.gdeltproject.org/api/v2/doc/doc`의 HTTPS endpoint만 허용하며
`mode=ArtList`, `format=json`, `sort=datedesc`, `maxrecords<=250`을 사용합니다.
`DeterministicOntologyAwarePlanner`와 `OntologyInstanceDiscovery-v3`는 생성형 AI나
웹 전체 검색이 아니라 registry gate, 독립 검색 범위와 구동·제동 용어를 적용하는
로컬 결정정책입니다. 사용자는 검색어·자료원·결과 수를 직접 고르지 않습니다.

한 실행은 scope에 맞춘 GDELT DOC 요청을 수행하며 최근 90일과 최대 250건을
넘지 않습니다. 직접 `file://`로 연 HTML에서의 호출은 브라우저 CORS 정책과
현재 GDELT 응답 설정에 의존합니다. GDELT의 rate limit, API 가용성·응답 필드·
CORS·운영 정책 변경은 known limitation입니다. HTTP 429는 자동 재시도하지 않고
호출 제한 오류와 최소 6초 후 재탐색 안내를 표시합니다. 현재 local registry
entry는 `rightsStatus=Allowed`이고
`usageRights.aiProcessing`, `displayMetadata`, `exportMetadata`, `retention` 네 값이
모두 true일 때만 실행합니다. 실제 배포 전에는 이 gate와 함께 policy
version·reviewDate·소유자·만료일을 운영 Source Registry 레코드로 고정해야
합니다. 생성형 planner를 추가할 때도 API 키를 HTML에 저장하지 않고 보안 backend에서 권리
gate를 통과한 질의 계획만 반환해야 합니다.

공식 근거: [GDELT Project](https://www.gdeltproject.org/),
[GDELT DOC 2.0 API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/),
[GDELT DOC endpoint](https://api.gdeltproject.org/api/v2/doc/doc),
[GDELT Context 2.0 API](https://blog.gdeltproject.org/announcing-the-gdelt-context-2-0-api/)

Planned NHTSA 어댑터의 공식 참조는
[NHTSA Datasets and APIs](https://www.nhtsa.gov/nhtsa-datasets-and-apis)와
[NHTSA API](https://api.nhtsa.gov/)입니다.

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
레코드를 근거로 O2 candidate `SituationCandidate`를 만들고 OpenXOntology
클래스에는 승인 전 `proposedType`으로 연결합니다. 제목만으로 기사 내용·사건
발생·원인·결함을 입증하거나 모델 파라미터를 결정하지 않습니다.

이 후보들은 Candidate graph의 Application Ontology 인스턴스입니다. 사용자 승인
전에는 승인 revision이나 승인 대상 domain graph를 만들지 않습니다. 승인 뒤에도
OpenXOntology `rdf:type`은 승인 기록이 아니라 별도로 생성된 실제 활동·참여자·
조건 인스턴스에만 부여합니다. 승인 결정은 자료 내용의 사실성·인과·결함을 자동
확정하는 결정과도 구분합니다.

기사 제목에 제동·가속 용어가 있어도 실제 운동학적 반응을 확정하지 않습니다.
구체적 활동이 명시되지 않으면 `VehicleActivity`를 보수적으로 추천하고, 사용자가
현재 OpenXOntology 클래스 중에서 수정한 뒤 승인할 수 있습니다. 위험점수·ASIL·
책임·근본원인은 추천하지 않습니다.

한국 TAAS·자동차리콜센터와 EU CARE·Safety Gate는 승인된 MVP 자료원으로
유지하지만 재활성화 가능한 자동 탐색 adapter 목록에는 아직 포함하지 않습니다. 각 공식 서비스의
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
- 이 fingerprint는 차량 독립 `OperationalSituationPattern`을 식별하며 서로 다른
  개별 사고 occurrence가 같다고 판정하거나 병합하는 키가 아니다.
- 제목만으로 안전하게 구조화하지 못한 frame은 source key를 fingerprint에
  포함한 source-bound 후보로 유지한다.
- 제목·문장 유사도만으로 서로 다른 출처 레코드나 개별 사건을 병합하지 않는다.
- 사용자가 승인 버튼을 누르는 시점에 candidate key, semantic fingerprint와 활성
  승인 인스턴스 중복을 다시 검사한다.
- 승인 시 고유한 `approvalDecisionId`로 불변 승인 record revision과
  `Approved` `ReviewDecision`을 연결하고 승인시각, 선택 클래스와 승인 이유를
  보존한다. 선택 클래스의 `rdf:type`은 승인 기록이 기술하는 별도 domain
  instance에만 만든다.
- 취소는 기존 기록을 삭제하지 않고 이전 결정을 참조하는 `Revoked` 결정을
  추가한다. 재승인은 새 `Approved` 결정과 매핑 revision을 만든다.
- 최신 결정이 `Approved`인 인스턴스만 활성 상태로 계산한다. 최신 결정이
  `Revoked`이면 후보 근거는 보존하되 승인 graph에서 제외한다.
- `DiscoveryRun`, SourceRecord, 후보, 결정 이력과 승인 인스턴스 revision을 JSON으로
  내보낸다. 가져오기는 실행–SourceRecord–후보 계보, 실행 ID 충돌, 결정 ID 충돌,
  승인·취소 교대 사슬, 후보·승인 연결과 fingerprint 중복을 검증한 뒤 전체를
  일괄 병합한다. 로컬 저장 key 간 실패에는 기존값 복원을 시도하지만 브라우저
  저장소의 원자적 트랜잭션으로 간주하지 않는다.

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
SourceArtifact
→ SourceFragment
→ Claim
→ IncidentCase
→ SituationCandidate
→ ReviewDecision
→ ApprovedOperationalSituation
→ ModelElementBinding
→ PlantModelElement
```

이 절은 확장 목표의 공통 계보입니다. 현재 워크벤치는 이에 대응하는
`supportsCandidate`, `supportsApproved`, `approvedAs`와 명시적 모델 바인딩 관계를
사용합니다. 목표 Application Ontology의 각 단계에는 `wasDerivedFrom`, 생성
규칙·모델 버전, 생성시각, 검토상태와
상류·하류 ID를 보존합니다. 정정·철회된 출처는 삭제하지 않고 관련 후보,
승인 상황, 모델 변경 요청과 검증 결과를 `NeedsRevalidation`으로 표시합니다.

## 증거 역할 분리

- `SituationDiscoveryEvidence`: 기사·신고로 상황 후보 발굴
- `IncidentEvidence`: 공식 사건 레코드로 기록된 상태 보강
- `StatisticalContextEvidence`: 집계·표본으로 분포와 맥락 설명
- `DefectMechanismEvidence`: 조사·리콜로 메커니즘 후보 지지
- `CalibrationEvidence`: 시험·측정으로 파라미터 결정
- `ValidationEvidence`: 특정 모델 revision의 적합성 검증

`supportsNeedForRepresentation`, `supportsParameterValue`,
`supportsValidationResult`는 서로 다른 관계로 관리합니다.
