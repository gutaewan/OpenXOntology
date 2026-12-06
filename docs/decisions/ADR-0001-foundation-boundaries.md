# ADR-0001: 온톨로지·증거·플랜트 모델의 경계

- 상태: Accepted, 0.9.0 amendment 적용
- 결정일: 2026-12-06
- 관련 요구사항: `REQ-ONT-001`, `REQ-EVD-002`, `REQ-EVD-003`,
  `REQ-EVD-007`, `REQ-EVD-008`, `REQ-MDL-002`, `REQ-MDL-005`,
  `REQ-MDL-006`~`007`, `REQ-SRC-004`, `REQ-SRC-005`, `REQ-OPS-001`~`011`,
  `REQ-REV-001`, `REQ-REV-004`, `REQ-APP-004`, `REQ-VAL-003`,
  `REQ-VIS-006`, `REQ-VIS-009`

## 0.9.0 대체 메모

결정 21의 활성 `PlantModelExtensionCase` 승격은 `REQ-MDL-007`과
`REQ-APP-004`로 대체되었습니다. 현재 수직 슬라이스는 승인·평가된 운용상황에서
끝나며, 플랜트 모델 구성과 승인 인스턴스–요소 바인딩은 독립 기능으로 유지합니다.
구버전 확장 사례와 관련 결정은 삭제하지 않고 작업공간 2.1.0의 읽기 전용
`retiredArtifacts`로 이전합니다. 이 메모는 아래 역사적 결정문을 삭제하지 않고
현재 적용 범위만 한정합니다.

## 배경

뉴스·공식자료에서 발견한 구동·제동 상황을 OpenXOntology로 정리하고, 그
상황을 플랜트 모델의 부족한 표현과 변경·검증으로 연결해야 합니다. 기사나
소비자 신고는 주장이고, 통계는 맥락이며, 플랜트 파라미터에는 별도의 시험
근거가 필요합니다.

## 결정

1. ASAM OpenXOntology 원본은 읽기 전용 기준 모델로 유지한다.
2. 출처·Claim·검토·운용상황·모델 브리지는 별도 Application Ontology에 둔다.
3. Source, Claim, Candidate, Approved, Model 및 Audit graph를 분리한다.
4. 제어 요구와 실제 운동학적 반응을 별도 엔티티로 표현한다.
5. 기사·신고·통계·리콜·보정·검증 증거의 역할을 분리한다.
6. 기사나 통계로 플랜트 파라미터를 직접 갱신하지 않는다.
7. 자동화는 후보만 생성하고 승인·모델 변경·release에는 사람 결정을 요구한다.
8. 자동 위험평가는 MVP에서 제외한다.
9. `EvidenceDiscoveryScope`에는 차량 연식·제조사·모델을 두지 않고 관할·언어·
   최근 조회일수·온톨로지 초점과 `PublicSourceRegistry-v2`만 둔다. 차량 구성은
   `PlantModelTargetProfile`에만 유지하며 어느 쪽도 다른 쪽을 암묵적으로
   변경하거나 제한하지 않는다.
10. 자동 후보는 승인 전 제안 관계 `proposedType`을 사용한다. 사람 승인은 불변
    class mapping revision을 만들며, OpenXOntology 클래스의 `rdf:type`은 승인
    기록이 기술하는 실제 domain occurrence를 별도로 materialize할 때만 생성한다.
11. 자료원 실행은 Source Registry의 enabled·권리·기술 gate로 결정하고
    포함·제외·실패 사유와 실행 범위·정책·처리 건수를 `DiscoveryRun` 감사
    계보에 보존한다.
12. 동일 후보는 결정적 candidate key로 제외하고 exact semantic fingerprint가
    같은 패턴만 근거를 집약한다. 문장 유사도만으로 사건을 병합하지 않는다.
13. `Paused` 이전에 구현된 live 일반 뉴스 capability는 GDELT DOC 2.0의 E0
    메타데이터로 제한하고
    title·URL·domain·language·sourcecountry·seendate만 저장한다. 기사 원문·본문
    요약·이미지는 저장하지 않으며 GDELT 제공 사실과 원 출판사 권리의 별도 경계를
    표시한다. SourceRecord는 O1 discovery이고 여기서 생성된 상황 후보는 O2
    candidate이다.
14. 차종 조건이 필요한 NHTSA `byVehicle` 어댑터와 권리·backend가 확정되지 않은
    GDELT Context·계약 뉴스·일반 웹 검색은 live 자동 탐색에서 제외한다.
15. GDELT `sourcecountry`는 매체·출처 국가 필터로만 사용한다. 화면의 매체 관할은
    발행처 범위의 근사치이며 기사 제목만으로 사건 발생지역·관할을 확정하지 않는다.
    `EU`는 EU-27 매체국가 OR 필터로 확장하고 UK는 제외하며 token 매핑은 registry
    query version으로 관리한다.
16. 인터넷·공개자료 자동 탐색은 현재 `Paused` 운영 모드로 전환한다. 탐색 코드와
    기존 DiscoveryRun·SourceRecord·후보·승인 revision은 보존하고, 재활성화에는
    사용자 승인과 Source Registry gate 재검토를 요구한다.
17. 최초 인스턴스 확장 입력은 revision과 checksum을 고정한 `OPERATIONAL.md`
    `CatalogDesignSource`이다. 이는 실제 사건의 증거가 아니라 분류·관계 설계
    근거이며 기준 commit에 포함해 고정하기 전에는 승인 graph 기준으로 사용하지
    않는다.
18. 알려진 분류 개념은 `OperationalClassificationConcept` 온톨로지 인스턴스로
    관리하고 `occurrenceStatus=ClassificationOnly`, 안정적 ID와 class mapping으로
    실제 사건 `DomainOccurrence`와 구분한다.
19. 승인 기록은 별도 불변 revision으로 유지한다. `ReviewDecision`을 분류 개념,
    활동·참여자·조건 인스턴스로 타입화하지 않는다.
20. 결합 가능성은 구조·의미·시간·물리·모델 적용성 Gate와 사람 검토를 거쳐
    `Feasible`, `ConditionallyFeasible`, `Infeasible`, `Undetermined`,
    `OutOfPlantModelScope`로 판단한다. 이 판단으로 위험도·ASIL·책임을 자동
    산출하지 않는다.
21. (0.9.0에서 대체됨) 승인된 관계 추론 상황 또는 시간 시나리오가 `Feasible` 또는 명시적 가정을 가진
    `ConditionallyFeasible`이고 특정 PlantModelRevision의 커버리지가
    `Partial/NotCovered`일 때만 `PlantModelExtensionCase`로 승격한다. 확장 사례는
    모델 Gap·변경 요청·수용 기준·검증 명세를 추적하지만 모델 파일·파라미터·
    release를 자동 변경하지 않는다.
22. 관계 추론 상황은 사용자가 직접 작성하거나 모든 분류 값을 무작위·Cartesian
    product로 조합하지 않는다. prototype 관계는 intended predicate IRI를 담은
    reified `OntologyRelationAssertion`으로 저장하고 base predicate triple은 실제
    occurrence materialization 전에는 만들지 않는다. revision 고정·schema/참조
    검증을 통과한 eligible baseline assertion과 versioned rule의 hierarchy·
    domain/range·cardinality·`requires/excludes` 조건을 만족하는 연결 subgraph만
    결정적으로 후보 생성하고 derivation trace를 보존한다.
23. 시간 전개는 별도 `TemporalScenario`로 유지하되 UI·문서·신규 ID에서 `OS-L3`
    명칭을 사용하지 않는다. legacy `OS-L3-*`는 import alias로만 보존한다.
24. 관계 그래프의 노드는 직접 드래그할 수 있고 `Auto Layout`은 노드 충돌과 간선
    교차를 줄이도록 계층·관계 방향·컴포넌트 간격을 결정적으로 조정한다.
25. local v1 관계 추론 후보 생성은 revision 고정·schema/참조 검증을 통과한
    eligible baseline snapshot에 대한 versioned closed-world rule
    evaluation이다. fingerprint에 Base/Application Ontology checksum, rule·engine·
    entailment/closed-world profile version, node·edge revision과 제약을 포함한다.
    후보 생성은 입력을 승인하지 않으며 downstream 활성화에는 승인 의존성을
    별도로 검증한다.
26. legacy 상황은 relation trace를 재구성한 경우에만 활성 관계 추론 상황으로
    승격한다. 이를 참조하는 legacy 시나리오도 선행 상황이 승격된 경우에만
    `TS-*`로 변환하며, 실패하면 `LegacyNeedsInference`로 차단한다.
27. Application vocabulary의 source of truth는
    `ontology/OpenXApplicationOntology.ttl`이다. JSON seed의 `app:*` IRI는 TTL에
    선언된 class/property를 참조해야 하며 문자열만으로 formal ontology 정의를
    대체하지 않는다. 실제 occurrence materialization SHACL은 후속 범위다.

## 결과

- 출처에서 모델 revision까지 양방향 추적이 가능해진다.
- 동일 사건에 상충하는 Claim을 손실 없이 보존할 수 있다.
- 자료의 권위와 사용 목적을 혼동하지 않는다.
- 승인 전 후보의 OWL 추론이 승인 그래프를 오염시키지 않는다.
- 수동 상황 작성과 무근거 조합을 제거하고 결과마다 사용한 node·edge·rule을
  설명할 수 있다.
- Application Ontology, SHACL, 검토 UI와 모델 registry가 추가로 필요하다.

## 재검토 조건

- 실제 플랜트 모델 형식과 connector가 확정될 때
- 자동 보정 또는 위험평가가 범위에 포함될 때
- 공식 표준이 출처·Claim·검토·모델 연결 개념을 제공하게 될 때
