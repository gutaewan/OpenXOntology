# 온톨로지 가시화 명세

## 현재 제공 범위

저장소의 가시화 도구는 현재 OpenXOntology TTL에서 다음 정보를 읽어 정적
HTML 탐색 화면을 생성하는 것을 첫 단계로 합니다.

현재 기준본에는 URI 클래스 346개(Core 71, Domain 274, 기타 1), 이름이 있는
`rdfs:subClassOf` 관계 465개와 blank-node restriction 24개가 있습니다. 시작점은
`CoreConcepts`와 `DomainConcepts`입니다. 이름이 있는 부모를 둘 이상 갖는
클래스가 86개이므로 계층을 엄격한 단일 트리로 표시하지 않습니다.

- 클래스 이름·IRI·정의 검색
- `rdfs:subClassOf` 상·하위 계층과 다중상속 탐색
- Core/Domain namespace 구분
- 선택 클래스의 부모·자식 직접 상속 관계와 설명 표시
- 클래스·object property·datatype property 개수 표시
- 원본 TTL이 변경되면 동일 명령으로 재생성

이 범위로 `REQ-VIS-001`을 구현합니다. Claim·상황·모델 인스턴스가
도입되면 `REQ-VIS-002`에 따라 같은 탐색기 안에서 아래 뷰로 확장합니다.

## 사용법

```bash
make visualize
```

현재 기준 TTL에서 재생성된 결과는
[`visualization/openxontology.html`](../../visualization/openxontology.html)입니다. HTML은
외부 CDN이나 서버 없이 로컬 브라우저에서 열 수 있습니다.

## 목표 뷰

| 뷰 | 목적 |
|---|---|
| 전체 맵 | OpenX Core/Domain, Application, Evidence, Situation, Plant Model 범위 |
| 클래스 계층 | 상속·다중상속·정의·제약 확인 |
| 관계 그래프 | 명시·추론·후보·승인 관계 구분 |
| 상황 시간선 | 입력·차량 상태·반응·환경의 전개 |
| 출처 계보 | Source에서 승인 상황까지 역추적 |
| 모델 브리지 | 상황–현상–모델 요소–Gap–검증 연결 |
| 수준 매트릭스 | 현재 E/O/P 수준과 목표·Gap 비교 |
| 영향·diff | revision 변경의 상·하류 영향과 stale 항목 |
| 검증 오버레이 | SHACL·단위·출처·권리·ModelBinding 오류 |

## 현재와 목표 시각적 의미

현재 클래스 탐색기의 실선 화살표는 이름이 있는 명시적
`rdfs:subClassOf` 관계(하위 → 상위)만 뜻합니다. Core/Domain/Other는 색상과
텍스트 배지를 함께 사용합니다.

확장 뷰에서는 다음 표기를 사용합니다.

- 실선: 승인된 명시 관계
- 점선: OWL 추론 관계
- 파선: 규칙 또는 모델이 제안한 후보 관계
- 경고: 상충·근거 부족·SHACL 위반
- 시계: 재검토 또는 stale
- 잠금: 이용권으로 원문·발췌 표시 제한

색상만으로 의미를 전달하지 않고 선 모양·노드 형태·텍스트 라벨을 함께
사용합니다. 과밀한 전체 그래프 대신 검색한 노드의 1~2 hop부터 펼칩니다.

## 목표 공통 설명 카드

노드와 관계를 선택하면 다음 정보를 표시합니다.

```text
이름·정의·IRI
소속 ontology와 version
계층 경로
명시/추론/후보/승인 상태
출처·원문 위치·반입 이유
MappingProposal과 ReviewDecision
E/O/P 수준
상류·하류 영향
연결된 PlantModelElement와 ValidationResult
```

## 현재 단계 완료 조건 (`REQ-VIS-001`)

- 현재 TTL을 파싱해 가시화 결과를 재현할 수 있다.
- 클래스 검색과 이름이 있는 직접 상속 계층 탐색이 가능하다.
- 익명 OWL restriction은 개수를 표시하되 현재 그래프에서는 생략한다.
- Core/Domain/Other 범위를 구분하고 정의·IRI를 확인할 수 있다.
- 외부 CDN이나 서버 없이 생성된 HTML을 열 수 있다.

## 확장 단계 완료 조건 (`REQ-VIS-002`)

- 명시·추론·후보 관계를 혼동하지 않는다.
- 승인 관계를 원자료까지 추적할 수 있도록 확장 가능한 데이터 구조를 쓴다.
- 권리 없는 원문은 화면과 내보내기에서 노출되지 않는다.
- ontology/model revision 변경의 영향을 표시할 수 있다.
