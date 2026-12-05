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

현재 TTL을 기준으로 외부 CDN이 필요 없는 단일 HTML 워크벤치를
재생성합니다.

```bash
make visualize
```

생성된 `visualization/openxontology.html`을 브라우저에서 열면 다음 세 화면을
사용할 수 있습니다.

- `온톨로지 구조`: 클래스 이름·IRI·정의, Core/Domain/Other 계층과 상위·하위
  다중 상속 관계 탐색
- `인스턴스 관계`: 원본 명명 인스턴스와 플랜트 모델 초안 요소·의미 클래스·
  요소 관계 가시화
- `플랜트 모델 구성`: Draft 모델 자산과 안정적 요소 ID, OpenXOntology 클래스
  바인딩, 요소별 P-Level, 모델 경로·인터페이스, 요소 관계 작성·검증 및 JSON
  가져오기·내보내기

온톨로지 구조와 인스턴스 그래프는 마우스 휠로 확대·축소하고 빈 공간을
드래그해 이동할 수 있으며, 전체 보기와 선택 중심 조작도 제공합니다. 현재
기준 TTL에는 명명 인스턴스가 없으므로 인스턴스 화면은 이를 명시하며, 구성
화면에서 작성한 초안을 원본과 구분해 즉시 표시합니다. 구성 UI는 원본 TTL,
실제 모델 파일 또는 release를 자동 변경하지 않습니다.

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
