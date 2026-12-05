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

`REQ-EVD-004`~`REQ-EVD-006`의 현재 구현은 인증 키 없이 조회할 수 있는 NHTSA
공식 API를 사용합니다. 사용자가 공개자료 검색조건을 입력하지 않고 플랜트
모델의 미국 차량 discovery profile(연식·제조사·모델)을 설정하면, 추천 화면
첫 진입 때 로컬 결정정책 에이전트가 Complaint와 Recall을 순차 조회합니다.
같은 프로필·온톨로지 범위는 명시적 재탐색 전까지 반복 조회하지 않으며 결과는
곧바로 온톨로지 인스턴스가 되지 않습니다.

| 어댑터 | 공식 API | 안정적인 자료 키 | E-Level | 허용되는 추천 역할 |
|---|---|---|---|---|
| NHTSA Consumer Complaint | `complaints/complaintsByVehicle` | `nhtsa:complaint:{ODI number}` | E1 | 신고가 주장한 차량 활동의 클래스 매핑 후보 발굴 |
| NHTSA Safety Recall | `recalls/recallsByVehicle` | `nhtsa:recall:{campaign number}` | E4 | 결함·시정조치가 관련될 수 있는 클래스 매핑과 메커니즘 검토 후보 |

현재 코드는 `api.nhtsa.gov`의 위 검색·상세 경로만 허용하는 정적 allowlist를
사용합니다. `DeterministicOntologyAwarePlanner`와
`OntologyAwareDiscovery-v1`은 생성형 AI나 웹 전체 검색이 아니라, 이 allowlist와
구동·제동 용어를 모델·온톨로지 범위에 적용하는 로컬 결정정책입니다. 목표
아키텍처의 Source Registry 레코드와 런타임 권리 gate는 아직 구현하지 않았으며
`REQ-SRC-001`은 승인된 후속 요구사항입니다. 이 슬라이스는 차종 단위 조회만
수행하고 bulk VIN 조회는 제공하지 않습니다.

한 실행은 Complaint와 Recall 두 요청을 순차 수행합니다. 직접 `file://`로 연
HTML에서의 호출은 브라우저 CORS 정책과 현재 NHTSA 응답 설정에 의존합니다.
NHTSA의 자동 traffic rate control, API 가용성·응답 필드·CORS·운영 정책 변경은
known limitation입니다. 실제 배포 전 usageRights, policy version·reviewDate,
표시·내보내기·보존 조건을 Source Registry 레코드로 고정해야 합니다. 생성형
planner를 추가할 때도 API 키를 HTML에 저장하지 않고 보안 backend에서 권리
gate를 통과한 질의 계획만 반환해야 합니다.

공식 근거: [NHTSA Datasets and APIs](https://www.nhtsa.gov/nhtsa-datasets-and-apis),
[NHTSA API Use Policy](https://api.nhtsa.gov/)

후보에는 기관·관할, 자료 유형, 레코드 ID, 상세 API URL, 검색시각, 차종,
발생·접수일 또는 보고일, 구성품, 공개 요약, 정책이 자동 적용한 용어, 추천 클래스와
추천 이유를 보존합니다. 또한 `discoveryRunId`, planner 종류·version, discovery
profile 서명과 자료 선택 이유를 보존합니다. NHTSA 신고 응답의 VIN 필드는
후보로 추출하거나 지속
저장·표시·내보내지 않으며, 공개 요약의 17자리 VIN 형식, 이메일과 미국
전화번호 패턴을 마스킹합니다. 이름·주소·국제
전화번호 등 탐지하지 못할 수 있는 형식은 승인 전에 사람이 검토해야 합니다.
공개 API라도 호출 빈도·가용성·응답 형식과 이용 조건은 후속 Source Registry
gate에서 관리해야 합니다.

Complaint는 공식 사이트에 수록된 소비자 신고이지만 내용 자체는 E1
`ReportedClaim`입니다. 사용자가 추천을 승인하는 행위는 **출처가 연결된 매핑
후보를 검토 승인**하는 것이며, 신고 내용을 사실, 원인, 결함 또는
`ApprovedOperationalSituation`으로 확정하지 않습니다. Recall은 E4이지만 특정
사고의 원인을 자동 입증하거나 모델 파라미터를 결정하지 않습니다.

제동 페달 입력이나 “정지하지 못함”만 확인된 신고에는 실제 속도 감소를 뜻하는
`Decelerate`를 자동 추천하지 않습니다. 구체적 활동이 명시되지 않으면
`VehicleActivity`를 보수적으로 추천하고, 사용자가 현재 OpenXOntology 클래스
중에서 수정한 뒤 승인할 수 있습니다. 위험점수·ASIL·책임·근본원인은 추천하지
않습니다.

한국 TAAS·자동차리콜센터와 EU CARE·Safety Gate는 승인된 MVP 자료원으로
유지하지만 현재 라이브 자동 탐색 어댑터에는 포함하지 않습니다. 각 공식 서비스의
API 키·이용 신청, 안정적인 레코드 식별자, 필드 version과 표시·보존 조건을
Source Registry에서 확정한 뒤 동일한 어댑터 계약으로 추가합니다.

## 추천 중복 방지와 승인 이력

- 동일한 query URI의 탐색 계획은 한 실행에서 한 번만 수행한다.
- API 응답과 두 자료원 작업 전체에서 같은 `sourceKey`는 한 번만 후보화한다.
- `sourceKey`가 다르더라도 canonical 공식 상세 URI가 같으면 중복 소스로
  제외한다.
- 결과를 표시하기 전에 이미 활성 승인된 `sourceKey` 또는 canonical 상세 URI를
  제외한다.
- 서로 다른 ODI·campaign ID는 요약문이 유사하다는 이유만으로 합치지 않는다.
- 사용자가 승인 버튼을 누르는 시점에 같은 `sourceKey` 또는 canonical 상세 URI를
  다시 검사한다.
- 승인 시 고유한 `approvalDecisionId`로 `ApprovedMapping` revision과
  `Approved` `ReviewDecision`을 연결하고 승인시각, 선택 클래스와 추천 이유를
  보존한다.
- 취소는 기존 기록을 삭제하지 않고 이전 결정을 참조하는 `Revoked` 결정을
  추가한다. 재승인은 새 `Approved` 결정과 매핑 revision을 만든다.
- 최신 결정이 `Approved`인 매핑만 활성 상태로 계산하고 해당 `sourceKey` 또는
  canonical 상세 URI를 추천에서 제외한다. 최신 결정이 `Revoked`이면 이후
  탐색에서 다시 추천될 수 있다.
- 결정 이력과 연결된 모든 매핑 revision을 JSON으로 내보낸다. 가져오기는 결정
  ID 충돌, 승인·취소 교대 사슬과 매핑 연결을 검증한 뒤 전체를 원자적으로
  병합한다.

## Source Registry 필수 항목

```text
sourceId
name / agency / jurisdiction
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
→ MappingProposal
→ ReviewDecision
→ ApprovedOperationalSituation
```

각 단계에는 `wasDerivedFrom`, 생성 규칙·모델 버전, 생성시각, 검토상태와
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
