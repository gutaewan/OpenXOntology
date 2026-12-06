# ASAM OpenXOntology 로컬 사용 환경

ASAM이 공개한 **OpenXOntology Concept v1.0.0** 배포본과, Turtle/OWL 온톨로지를
바로 읽고 검색하고 SPARQL 질의할 수 있는 로컬 Python 환경입니다.

> ASAM은 이 배포본을 현재도 `Concept` 상태로 안내합니다. 실제 표준 적용 전에
> 프로젝트 요구사항에 맞는지 검토하세요.

## 포함 내용

- `ontology/OpenXOntology.ttl`: 공식 Turtle/OWL 온톨로지
- `ontology/OpenXApplicationOntology.ttl`: OpenXOntology에 없는 세부 분류 클래스,
  관계 추론 상황·시간 시나리오·추론 계보·검토 메타데이터를 정의하는 로컬
  Application Ontology v0.3
- `OPERATIONAL.md`: 차량 중심 운용상황 분류·관계 설계 기준
- `data/operational_instance_seed.json`: checksum과 revision이 고정된 최초 분류 개념·관계 규칙·추론 상황·시간 시나리오 작업공간
- `data/operational_classification_bundle.example.json`: 추가 분류 source 병합 예제
- `schemas/operational-classification-bundle.schema.json`: 분류 bundle 1.0.0 교환 스키마
- `ontology-discovery-proposal-batch` 1.0.0: 독립 일일 worker와 정적 검토 UI 사이의 후보 artifact 계약
- `documentation/html/`: 공식 User Guide 및 Model Reference HTML
- `documentation/pdf/`: 공식 User Guide 및 Model Reference PDF
- `tools/openxontology.py`: 메타데이터 확인, 검색, SPARQL 실행 도구
- `tools/visualize_ontology.py`: 온톨로지·인스턴스·플랜트 모델 워크벤치 생성기
- `tools/youtube_search_server.py`: API key를 브라우저에 노출하지 않는 YouTube
  metadata 직접 검색과 권리 확인 로컬 영상 분석용 loopback backend
- `tools/video_analysis_worker.py`: scene/motion 탐색, DETR 객체 검출, IoU tracking,
  OpenXOntology Candidate graph 생성과 exact 중복 억제 worker
- `config/video-model-registry.json`: 승인 모델 revision·라이선스·artifact checksum gate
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

생성된 `visualization/openxontology.html`을 브라우저에서 열면 다음 여섯 화면을
사용할 수 있습니다.

- `온톨로지 구조`: 클래스 이름·IRI·정의, Core/Domain/Other 계층과 상위·하위
  다중 상속 관계 탐색
- `인스턴스 관계`: 운용 분류 클래스, 실제 명명 인스턴스, ontology relation,
  관계 추론 상황, 시간 시나리오, 가능성 평가와 플랜트 모델 관계 가시화
- `운용상황 인스턴스`: `OPERATIONAL.md` baseline과 추가 `CatalogDesignSource`
  분류 bundle의 개념·관계·규칙을 검토하고 추론 상황, 시간 시나리오와 가능성
  평가를 승인·교환
- `독립 Daily Agent 검토함`: 매일 생성된 proposal batch를 가져와 신규·유사 후보,
  온톨로지 정합성, 출처·제한과 운용상황 전달 가능성을 검토하고 승인·폐기
- `YouTube 운용상황 추출`: `신규 영상 검색`을 누르면 로컬 backend가 공식 Data
  API를 직접 검색해 신규·유사 차량 주행 후보와 권리·원본 gate를 표시. 준비된
  영상 metadata와 독립적으로 권리 확인 로컬 파일을 등록해 실제 frame 분석을
  시작·협력적 정지하고 Candidate 인스턴스 graph와 JSON 결과를 검토
- `플랜트 모델 구성`: Draft 모델 자산과 안정적 요소 ID, OpenXOntology 클래스
  바인딩, 독립 `PlantModelTargetProfile`, 요소별 P-Level, 모델 경로·인터페이스,
  요소 관계와 승인 인스턴스 바인딩 작성·검증 및 JSON 교환

온톨로지 구조와 인스턴스 그래프는 마우스 휠로 확대·축소하고 빈 공간을
드래그해 이동할 수 있습니다. 각 노드도 자동 배치 경계 제한 없이 직접 드래그해
배치할 수 있으며,
`Auto Layout`은 노드 겹침과 간선 교차를 줄이도록 간격을 다시 계산합니다. 전체
보기와 선택 중심 조작도 제공합니다. 그래프는 탭의 전체 가용 폭을 사용하고,
노드를 더블클릭하면 그 노드와 직접 연결된 이웃·간선만 표시합니다. 중첩 집중
보기는 `뒤로가기`로 직전 범위를 복원할 수 있습니다. 인스턴스 그래프 노드를
선택하면 오른쪽 속성 패널이 열리고 UML stereotype, 계보·revision과 검토 상태를
확인할 수 있습니다. compact 노드 면의 승인 상태는 색으로 축약하지만 상태 텍스트는
속성 패널과 노드의 `aria-label`에 남습니다. 현재
기준 TTL에는 명명 인스턴스가 없으므로 인스턴스 화면은 이를 명시하며, 구성
화면에서 작성한 초안을 원본과 구분해 즉시 표시합니다. 구성 UI는 원본 TTL,
실제 모델 파일 또는 release를 자동 변경하지 않습니다.

YouTube 기능은 사전 승인 없이 YouTube 시청각 콘텐츠를 다운로드·캐시하지
않습니다. video ID·URL exact 중복은 제외하고 near duplicate는 `Similar`로 남기며,
현재 분석 경로는 권리 근거·증빙 참조가 있는 로컬 파일만 처리합니다. media exact
hash, segment fingerprint, 상황 graph fingerprint 중복을 순서대로 억제하며 권리
확인 스트림의 authorization snapshot·source revision·locator adapter는 후속 범위입니다. 전체
전략과 단계별 라이브러리는
[`docs/video/youtube-operational-instance-extraction.md`](docs/video/youtube-operational-instance-extraction.md)에
정리되어 있습니다.

균등 프레임 캡처만 사용하는 방식은 채택하지 않습니다. 권리 확인 원본·스트림을
저빈도로 탐색한 뒤 scene·motion·track 변화가 있는 구간만 고밀도 연속 프레임으로
재분석합니다. 일반 YouTube player 화면 캡처와 headless 우회는 입력으로 사용하지
않으며, metadata-only 결과는 `Blocked`가 아니라 자동 분석 제한 원인을 표시합니다.

실제 영상 분석의 목표는 시간 구간별 객체·행동·관계에서 중복되지 않은 상황 graph를
도출하는 것입니다. 각 개체는 가장 구체적인 OpenXOntology class에 우선 매핑하고,
적합한 class가 없을 때만 승인된 Application Ontology class를 사용합니다. 둘 다
없으면 Application 하위 class 확장 제안을 만들며 OpenXOntology 원본은 변경하지
않습니다. Ultralytics는 기본 구성에서 제외하고 코드·가중치·학습 데이터 권리가
각각 검증된 모델만 registry 승인 뒤 실행합니다.

직접 검색은 HTML 파일을 단독으로 여는 방식이 아니라 API key를 보호하는 로컬
backend와 함께 실행합니다.

최초 1회 승인 모델을 설치하고 checksum을 확인합니다.

```bash
make video-model-setup
```

로컬 영상 분석만 사용할 때는 YouTube API key가 없어도 서버를 시작할 수 있습니다.

```bash
make youtube-app
```

먼저 Google Cloud Console에서 YouTube Data API v3를 활성화하고, 해당 API로 사용을
제한한 API key를 발급합니다. 키 값은 파일이나 git 설정에 저장하지 않습니다.

```bash
export YOUTUBE_API_KEY='Google Cloud Console에서 발급한 키'
make youtube-app
```

그런 다음 터미널에 표시된 workbench URL을 열고 `YouTube 운용상황 추출 → 신규
영상 검색`을 누릅니다. 기본 포트는 `8765`이며 이미 사용 중이면 서버가 다음 가용
포트를 선택해 실제 URL을 출력합니다. 포트를 고정하려면 `YOUTUBE_PORT=8766 make
youtube-app` 또는 `python tools/youtube_search_server.py --port 8766`을 사용합니다.
검색어는 시스템 정책에 고정되어 사용자가 입력하지 않으며, API key는 브라우저·
HTML·저장소에 기록하지 않습니다.

초기 운용상황 작업공간은 `OPERATIONAL.md`와 SHA-256으로 고정한
`data/operational_instance_seed.json`의 현재 schema에서 생성됩니다. 이미 알고
있는 항목은 OpenXOntology 클래스 자체를 운용상황 분류체계로 사용합니다. 원본보다
세분된 분류가 필요한 경우에만 Application Ontology v0.3에 명시적인 하위 클래스로
정의하며, 실제 상황이 관찰·승인된 뒤에만 해당 클래스의 인스턴스를 생성합니다.
현재 분류 카탈로그의 상세 조건은 온톨로지 인스턴스가 아니라 검토·교환용 JSON
레코드로 관리하고,
추가 설계 기준은 별도 revision·SHA-256이 있는
`operational-classification-bundle` 1.0.0 JSON으로 병합합니다. 가져온 클래스 참조는
항상 `Candidate`입니다. 같은 ID·revision·내용 또는 같은 의미 fingerprint의
항목과 같은 relation fingerprint가 기존 작업공간에 있으면 중복으로 건너뜁니다.
반면 한 입력 bundle 안의 stable ID·의미 fingerprint·relation ID/fingerprint
중복은 입력 오류로 전체 거부합니다. 같은 stable ID의 다른 내용, 다른
revision·내용의 동일 CatalogDesignSource ID 또는 instance IRI 충돌이 하나라도
있어도 작업공간을 바꾸지 않고 bundle 전체를 거부합니다. relation assertion이
없는 새 클래스 참조는 검토 목록에는 추가되지만 관계 추론 상황을 자동으로 만들지
않습니다.
상황은 사용자가 직접 만들거나
무작위 조합하지 않습니다. 분류 클래스 관계는 base predicate triple이 아닌 reified
assertion으로 보존하고, revision 고정·검증을 통과한 eligible baseline과 versioned
closed-world rule을 만족하는 연결 subgraph만 관계 추론 상황 후보로 생성합니다.
관계 추론 상황 카드는 relation assertion을 자연어로 요약하고 ID·관계·규칙·
constraint·checksum·fingerprint는 `자세히 보기` dialog에서 분리해 표시합니다.
승인 가능한 작업 항목은 `Discarded`로 폐기할 수 있지만 revision과 근거는 삭제하지
않고 append-only 검토 이력에 보존하며, 다시 사용하려면 검토를 재개해야 합니다.
승인 graph·평가는 별도 승인 의존성을 요구합니다. 시간 전개는 별도 `시간
시나리오`로 관리합니다. 사용자가 각 revision을
승인하고 구조·의미·시간·물리·모델 적용성 Gate를 검토한 뒤에만
`Feasible`, `ConditionallyFeasible`, `Infeasible`, `Undetermined` 또는
`OutOfPlantModelScope` 판정을 기록합니다. 활성 `PlantModelExtensionCase`
생성·승인·그래프 투영은 종료했으며, 구버전 작업공간의 사례와 결정은 삭제하지
않고 읽기 전용 legacy archive로 보존합니다. 플랜트 모델 자산·대상 profile·요소·
관계·P-Level과 승인 인스턴스 바인딩 구성은 계속 사용할 수 있습니다.
위험도·ASIL·책임은 자동으로
평가하지 않으며 실제 OWL graph, 모델 파일, 파라미터와 release도 변경하지 않습니다.

### `OPERATIONAL.md` 외 운용 분류 클래스 추가

1. `운용상황 인스턴스` 탭에서 `분류 클래스 템플릿`을 내려받습니다.
2. 새 `CatalogDesignSource`의 stable ID, locator, revision, SHA-256과 설명을 기록하고
   각 분류 클래스의 상세 속성·직접 클래스 IRI·원문 위치를 채웁니다.
3. 온톨로지 관계 근거가 있으면 선택적으로 `relationAssertions`를 추가합니다. 관계가
   없으면 클래스 참조만 반입되며 추론 상황은 생성되지 않습니다.
4. `분류 클래스 JSON 병합`으로 파일을 선택하고 추가·중복 제외 건수를 확인한 뒤
   병합을 승인합니다. 반입된 항목은 원자료 상태와 관계없이 `Candidate`입니다.

전체 backup을 복원할 때만 별도의 `작업공간 JSON 교체`를 사용합니다.

### 독립 일일 외부자료 탐색

독립 worker는 기본적으로 매일 `08:00 Asia/Seoul`에 실행됩니다. 저장소의 GitHub
Actions cron은 전날 `23:00 UTC`로 설정하지만 GitHub 사정에 따라 실제 시작은
지연될 수 있습니다. 정적 HTML은 외부 endpoint를 직접 호출하지 않습니다. worker가
생성한 `ontology-discovery-proposal-batch` artifact를 내려받아 `독립 에이전트 후보
JSON 가져오기`로 검토 대기열에 병합합니다.

로컬에서 즉시 한 번 실행하려면 다음 명령을 사용합니다. 같은 현지 날짜·scope·정책의
중복 실행은 state가 차단하며, 명시적으로 다시 시도할 때만 `--force`를 붙입니다.

```bash
make discovery
.venv/bin/python tools/discovery_agent.py run --force
```

결과는 `data/discovery/inbox/`, 중복 제거 state는 `data/discovery/state.json`에
생성되며 둘 다 Git 추적 대상이 아닙니다. 워크벤치에서 내보낸
`openxontology-instance-library.json`을 현재 승인 인스턴스 비교 기준으로 사용할
때는 `--known-library openxontology-instance-library.json`을 추가합니다. 수집 실패도
제한된 재시도 후 `Failed` manifest artifact로 남고, 수동 재시도 전까지 승인·
운용상황 작업공간은 바뀌지 않습니다.

현재 live 자료원은 GDELT DOC 2.0 `ArtList`이며 기사 본문·본문 요약·이미지를 가져오지
않고 title·URL·domain·language·sourcecountry·seendate 메타데이터만 사용합니다.
NHTSA, EU Safety Gate, TAAS·한국 공공데이터와 CARE는 Source Registry에서 권리,
인증, parser gate가 충족될 때까지 `Planned/Blocked`로 남습니다. GDELT가 제공한
메타데이터 권리는 원 출판사 본문의 이용권으로 간주하지 않습니다.

에이전트는 canonical URL·source key와 semantic fingerprint로 exact 중복을 제외하고,
완전히 같지 않은 유사 후보는 자동 병합하지 않은 채 차이를 표시합니다. 후보를
보이기 전에 제안 class의 존재·상속, OWL restriction·disjointness·domain/range·
cardinality, Application relation role과 closed-world profile을 확인합니다. 결과는
`Eligible`, `NeedsMapping`, `Inconsistent`, `InsufficientEvidence` 중 하나이며
`Unknown`은 통과로 보지 않습니다.

사용자는 `Eligible` 후보만 승인할 수 있습니다. 승인 전에는 운용상황 작업공간이
바뀌지 않습니다. 승인 후 `OperationalCandidateTransfer`가 후보·출처·승인 결정·
ontology snapshot과 factor/relation 제안을 고정하고, 현재 relation subgraph가
검증될 때만 기존 관계 추론 상황에 연결합니다. 관계 정보가 부족하면 승인 사실은
보존하되 `NoEligibleRelationSubgraph`로 남기며 임의 상황을 만들지 않습니다.
세부 정책은
[`docs/sources/source-and-evidence-policy.md`](docs/sources/source-and-evidence-policy.md)를
참조하세요.

브라우저 로컬 저장 방식의 MVP이므로 같은 HTML 파일을 여러 탭에서 동시에
편집하지 말고, 중요한 운용상황 작업공간·승인 이력·모델 초안은 JSON으로 내보내
보관하세요.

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
