# ASAM OpenXOntology 로컬 사용 환경

ASAM이 공개한 **OpenXOntology Concept v1.0.0** 배포본과, Turtle/OWL 온톨로지를
바로 읽고 검색하고 SPARQL 질의할 수 있는 로컬 Python 환경입니다.

> ASAM은 이 배포본을 현재도 `Concept` 상태로 안내합니다. 실제 표준 적용 전에
> 프로젝트 요구사항에 맞는지 검토하세요.

## 포함 내용

- `ontology/OpenXOntology.ttl`: 공식 Turtle/OWL 온톨로지
- `documentation/html/`: 공식 User Guide 및 Model Reference HTML
- `documentation/pdf/`: 공식 User Guide 및 Model Reference PDF
- `tools/openxontology.py`: 메타데이터 확인, 검색, SPARQL 실행 도구
- `tools/visualize_ontology.py`: 온톨로지·인스턴스·플랜트 모델 워크벤치 생성기
- `queries/list_classes.rq`: SPARQL 예제
- `docs/`: 승인된 MVP 요구사항과 온톨로지·자료원·플랜트 모델 명세
- `visualization/openxontology.html`: 현재 TTL에서 생성된 자체 포함형 플랜트 모델 워크벤치
- `.venv/`: RDFLib가 설치된 로컬 Python 가상환경

## 바로 사용하기

온톨로지가 정상적으로 파싱되는지 확인합니다.

```bash
make verify
```

메타데이터와 리소스 수를 표시합니다.

```bash
make info
```

IRI, 라벨, 설명에서 개념을 검색합니다.

```bash
.venv/bin/python tools/openxontology.py search Vehicle
```

예제 SPARQL 질의를 실행합니다.

```bash
make classes
```

직접 만든 SPARQL 파일도 같은 방식으로 실행할 수 있습니다.

```bash
.venv/bin/python tools/openxontology.py query path/to/query.rq
```

`SELECT`와 `ASK` 결과는 터미널에 TSV 형식으로 출력됩니다. `CONSTRUCT`와
`DESCRIBE` 결과는 기본적으로 Turtle 형식으로 출력됩니다.

## 온톨로지·플랜트 모델 워크벤치

현재 TTL을 기준으로 외부 CDN이나 별도 앱 서버가 필요 없는 단일 HTML 워크벤치를
재생성합니다.

```bash
make visualize
```

생성된 `visualization/openxontology.html`을 브라우저에서 열면 다음 네 화면을
사용할 수 있습니다.

- `온톨로지 구조`: 클래스 이름·IRI·정의, Core/Domain/Other 계층과 상위·하위
  다중 상속 관계 탐색
- `인스턴스 관계`: 원본 명명 인스턴스, SourceRecord, 자동 생성 후보,
  사용자 승인 온톨로지 인스턴스와 플랜트 모델 초안·바인딩 가시화
- `AI 자료 추천`: 플랜트 모델과 독립된 `EvidenceDiscoveryScope`에서 registry
  gate를 통과한 모든 자료원을 자동 탐색하고 중복을 제외한 후보 인스턴스 생성
- `플랜트 모델 구성`: Draft 모델 자산과 안정적 요소 ID, OpenXOntology 클래스
  바인딩, 독립 `PlantModelTargetProfile`, 요소별 P-Level, 모델 경로·인터페이스,
  요소 관계와 승인 인스턴스–모델 요소 바인딩 작성·검증 및 JSON 교환

온톨로지 구조와 인스턴스 그래프는 마우스 휠로 확대·축소하고 빈 공간을
드래그해 이동할 수 있으며, 전체 보기와 선택 중심 조작도 제공합니다. 현재
기준 TTL에는 명명 인스턴스가 없으므로 인스턴스 화면은 이를 명시하며, 구성
화면에서 작성한 초안을 원본과 구분해 즉시 표시합니다. 구성 UI는 원본 TTL,
실제 모델 파일 또는 release를 자동 변경하지 않습니다.

공개자료 자동 탐색에는 인터넷 연결이 필요합니다. 검색 범위는 플랜트 모델과
독립된 `EvidenceDiscoveryScope`입니다. 이 범위에는 관할(`ALL/KR/US/EU`),
언어(`ALL/KO/EN`), 최근 조회일수(1~90), 온톨로지 초점과
`PublicSourceRegistry-v2`만 있으며 차량 연식·제조사·모델은 없습니다. 차량 구성은 플랜트 모델의
`PlantModelTargetProfile`에서만 관리합니다. 추천 화면 첫 진입 때 로컬
온톨로지 인식 정책 에이전트가 검색어와 eligible registry entries를 자동으로
선택하며, 사용자는 자료원·검색어·결과 수를 직접 입력하지 않습니다.
GDELT의 `sourcecountry`는 사건 발생지역이 아니라 매체·출처 국가이므로 화면의
`매체 관할`은 발행처 범위의 근사치입니다. 제목만으로 사건 관할을 확정하지
않습니다.

현재 `AI` 에이전트는 생성형 모델이나 웹 전체 검색 서비스가 아니라
`OntologyInstanceDiscovery-v3` 결정정책입니다. Source Registry에서 `enabled`이고
AI 처리·표시·메타데이터 내보내기·보존 권리와 기술 gate를 통과한 모든 자료원에
정책 용어를 적용합니다. “모든 공개자료”는 무제한 웹 크롤링이 아니라 이 gate를
통과한 전체 자료원을 뜻하며, 현재 유일한 live adapter는 GDELT DOC 2.0
`ArtList` 메타데이터입니다. NHTSA `byVehicle`은 차종 필터를 요구하므로 Planned로
전환했고 GDELT Context·계약 뉴스·일반 웹 검색 backend도 아직 Planned/Blocked입니다.

GDELT 응답에서는 title, URL, domain, language, sourcecountry, seendate만
E0/O1 discovery SourceRecord로 저장합니다. 기사 원문·본문 요약·이미지와 응답의
social image는 가져오거나 저장하지 않습니다. 제목에 구동·제동 정책 용어가
일치한 관련 레코드는 O2 candidate `SituationCandidate`로 자동 생성됩니다.
비관련 메타데이터는 보존하지 않고 정규화 제외·응답 중복·정책 제외 건수를
분리해 감사합니다. 후보는
Application Ontology 인스턴스이며 선택 클래스에는 승인 전
제안 관계인 `proposedType`으로 연결됩니다. 사용자가 클래스와 근거를 확인·수정해
승인한 뒤에만 `ApprovedOperationalSituation` 또는 `ApprovedOntologyInstance`
revision과 선택 OpenXOntology 클래스의 승인된 `rdf:type`을 생성합니다.

자료는 `sourceKey`와 canonical URI로, 후보는 결정적 `SituationFrame-v1`
fingerprint로 중복 제거합니다. MVP가 안전하게 추출한 후보 종류·제안 클래스·
상황·요구·반응·구성품 계열이 모두 같은 상황 패턴만 기존 후보에 근거를
집약합니다. 이 후보는 차량 독립 `OperationalSituationPattern`이며 특정 사고
occurrence의 동일성 판정이 아닙니다. canonical 기사 URL과 SourceRecord는 각각
보존하고, 불완전한 frame은 source-bound 후보로 유지하므로 유사 제목만으로
사건을 병합하지 않습니다.
검색 범위가 바뀌어도 기존 후보 라이브러리는 보존되며 새 범위의 중복 없는
근거와 후보가 누적됩니다. 승인은 자료 내용을 사실·원인·결함으로 자동 확정하는
결정이 아니며 위험도를 자동 평가하지 않습니다. 기사 제목에 차종명이 나타나도
SourceRecord 제목의 일부일 뿐 후보 identity나 플랜트 모델 대상 차량으로
승격하지 않습니다. 승인·취소·재승인은 append-only `ReviewDecision` 사슬로 보존되고 최신
결정에서 활성 승인 인스턴스를 계산합니다. 실행 범위·계획·성공·제외·실패와
처리 건수는 `DiscoveryRun` manifest로 보존합니다. 이 manifest, SourceRecord,
결정 이력과 연결된 후보·승인 revision은 JSON으로 사전 검증 후 일괄 병합하거나
내보낼 수 있습니다. 두 로컬 저장 key 중
하나의 저장이 실패하면 기존값 복원을 시도하지만 브라우저 저장소 자체가 트랜잭션을
제공하는 것은 아닙니다.
브라우저 로컬 저장 방식의 MVP이므로 같은 HTML 파일을 여러 탭에서 동시에
편집하지 말고, 중요한 이력은 JSON으로 내보내 보관해야 합니다.
현재 live registry는 [GDELT DOC 2.0 API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
메타데이터만 지원하며 화면과 JSON에 GDELT 제공 사실을 표시합니다. 직접
`file://`로 연 HTML의 조회는 [공식 DOC endpoint](https://api.gdeltproject.org/api/v2/doc/doc)의
API 가용성·CORS·rate limit에 의존합니다. 한 실행은 최근 90일 이내, 최대
250건으로 제한됩니다. GDELT가 제공한 기사 URL은 원 출판사로 연결되며,
GDELT 메타데이터 이용이 해당 출판사의 기사 본문 이용권을 부여하지 않습니다.

초기 포커스를 바꾸거나 다른 TTL을 사용할 때는 생성기를 직접
실행할 수 있습니다.

```bash
.venv/bin/python tools/visualize_ontology.py \
  --input ontology/OpenXOntology.ttl \
  --output visualization/openxontology.html \
  --focus Decelerate \
  --depth 2
```

## 검증

온톨로지 파싱, 시각화 단위 테스트, HTML 재생성을 한 번에
확인합니다.

```bash
make check
```

MVP의 승인된 요구사항과 현재 미결정 항목은
[`docs/README.md`](docs/README.md)에서 확인할 수 있습니다.

이 도구는 RDF 파싱·검색·SPARQL 질의용이며 OWL/SWRL 추론기는 아닙니다.
공식 User Guide도 이 버전의 전체 온톨로지는 누락된 object property와 SWRL
rule 때문에 현재 추론을 지원하지 않으며, 포함된 data-journey 예제는 축소된
데모라고 설명합니다. 가이드의 HermiT 기반 예제를 재현하려면 Java와
Protégé/HermiT 같은 별도 추론 환경이 필요합니다. 현재 이 컴퓨터에는 Java
runtime이 설치되어 있지 않습니다.

## 가상환경 다시 만들기

`.venv`를 지웠거나 다른 컴퓨터에서 이 폴더를 사용하는 경우 다음 명령으로
재구성합니다.

```bash
make setup
```

Python 3.8.1 이상이 필요하며, 의존성은 `requirements.txt`에 고정되어 있습니다.

## GUI에서 열기

OWL 편집기인 [Protégé](https://protege.stanford.edu/)를 사용하는 경우
`ontology/OpenXOntology.ttl` 파일을 직접 열면 됩니다. Protégé는 이 폴더에
포함하거나 자동 설치하지 않았습니다.

## 출처와 버전

- 공식 배포 페이지: <https://www.asam.net/standards/asam-openxontology/>
- 배포 파일: `ASAM_OpenXONTOLOGY_BS_V1-0-0-PR1-43-g0248cfe.zip`
- 다운로드 확인일: 2026-12-05
- 배포 ZIP SHA-256: `092386ed87059b41cccf060cc0dec5fd72a7fd83797b8fc685d1b2be8d776625`
- 온톨로지 IRI: `http://ontology.asam.net/ontologies/OpenXOntology.owl`
- 버전 IRI: `http://ontology.asam.net/ontologies/OpenXOntology.owl/1.0.0`

라이선스 문구는 `ontology/OpenXOntology.ttl`의 `owl:versionInfo`에 포함되어
있으며, ASAM의 라이선스 안내는 <https://www.asam.net/license/>에서 확인할 수
있습니다.
