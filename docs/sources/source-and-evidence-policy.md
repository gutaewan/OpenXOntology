# 자료원과 증거 정책

## MVP 자료원

| 자료원 | 역할 | 온톨로지 배치 | 제한 |
|---|---|---|---|
| 허가 기사·요약·메타데이터 | 희귀·신규 상황 발굴 | `NewsArticle → Claim` | 계약 범위만 저장·처리·표시·내보내기 |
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

## 현재 라이브 공개자료 어댑터

`REQ-SRC-003`, `REQ-EVD-004`~`REQ-EVD-008`의 현재 구현은 Source Registry에서
`enabled`이고 AI 처리·표시·내보내기·보존 권리와 기술 gate를 통과한 모든
자료원을 실행합니다. “모든 공개자료”는 웹 전체를 무제한 수집한다는 뜻이
아니라 **registry gate를 통과한 모든 자료원**을 뜻합니다. 매 실행은 상태·시각,
범위 snapshot·서명, 정책·registry version, 계획·성공·실패 자료원, 비활성·권리
미확인·adapter 미구현 등으로 제외된 자료원과 사유, raw·정규화·정규화 제외·
응답 중복·정책 관련·정책 제외·신규·라이브러리 중복·승인제외 건수를
`DiscoveryRun` manifest에 함께 보존합니다.

현재 live registry는 인증 키 없이 조회할 수 있는 아래 NHTSA 두 자료원뿐입니다.
한국·유럽 자료원과 허가 뉴스는 승인된 목표 범위이지만 권리·식별자·adapter가
확정되기 전에는 실행 목록에 포함하지 않습니다.

| registry entry | 공식 API | 안정적인 자료 키 | E-Level | 자동 생성 후보 |
|---|---|---|---|---|
| NHTSA Consumer Complaint | `complaints/complaintsByVehicle` | `nhtsa:complaint:{ODI number}` | E1 | `SituationCandidate` |
| NHTSA Safety Recall | `recalls/recallsByVehicle` | `nhtsa:recall:{campaign number}` | E4 | `DefectMechanismCandidate` |

검색 조건은 플랜트 모델과 독립된 `EvidenceDiscoveryScope`에 저장합니다. 현재
NHTSA `byVehicle` API용 연식·제조사·모델은 source query filter이며
`PlantModelTargetProfile`이나 모델 revision을 고정하지 않습니다. 추천 화면 첫
진입 때 로컬 결정정책 에이전트가 eligible registry entries를 순차 조회하고,
같은 `EvidenceDiscoveryScope`는 명시적 재탐색 전까지 반복 조회하지 않습니다.
scope가 바뀌면 진행 중 요청과 반복 실행 서명만 무효화하며, 이전 scope에서 만든
SourceRecord와 후보 인스턴스 라이브러리는 보존하고 중복 없는 결과를 누적합니다.
차량 필터는 각 SourceRecord의 query provenance로 남지만 차량 독립 상황 패턴
후보의 고유 속성으로 복사하거나 플랜트 모델 대상 차량으로 해석하지 않습니다.
조회한 원시 응답 중 구동·제동 정책 용어가 일치한 레코드만 SourceRecord와
후보로 보존합니다. 제외된 응답 본문은 보존하지 않고 `DiscoveryRun`의
`normalizationExcludedRecords`, `responseDuplicateRecords`,
`policyExcludedRecords`로 제외 원인을 구분해 감사합니다.

현재 코드는 `api.nhtsa.gov`의 위 검색·상세 경로만 허용합니다.
`DeterministicOntologyAwarePlanner`와 `OntologyInstanceDiscovery-v2`는 생성형 AI나
웹 전체 검색이 아니라 registry gate, 독립 검색 범위와 구동·제동 용어를 적용하는
로컬 결정정책입니다. 이 슬라이스는 차종 단위 조회만 수행하고 bulk VIN 조회는
제공하지 않습니다.

한 실행은 Complaint와 Recall 두 요청을 순차 수행합니다. 직접 `file://`로 연
HTML에서의 호출은 브라우저 CORS 정책과 현재 NHTSA 응답 설정에 의존합니다.
NHTSA의 자동 traffic rate control, API 가용성·응답 필드·CORS·운영 정책 변경은
known limitation입니다. 현재 local registry entry는 `rightsStatus=Allowed`이고
`usageRights.aiProcessing`, `displaySummary`, `exportMetadata`, `retention` 네 값이
모두 true일 때만 실행합니다. 실제 배포 전에는 이 gate와 함께 policy
version·reviewDate·소유자·만료일을 운영 Source Registry 레코드로 고정해야
합니다. 생성형
planner를 추가할 때도 API 키를 HTML에 저장하지 않고 보안 backend에서 권리
gate를 통과한 질의 계획만 반환해야 합니다.

공식 근거: [NHTSA Datasets and APIs](https://www.nhtsa.gov/nhtsa-datasets-and-apis),
[NHTSA API Use Policy](https://api.nhtsa.gov/)

`SourceRecord`에는 기관·관할, 자료 유형, 레코드 ID, 상세 API URL·query URI,
검색시각, 검색 차종, 발생·접수일 또는 보고일, 구성품, 공개 요약,
`discoveryRunId`, planner 종류·정책, `EvidenceDiscoveryScope` 서명, 레코드별
일치 용어와 후보 포함 이유를 보존합니다. 연결된 자동 후보에는 집계된 정책
용어, 제안 클래스와
매핑 이유, candidate key, semantic fingerprint, 생성 정책과 생성 이유를
보존합니다. NHTSA 신고 응답의 VIN 필드는
후보로 추출하거나 지속
저장·표시·내보내지 않으며, 공개 요약의 17자리 VIN 형식, 이메일과 미국
전화번호 패턴을 마스킹합니다. 이름·주소·국제
전화번호 등 탐지하지 못할 수 있는 형식은 승인 전에 사람이 검토해야 합니다.
공개 API라도 호출 빈도·가용성·응답 형식과 이용 조건은 Source Registry gate에서
관리해야 합니다.

Complaint는 공식 사이트에 수록된 소비자 신고이지만 내용 자체는 E1
`ReportedClaim`입니다. 자동화는 이 중 구동·제동 정책 용어가 일치하는 관련
레코드를 근거로 `SituationCandidate`를 만들고
OpenXOntology 클래스에는 승인 전 `proposedType`으로 연결합니다. Recall은
E4 `DefectMechanismEvidence`이며 `DefectMechanismCandidate`를 만들 수 있지만
특정 사고 원인을 자동 입증하거나 모델 파라미터를 결정하지 않습니다.

이 후보들은 Candidate graph의 Application Ontology 인스턴스입니다. 사용자 승인
전에는 선택한 OpenXOntology 클래스의 승인된 `rdf:type`,
`ApprovedOperationalSituation` 또는 `ApprovedOntologyInstance`를 만들지
않습니다. 승인 결정은 자료 내용의 사실성·인과·결함을 자동 확정하는 결정과도
구분합니다.

제동 페달 입력이나 “정지하지 못함”만 확인된 신고에는 실제 속도 감소를 뜻하는
`Decelerate`를 자동 추천하지 않습니다. 구체적 활동이 명시되지 않으면
`VehicleActivity`를 보수적으로 추천하고, 사용자가 현재 OpenXOntology 클래스
중에서 수정한 뒤 승인할 수 있습니다. 위험점수·ASIL·책임·근본원인은 추천하지
않습니다.

한국 TAAS·자동차리콜센터와 EU CARE·Safety Gate는 승인된 MVP 자료원으로
유지하지만 현재 라이브 자동 탐색 어댑터에는 포함하지 않습니다. 각 공식 서비스의
API 키·이용 신청, 안정적인 레코드 식별자, 필드 version과 표시·보존 조건을
Source Registry에서 확정한 뒤 동일한 어댑터 계약으로 추가합니다.

## 소스·후보 중복 방지와 승인 이력

- 동일한 query URI의 탐색 계획은 한 실행에서 한 번만 수행한다.
- API 응답과 모든 eligible registry entry 작업에서 같은 `sourceKey`는 한 번만
  `SourceRecord`로 만든다.
- `sourceKey`가 다르더라도 canonical 공식 상세 URI가 같으면 중복 소스로
  제외한다.
- MVP candidate key는 versioned `SituationFrame-v1`의 후보 종류·제안 클래스·
  상황·요구·반응·구성품 계열로 만든 결정적 fingerprint이다. 같은 key는 다시
  만들지 않는다.
- 이 구조화 frame이 모두 같은 상황 패턴이면 새 패턴 노드 대신 새
  SourceRecord에서 기존 후보로 `supportsCandidate` 근거를 추가하되, 서로 다른 ODI 등 공식 ID와 SourceRecord는
  각각 보존한다.
- 이 fingerprint는 차량 독립 `OperationalSituationPattern`을 식별하며 서로 다른
  개별 사고 occurrence가 같다고 판정하거나 병합하는 키가 아니다.
- Recall 메커니즘과 안전하게 구조화하지 못한 frame은 source key를 fingerprint에
  포함한 source-bound 후보로 유지한다.
- 요약문 유사도만으로 서로 다른 공식 레코드나 개별 사건을 병합하지 않는다.
- 사용자가 승인 버튼을 누르는 시점에 candidate key, semantic fingerprint와 활성
  승인 인스턴스 중복을 다시 검사한다.
- 승인 시 고유한 `approvalDecisionId`로 불변 승인 인스턴스 revision과
  `Approved` `ReviewDecision`을 연결하고 승인시각, 선택 클래스와 승인 이유를
  보존한다. 이때만 선택 클래스의 승인된 `rdf:type`을 만든다.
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
