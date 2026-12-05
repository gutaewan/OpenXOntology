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
- `인스턴스 관계`: 원본 명명 인스턴스와 플랜트 모델 초안 요소·의미 클래스·
  요소 관계, 사용자 승인 매핑 아티팩트 가시화
- `AI 자료 추천`: 플랜트 모델 차량 범위로 NHTSA Complaint(E1)·Recall(E4)을
  자동 탐색하고, 현재 온톨로지 의미 범위를 탐색 초점·서명으로 기록하며,
  중복을 제외한 출처·추천 클래스·이유를 검토한 뒤 명시적으로 승인
- `플랜트 모델 구성`: Draft 모델 자산과 안정적 요소 ID, OpenXOntology 클래스
  바인딩, 공개자료 탐색용 차량 연식·제조사·모델, 요소별 P-Level, 모델
  경로·인터페이스, 요소 관계 작성·검증 및 JSON 가져오기·내보내기

온톨로지 구조와 인스턴스 그래프는 마우스 휠로 확대·축소하고 빈 공간을
드래그해 이동할 수 있으며, 전체 보기와 선택 중심 조작도 제공합니다. 현재
기준 TTL에는 명명 인스턴스가 없으므로 인스턴스 화면은 이를 명시하며, 구성
화면에서 작성한 초안을 원본과 구분해 즉시 표시합니다. 구성 UI는 원본 TTL,
실제 모델 파일 또는 release를 자동 변경하지 않습니다.

공개자료 자동 탐색에는 인터넷 연결이 필요합니다. 플랜트 모델 구성에서 미국
대상 차량의 연식·제조사·모델을 한 번 정의하면, 추천 화면 첫 진입 때 로컬
온톨로지 인식 정책 에이전트가 NHTSA Complaint와 Recall을 순차 조회합니다.
사용자는 자료원·검색어·결과 수를 직접 입력하지 않으며, 같은 차량·온톨로지
범위는 명시적으로 `AI 다시 탐색`을 누르기 전까지 반복 조회하지 않습니다.

현재 `AI` 에이전트는 생성형 모델이나 웹 전체 검색 서비스가 아니라
`OntologyAwareDiscovery-v1` 결정정책입니다. NHTSA 공식 API allowlist와
정책에 고정된 구동·제동 용어를 자동 적용하고, `sourceKey`와 canonical 상세 URI로 중복 결과·
중복 소스를 제거하며 활성 승인 자료도 제외합니다. 향후 생성형 planner는 API
키를 브라우저에 두지 않는 별도 보안 backend로 연결해야 합니다.

자동 탐색 결과는 후보일 뿐 자동으로 인스턴스가 되지 않으며, 사용자가 선택
클래스를 확인·수정하고 승인한 뒤에만
`ApprovedMapping` 검토 아티팩트로 그래프에 추가됩니다. 이 아티팩트는 선택
클래스에 `mapsToClass`로 연결되며 도메인 개체의 `rdf:type` 주장이 아닙니다.
활성 승인 상태의 NHTSA 레코드는 안정적인 자료 키 또는 canonical 상세 URI로
다음 추천에서 제외됩니다.
승인은 자료 내용을 사실, 원인 또는 승인 운용상황으로 확정하는 결정이 아니며
위험도를 자동 평가하지 않습니다. 신고 응답의 VIN 필드는 후보로 추출하거나
지속 저장·표시·내보내지 않으며, 공개 요약의 VIN 형식·이메일·미국 전화번호
패턴을 마스킹합니다. 이름·주소·그 밖의 형식은 승인 전에 사람이 확인해야
합니다. 승인·취소·재승인은 append-only `ReviewDecision` 사슬로 보존되고 최신
결정에서 활성 매핑을 계산합니다. 결정 이력과 연결된 모든 매핑 revision은
JSON으로 원자적으로 병합하거나 내보낼 수 있습니다.
브라우저 로컬 저장 방식의 MVP이므로 같은 HTML 파일을 여러 탭에서 동시에
편집하지 말고, 중요한 이력은 JSON으로 내보내 보관해야 합니다.
현재 라이브 자료원은 미국 NHTSA만 지원합니다. 직접 `file://`로 연 HTML의
조회는 브라우저 CORS와 NHTSA API 가용성·트래픽 제어 정책에 의존하며, 한국·
유럽 자료원은 Source Registry 권리 gate와 안정적 API 계약을 확정한 뒤
추가해야 합니다.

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
