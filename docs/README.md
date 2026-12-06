# OpenXOntology MVP 살아 있는 명세

이 디렉터리는 근거 기반 차량 운용상황을 사람의 검토로 정리하고, 승인된
상황을 플랜트 모델 변경·검증으로 연결하는 MVP의 단일 기준 문서입니다.
대화나 임시 메모보다 이 문서들의 승인 상태와 revision을 우선합니다.

## 기준선

- 명세 버전: `1.1.0`
- 기준일: 2026-12-07
- 기준 OpenXOntology: `1.0.0`
- 기준 TTL SHA-256: `962a64623e785ad3050ab1c7106e8589127aa9de5cc456b27ab59bd4e1a019b6`
- 기준 TTL 확인일: 2026-12-06
- 상태: `OPERATIONAL.md` baseline 및 추가 `CatalogDesignSource` 분류 bundle과,
  매일 08:00(Asia/Seoul)에 별도 worker가 만드는 외부자료 탐색 artifact를 사람의
  승인 아래 운용상황 작업공간으로 전달하는 기준선. 정적 UI는 외부 endpoint를
  직접 호출하지 않고 내려받은 JSON artifact만 가져온다. YouTube 기능은 별도
  localhost backend가 공식 Data API를 직접 검색해 결과를 화면에 반환하며 API key를
  브라우저에 노출하지 않는다. HTML은 영상 추출 worker가 아니라 검색 목록·시작·
  정지 요청의 control plane이다.
- 현재 구현 경계: 알려진 분류는 OpenXOntology 클래스를 직접 참조하고 원본보다
  세분된 분류만 Application Ontology v0.3의 명시적 하위 클래스로 정의한다.
  실제 상황이 구체화될 때만 해당 클래스의 인스턴스를 만들며, 카탈로그 상세
  profile은 검토·교환용 JSON 레코드로 관리한다. 이 클래스 참조와
  revision 고정·검증을 통과한 reified relation assertion과 versioned closed-world
  rule에서 관계 추론 상황 후보를 결정적으로 생성한다. relation assertion이 없는
  새 개념을 무작위 상황으로 조합하지 않으며 승인 graph·평가는 참조 분류 개념·
  추론 상황·시간 시나리오의 승인 의존성을 요구한다.
  관계 추론 상황은 자연어 요약과 별도 기술 상세 dialog로 검토하며 후보의 승인·
  폐기·재검토는 삭제하지 않는 `ReviewDecision`으로 보존한다. 온톨로지·인스턴스
  온톨로지 구조 화면은 좌측 클래스 계층·중앙 관계 그래프·우측 클래스 속성의
  3패널로 구성하고, 그래프는 직접 연결 노드 집중 보기와 뒤로가기를 제공한다.
  선택 클래스의 상속·속성·OWL 제약과 연결 인스턴스를 우측에서 확인하며,
  인스턴스 노드를 선택하면 UML stereotype과 전체 상태를 오른쪽 속성 패널에서
  확인한다. relation
  assertion/rule별 별도 승인 UI는 후속 범위다. formal vocabulary는
  `ontology/OpenXApplicationOntology.ttl`에 두고 실제 occurrence SHACL/
  materialization은 후속 범위다.
  활성 `PlantModelExtensionCase` 워크플로우는 종료했고 구버전 사례·결정은 읽기
  전용 archive로 보존한다. 플랜트 모델 구성과 승인 인스턴스 바인딩은 유지한다.
  실제 사건 occurrence graph와 정식 OWL/SWRL rule 배포는 후속 범위다.
  YouTube 영상 추출은 권리 확인 원본의 segment·observation·관계 계보를 거쳐
  Candidate occurrence를 제안하는 후속 worker 범위이며, control plane은
  metadata-only 영상이나 정확 중복 영상을 추출 준비 상태로 승격하지 않는다.
  실제 분석에서는 OpenXOntology class를 우선하고 승인된 Application class를
  보완적으로 사용하며, 적합한 class가 없으면 Application class 확장 제안만 만든다.
  OpenXOntology는 불변이고 Application Ontology 변경은 별도 release로 관리한다.
- 현재 교환 계약: 운용상황 작업공간 `3.0.0`, 분류 bundle `1.0.0`,
  `ontology-discovery-proposal-batch` `1.0.0`, YouTube direct-search API response
  `youtube-video-discovery-batch` `1.0.0`, 허가 영상 입력
  `authorized-video-source` `1.0.0`, 모델 registry `video-model-registry` `1.0.0`,
  실제 영상 분석 결과 `video-analysis-result` `1.0.0`
- MVP 초점: 구동·제동, 한국·미국·유럽
- 최종 목적: 승인 운용상황을 플랜트 모델의 요구사항, Gap, 변경 요청 및
  검증으로 연결

## 문서 지도

| 문서 | 목적 |
|---|---|
| [요구사항 카탈로그](requirements/requirements-catalog.md) | 안정적인 요구사항 ID, 상태, 수용 기준 |
| [MVP 논리 아키텍처](application/mvp-architecture.md) | 앱 모듈, 처리 흐름, 역할과 비목표 |
| [온톨로지·수준·모델 브리지](ontology/architecture-and-levels.md) | Base/Application/Plant 계층과 E/O/P 수준 |
| [운용상황 인스턴스 확장 전략](ontology/instance-extension-strategy.md) | 다중 설계 source 분류 개념, 관계 기반 상황 추론, 시간 시나리오와 가능성 평가 |
| [자료원·증거 정책](sources/source-and-evidence-policy.md) | 일일 독립 worker, live/planned 자료원, 이용권·중복·정합성·승격 금지 규칙 |
| [YouTube 운용상황 추출 전략](video/youtube-operational-instance-extraction.md) | 공식 metadata 발견, 권리 gate, 영상 분할·중복 필터, 온톨로지 매핑과 시작·정지 계약 |
| [온톨로지·플랜트 모델 워크벤치 명세](visualization/ontology-visualization.md) | 구조·운용상황 워크스페이스·분류 bundle·속성 패널·독립 탐색 에이전트 검토함·플랜트 모델 구성 기능 |
| [ADR-0001](decisions/ADR-0001-foundation-boundaries.md) | 핵심 경계와 설계 결정 |
| [변경 이력](changelog.md) | 명세 revision의 변경 내역 |

## 요구사항 변경 절차

1. 새 요구를 발견하면 시스템이 `REQ-{영역}-{순번}` ID를 자동 부여한다.
2. 초안은 `Draft` 또는 `Proposed`로 기록한다.
3. 사용자가 승인한 뒤에만 `Approved`로 변경한다.
4. 의미가 달라지는 변경은 같은 ID의 새 revision으로 제안하고 다시 승인받는다.
5. 기각·대체된 ID도 삭제하거나 재사용하지 않는다.
6. 승인된 revision은 덮어쓰지 않고 변경 이력과 대체 관계를 보존한다.

상태 흐름은 다음과 같습니다.

```text
Draft → Proposed → Approved → Implemented → Verified
                    ├─ Deferred
                    ├─ Rejected
                    ├─ Superseded
                    └─ Deprecated
```

## 추적성 원칙

정리 완료된 항목은 다음 경로를 추적할 수 있어야 합니다.

```text
사용자 목표
→ 요구사항
→ 자료원·근거
→ 설계 결정
→ 온톨로지 엔티티·관계
→ 앱 화면·서비스
→ 플랜트 모델 요소
→ 검증 항목
→ 모델·앱 release
```

새로운 엔티티, 관계 또는 기능은 요구사항 ID, 도입 이유, E/O/P 수준, 상류
근거, 하류 영향, 수용 기준과 revision이 정해져야 정리 완료로 간주합니다.
