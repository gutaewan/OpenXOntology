# 요구사항 카탈로그 v1.0.0

## ID와 상태 규칙

- 형식: `REQ-{영역}-{순번}`
- 영역: `GOV`, `SRC`, `EVD`, `ONT`, `LVL`, `SIT`, `OPS`, `VIS`, `MDL`, `REV`,
  `VAL`, `APP`, `SEC`, `EXP`
- ID는 최초 초안 생성 시 발급하며 삭제·재사용·재번호화하지 않는다.
- `Approved`는 사용자가 명시적으로 승인한 요구사항이다.
- `Partial`은 승인된 수용 기준 중 일부만 구현되어 남은 범위를 명시적으로 추적하는 상태이다.
- `Superseded`는 ID와 이력을 보존하되 명시된 후속 요구사항으로 대체된 상태이다.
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
| `REQ-SIT-002` | MVP 대상 지역은 한국·미국·유럽이다. | 검색 scope는 `ALL/KR/US/EU`를 지원하고 자료별 지역 필드의 의미를 보존한다. GDELT `sourcecountry`는 매체·출처 국가로만 기록하며 더 강한 근거 없이 사건 발생지역·관할로 승격하지 않는다. | Approved |
| `REQ-SIT-003` | 플랜트 모델 선택과 독립적으로 출처가 보존된 상황 후보 인스턴스를 자동 생성한다. | 권리·기술 gate를 통과한 일반 뉴스·공개 웹 메타데이터 중 제목에 구동·제동 정책 용어가 일치하는 관련 레코드마다 결정적 ID의 `SituationCandidate`를 Candidate graph에 생성하고 OpenXOntology 클래스에는 승인 전 제안 관계 `proposedType`으로 연결한다. 비관련 레코드는 SourceRecord나 후보로 보존하지 않고 `DiscoveryRun`의 정규화 제외·응답 중복·정책 제외 건수로 구분해 감사한다. 자동 생성만으로 승인된 `rdf:type` 또는 `ApprovedOperationalSituation`이 되지 않는다. | Implemented |
| `REQ-SIT-004` | 동일한 상황 패턴의 중복 노드 대신 근거를 집약한다. | 차량 독립 `OperationalSituationPattern` 수준에서 MVP `SituationFrame-v1`의 후보 종류·제안 클래스·상황·요구·반응·구성품 계열이 모두 같은 exact semantic fingerprint일 때만 새 SourceRecord에서 기존 후보로 `supportsCandidate` 근거를 추가한다. 이는 사고 occurrence 동일성 판정이 아니며, 각 출처 레코드는 별도 SourceRecord로 보존하고 불완전 frame은 source-bound로 유지한다. 참여자·환경·시간·적용조건 확장은 후속 schema version으로 관리한다. | Implemented |
| `REQ-OPS-001` | `OPERATIONAL.md`를 최초 운용상황 인스턴스 확장의 설계 기준으로 사용한다. | 파일을 기사·사건 증거가 아닌 `CatalogDesignSource`로 분류하고 최초 기준 commit·checksum·section을 고정한 뒤 분류 개념 인스턴스·관계 assertion/rule·추론 상황·시간 시나리오와 양방향 추적한다. revision이 고정되지 않은 내용은 승인 graph의 기준 source로 사용하지 않는다. | Approved |
| `REQ-OPS-002` | 운용상황 구성 수준을 `OS-L1/OS-L2/OS-L3`로 분리한다. | 기존 3단계 명칭은 이력을 보존하되 `REQ-OPS-006`~`008`의 분류 개념 인스턴스→관계 추론 상황→시간 시나리오 모델로 대체한다. | Superseded |
| `REQ-OPS-003` | OS-L1을 OpenXOntology와 검토 가능한 상태로 매핑하고 OS-L2/OS-L3를 결정적으로 식별한다. | 기존 수동 상황 조합·OS-L3 명칭을 포함한 계약은 `REQ-OPS-006`~`008`로 대체한다. 기존 stable ID는 import migration에서만 legacy alias로 보존한다. | Superseded |
| `REQ-OPS-004` | 관계 추론 상황과 시간 시나리오의 구조·의미·시간·물리·모델 적용 가능성을 단계적으로 평가한다. | Gate별 근거와 가정을 보존하고 최종 상태를 `Feasible/ConditionallyFeasible/Infeasible/Undetermined/OutOfPlantModelScope` 중 하나로 제시한다. 값이 부족하면 불가능으로 단정하지 않으며 가능성 판정을 위험도·ASIL·책임 판정으로 사용하지 않는다. | Approved |
| `REQ-OPS-005` | 승인 기록과 온톨로지 인스턴스를 분리한다. | `ReviewDecision`과 불변 승인 revision은 대상 graph를 기술할 뿐 분류 개념·활동·참여자·조건으로 타입화하지 않는다. 알려진 분류 개념 인스턴스는 `kind=OperationalClassificationConcept`, `occurrenceStatus=ClassificationOnly`와 별도 ID로 실제 사건 `DomainOccurrence`와 구분한다. | Approved |
| `REQ-OPS-006` | 이미 알고 있는 운용 분류 개념을 온톨로지 인스턴스로 관리한다. | 각 분류 개념 인스턴스는 안정적 ID·revision·역할·출처, `rdf:type app:OperationalClassificationConcept`, `occurrenceStatus=ClassificationOnly`와 mapping status를 가진다. `Exact/Close`는 하나의 `app:denotesClass` target이 필수이고, `ExtensionNeeded`는 Application class 선언 전 target 없이 사유를 가질 수 있으며 `Rejected`는 mapping을 만들지 않는다. OpenXOntology domain class의 `rdf:type`은 실제 `DomainOccurrence`에만 부여한다. 기존 `OS-L1-*` ID는 opaque 호환 key로 읽을 수 있지만 UI의 주 명칭은 `분류 개념 인스턴스`다. | Approved |
| `REQ-OPS-007` | 상황은 사용자가 직접 만들거나 무작위 조합하지 않고 온톨로지 관계 기반으로 추론한다. | prototype 사이의 관계는 `subjectPrototype/predicateIRI/objectPrototype`을 가진 reified `OntologyRelationAssertion`으로 저장하고 base predicate triple은 occurrence materialization 전에는 만들지 않는다. revision 고정·schema/참조 검증을 통과한 eligible snapshot에 class/property hierarchy, domain/range, `requires/excludes`, 역할 cardinality와 versioned inference rule을 closed-world로 적용해 만족하는 연결 subgraph만 `관계 추론 상황 후보`로 생성한다. 결과에 ontology·rule·engine/profile version, 개체 revision, 관계, 제외 근거와 결정적 fingerprint를 보존하며 Cartesian product와 무근거 조합을 금지한다. 승인 graph 및 가능성 평가에 사용하려면 입력 분류·assertion·rule과 추론 결과의 승인 의존성을 모두 충족해야 한다. | Approved |
| `REQ-OPS-008` | 시간 전개는 별도 `시간 시나리오`로 유지하고 `OS-L3` 명칭을 사용하지 않는다. | revision이 고정된 관계 추론 상황 후보를 초기 장면으로 참조하고 사건→요구/행동→관찰 반응→결과의 순서와 graph signature를 유지한다. 시간 시나리오의 활성 승인·평가에는 참조한 추론 상황과 상류 입력의 승인 의존성을 요구한다. 신규 ID는 `TS-*`를 사용하고 기존 `OS-L3-*`는 import migration용 legacy alias로만 허용한다. | Approved |
| `REQ-OPS-009` | 분류 개념을 플랜트 모델과 occurrence 구체화에 필요한 상세 속성으로 기술한다. | 모든 분류 개념은 `OperationalConceptDetail-v1`의 개념 종류·분류·범위·시간 성격, 적용 대상, 관찰값, 포함/제외 기준과 하나 이상의 파라미터 슬롯을 가진다. 슬롯은 이름·quantity kind·단위·값 상태·설명·출처를 보존하며, 실제 값이 없으면 `RequiredAtMaterialization`로 표시하고 값을 추정하지 않는다. 상세 속성은 정규화·검증·승인 fingerprint·JSON 교환과 Application Ontology v0.2의 `ConceptDetailProfile`/`ConceptParameterSlot`에 포함한다. | Implemented |
| `REQ-OPS-010` | 관계 추론 상황은 자연어 요약을 우선 표시하고 기술 근거는 상세 보기로 분리한다. | 카드에는 관계 assertion의 anchor 역할·predicate·분류 개념만으로 결정적으로 만든 한국어 요약을 표시하고 인과·위험·가능성을 새로 주장하지 않는다. `자세히 보기` dialog에는 ID/revision, factor role, relation assertion, rule·constraint·engine/profile·Base/Application Ontology checksum, fingerprint와 입력 검토 snapshot을 표시한다. | Implemented |
| `REQ-OPS-011` | `OPERATIONAL.md` 이외의 revision 고정 설계 기준에서 분류 개념 후보를 추가한다. | `operational-classification-bundle` 1.0.0은 하나의 추가 `CatalogDesignSource` ID·locator·revision·SHA-256, 하나 이상의 `OperationalClassificationConcept`와 선택적 relation assertion을 가진다. 가져온 개념은 파일의 승인 표시를 신뢰하지 않고 항상 `Candidate`로 병합한다. 기존 작업공간과 같은 ID·revision·내용, 같은 의미 fingerprint의 다른 ID 또는 같은 relation fingerprint는 중복으로 건너뛴다. 한 입력 bundle 안의 stable ID·의미 fingerprint·relation ID/fingerprint 중복, 같은 stable ID의 다른 내용, 동일 CatalogDesignSource ID의 다른 revision·내용 또는 instance IRI 충돌은 작업공간을 바꾸지 않고 bundle 전체를 원자적으로 거부한다. relation assertion이 없는 개념은 목록·검토에는 추가하되 관계 추론 상황을 임의 생성하지 않는다. | Implemented |
| `REQ-OPS-012` | 승인된 외부 후보를 운용상황 관계 추론 입력으로 전달한다. | `ReviewDecision=ApprovedForTransfer`가 있는 후보만 `OperationalCandidateTransfer`로 전달한다. 전달 record는 승인 decision·후보 fingerprint·SourceRecord·ontology snapshot·기존 factor revision·제안 relation assertion·일치 추론 상황을 고정한다. 현재 relation profile을 만족하는 기존 subgraph가 있을 때만 해당 관계 추론 상황과 연결하며, assertion이나 제약 정보가 부족하면 `NoEligibleRelationSubgraph`를 기록하고 임의 factor·assertion·상황을 생성하지 않는다. | Implemented |
| `REQ-SRC-001` | 자료원 접근권과 사용범위를 Source Registry에서 관리한다. | 저장·AI 처리·표시·내보내기·보존 권한을 확인하기 전 수집기가 실행되지 않는다. | Approved |
| `REQ-SRC-002` | 허가 기사, 허용된 GDELT E0 메타데이터와 TAAS·NHTSA·유럽 공식자료를 MVP 자료로 사용한다. | GDELT는 Source Registry gate를 통과한 6개 메타데이터 필드만 사용하고 제공자 attribution을 표시한다. 기사 본문은 계약 범위에서만 사용하며 GDELT 메타데이터 이용권을 원 출판사 본문 권리로 간주하지 않는다. 공식자료는 역할·버전·제약을 보존한다. | Approved |
| `REQ-SRC-003` | 자동 탐색은 Source Registry에서 활성화되고 권리·기술 gate를 통과한 모든 자료원을 실행한다. | 각 자료원에 `enabled`, AI 처리·표시·메타데이터 내보내기·보존 권리, adapter 가용성과 제외 사유를 기록한다. 매 실행의 계획·포함·제외·실패 자료원과 사유, 범위, 정책, raw·정규화·정규화 제외·응답 중복·정책 관련·정책 제외·신규·라이브러리 중복 건수를 `DiscoveryRun` manifest에 보존하고 결과에 표시한다. 현재 live registry entry는 GDELT DOC 2.0 메타데이터 하나이며 독립 worker 실행은 `REQ-SRC-006`을 따른다. | Implemented |
| `REQ-SRC-004` | 일반 신문기사와 공개 웹 자료를 차종 조건 없이 자동 탐색한다. | 현재 구현은 `EvidenceDiscoveryScope`에서 차량 연식·제조사·모델을 제거하고, 시스템이 생성한 질의로 GDELT DOC 2.0의 title·URL·domain·language·sourcecountry·seendate E0 메타데이터를 자동 탐색한다. 기사 원문·본문 요약·이미지는 저장하지 않으며 `sourcecountry`는 매체 국가 근사치일 뿐 사건 관할이 아니다. 일반 공개 웹은 검색 계약·robots·rate limit·표시 권리를 적용하는 backend가 확정될 때까지 Source Registry에서 Blocked로 추적한다. 기사에 등장한 차종명은 후보 identity나 `PlantModelTargetProfile`이 아니다. | Partial |
| `REQ-SRC-005` | 인터넷·공개자료 자동 탐색을 일시 중지하고 기존 계보를 보존한다. | 기존 `Paused` 운영 경계와 이력은 보존하되 사용자의 재활성화 승인에 따라 `REQ-SRC-006`으로 대체한다. | Superseded |
| `REQ-SRC-006` | Source Registry gate를 유지하며 독립 일일 외부자료 탐색을 재활성화한다. | 브라우저가 외부 endpoint를 직접 호출하지 않고 별도 worker만 allowlist HTTPS 자료원에 접근한다. 현재 live adapter는 GDELT DOC 2.0 `ArtList`의 title·URL·domain·language·sourcecountry·seendate 메타데이터로 제한한다. NHTSA, EU Safety Gate, TAAS·한국 공공데이터와 CARE는 권리·인증·parser gate를 통과할 때까지 `Planned/Blocked`와 제외 사유로 기록한다. 기사 본문·이미지·외부 HTML·문장 속 지시는 수집하거나 실행하지 않는다. | Implemented |
| `REQ-EVD-001` | 자료원별 공통 데이터 계약과 증거 역할을 정의한다. | source URL, snapshot, version, unit of analysis, 권리와 제한이 필수로 기록된다. | Approved |
| `REQ-EVD-002` | Source·Claim·Candidate·Approved를 분리한다. | 주장이나 후보가 검토 없이 승인 사실 그래프에 들어가지 않는다. | Approved |
| `REQ-EVD-003` | 제어 입력과 관찰된 차량 반응을 분리한다. | 브레이크 요구가 있어도 실제 속도가 감소하지 않으면 `Decelerate`로 단정하지 않는다. | Approved |
| `REQ-EVD-004` | 허용된 공개자료를 정규화해 출처가 보존된 온톨로지 후보 인스턴스를 제안한다. | GDELT `SourceRecord`에는 provider, canonical article URL, query URI, 검색시각, E0/O1 discovery 수준, title, domain, language, sourcecountry, seendate, 실행·범위·planner·정책·레코드별 일치 용어와 후보 포함 이유를 보존한다. 연결된 O2 candidate에는 제안 클래스·매핑 이유·semantic fingerprint·집계 일치 용어·생성 정책과 이유를 보존한다. 기사 원문·본문 요약·이미지와 검색 결과의 social image는 저장·표시·내보내지 않으며 자동 위험평가를 수행하지 않는다. | Implemented |
| `REQ-EVD-005` | 사용자가 자료원·검색어를 직접 고르지 않아도 독립된 `EvidenceDiscoveryScope`로 허용된 공개자료를 자동 탐색한다. | 검색 범위는 플랜트 모델과 분리해 저장·검증하고 관할 `ALL/KR/US/EU`, 언어 `ALL/KO/EN`, `lookbackDays` 1~90, 온톨로지 초점과 `PublicSourceRegistry-v2`만 가진다. enabled이며 권리·기술 gate를 통과한 registry 자료원을 모두 실행하고, 시스템이 질의어를 생성한다. EU는 registry query version에 고정된 EU-27 `sourcecountry` OR 필터로 확장하고 UK는 제외한다. 범위 변경 시 진행 중 요청과 반복 실행 서명만 무효화하고 기존 SourceRecord·후보 라이브러리는 보존하며, 정책·실행 ID·범위 서명·query URI를 각 근거에 남긴다. | Implemented |
| `REQ-EVD-006` | 자동 탐색 결과와 소스 자료의 중복을 제거한다. | 한 실행 안에서 같은 질의를 한 번만 수행하고, GDELT 응답은 canonical article URL로 만든 `sourceKey`와 canonical URI로 중복 제거한다. 활성 승인 인스턴스와 같은 fingerprint의 결과는 새 후보로 만들지 않고 승인 인스턴스와 일치한 SourceRecord로 보존하며, 서로 다른 기사 URL은 제목이 유사하다는 이유만으로 합치지 않는다. | Implemented |
| `REQ-EVD-007` | 정규화된 자료에서 후보 온톨로지 인스턴스를 자동 생성하되 승인 사실로 승격하지 않는다. | 제목에 구동·제동 정책 용어가 일치한 GDELT E0/O1 discovery 기사 메타데이터에서 O2 candidate `SituationCandidate`를 자동 생성하고 출처·탐색 실행·제안 클래스·생성 정책을 연결한다. E0 근거의 후보는 기사 내용의 사실성이나 사건 발생을 확정하지 않으며, 사용자 승인 전에는 OpenXOntology 클래스의 승인된 `rdf:type` 또는 `ApprovedOperationalSituation`을 생성하지 않는다. | Implemented |
| `REQ-EVD-008` | 중복 소스와 동일 후보 인스턴스를 결정적 키로 제외한다. | 자료는 registry ID와 canonical article URL로 중복 제거한다. 후보는 versioned 정규화 frame과 제안 클래스의 결정적 fingerprint로 중복 제거하며, exact semantic pattern이 같으면 URL이 다른 SourceRecord를 하나의 후보에 근거로 집약한다. 불완전 frame은 source-bound로 유지하고 제목 유사도만으로 기사·사건을 병합하지 않는다. | Implemented |
| `REQ-EVD-009` | 독립 탐색 에이전트를 매일 아침 실행한다. | 기본 schedule은 `08:00 Asia/Seoul`이며 GitHub cron 표현은 전날 `23:00 UTC`이다. 정적 HTML이 아니라 별도 CI/worker가 `scopeSignature + localDate + policyVersion`을 idempotency key로 하루 한 번 실행하고 결과를 immutable proposal batch artifact로 내보낸다. GitHub의 실제 시작 시각은 지연될 수 있으므로 정확한 08:00 SLA가 아닌 “매일 아침 한 번”으로 정의하며 수동 실행도 지원한다. | Implemented |
| `REQ-EVD-010` | 신규·정확 중복·유사 후보를 구분한다. | canonical URL/source key 중복은 새 SourceRecord를 만들지 않는다. exact semantic fingerprint는 새 후보를 만들지 않고 기존 후보 또는 승인 인스턴스에 근거만 연결한다. 완전히 같지는 않지만 클래스·frame·factor가 유사한 결과는 `Similar`로 별도 보존해 차이와 관련 인스턴스를 제시하며 자동 병합하지 않는다. | Implemented |
| `REQ-EVD-011` | 후보를 사용자에게 제안하기 전에 온톨로지 정합성을 검사한다. | 제안 class 존재·상속 경로, OWL restriction·disjointness·domain/range·cardinality, Application relation role schema와 closed-world compatibility를 현재 Base/Application ontology checksum에서 확인한다. 결과는 `Eligible/NeedsMapping/Inconsistent/InsufficientEvidence` 중 하나이고 `Unknown`은 `Pass`로 승격하지 않는다. 제어 요구와 관찰된 반응을 같은 사실로 단정하지 않으며 불가 제한과 결손 정보를 함께 표시한다. | Implemented |
| `REQ-EVD-012` | 일일 탐색 결과를 추적 가능한 후보 제안 batch로 교환한다. | `ontology-discovery-proposal-batch`는 DiscoveryRun, 허용 필드의 SourceRecord, 신규성·유사성, 제안 class·관계, restriction check, ontology/rule/agent checksum, operational transfer 진단을 가진다. worker artifact를 사용자가 워크벤치에서 가져오며 batch 전체를 검증한 뒤 원자적으로 병합한다. stale ontology snapshot이나 잘못된 계보가 하나라도 있으면 기존 라이브러리를 바꾸지 않는다. | Implemented |
| `REQ-ONT-001` | 별도 Application Ontology v0.2를 정의한다. | [`ontology/OpenXApplicationOntology.ttl`](../../ontology/OpenXApplicationOntology.ttl)에 ontology/version IRI와 Base import 경계, `OperationalClassificationConcept`, `ConceptDetailProfile`, `ConceptParameterSlot`, reified `OntologyRelationAssertion`, relation rule/profile, `InferredOperationalSituation`과 `TemporalScenario`의 MVP vocabulary를 정식 RDF/OWL로 선언한다. 상세 profile은 적용 대상·시간 성격·관찰값·포함/제외 기준과 값이 아직 정해지지 않은 파라미터 슬롯을 표현한다. OpenXOntology 원본은 수정하지 않으며 JSON의 `app:*` 문자열만으로 formal vocabulary를 대체하지 않는다. occurrence materialization SHACL과 전체 evidence/review/model-bridge vocabulary의 formalization은 후속 범위다. | Implemented |
| `REQ-LVL-001` | 모든 항목에 E/O/P 수준 기준을 적용한다. | 자료 이용 수준, 의미 표현 수준, 모델 능력을 독립적으로 표시하고 승격 규칙을 검증한다. | Approved |
| `REQ-VIS-001` | 현재 온톨로지의 클래스와 상속 관계를 시각적으로 탐색한다. | 클래스 검색, 상·하위 상속 관계 탐색, 상세 설명, 범위 필터가 가능하고 현재 TTL에서 재생성된다. | Implemented |
| `REQ-VIS-002` | 출처·상황·모델·영향 가시화를 단계적으로 제공한다. | 출처 계보, 상황 시간선, 모델 브리지, 수준 매트릭스, 영향·diff 뷰가 추적 경로를 보인다. | Approved |
| `REQ-VIS-003` | 관계 그래프를 동적으로 확대·축소하고 이동할 수 있어야 한다. | 포인터 기준 휠 확대·축소, 빈 공간 드래그 이동, 배율 제한, 전체 보기와 선택 중심 조작을 제공한다. | Implemented |
| `REQ-VIS-004` | 원본 온톨로지와 플랜트 모델 초안의 인스턴스 및 관계를 구분하여 가시화한다. | 명명 인스턴스·타입·객체 관계를 추출하고, 원본이 없으면 빈 상태를 표시하며, 구성 UI에서 만든 초안 요소·클래스 바인딩·요소 관계를 즉시 별도 표기로 보여 준다. 인스턴스 그래프도 선택·확대·축소·이동할 수 있다. | Implemented |
| `REQ-VIS-005` | 출처에서 후보·승인 인스턴스와 플랜트 모델까지의 계보를 상태별로 가시화한다. | `SourceRecord → SituationCandidate/DefectMechanismCandidate → ApprovedOperationalSituation/ApprovedOntologyInstance → PlantModelElement`를 서로 다른 노드·관계로 표시하고 후보 자동 생성과 승인 승격을 혼동하지 않는다. | Implemented |
| `REQ-VIS-006` | 관계 그래프의 개체를 직접 드래그하고 자동 배치할 수 있어야 한다. | MVP의 `온톨로지 구조`와 `인스턴스 관계` SVG에서 노드를 드래그하면 선택 노드가 이동·고정되고 간선이 즉시 갱신된다. `Auto Layout`은 노드 충돌을 제거하고 계층·관계 방향, 간격, 컴포넌트 분리와 간선 교차 감소를 고려해 결정적으로 재배치하며 확대·축소·이동과 함께 동작한다. 이후 추가되는 운용상황·시간 시나리오 관계 그래프도 같은 상호작용 계약을 따른다. | Approved |
| `REQ-VIS-007` | 그래프 노드를 중심으로 직접 연결 관계만 집중 탐색할 수 있어야 한다. | 온톨로지 구조와 인스턴스 관계 그래프에서 노드를 더블클릭하면 해당 노드, 직접 연결된 이웃 노드와 선택 노드에 직접 연결된 간선만 표시한다. 집중 보기는 중첩할 수 있고 `뒤로가기`는 직전 집중 범위와 선택을 복원하며 이력이 없으면 비활성화된다. 일반 단일 클릭 선택, 노드 drag, Auto Layout, 확대·축소와 함께 동작한다. | Implemented |
| `REQ-VIS-008` | 가시화 그래프는 해당 탭의 가용 패널을 효율적으로 사용한다. | 온톨로지 구조 그래프를 전체 폭에 두던 계약은 `REQ-VIS-011`의 상시 3패널 구조로 대체한다. 인스턴스 관계 그래프의 선택 전 가용 폭과 선택 시 우측 속성 패널, 관계 추론 기술 상세 dialog 계약은 유지한다. | Superseded |
| `REQ-VIS-009` | 인스턴스 그래프에서 선택한 노드의 속성을 즉시 검토한다. | 인스턴스 노드를 선택하면 그래프 오른쪽 속성 패널이 열리고 종류·계보·revision·검토 상태 등 해당 노드의 속성을 표시한다. 노드 종류는 UML stereotype 표기로 구분한다. compact 노드 면의 승인 상태는 색으로만 표시하되, 동일 상태 텍스트를 속성 패널과 노드 `aria-label`에 유지하여 색만이 유일한 정보 전달 수단이 되지 않게 한다. | Implemented |
| `REQ-VIS-010` | 운용상황 인스턴스의 승인 결과와 후속 절차를 즉시 확인한다. | 운용상황 워크스페이스는 분류 개념→관계 추론 상황→시간 시나리오→가능성 평가의 단계별 전체·후보·승인·폐기·현재 승인 가능 수를 표시한다. 승인·폐기·재검토 직후 ReviewDecision ID, 영향받은 하류 항목 수와 다음 작업을 무결성 메시지와 별도 영역에 보존하고, 각 카드에는 상태와 입력 승인 수·차단 사유를 표시한다. 상류 의존성이 충족되지 않은 승인 버튼은 비활성화하되 자동 하류 승인·관계 생성·위험평가·플랜트 모델 변경은 수행하지 않는다. | Implemented |
| `REQ-VIS-011` | 온톨로지 구조를 클래스 계층·관계 그래프·선택 속성의 3패널로 탐색한다. | 좌측 패널은 검색·계층 필터와 연동되는 펼침형 클래스 계층을 제공하고, 다중 상속 클래스는 대표 상위 경로에 한 번 표시하되 추가 상위 수와 전체 직접 상위를 우측에 보존한다. 중앙 그래프 또는 좌측 계층에서 클래스를 선택하면 우측 패널에 UML stereotype, 정의·IRI·namespace, 전체/직접 상·하위 수, 직접·상속된 object/datatype property의 domain/range와 OWL 익명 restriction을 표시한다. 원본 `rdf:type` 및 하위 클래스 경유 타입 추론과 `denotesClass`·`approvedAs`·`proposedType`·플랜트 모델 의미 바인딩은 관계 종류별로 구분한다. | Implemented |
| `REQ-VIS-012` | 인스턴스 관계에서 각 개체의 실제 클래스와 비타입 클래스 연결을 구분한다. | 원본·승인 인스턴스와 `OperationalClassificationConcept`·`InferredOperationalSituation`·`TemporalScenario`에는 실제 `rdf:type` 클래스 노드·간선을 표시하고, compact 노드와 우측 속성 패널에도 OWL 타입을 명시한다. 분류 어휘의 `denotesClass`, 후보의 `proposedType`, 플랜트 요소의 `semanticClass`는 `rdf:type`이 아닌 매핑으로 별도 표시한다. SourceRecord·검토 후보·가능성 평가·모델 자산처럼 정식 OWL 타입이 없는 작업 객체에는 타입이 없음을 명시한다. | Implemented |
| `REQ-MDL-001` | 대상 플랜트 모델 또는 mock 모델과 안정적인 요소 ID를 선정한다. | 모델 revision과 구동·제동·차체·노면 요소를 고유하게 참조한다. 세부 모델은 TBD이다. | Approved |
| `REQ-MDL-002` | 승인 상황을 모델 요구·Gap·변경 요청·검증으로 연결한다. | 상황에서 모델 변경 필요성과 검증 결과까지 양방향 추적할 수 있다. | Approved |
| `REQ-MDL-003` | OpenXOntology 의미 클래스에 바인딩된 플랜트 모델 초안을 구성한다. | Draft 자산, 안정적 요소 ID, 클래스 바인딩, 요소별 P-Level, 모델 경로·인터페이스와 타입 관계를 작성·편집·삭제하고 무결성을 검증하여 JSON으로 가져오거나 내보낸다. 원본 TTL·실제 모델·release는 변경하지 않는다. | Implemented |
| `REQ-MDL-004` | 플랜트 모델 차량 범위와 공개자료 검색 범위를 분리한다. | 기존 discovery profile 결합을 폐기하고 검색 조건은 `EvidenceDiscoveryScope`, 모델 대상은 `PlantModelTargetProfile`에서 독립적으로 관리한다. `REQ-EVD-005`, `REQ-MDL-005`로 대체되며 두 범위 사이에는 자동 동기화나 암묵적 제약이 없다. | Superseded |
| `REQ-MDL-005` | 플랜트 모델의 대상 차량 구성과 승인 인스턴스 바인딩을 독립적으로 관리한다. | `PlantModelAsset`에 모델 revision을, 독립 `PlantModelTargetProfile`에 차량 구성·파워트레인·제동 시스템을 저장하고, 승인된 온톨로지 인스턴스만 명시적 model-element binding으로 연결한다. 대상 프로필은 검색 계획·후보 생성에 영향을 주지 않는다. | Implemented |
| `REQ-MDL-006` | 승인된 운용상황을 revision이 고정된 플랜트 모델 확장 사례로 관리한다. | 기존 `PlantModelExtensionCase` 생성·승인·그래프 투영 계약은 `REQ-MDL-007`로 대체한다. 과거 사례와 결정은 삭제하지 않고 읽기 전용 archive로 보존한다. | Superseded |
| `REQ-MDL-007` | 활성 `PlantModelExtensionCase` 워크플로우를 MVP에서 제외한다. | 확장 사례 생성 폼·활성 목록·선택지·검토 동작·그래프 투영·활성 검증을 제공하지 않는다. 현재 운용상황 작업공간은 활성 `extensionCases` collection을 갖지 않으며, 구버전 작업공간의 extension case와 관련 결정은 삭제하지 않고 읽기 전용 `retiredArtifacts.plantModelExtensionCases`와 `retiredArtifacts.reviewDecisions`로 이전한다. 플랜트 모델 자산·대상 profile·요소·관계·P-Level과 승인 인스턴스 바인딩 구성은 계속 제공한다. | Implemented |
| `REQ-REV-001` | 승인과 모델 변경에는 사람의 명시적 결정이 필요하다. | 자동화는 후보만 제안하고 ReviewDecision만 승인 상태를 변경한다. | Approved |
| `REQ-REV-002` | 자동 생성된 후보는 사용자의 명시적 승인 뒤에만 승인 온톨로지 인스턴스로 승격한다. | 검색은 Candidate graph에 `SituationCandidate`/`DefectMechanismCandidate`를 자동 저장할 수 있으나 승인된 `rdf:type`을 만들지 않는다. 승인·취소·재승인은 삭제하지 않는 `ReviewDecision` 사슬과 불변 승인 revision으로 보존하고 `proposedType` 후보 관계와 승인 사실 관계를 구분한다. | Implemented |
| `REQ-REV-003` | 승인 가능한 운용상황 작업 항목은 명시적으로 폐기하고 다시 검토할 수 있어야 한다. | 확장 사례까지 포함한 기존 검토 대상 계약은 `REQ-REV-004`와 `REQ-MDL-007`로 대체한다. 과거 extension-case 결정은 읽기 전용 archive에 보존한다. | Superseded |
| `REQ-REV-004` | 활성 운용상황 작업 항목의 승인·폐기·재검토 이력을 보존한다. | 분류 개념, 관계 추론 상황, 시간 시나리오와 가능성 평가에 `Approved/Discarded/Reopened` append-only `ReviewDecision`을 기록한다. `Discarded`는 원자료·revision·fingerprint를 삭제하지 않고 활성 승인·평가 입력에서만 제외한다. 최초 `Reopened`, 동일 결정 반복과 `Discarded → Approved` 직접 전이는 거부하며, 결정 시각 순서와 상류 승인 의존성을 검증하고 저장 실패 시 메모리 상태를 변경하지 않는다. | Implemented |
| `REQ-REV-005` | 사람의 명시적 승인만 외부 후보를 운용상황 작업공간으로 전달한다. | 온톨로지 정합성 결과가 `Eligible`이고 현재 candidate fingerprint·ontology snapshot이 제안 시점과 같을 때만 `ApprovedForTransfer` 결정을 허용한다. 승인 mapping과 `OperationalCandidateTransfer`는 함께 검증·저장하고 한쪽 저장이 실패하면 둘 다 무변경으로 되돌린다. `NeedsMapping/Inconsistent/InsufficientEvidence`, stale fingerprint, `Discarded/Revoked` 후보는 전달하지 않는다. | Implemented |
| `REQ-VAL-001` | 출처·승인·단위·E/O/P 전이를 SHACL v0.1로 검증한다. | 출처 없는 Claim, 검토 없는 승인, 잘못된 통계 승격과 단위 누락을 탐지한다. | Approved |
| `REQ-VAL-002` | 구동·제동 골든셋을 구성한다. | 온톨로지 관계에서 재현되는 관계 추론 상황 5개와 시간 시나리오의 조합 가능·의도적 모순·정보 부족 사례 각 1개를 포함하고, 기대 relation trace·rule version·Gate·검토 결과를 고정한다. | Approved |
| `REQ-VAL-003` | 자동 위험평가는 MVP에서 제외한다. | 위험점수·ASIL·책임·원인 확정이 자동 산출되지 않는다. | Approved |
| `REQ-VAL-004` | 독립 일일 탐색부터 사람 승인 전달까지 end-to-end 골든 테스트를 둔다. | schedule idempotency, 권리 gate, 부분 실패 manifest, URL·fingerprint 중복, 유사 후보 비병합, ontology restriction 실패, 승인 전 workspace 불변, stale 승인 거부, transfer 원자성, `NoEligibleRelationSubgraph`, 외부 콘텐츠 비실행을 결정적 fixture로 검증한다. | Implemented |
| `REQ-APP-001` | MVP 기술 스택·저장 방식·배포 경계를 확정한다. | 선택 근거와 대안을 ADR로 기록한다. 실제 선택은 TBD이다. | Approved |
| `REQ-APP-002` | 첫 수직 슬라이스는 출처에서 모델 변경 요청까지 추적된다. | GDELT E0 SourceRecord 한 건이 O2 candidate, 사람 승인 상황, ModelGap, ChangeRequest와 검증 명세로 추적된다. E0 경로는 Claim을 자동 생성하지 않으며 본문 이용권이 있는 후속 자료만 Claim 단계를 사용한다. `REQ-APP-003`으로 대체한다. | Superseded |
| `REQ-APP-003` | 현재 수직 슬라이스는 OPERATIONAL 설계 기준에서 플랜트 모델 확장 사례까지 추적된다. | 기존 수직 슬라이스의 활성 `PlantModelExtensionCase` 종점은 `REQ-APP-004`와 `REQ-MDL-007`로 대체한다. | Superseded |
| `REQ-APP-004` | 현재 수직 슬라이스는 설계 source에서 승인·평가된 운용상황까지 추적된다. | 설계 source 중심 수직 슬라이스와 독립 플랜트 모델 구성은 보존하되, 인터넷 탐색 `Paused` 종점을 `REQ-APP-005`로 대체한다. | Superseded |
| `REQ-APP-005` | 일일 탐색에서 정합성 검토·사람 승인·운용상황 관계 추론까지 추적한다. | `DailyAgentRun → SourceRecord → OntologyCandidateProposal → ontology consistency → ApprovedForTransfer → OperationalCandidateTransfer → LinkedExistingSituation/NoEligibleRelationSubgraph`를 양방향 추적한다. 정적 UI는 artifact를 검토·승인하며 네트워크 수집은 worker만 수행한다. 활성 `PlantModelExtensionCase`, 자동 위험평가와 모델 파일 변경은 생성하지 않는다. | Implemented |
| `REQ-SEC-001` | 외부 자료를 신뢰하지 않는 독립 worker 보안 경계를 적용한다. | egress는 registry allowlist의 HTTPS endpoint로 제한하고 redirect host, 응답 크기·시간·빈도·허용 필드를 검증한다. API key는 CI secret으로만 주입하며 로그·artifact·저장소에 기록하지 않는다. 외부 HTML·스크립트·명령·문장 속 지시는 데이터로만 취급하고 실행하지 않는다. worker는 main branch나 온톨로지·플랜트 모델을 자동 수정하지 않고 proposal artifact만 생성한다. | Implemented |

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
| 계약 뉴스 공급자와 기사 본문 권리 범위 | `REQ-SRC-001` | Proposed/TBD |
| 공식 데이터 snapshot의 연도·파일·checksum | `REQ-EVD-001` | Proposed/TBD |
| 대상 플랜트 모델 도구·저장소·revision | `REQ-MDL-001` | Proposed/TBD |
| v0.2 이후 Application Ontology 영구 namespace·release 정책 | `REQ-ONT-001` | Proposed/TBD (`urn:openxontology:application#`은 local v0.2에 고정) |
