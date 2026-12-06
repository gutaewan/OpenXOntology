# 온톨로지·플랜트 모델 워크벤치 명세

## 현재 제공 범위

저장소의 생성기는 현재 OpenXOntology TTL을 읽어 외부 서버 없이 동작하는
`OpenXOntology 기반 플랜트 모델 워크벤치`를 생성합니다. 화면 전체를
`클래스 탐색기`라고 부르지 않고 기능 경계를 다음 다섯 화면으로 구분합니다.

| 현재 화면 | 책임 |
|---|---|
| 온톨로지 구조 | 클래스 검색, 직접 상속·다중상속, 정의와 IRI 탐색 |
| 인스턴스 관계 | 원본 인스턴스, 보존된 SourceRecord·후보, `OperationalClassificationConcept`·reified ontology relation·추론 상황·시간 시나리오·검토 revision과 플랜트 모델 초안·바인딩을 구분해 가시화하고 선택 노드 속성을 오른쪽 패널에 표시 |
| 운용상황 워크스페이스 | `OPERATIONAL.md` seed와 추가 `CatalogDesignSource` bundle의 분류 개념·관계·rule, 추론 상황, 시간 시나리오와 가능성 평가 검토 |
| AI 자료 추천 | 현재 `Paused`; 기존 탐색 계보 조회와 재활성화 가능한 공개자료 capability 상태 표시 |
| 플랜트 모델 구성 | Draft 자산·독립 `PlantModelTargetProfile`·요소·클래스·P-Level·요소 관계·승인 인스턴스 바인딩 작성 및 JSON 교환 |

현재 기준본에는 URI 클래스 346개(Core 71, Domain 274, 기타 1), 이름이 있는
`rdfs:subClassOf` 관계 465개와 blank-node restriction 24개가 있습니다. 명명된
인스턴스와 인스턴스 간 object-property 관계는 각각 0개입니다. 시작점은
`CoreConcepts`와 `DomainConcepts`입니다. 이름이 있는 부모를 둘 이상 갖는
클래스가 86개이므로 계층을 엄격한 단일 트리로 표시하지 않습니다.

- 클래스 이름·IRI·정의 검색
- `rdfs:subClassOf` 상·하위 계층과 다중상속 탐색
- Core/Domain namespace 구분
- 선택 클래스의 부모·자식 직접 상속 관계와 설명 표시
- 클래스·object property·datatype property 개수 표시
- 포인터 위치 기준 마우스 휠 확대·축소와 빈 공간 드래그 이동
- 각 노드를 직접 드래그해 위치를 바꾸고 연결 간선을 실시간 갱신
- `Auto Layout`으로 node collision 제거, 컴포넌트·계층 간격 조정과 간선 교차 감소
- 노드를 더블클릭해 해당 노드와 직접 연결된 이웃·간선만 표시하고 `뒤로가기`로
  직전 집중 범위를 복원
- 온톨로지 그래프는 탭의 전체 가용 폭에 표시하고, 인스턴스 노드를 선택하면
  오른쪽 속성 패널을 열어 상세를 표시
- 인스턴스 노드 종류를 UML stereotype으로 표시하고 compact 노드의 승인 상태는
  색으로 축약하되 상태 텍스트는 속성 패널과 노드 `aria-label`에 보존
- 전체 보기, 선택 중심, 확대·축소 버튼과 현재 배율 표시
- `owl:NamedIndividual` 또는 알려진 클래스의 URI 인스턴스와 인스턴스 간
  object-property 관계 추출
- 원본에 인스턴스가 없을 때 이를 명시하고 플랜트 모델 초안 작성 경로 제공
- 모델 자산·독립 대상 차량 프로필·요소·의미 클래스·P-Level·경로·인터페이스·
  요소 관계와 승인 인스턴스–요소 바인딩 구성
- 원본, SourceRecord, 후보, 승인 인스턴스와 플랜트 모델 초안을 별도 표기로 표시
- `OPERATIONAL.md` seed와 병합된 추가 source의 상세 속성이 있는
  `OperationalClassificationConcept`·reified ontology relation·rule 및 source
  ID·locator/sourceRef·revision 표시
- 추가 classification bundle을 Candidate로 원자적 병합하고 동일 항목 skip,
  의미·relation fingerprint 중복 skip, stable ID·source·instance IRI 충돌 전체 거부
- 관계 추론 결과는 자연어 요약을 우선 표시하고 node·edge·rule trace, 누락/제외
  이유와 결정적 fingerprint는 `자세히 보기` dialog에 표시
- 시간 시나리오 step·시간 관계 구성과 승인
- 후보·승인 항목을 append-only `ReviewDecision`으로 폐기·재검토하고 폐기 상태를
  삭제와 구분해 표시
- Gate별 가능성 평가와 구버전 extension case의 읽기 전용 archive 보존
- 승인 revision과 분류 개념·추론 상황·시간 시나리오 노드를 표시. 실제
  활동·참여자·조건 도메인 인스턴스와 OpenXOntology `rdf:type` 생성은 아직
  구현하지 않음
- 인터넷 탐색 실행은 `Paused`로 표시하고 화면 진입·scope 변경 시 네트워크 요청 금지
- 재활성화 시에만 플랜트 모델과 독립된 검색 범위로 eligible registry entries를 자동 계획·순차 실행
- GDELT E0/O1 discovery 기사 메타데이터→O2 candidate `SituationCandidate` 자동 생성
- 자료 키·출처 URL·E/O 수준·제안 클래스·후보 fingerprint·추천 이유 표시
- 탐색 실행 ID·planner 정책·scope 서명·자료원 포함/제외 사유 표시
- 중복 query·`sourceKey`·canonical URI·candidate key를 제외하고 exact semantic
  fingerprint가 같은 패턴은 근거를 집약
- 후보 `proposedType`과 검토 revision을 분리하고, 보존/가져온 실제 도메인
  인스턴스에 `rdf:type`이 있을 때 승인 기록과 별도 노드로 표시
- 후보·승인 revision·결정 이력 JSON 가져오기·내보내기와 fingerprint 중복 방지
- 중복 ID·클래스·P-Level·관계 끝점·자기·중복 관계 검사와 JSON 교환
- 원본 TTL이 변경되면 동일 명령으로 재생성

클래스·상속 탐색 범위로 `REQ-VIS-001`을, 동적 이동·확대·축소로
`REQ-VIS-003`을, 노드 drag·자동 배치로 `REQ-VIS-006`을, 직접 연결 집중 보기와
전체 폭 그래프로 `REQ-VIS-007`~`008`을, 인스턴스 선택 속성 패널과 UML
stereotype으로 `REQ-VIS-009`를, 원본·초안 인스턴스
관계로 `REQ-VIS-004`를, 플랜트 모델
초안 구성으로 `REQ-MDL-003`, 검색·모델 범위 분리와 바인딩으로
`REQ-MDL-004`~`REQ-MDL-005`를 구현합니다. registry 탐색·후보 자동 생성·중복
제거·승인의 보존 capability로 `REQ-SRC-003`~`REQ-SRC-004`, `REQ-EVD-004`~`REQ-EVD-008`,
`REQ-SIT-003`~`REQ-SIT-004`, `REQ-REV-002`를 구현합니다. 출처→후보→승인→
플랜트 모델 가시화는 `REQ-VIS-005`의 현재 범위이며 ModelGap 이후 전체 영향은
`REQ-VIS-002`의 다음 단계입니다. 운용상황 워크스페이스는 `REQ-OPS-001`,
`REQ-OPS-004`~`011`, `REQ-REV-004`, `REQ-SRC-005`와 `REQ-MDL-007`·
`REQ-APP-004`의 로컬
브라우저 추론/검토 초안을 구현합니다. OWL/SWRL rule 배포와 실제 occurrence
materialization은 후속 범위입니다.

## 사용법

```bash
make visualize
```

현재 기준 TTL에서 재생성된 결과는
[`visualization/openxontology.html`](../../visualization/openxontology.html)입니다. HTML은
외부 CDN이나 서버 없이 로컬 브라우저에서 열 수 있습니다.

온톨로지 구조·로컬 인스턴스·운용상황 워크스페이스·플랜트 모델 구성은
오프라인에서도 동작합니다. `AI 자료 추천`은 현재 `Paused`이며 탭을 열어도
GDELT 또는 다른 외부 endpoint를 호출하지 않습니다. 기존 DiscoveryRun,
SourceRecord, 후보와 승인 revision은 그대로 조회·교환할 수 있습니다.

재활성화 가능한 legacy capability의 `EvidenceDiscoveryScope`는 관할(`ALL/KR/US/EU`), 언어
(`ALL/KO/EN`), 최근 조회일수(1~90), 온톨로지 초점과
`PublicSourceRegistry-v2`만 가지며
차량 필드는 없습니다. 사용자 승인과 Source Registry 재검토로 탐색이 재활성화된
경우에만 추천 탭 첫 진입 시 agent가 enabled이고 권리·기술 gate를 통과한 entry를
선택합니다. 구현 adapter는 GDELT DOC 2.0 ArtList 하나이며 정책 용어와 결과
정렬을 적용해 최근 90일·최대 250건을 조회하도록 보존돼 있습니다. 구동·제동
정책 초점과 `PublicSourceRegistry-v2`는 scope 서명에 기록합니다.
공식 API 참조는 [GDELT DOC 2.0 API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)와
[DOC endpoint](https://api.gdeltproject.org/api/v2/doc/doc)를 기준으로 합니다.
재활성화된 경우에도 사용자는 자료원·검색어·결과 수를 직접 고르지 않으며,
독립 검색 필터를 설정하고 `AI 다시 탐색`으로 같은 자동 계획을 재실행합니다.
화면의 `매체 관할`은 GDELT `sourcecountry`에 따른 발행처 범위의 근사치이며
사건 발생지역·관할을 뜻하지 않습니다. 기사 제목만으로 사건 관할을 확정해
표시하지 않습니다. `EU`는 `PublicSourceRegistry-v2`의 EU-27 매체 국가 OR
필터로 실행되고 UK는 제외됩니다. GDELT country token 변경은 known limitation이며
registry query version으로 관리합니다.
원시 응답의 제목 중 정책 용어가 일치하는 관련 레코드만 SourceRecord와 후보로
보존하고, raw·정규화·정규화 제외·응답 중복·정책 관련·정책 제외·신규·
라이브러리 중복·승인제외 건수는 `DiscoveryRun`
manifest에 남깁니다.
기사 제목에 차종명이 있어도 SourceRecord title의 일부로만 표시하고 차량 독립
상황 패턴 후보나 플랜트 모델 대상 차량의 고유 속성으로 표시하지 않습니다.

보존된 화면의 `AI` capability는 `DeterministicOntologyAwarePlanner`가
`OntologyInstanceDiscovery-v3` 정책을 실행한다는 뜻입니다. 현재 생성형 모델이나
웹 전체 검색은 사용하지 않으며, 생성형 planner는 API 키와 Source Registry
권리 gate를 브라우저 밖 보안 backend에 둔 뒤 확장합니다.

플랜트 모델 구성의 `PlantModelTargetProfile`은 모델 revision의 대상 차량
구성을 설명하며 검색 scope와 자동으로 동기화되지 않습니다. 자동 생성 후보의
`proposedType`, 검토 revision과 모델 요소 바인딩은 표시하지만, 사람 승인 뒤
별도 활동·참여자·조건 노드를 만들고 선택 클래스의 `rdf:type`을 부여하는
domain-graph materialization은 후속 구현입니다.

온톨로지 구조와 인스턴스 관계 그래프에서 마우스 휠 또는 트랙패드 스크롤로
포인터 위치를 기준으로
확대·축소하고, 노드가 없는 공간을 드래그해 이동합니다. `전체 보기`는 현재
관계 그래프 전체를 다시 맞추고, `선택 중심`은 선택한 클래스를 화면 중앙에
배치합니다. 인스턴스 관계 화면에서는 선택한 인스턴스 또는 클래스 참조를
중앙에 배치합니다. 확대·축소 범위는 35%~800%입니다. 노드를 드래그하면 graph
좌표계의 위치가 갱신되고 연결 간선이 즉시 따라옵니다. `Auto Layout`은 사용자가
고정한 위치를 해제한 뒤 계층/관계 방향, 연결 컴포넌트, 최소 node 간격과 간선
교차 수를 고려해 결정적으로 재배치합니다.

노드를 더블클릭하면 현재 그래프의 전체 연결 성분이 아니라 **선택 노드와 직접
연결된 이웃 노드, 그리고 선택 노드에 직접 닿는 간선만** 남깁니다. 이 상태에서
다른 노드를 다시 더블클릭해 집중 범위를 중첩할 수 있으며 `뒤로가기`는 직전
집중 범위와 선택을 복원합니다. 집중 이력이 없으면 버튼은 비활성화됩니다. 단일
클릭 선택, 노드 drag, 확대·축소와 Auto Layout은 집중 보기에서도 유지됩니다.

온톨로지 구조 그래프는 탭의 전체 가용 폭을 사용합니다. 인스턴스 관계 그래프는
선택 전 가용 폭을 사용하고 노드를 선택하면 오른쪽 속성 패널을 열어 종류·계보·
revision·검토 상태를 표시합니다. 노드 종류는 UML stereotype으로 구분합니다.
compact 노드 면에서는 승인 상태 문구를 반복하지 않고 색으로 축약하지만, 상태
텍스트를 속성 패널과 SVG 노드 `aria-label`에 계속 제공하므로 색만이 유일한 정보
전달 수단은 아닙니다. 관계 추론 상황의 긴 기술 trace는 `자세히 보기` modal
dialog에서 제공하며 닫기 버튼과 Escape를 지원하고 닫은 뒤 호출 버튼으로 초점을
돌려줍니다.

플랜트 모델 구성 초안은 브라우저 로컬 저장소에 임시 보존됩니다. 검증을
통과한 초안은 JSON으로 내보내고, 같은 구조의 JSON을 다시 가져올 수 있습니다.
이 동작은 원본 TTL이나 실제 플랜트 모델 파일을 수정하지 않습니다.

운용상황 워크스페이스도 브라우저 로컬 초안입니다. seed와 추가 classification
bundle의 분류 개념, relation assertion·rule, 추론 상황·시간 시나리오, 검토 결정과
가능성 평가를 JSON으로 보존할 수 있지만 원본 OpenXOntology TTL, formal
Application Ontology vocabulary TTL, 실제 플랜트 모델 파일·파라미터·release를
직접 수정하지 않습니다. 구버전 extension case는 읽기 전용 archive에만 보존합니다.

## 목표 뷰

| 뷰 | 목적 | 상태 |
|---|---|---|
| 전체 맵 | OpenX Core/Domain, Application, Evidence, Situation, Plant Model 범위 | Planned |
| 클래스 계층 | 상속·다중상속·정의·제약 확인 | Implemented(명명 상속) |
| 인스턴스 관계 | 원본·보존 SourceRecord/후보·`OperationalClassificationConcept`·relation trace·추론 상황·시간 시나리오·모델 초안 관계 확인 | Partial(실제 occurrence graph Planned) |
| 운용상황 워크스페이스 | 다중 설계 source 분류 개념·relation/rule·추론 상황·시간 시나리오와 평가 | Implemented(local draft) |
| AI 자료 추천 | 보존된 탐색 계보 조회와 재활성화 가능 capability 표시 | Implemented(Paused) |
| 상황 시간선 | InitialScene·TriggerEvent·Demand/Action·ObservedResponse·Outcome 전개 | Implemented(local draft) |
| 출처 계보 | SourceRecord에서 후보·승인 인스턴스까지 역추적 | Implemented(current candidates) |
| 모델 브리지 | 승인 인스턴스–PlantModelElement 명시적 바인딩 | Implemented(local draft) |
| 수준 매트릭스 | 현재 구성 단계/E/O/P 수준과 목표·Gap 비교 | Partial(P-Level 표시) |
| 영향·diff | revision 변경의 상·하류 영향과 stale 항목 | Planned |
| 검증 오버레이 | SHACL·단위·출처·권리·ModelBinding 오류 | Planned |

## 현재와 목표 시각적 의미

온톨로지 구조 화면의 실선 화살표는 이름이 있는 명시적
`rdfs:subClassOf` 관계(하위 → 상위)만 뜻합니다. Core/Domain/Other는 색상과
텍스트 배지를 함께 사용합니다.

인스턴스 관계 화면에서는 원본 TTL 인스턴스, 보존된 SourceRecord와
`SituationCandidate`/`DefectMechanismCandidate`, `OperationalClassificationConcept`·추론 상황·시간 시나리오, 사용자 검토
revision과 플랜트 모델 초안을 UML stereotype으로 구분합니다. 선택한 노드의
전체 속성과 상태는 오른쪽 패널에서 확인합니다. compact 노드 면의 승인 상태는
색으로만 표시하고 승인·후보·폐기 문자열은 반복하지 않지만, 동일 문자열은
속성 패널과 노드 `aria-label`에 포함합니다. 짧은
점선(mapping)은 승인 전 `proposedType`, 분류 개념의 `denotesClass` 매핑과 후보–승인
revision의 `approvedAs`를 나타냅니다. 타입 점선은 원본·실제 도메인 인스턴스의
`rdf:type`과 초안 요소의 semantic class 연결을 위한 표기입니다. 현재 로컬
운용상황 워크스페이스는 실제 도메인 인스턴스와 그 `rdf:type` edge를 생성하지
않으므로 이 표기는 원본/보존 데이터에 해당 edge가 있을 때만 나타납니다. 승인 기록 자체에는
`Decelerate` 같은 활동 타입을 표시하지 않습니다. 긴 파선(evidence)은 SourceRecord에서
후보·승인 인스턴스로 향하는 `supportsCandidate`와 `supportsApproved`이고, 실선은 원본 object property, 초안
구성·요소 관계와 승인 인스턴스–모델 요소의 `coversSituation`,
`requiresRepresentationOf`, `supportsMechanism`입니다. 이 MVP Application/Model
bridge 라벨과 초안 관계는 ASAM 원본 표준 속성으로 간주하지 않습니다.
폐기된 작업 항목도 상태 색, 속성 패널과 접근성 설명으로 구분하고 원자료·revision·
관계·fingerprint는 그래프와 JSON 감사 이력에 보존합니다. 이는 노드 삭제나 원본
온톨로지 수정이 아닙니다.

AI 자료 추천 화면은 기본적으로 `탐색 중지됨(Paused)`과 보존된 실행 수를
표시합니다. 재활성화된 경우에만 `설정 필요`, `AI 탐색 중`, `부분 완료`, `완료`, `오류`,
`자동 생성 후보`, `사용자 승인` 상태를 텍스트로 표시합니다. 자동 탐색 계획에는
독립 검색 범위, eligible/제외 자료원과 사유, 온톨로지 초점과 정책 version을
표시합니다. 후보·승인 상세에는 자료 키·URL, E/O 수준, 검색시각, 탐색
실행·정책, SourceRecord별 일치 용어·후보 포함 이유, candidate key·semantic
fingerprint, 제안/승인 클래스, 결정 ID와
승인시각을 표시합니다. 실행 manifest에는 상태·시각, 범위 snapshot·서명,
계획·성공·제외·실패 자료원과 사유, raw·정규화·정규화 제외·응답 중복·정책
관련·정책 제외·신규·라이브러리 중복·승인제외 건수를
보존하고 JSON 교환에 포함합니다. 후보 자동 생성과 `승인` 표시는 자료의
사실성·인과·결함을 자동 확정했다는 뜻이 아닙니다.

운용상황 워크스페이스는 내장·추가 source의 분류 개념 인스턴스, ontology
relation/rule, 관계 추론 상황과 시간 시나리오를 별도 영역으로 표시합니다.
분류 개념 상세에는
code·semantic role·`ClassificationOnly` 상태·source locator/sourceRef·매핑 상태와 대상
클래스뿐 아니라 개념 종류·분류·시간 성격·범위, 적용 대상, 관찰값, 포함/제외
기준과 파라미터 슬롯을 표시합니다. 슬롯의 실제 값이 없으면
`RequiredAtMaterialization`로 표시하며 추정값을 만들지 않습니다. 추론 상황
카드에는 relation assertion의 anchor와 역할만으로 만든 자연어 요약을 표시하고,
reified node/edge trace·ontology/rule/engine/profile version·누락/제외 이유·
fingerprint는 `자세히 보기` dialog에 표시합니다. 시간
시나리오에는 순서가 있는 step과 graph signature를 표시합니다. 가능성 평가는
Gate별 통과·실패·정보 부족, 가정과
최종 상태를 표시하며, 최종 상태를 위험도나 ASIL 점수로 표현하지 않습니다.
활성 extension case를 생성하거나 표시하지 않으며 구버전 데이터는 읽기 전용
archive로만 보존합니다.

확장 뷰에서는 다음 표기를 사용합니다.

- 실선: 승인된 명시 관계
- 점선: OWL 추론 관계
- 파선: 규칙 또는 모델이 제안한 후보 관계
- 경고: 상충·근거 부족·SHACL 위반
- 시계: 재검토 또는 stale
- 잠금: 이용권으로 원문·발췌 표시 제한

관계 종류와 노드 종류는 선 모양·UML stereotype·텍스트 라벨을 함께 사용합니다.
compact 노드의 승인 상태만 색으로 축약하고 동일 상태 텍스트는 속성 패널·ARIA에
제공합니다. 과밀한 전체 그래프 대신 검색한 노드의 1~2 hop부터 펼칩니다.

## 목표 공통 설명 카드

노드와 관계를 선택하면 다음 정보를 표시합니다.

```text
이름·정의·IRI
소속 ontology와 version
계층 경로
명시/추론/후보/승인/폐기 상태
출처·원문 위치·반입 이유
MappingProposal과 ReviewDecision
구성 단계와 E/O/P 수준
분류 인스턴스·relation/rule revision과 추론 fingerprint/시나리오 signature
CombinationAssessment Gate·가정·판정
상류·하류 영향
연결된 PlantModelElement와 ValidationResult
```

## 현재 단계 완료 조건 (`REQ-VIS-001`, `REQ-VIS-003`, `REQ-VIS-006`~`009`)

- 현재 TTL을 파싱해 가시화 결과를 재현할 수 있다.
- 클래스 검색과 이름이 있는 직접 상속 계층 탐색이 가능하다.
- 익명 OWL restriction은 개수를 표시하되 현재 그래프에서는 생략한다.
- Core/Domain/Other 범위를 구분하고 정의·IRI를 확인할 수 있다.
- 휠 확대·축소와 빈 공간 드래그 이동이 노드 선택과 충돌하지 않는다.
- 더블클릭하면 선택 노드의 직접 이웃과 직접 연결 간선만 표시하고 뒤로가기로
  직전 집중 범위를 복원한다.
- 온톨로지 그래프는 탭의 전체 가용 폭을 사용한다. 인스턴스 노드를 선택하면
  오른쪽 속성 패널을 열어 종류·계보·revision·상태를 표시한다.
- 인스턴스 노드 종류는 UML stereotype으로 구분하고 compact 노드의 승인 상태는
  색으로 축약하되 동일 상태 텍스트를 속성 패널과 노드 `aria-label`에 보존한다.
- 확대·축소 배율을 제한하고 전체 보기와 선택 중심으로 복구할 수 있다.
- 외부 CDN이나 서버 없이 생성된 HTML을 열 수 있다.

## 인스턴스·구성 단계 완료 조건 (`REQ-VIS-004`~`REQ-VIS-005`, `REQ-MDL-003`~`REQ-MDL-005`)

- 명명 인스턴스는 URI `owl:NamedIndividual` 또는 알려진 OWL 클래스의 URI
  subject로 제한하고, blank node·SWRL variable·클래스·속성을 오인하지 않는다.
- 인스턴스 관계는 선언된 object property이며 양 끝이 추출된 인스턴스일 때만
  원본 관계로 표시한다.
- 원본에 인스턴스가 없으면 빈 상태를 표시하고 사실 인스턴스를 임의 생성하지
  않는다.
- 플랜트 모델 초안 요소는 안정적 ID, OpenXOntology 클래스와 요소별 P-Level을
  가지며 작성 즉시 인스턴스 관계 화면에 나타난다.
- 원본·SourceRecord·후보·승인·초안·클래스 참조와 관계 의미를 색상 외 텍스트·
  선 모양으로도 구분한다.
- `supportsCandidate`·`supportsApproved`·`proposedType`·`approvedAs`·`rdf:type`과
  `coversSituation`·`requiresRepresentationOf`·`supportsMechanism`을 실제 edge
  라벨로 표시한다.
- 잘못된 ID·클래스·P-Level·관계 끝점을 검출하고 검증된 JSON 초안을 교환한다.
- `PlantModelTargetProfile`은 검색 scope와 독립적으로 저장·검증·JSON 교환하고
  검색 계획이나 후보 중복 판정에 영향을 주지 않는다.
- 승인된 온톨로지 인스턴스만 명시적 근거와 함께 PlantModelElement에 연결한다.
- SourceRecord→후보→승인 인스턴스→모델 요소 계보를 그래프에서 추적할 수 있다.
- 원본 TTL, 실제 플랜트 모델 파일, 파라미터와 release를 자동 변경하지 않는다.

## 운용상황 워크스페이스 목표 완료 조건 (`REQ-OPS-001`, `REQ-OPS-004`~`REQ-OPS-011`, `REQ-REV-004`, `REQ-MDL-007`, `REQ-APP-004`)

다음은 승인된 목표 완료 조건입니다. 로컬 작업공간은 분류 개념 인스턴스,
명시 관계·추론 규칙, 관계 추론 상황, 시간 시나리오, 검토 revision과 가능성
평가를 구분합니다. 실제 사건 occurrence를 구성하는 활동·참여자·조건
도메인 인스턴스의 OWL `rdf:type` materialization과 Application Ontology instance
graph 내보내기는 아직 완료하지 않았습니다.

또한 local v1은 stable ID마다 현재 revision 한 건만 편집·보관합니다. 참조는
revision에 고정되지만 동일 stable ID의 다중 revision 보관·전환 UI와
`supersedes`/영향·diff/`NeedsRevalidation` 관리는 후속 범위입니다.

- 기준 `OPERATIONAL.md`와 추가 `CatalogDesignSource`의 stable ID·revision·checksum·
  locator/sourceRef를 표시한다.
- `operational-classification-bundle` 1.0.0을 별도 병합 경로로 가져오고 새 개념은
  항상 Candidate로 반입한다. 기존 작업공간과 같은 ID·revision·내용, 같은 의미
  fingerprint의 다른 ID와 같은 relation fingerprint는 건너뛴다. 입력 bundle 내부
  stable ID·의미 fingerprint·relation ID/fingerprint 중복, 같은 stable ID의 다른
  내용, 동일 CatalogDesignSource ID의 다른 revision·내용 또는 instance IRI 충돌은
  기존 작업공간을 바꾸지 않고 전체 거부한다.
- 이미 알고 있는 분류 개념은 안정적 ID·revision·code·role·정의·출처,
  `rdf:type app:OperationalClassificationConcept`,
  `occurrenceStatus=ClassificationOnly`와 mapping status를 가진 인스턴스로
  표시한다. `Exact/Close`에는 `denotesClass` target을 표시하고,
  `ExtensionNeeded/Rejected`에는 target 부재와 사유를 표시한다. OpenXOntology
  domain class의 `rdf:type`으로 표시하지 않는다.
- 각 분류 개념은 `OperationalConceptDetail-v1`의 개념 종류·분류·시간 성격·범위,
  적용 대상·관찰값·포함/제외 기준과 출처가 있는 파라미터 슬롯을 가진다. 값이
  정해지지 않은 슬롯은 occurrence materialization 전까지 채우거나 추정하지 않는다.
- 사용자가 상황을 직접 조립하는 입력과 무작위·Cartesian product 조합은 제공하지
  않는다. reified relation assertion의 고정 snapshot에 versioned closed-world
  profile로 predicate 허용 목록, endpoint dimension, 역할·유일성·cardinality와
  rule을 적용해 만족하는 연결 star graph만 관계 추론 상황으로 만든다. hierarchy,
  property path와 `requires/excludes` closure는 후속 profile 범위다.
- 추가 개념에 relation assertion이 없으면 목록·검토에는 표시하되 이름·차원·
  OpenX 매핑만으로 관계나 상황을 임의 생성하지 않는다.
- 관계 추론 상황마다 사용한 개체 revision·간선·rule version, 충족 제약과
  제외·누락 이유, Base/Application Ontology checksum과 engine/profile version이
  포함된 결정적 fingerprint를 표시한다.
- 관계 추론 상황 카드의 자연어는 현재 assertion의 개념·역할·predicate만
  문장화하며, 긴 기술 trace는 별도 상세 dialog에서 조회한다.
- 시간 시나리오 후보는 revision이 고정된 관계 추론 상황 후보를 참조하고 순서가
  있는 Scene/Event/Transition step과 graph signature를 가진다. UI·신규 ID에는
  `OS-L3` 명칭을 사용하지 않고 `TS-*`를 사용한다. 활성 승인·평가에는
  참조 상황과 상류 입력의 승인 의존성을 요구한다.
- 승인 기록과 실제 도메인 인스턴스를 별도 노드로 만들고 OpenXOntology
  `rdf:type`은 실제 활동·참여자·조건에만 부여한다.
- 승인 가능한 각 작업 항목은 `Discarded` 결정으로 폐기할 수 있다. 폐기는
  append-only 감사 이력을 남기고 활성 선택·승인·평가 입력에서만 제외하며,
  다시 사용하려면 `Reopened` 결정이 필요하다.
- 구조·의미·시간·물리·모델 적용성 Gate별 결과·근거·가정을 표시하고 최종
  상태를 `Feasible`, `ConditionallyFeasible`, `Infeasible`, `Undetermined`,
  `OutOfPlantModelScope`로 제한한다.
- 값이나 관계가 부족하면 `Undetermined`로 두고 속도·TTC·마찰계수 등을 자동
  추정하지 않는다.
- 활성 `PlantModelExtensionCase` 생성·승인·선택·그래프 투영을 제공하지 않는다.
  작업공간 2.1.0에는 활성 `extensionCases` collection이 없고, 구버전 extension
  case와 관련 결정은 읽기 전용 `retiredArtifacts`로 이전한다.
- 플랜트 모델 자산·대상 profile·요소·관계·P-Level과 승인 인스턴스 바인딩은
  독립 구성 기능으로 유지한다.
- 동일 설계 source·분류 개념 revision·관계·rule version에서 같은 연결 subgraph가
  다시 도출되면 결정적 fingerprint로 중복을 차단한다. 시간 시나리오 중복은
  참조 상황 revision·step·시간 관계의 graph signature로 차단한다.
- legacy ID는 import migration에서만 alias로 읽고 신규 데이터에는 발급하지
  않는다.
- MVP의 온톨로지 구조·인스턴스 관계 SVG 노드는 직접 drag할 수 있고,
  `Auto Layout`은 노드 충돌을 제거하며 컴포넌트·계층 간격과 간선 교차 감소를
  고려해 결정적으로 재배치한다. 후속 운용상황·시간 시나리오 관계 그래프도 같은
  상호작용 계약을 따른다.
- 모든 변경은 로컬 브라우저 초안과 JSON 교환에 한정하며 원본 OWL graph와 실제
  모델 파일·파라미터·release를 변경하지 않는다.
- 가능성 평가나 검토 순서를 위험점수·발생 빈도·ASIL·책임 판정으로 표시하지
  않는다.

## 보존된 공개자료 탐색 capability 완료 조건 (`REQ-SRC-003`~`REQ-SRC-005`, `REQ-EVD-004`~`REQ-EVD-008`, `REQ-SIT-003`~`REQ-SIT-004`, `REQ-REV-002`)

- 현재 실행 모드를 `Paused`로 표시하고 화면 진입·scope 변경·새로고침으로
  네트워크 요청을 시작하지 않는다.
- 기존 DiscoveryRun·SourceRecord·후보·승인 revision과 JSON 교환 capability를
  보존한다.
- 재활성화에는 사용자 승인과 Source Registry 권리·기술 gate 재검토가
  필요하다고 표시한다.
- 아래 항목은 재활성화 시에만 실행되는 보존 capability의 계약이다.

- 사용자 자료원·검색어 입력 없이 독립 `EvidenceDiscoveryScope`로 질의 계획을
  만들고 구동·제동 정책 초점과 `PublicSourceRegistry-v2`를 scope 서명에 기록한다.
- Source Registry에서 enabled이고 권리·기술 gate를 통과한 모든 entry를 실행하고
  포함·제외 자료원과 사유를 표시한다. 현재 재활성화 가능한 구현 entry는 GDELT
  DOC 2.0 ArtList 메타데이터 하나이다.
- 재활성화된 추천 탭 첫 진입 때 scope 서명마다 한 번 GDELT DOC 2.0 ArtList를 조회하고,
  명시적 재탐색 전에는 같은 범위를 반복 호출하지 않는다.
- GDELT SourceRecord는 E0/O1 discovery, 생성된 `SituationCandidate`는 O2
  candidate로 표시하고 provider attribution을 유지한다.
- 조회 범위는 `lookbackDays` 1~90, 한 실행 최대 250건으로 제한하고 API 가용성·
  CORS·rate limit을 known limitation으로 표시한다. HTTP 429는 자동 재시도하지
  않고 호출 제한과 최소 6초 후 재탐색 안내를 표시한다.
- 각 SourceRecord에 안정적인 `sourceKey`, canonical article URL, 검색시각,
  title·domain·language·sourcecountry·seendate와 탐색 실행을 보존한다. 기사
  원문·본문 요약·이미지·social image는 저장·표시·내보내지 않는다.
- 구동·제동 정책 용어가 제목에 일치한 NewsArticleMetadata는
  `SituationCandidate`로 자동 생성하며 candidate key·semantic fingerprint·
  제안 클래스와 이유를 표시한다. 비관련 원시 레코드는 SourceRecord나 후보로
  저장하지 않고 정규화 제외·응답 중복·정책 제외 건수로 구분해 감사한다.
- `SituationCandidate` fingerprint는 차량 독립 `OperationalSituationPattern`
  동일성만 나타내며 개별 사고 occurrence 동일성으로 표시하지 않는다.
- 제목의 제동·가속 표현만으로 실제 `Decelerate`·`Accelerate`를 확정하지 않고, 추천 클래스는
  사용자가 승인 전에 수정할 수 있다.
- 자동 후보는 Candidate graph에 즉시 나타나되 `proposedType` 제안 관계만 가진다.
  명시적 승인 뒤에 별도 승인 record revision과 domain graph를 만들고 선택
  클래스의 `rdf:type`은 실제 domain instance에만 부여한다.
- 같은 query URI, `sourceKey`, canonical article URL과 candidate key를 중복 제거한다.
  exact semantic fingerprint가 같은 패턴은 서로 다른 article URL의 SourceRecord도
  근거로 집약하되 각 SourceRecord는 보존하며, 유사 제목만으로 개별 사건을
  자동 병합하지 않는다.
- 검색 scope가 바뀌면 진행 중 요청과 같은-scope 반복 실행 서명만 무효화한다.
  기존 SourceRecord·후보 라이브러리는 보존하고 새 범위의 중복 없는 근거와
  후보를 누적하며, 승인 시 후보 ID·semantic fingerprint와 활성 승인 중복을
  다시 검사한다.
- 한 자료원이 실패하면 성공 자료의 후보는 유지하고 부분 실패를 표시한다.
  Complete·Partial·Failed 실행 모두 `DiscoveryRun` manifest로 저장하며 실행–
  SourceRecord–후보 연결과 scope 서명을 가져오기 전에 검증한다.
- 현재 로컬 결정정책은 생성형 AI나 웹 전체 검색으로 오인되지 않도록 표시한다.
- 승인·취소·재승인은 append-only `ReviewDecision` 사슬과 고유 승인 revision으로
  보존하고, 최신 결정에서 활성 그래프 투영을 계산한다.
- 승인 전 후보는 자료를 사실·원인·결함으로 확정하지 않으며 자동 위험점수를
  만들지 않는다.

## 확장 단계 완료 조건 (`REQ-VIS-002`)

- 명시·추론·후보 관계를 혼동하지 않는다.
- 승인 관계를 원자료까지 추적할 수 있도록 확장 가능한 데이터 구조를 쓴다.
- 권리 없는 원문은 화면과 내보내기에서 노출되지 않는다.
- ontology/model revision 변경의 영향을 표시할 수 있다.
