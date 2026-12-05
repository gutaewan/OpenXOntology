# MVP 논리 아키텍처

## 제품 정의

제품은 자동 판단기가 아니라 **근거 기반 차량 운용상황 후보 검토 및 플랜트
모델 변경 추적 워크벤치**입니다.

```text
자료원·권리 검사
→ 정규화와 Claim 추출
→ 동일 사건 군집화
→ 온톨로지 매핑 제안
→ 구동·제동 상황 후보
→ 사람 검토·승인
→ 승인 상황 라이브러리
→ 플랜트 모델 커버리지 평가
→ ModelGap·ModelChangeRequest
→ 검증 명세·결과
```

## 주요 모듈

| 모듈 | 책임 |
|---|---|
| Source Registry | 자료원·계약·권리·snapshot·보존 정책 |
| Ingestion | 허용된 자료만 공통 SourceRecord로 변환 |
| Claim & Incident | 원문 위치를 가진 주장과 동일 사건 묶음 관리 |
| Ontology Mapping | 기존 엔티티 재사용·신설·관계 후보와 배치 이유 제안 |
| Situation Review | 후보의 승인·수정·보류·병합·분리·기각 |
| Ontology Visualization | 클래스·관계·근거·상황·모델 브리지 탐색 |
| Impact Explorer | 논리·증거·규칙·모델·검증·출력 영향 표시 |
| Plant Model Registry | 모델 asset·revision·요소·파라미터·유효영역 관리 |
| Model Gap & Change | 승인 상황이 요구하는 표현과 모델 부족분·변경 요청 관리 |
| Validation | 상황에서 파생된 시험 명세와 revision 고정 결과 관리 |

## 그래프 경계

- Base graph: ASAM OpenXOntology, 읽기 전용
- Source graph: 자료 메타데이터, snapshot, 이용권
- Claim graph: 자료가 주장한 내용과 상충 관계
- Incident graph: 동일 사건으로 제안된 Claim 묶음
- Candidate graph: 승인 전 제안 assertion
- Review graph: 사람의 결정과 변경 이력
- Approved graph: 불변 revision의 승인 상황
- Statistics graph: TAAS·CRSS·CARE 등의 통계 맥락
- Model graph: 모델 자산·요소·바인딩·Gap·변경·검증
- Audit graph: 규칙·모델·사용자·출력 이력

자동화 모듈은 Approved graph나 모델 release를 직접 변경할 수 없습니다.

## 첫 수직 슬라이스

```text
NHTSA 또는 권리 확인된 제동 사례
→ SourceFragment
→ BrakeDemand Claim + 속도 비감소 Claim
→ BrakeAppliedWithoutExpectedDeceleration 후보
→ 사람 승인
→ 승인 상황 시각화
→ PlantModelElement 수동 연결
→ ModelCapabilityGap
→ ModelChangeRequest
→ ValidationSpecification 내보내기
```

실제 기사 계약이나 실제 모델이 준비되기 전에는 합성 기사와 공개 공식자료,
안정적인 요소 ID를 가진 mock 모델을 사용할 수 있습니다.

## 역할

- 자료 관리자: 권리·자료원·snapshot
- 자료 분석가: Claim·사건 군집
- 온톨로지 검토자: 클래스·관계·수준
- 차량동역학 검토자: 구동·제동 입력과 반응
- 모델 소유자: 모델 요소·Gap·변경·release
- 감사자: 전체 계보와 변경 이력

신규 클래스, 인과 주장 또는 여러 승인 상황에 영향을 주는 변경에는 독립적인
두 번째 검토를 권장합니다.
