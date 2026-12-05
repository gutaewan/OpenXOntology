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

- 출처·권리: `SourceArtifact`, `SourceFragment`, `UsageRights`
- 증거: `Claim`, `ReportedClaim`, `OfficialEvidence`, `StatisticalObservation`
- 사례·상황: `IncidentCase`, `SituationCandidate`, `ApprovedOperationalSituation`
- 제어·반응: `BrakeDemand`, `PropulsionDemand`, `BrakingResponse`,
  `PropulsionResponse`, `InsufficientResponse`
- 검토: `MappingProposal`, `ReviewDecision`, `ReviewStatus`, `ChangeSet`
- 영향: `ImpactTrace`, `AffectedCandidate`, `AffectedExport`

### Plant Model Ontology

- `PlantModelAsset`, `PlantModelElement`, `ModelInterface`, `ModelParameter`
- `PhysicalPhenomenon`, `PlantModelRequirement`, `ModelCoverageAssessment`
- `ModelGap`, `ModelChangeRequest`, `ModelRevision`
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
| `O1` | 자료가 주장한 내용 | Claim |
| `O2` | 정규화된 객체·상태·사건 | 후보 사실 |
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

- `O0 → O1`: 이용권, snapshot, 원문 필드 위치가 필요하다.
- `O1 → O2`: 엔티티·시간·단위 정규화와 사람 검토가 필요하다.
- `O2 → O3`: 참여자·환경·시간 순서·입력과 반응을 구분해야 한다.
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
