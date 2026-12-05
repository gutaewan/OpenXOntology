# ADR-0001: 온톨로지·증거·플랜트 모델의 경계

- 상태: Accepted
- 결정일: 2026-12-06
- 관련 요구사항: `REQ-ONT-001`, `REQ-EVD-002`, `REQ-EVD-003`,
  `REQ-EVD-007`, `REQ-EVD-008`, `REQ-MDL-002`, `REQ-MDL-005`,
  `REQ-SRC-004`, `REQ-REV-001`, `REQ-VAL-003`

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
10. 자동 후보는 승인 전 제안 관계 `proposedType`을 사용하고 사람 승인 뒤에만
    OpenXOntology 클래스의 승인된 `rdf:type`을 생성한다.
11. 자료원 실행은 Source Registry의 enabled·권리·기술 gate로 결정하고
    포함·제외·실패 사유와 실행 범위·정책·처리 건수를 `DiscoveryRun` 감사
    계보에 보존한다.
12. 동일 후보는 결정적 candidate key로 제외하고 exact semantic fingerprint가
    같은 패턴만 근거를 집약한다. 문장 유사도만으로 사건을 병합하지 않는다.
13. 현재 live 일반 뉴스 자료원은 GDELT DOC 2.0의 E0 메타데이터로 제한하고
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

## 결과

- 출처에서 모델 revision까지 양방향 추적이 가능해진다.
- 동일 사건에 상충하는 Claim을 손실 없이 보존할 수 있다.
- 자료의 권위와 사용 목적을 혼동하지 않는다.
- 승인 전 후보의 OWL 추론이 승인 그래프를 오염시키지 않는다.
- Application Ontology, SHACL, 검토 UI와 모델 registry가 추가로 필요하다.

## 재검토 조건

- 실제 플랜트 모델 형식과 connector가 확정될 때
- 자동 보정 또는 위험평가가 범위에 포함될 때
- 공식 표준이 출처·Claim·검토·모델 연결 개념을 제공하게 될 때
