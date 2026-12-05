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
