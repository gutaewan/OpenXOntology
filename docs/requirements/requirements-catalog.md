# 요구사항 카탈로그 v0.2.0

## ID와 상태 규칙

- 형식: `REQ-{영역}-{순번}`
- 영역: `GOV`, `SRC`, `EVD`, `ONT`, `LVL`, `SIT`, `VIS`, `MDL`, `REV`,
  `VAL`, `APP`, `SEC`, `EXP`
- ID는 최초 초안 생성 시 발급하며 삭제·재사용·재번호화하지 않는다.
- `Approved`는 사용자가 명시적으로 승인한 요구사항이다.
- 요구사항 자체가 승인되어도 기술 제품, 데이터 파일, 임계값처럼 아직 선택되지
  않은 세부 값은 `TBD`로 남을 수 있다.

## 승인된 요구사항

| ID | 요구사항 | 핵심 수용 기준 | 상태 |
|---|---|---|---|
| `REQ-GOV-001` | 요구사항 ID를 시스템이 자동 생성한다. | 신규 요구에 중복 없는 ID가 부여되고 폐기 ID가 재사용되지 않는다. | Approved |
| `REQ-GOV-002` | 시스템이 초안을 제안하고 사용자가 승인한다. | 승인 전 항목은 확정 요구사항이나 승인 그래프에 반영되지 않는다. | Approved |
| `REQ-GOV-003` | 모든 합의를 살아 있는 명세 v0.1로 기준선화한다. | 요구사항·결정·수준·자료·모델·가시화 문서가 상호 연결된다. | Implemented |
| `REQ-GOV-004` | 승인 revision은 불변으로 보존한다. | 변경 시 새 revision을 만들고 이전 revision과 변경 사유를 조회할 수 있다. | Approved |
| `REQ-SIT-001` | MVP는 종방향 구동·제동 운용상황을 우선한다. | 구동 요구/반응과 제동 요구/반응의 정상·부족·비의도 상황을 표현한다. | Approved |
| `REQ-SIT-002` | MVP 대상 지역은 한국·미국·유럽이다. | 모든 자료와 상황에 관할 지역과 자료 정의를 보존한다. | Approved |
| `REQ-SRC-001` | 자료원 접근권과 사용범위를 Source Registry에서 관리한다. | 저장·AI 처리·표시·내보내기·보존 권한을 확인하기 전 수집기가 실행되지 않는다. | Approved |
| `REQ-SRC-002` | 허가 기사와 TAAS·NHTSA·유럽 공식자료를 MVP 자료로 사용한다. | 뉴스는 계약 범위만 사용하고 공식자료는 역할·버전·제약을 보존한다. | Approved |
| `REQ-EVD-001` | 자료원별 공통 데이터 계약과 증거 역할을 정의한다. | source URL, snapshot, version, unit of analysis, 권리와 제한이 필수로 기록된다. | Approved |
| `REQ-EVD-002` | Source·Claim·Candidate·Approved를 분리한다. | 주장이나 후보가 검토 없이 승인 사실 그래프에 들어가지 않는다. | Approved |
| `REQ-EVD-003` | 제어 입력과 관찰된 차량 반응을 분리한다. | 브레이크 요구가 있어도 실제 속도가 감소하지 않으면 `Decelerate`로 단정하지 않는다. | Approved |
| `REQ-ONT-001` | 별도 Application Ontology v0.1을 정의한다. | OpenXOntology 원본을 수정하지 않고 Source, Claim, Situation, Review, Model Bridge를 확장한다. | Approved |
| `REQ-LVL-001` | 모든 항목에 E/O/P 수준 기준을 적용한다. | 자료 이용 수준, 의미 표현 수준, 모델 능력을 독립적으로 표시하고 승격 규칙을 검증한다. | Approved |
| `REQ-VIS-001` | 현재 온톨로지의 클래스와 상속 관계를 시각적으로 탐색한다. | 클래스 검색, 상·하위 상속 관계 탐색, 상세 설명, 범위 필터가 가능하고 현재 TTL에서 재생성된다. | Implemented |
| `REQ-VIS-002` | 출처·상황·모델·영향 가시화를 단계적으로 제공한다. | 출처 계보, 상황 시간선, 모델 브리지, 수준 매트릭스, 영향·diff 뷰가 추적 경로를 보인다. | Approved |
| `REQ-VIS-003` | 관계 그래프를 동적으로 확대·축소하고 이동할 수 있어야 한다. | 포인터 기준 휠 확대·축소, 빈 공간 드래그 이동, 배율 제한, 전체 보기와 선택 중심 조작을 제공한다. | Implemented |
| `REQ-VIS-004` | 원본 온톨로지와 플랜트 모델 초안의 인스턴스 및 관계를 구분하여 가시화한다. | 명명 인스턴스·타입·객체 관계를 추출하고, 원본이 없으면 빈 상태를 표시하며, 구성 UI에서 만든 초안 요소·클래스 바인딩·요소 관계를 즉시 별도 표기로 보여 준다. 인스턴스 그래프도 선택·확대·축소·이동할 수 있다. | Implemented |
| `REQ-MDL-001` | 대상 플랜트 모델 또는 mock 모델과 안정적인 요소 ID를 선정한다. | 모델 revision과 구동·제동·차체·노면 요소를 고유하게 참조한다. 세부 모델은 TBD이다. | Approved |
| `REQ-MDL-002` | 승인 상황을 모델 요구·Gap·변경 요청·검증으로 연결한다. | 상황에서 모델 변경 필요성과 검증 결과까지 양방향 추적할 수 있다. | Approved |
| `REQ-MDL-003` | OpenXOntology 의미 클래스에 바인딩된 플랜트 모델 초안을 구성한다. | Draft 자산, 안정적 요소 ID, 클래스 바인딩, 요소별 P-Level, 모델 경로·인터페이스와 타입 관계를 작성·편집·삭제하고 무결성을 검증하여 JSON으로 가져오거나 내보낸다. 원본 TTL·실제 모델·release는 변경하지 않는다. | Implemented |
| `REQ-REV-001` | 승인과 모델 변경에는 사람의 명시적 결정이 필요하다. | 자동화는 후보만 제안하고 ReviewDecision만 승인 상태를 변경한다. | Approved |
| `REQ-VAL-001` | 출처·승인·단위·E/O/P 전이를 SHACL v0.1로 검증한다. | 출처 없는 Claim, 검토 없는 승인, 잘못된 통계 승격과 단위 누락을 탐지한다. | Approved |
| `REQ-VAL-002` | 구동·제동 골든셋을 구성한다. | 정상·상충·결측·중복·기각 사례와 기대 매핑·검토 결과를 포함한다. 표본 크기는 TBD이다. | Approved |
| `REQ-VAL-003` | 자동 위험평가는 MVP에서 제외한다. | 위험점수·ASIL·책임·원인 확정이 자동 산출되지 않는다. | Approved |
| `REQ-APP-001` | MVP 기술 스택·저장 방식·배포 경계를 확정한다. | 선택 근거와 대안을 ADR로 기록한다. 실제 선택은 TBD이다. | Approved |
| `REQ-APP-002` | 첫 수직 슬라이스는 출처에서 모델 변경 요청까지 추적된다. | 사례 한 건이 Claim, 승인 상황, ModelGap, ChangeRequest, 검증 명세를 통과한다. | Approved |

## 승인된 MVP 비목표

- 자동 위험점수 및 ASIL 결정
- 사고 책임 또는 근본원인 자동 확정
- 기사에 없는 속도·TTC·마찰계수 추정
- 기사·통계로 물리 파라미터 직접 변경
- 자동 모델 파일 수정·보정·release
- 무허가 뉴스 원문 수집
- OpenSCENARIO 자동 생성

## 결정이 필요한 세부사항

아래 항목은 상위 요구사항은 승인되었지만 값이나 구현 대안은 아직 승인되지
않았습니다.

| 항목 | 관련 요구사항 | 상태 |
|---|---|---|
| 백엔드·프런트엔드·그래프 저장 기술 | `REQ-APP-001` | Proposed/TBD |
| 실제 뉴스 계약 공급자와 권리 범위 | `REQ-SRC-001` | Proposed/TBD |
| 공식 데이터 snapshot의 연도·파일·checksum | `REQ-EVD-001` | Proposed/TBD |
| 골든셋 표본 크기와 합격 임계값 | `REQ-VAL-002` | Proposed/TBD |
| 대상 플랜트 모델 도구·저장소·revision | `REQ-MDL-001` | Proposed/TBD |
| Application Ontology namespace와 release 정책 | `REQ-ONT-001` | Proposed/TBD |
