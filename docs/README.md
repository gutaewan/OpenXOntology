# OpenXOntology MVP 살아 있는 명세

이 디렉터리는 근거 기반 차량 운용상황을 사람의 검토로 정리하고, 승인된
상황을 플랜트 모델 변경·검증으로 연결하는 MVP의 단일 기준 문서입니다.
대화나 임시 메모보다 이 문서들의 승인 상태와 revision을 우선합니다.

## 기준선

- 명세 버전: `0.4.0`
- 기준일: 2026-12-06
- 기준 OpenXOntology: `1.0.0`
- 기준 TTL SHA-256: `962a64623e785ad3050ab1c7106e8589127aa9de5cc456b27ab59bd4e1a019b6`
- 기준 TTL 확인일: 2026-12-06
- 상태: 독립 검색 범위·registry 전체 자동 탐색·후보 인스턴스 자동 생성·중복 제외·승인 인스턴스와 플랜트 모델 바인딩을 반영한 기준선
- MVP 초점: 구동·제동, 한국·미국·유럽
- 최종 목적: 승인 운용상황을 플랜트 모델의 요구사항, Gap, 변경 요청 및
  검증으로 연결

## 문서 지도

| 문서 | 목적 |
|---|---|
| [요구사항 카탈로그](requirements/requirements-catalog.md) | 안정적인 요구사항 ID, 상태, 수용 기준 |
| [MVP 논리 아키텍처](application/mvp-architecture.md) | 앱 모듈, 처리 흐름, 역할과 비목표 |
| [온톨로지·수준·모델 브리지](ontology/architecture-and-levels.md) | Base/Application/Plant 계층과 E/O/P 수준 |
| [자료원·증거 정책](sources/source-and-evidence-policy.md) | 자료별 역할, 이용권, 승격 금지 규칙 |
| [온톨로지·플랜트 모델 워크벤치 명세](visualization/ontology-visualization.md) | 구조·AI 공개자료 자동 탐색·후보/승인 인스턴스·모델 구성 기능과 단계적 확장 기준 |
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
