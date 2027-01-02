---
name: evova-workstation-plugin
description: Create, update or review an evova-workstation plugin package. Use for plugin.yaml, graph node and data type declarations, Python SDK workers with progress reporting, error codes, model downloads and stop/resume, 3DGS training nodes with CUDA extensions, converters, external tools, preview views, document editors and their Add menu items, status line items, file type icons and file views, scene tool tabs, parameter migrations, validators, compatibility probes, Slang splat renderers, localizations, installation sources and offline packs for PCs without internet.
license: MIT
---

# evova-workstation 플러그인 작성

대상 앱 버전과 기존 패키지의 manifest, 예제 및 SDK를 먼저 확인합니다. 새 패키지는 비공개 앱 소스를 참조하지 않고 독립 폴더에서 작성합니다. SDK는 PyPI의 `evova-workstation-plugin`이며, 아래 표에 없는 버전이나 다른 배포 주소를 추측하지 않습니다.

## 패키지와 실행 환경

플러그인 루트에 `plugin.yaml`을 둡니다. ID는 소문자 영숫자와 하이픈으로 구성하고 처음과 끝은 영숫자로 둡니다. 아래는 Python 노드를 제공하는 경우의 시작점입니다. 전체 항목, 권한마다 필요한 때, 업데이트 선언, 플러그인이 꺼지는 이유는 [manifest 참고](references/manifest.md)에 있습니다.

```yaml
plugin:
  id: sample-cloud
  api_version: 1
  version: 0.1.0
  name: name
  description: description
  license: MIT
permissions: [python, nodes]
runtime:
  kind: python
  lifecycle: task
  python: '3.11'
  sdk: 0.1.0
  lockfile: uv.lock
  entry: sample_cloud.worker:plugin
```

- `plugin.api_version`은 호스트 API 판입니다. 생략하면 1판으로 취급합니다. 패키지 배포 버전은 `plugin.version`에 따로 지정합니다.
- 워커는 기본적으로 작업마다 종료합니다. 준비 비용이 큰 모델을 같은 프로젝트의 여러 노드 실행에서 재사용해야 하면 `runtime.lifecycle: session`을 지정합니다. 작업별 경로, 취소 상태나 입력은 전역 변수에 남기지 않습니다. 취소하거나 실패한 작업의 워커는 다시 쓰지 않으므로, 전역 변수의 모델이 없으면 다시 읽게 작성합니다. 호스트가 어느 시점에든 워커를 다시 시작할 수 있게 작성합니다.
- `plugin.license`에는 패키지의 SPDX 식별자를 적습니다. 조건이 여럿이면 `Apache-2.0 AND BSD-3-Clause`처럼 SPDX 식으로 적어도 됩니다. 적지 않은 패키지는 앱이 켜지 않습니다. 예시 라이선스는 실제 배포 조건으로 교체합니다. 코드와 모델, 사용자가 별도로 받을 도구의 조건을 각각 확인합니다. 비공개 데이터와 인증 정보는 포함하지 않습니다.
- Python 의존성은 패키지의 `pyproject.toml`과 `uv.lock`으로 관리합니다. SDK는 앱이 워커에 제공하므로 `[project] dependencies`에 적지 않고, 개발 의존성으로만 받습니다(아래 "SDK와 앱 버전"). `.venv`, 개발 캐시, 학습 데이터와 모델 가중치를 배포 파일에서 제외합니다.
- 앱은 `uv.lock`으로 설치본마다 Python 환경을 한 번 만듭니다. 여러 창이나 프로젝트가 같은 환경이나 같은 모델을 요청해도 한 번만 만들거나 받고, 모두 같은 진행과 결과를 봅니다. 환경을 만드는 동안 그 플러그인의 노드를 실행하면 실패하지 않고 환경이 끝날 때까지 기다렸다가 시작합니다. 사용 중인 패키지와 캐시는 다음처럼 막힙니다. 그 판의 환경을 만드는 중이면 패키지를 지우거나 업데이트할 수 없습니다(`plugin.in_use_env`). 그 플러그인의 모델을 받는 중이면 패키지를 지울 수 없습니다(`plugin.in_use_model`). 노드가 어느 프로젝트에서든 실행 중이면 패키지를 지우거나 업데이트할 수 없고, 다 만든 환경을 다시 만들 수도 없습니다(`plugin.in_use_run`). 모델을 받는 중에는 그 모델이나 플러그인 캐시를 지울 수 없습니다(`plugin.model_busy`). 앱 밖에서 띄운 다른 프로세스가 같은 환경을 만들거나 같은 모델을 받고 있으면 시작하지 않고 `plugin.env_busy`나 `plugin.model_busy`로 알립니다. 그 프로세스가 그 판의 환경을 만드는 중이면 패키지 지우기도 `plugin.env_busy`로 막힙니다. 플러그인 캐시를 지워도 캐시 폴더의 `.downloads/` 안에 있는 `.lock` 파일은 남습니다. 플러그인 코드는 이 폴더의 파일을 지우지 않습니다. 개발 중 새 판을 설치하거나 환경을 다시 만들어 시험할 때는 실행을 먼저 끝냅니다. 개발용으로 연결한 폴더는 복사하지 않고 그대로 쓰지만, 앱의 Python 환경은 그 폴더의 `.venv`가 아니라 앱 캐시 폴더(`dev-envs/<id>-<연결 경로 해시>/`)에 따로 만듭니다. 그래서 직접 `uv sync`로 만든 `.venv`와 dev 의존성은 앱이 건드리지 않고, 앱 환경은 늘 `uv.lock`과 manifest의 Python 판 그대로입니다. 앱은 설치하거나 연결할 때 환경을 만들지 않습니다. 사용자가 그 플러그인의 노드에서 "환경 받기"나 "모델 받기"를 눌러야 만들고, 노드가 없는 플러그인은 편집기를 열거나 상태 표시줄 항목을 눌러, 진단을 기다리는 플러그인은 플러그인 창 권한 탭의 진단 자리에서 "환경 받기"를 누릅니다. 플러그인 창은 환경과 받은 모델을 보여 주고 지우기만 합니다. `uv.lock`을 바꾸면 환경이 lockfile과 맞지 않는 상태가 되어 같은 곳에 다시 "환경 받기"가 뜹니다. 개발용 연결의 권한 승인은 연결 폴더로 기억하므로 코드를 고쳐도 다시 승인하지 않고, 새 권한을 선언했을 때만 그 권한을 다시 묻습니다. 설치한 패키지는 내용이 바뀌면 다시 승인해야 합니다.
- 모듈을 가져올 때는 등록만 합니다. 대용량 라이브러리 로딩과 GPU 초기화는 실제로 필요한 함수에서 처리합니다. 제어 통신은 SDK에 맡깁니다. 별도 CLI를 실행한다면 취소 시 자식도 정리합니다.
- OS와 GPU 요구 조건은 `requirements`에 선언합니다. NVIDIA GPU가 필요하면 `backend: [cuda]`와 함께 `cuda`(드라이버가 지원해야 하는 CUDA 버전), `min_compute_capability`, `min_vram_gb`를 적습니다. 실행할 때 C++이나 CUDA 확장을 컴파일하면 `cxx_compiler`에 받아들이는 컴파일러를 적습니다([학습 노드](references/training.md)). 요구 조건은 패키지 전체에 하나이므로, 학습 노드와 렌더러를 함께 넣은 패키지는 렌더러도 그 GPU에서만 켜집니다. 실제 실행 검사가 필요한 패키지는 `requirements.diagnostic: true`와 `@plugin.compatibility`를 사용합니다. 인자 없는 함수가 제한 시간 안에 참을 반환해야 합니다. 진단은 사용자가 동의한 뒤 실행되므로 설치나 다운로드를 몰래 수행하지 않습니다.

### SDK와 앱 버전

- 플러그인 폴더에서 `uv add --dev evova-workstation-plugin==0.1.0`으로 SDK를 받으면 자동 완성, 타입 검사와 단위 테스트를 쓸 수 있습니다. 앱은 환경을 만들 때 개발 의존성을 설치하지 않고, 실행할 때는 앱에 든 SDK를 넣습니다. 그래서 개발용으로 받은 버전은 사용자 PC의 실행에 영향을 주지 않습니다.
- `runtime.sdk`에는 필요한 최소 SDK 버전을 `0.1.0` 형식으로 적습니다. Python 런타임의 필수 항목이며 범위나 프리릴리스는 쓸 수 없습니다. 앱에 든 SDK가 이보다 낮으면 앱은 플러그인을 켜지 않고 앱을 업데이트하라고 알립니다(`plugin.sdk_too_old`).
- 개발용으로 받는 SDK는 `runtime.sdk`와 같은 버전으로 맞춥니다. 더 새 SDK로 개발하면 선언한 버전에 없는 API를 써도 타입 검사가 찾지 못합니다. 개발용 연결에서는 앱이 `uv.lock`을 보고 경고합니다(`plugin.sdk_declared_lower`).
- PyPI에 접속할 수 없는 PC에서는 앱이 풀어 둔 사본으로 타입 검사와 테스트를 합니다. Windows는 `%LOCALAPPDATA%\evova-workstation\cache\python-sdk\<내용 해시>\`, Linux는 `${XDG_CACHE_HOME:-~/.cache}/evova-workstation/python-sdk/<내용 해시>/`이고, 이 폴더를 pyright의 `extraPaths`와 pytest의 `pythonpath`에 넣습니다. 이때는 `pyproject.toml`에 SDK를 적지 않습니다. 받을 수 없는 의존성이 있으면 `uv lock`이 실패합니다.
- 공개 API는 `evova_workstation_plugin`에서 바로 가져올 수 있는 이름입니다. 하위 모듈의 나머지는 예고 없이 바뀔 수 있으므로 쓰지 않습니다.
- 기능이 더해지면 SDK 버전만 오르고 기존 플러그인은 그대로 동작합니다. 기존 기능이 없어지거나 바뀌면 `plugin.api_version`이 요구하는 호스트 API 판도 오르므로, 새 판에 맞춰 플러그인을 고쳐 배포합니다.

| 앱 | SDK |
|---|---|
| 개발 중 (첫 릴리스 전) | 0.1.1 |

PyPI에 아직 없는 버전의 API("SDK 0.1.1부터"라고 적은 것)는 일반 개발 의존성으로 받을 수 없습니다. 그 API가 필요 없으면 PyPI에 있는 버전으로 `runtime.sdk`와 개발 의존성을 함께 맞춥니다. 앱의 SDK가 더 높아도 그대로 동작합니다. 꼭 필요하면 `runtime.sdk`에 그 버전을 적고, 위의 앱이 풀어 둔 사본으로 타입 검사와 테스트를 합니다.

## 그래프와 데이터

1. `nodes/*.yaml`에서 노드 ID, 정수 버전, `runtime: python`, `entry`, 포트와 파라미터를 선언합니다. `entry`와 Python의 `@plugin.node(...)`에 같은 이름을 씁니다. 포트와 기본 입력 위젯은 정적 선언으로 결정됩니다.
2. `from evova_workstation_plugin import Plugin`과 `plugin = Plugin()`으로 등록합니다. 실행 함수에서 `ctx.input_path(port)`, `ctx.output_path(port)`, `ctx.param(name)`을 사용합니다. 호스트가 지정한 출력 폴더 안에서만 결과를 만들고 긴 반복 중 `ctx.check_cancelled()`를 부릅니다. 진행, 실패, 모델 받기, "여기서 중단"과 이어 하기, Windows의 한글 경로는 [실행 중인 노드](references/node-runtime.md)를 따릅니다.
3. 기존 타입으로 계약을 표현할 수 있으면 해당 ID를 사용합니다. 다른 패키지 타입도 참조할 수 있습니다. 새 타입은 자신의 ID 아래에 정의하고 외부 공급자는 `plugin.depends`로 선언합니다.
   - 3DGS 결과를 내는 노드는 출력 타입을 `core.GaussianModel`(PLY), `core.GaussianCompressedPly`, `core.GaussianSpz`, `core.GaussianSog`, `core.GaussianGltf`, `core.GaussianUsd` 중 하나로 선언합니다. 이 타입의 출력은 실행이 끝나면 앱 탐색기의 가상 에셋 목록에 나타나고, 사용자가 복사 없이 USD 씬에 넣습니다. 씬은 기본으로 그 노드의 가장 최근 결과를 따르므로, 같은 입력과 파라미터에서 같은 파일을 내도록(캐시 키 규칙) 작성합니다.
4. 사용자에게 보여 줄 이름과 설명, 매개변수와 오류는 번역 키로 둡니다. `locales/ko.json`과 `locales/en.json`은 플러그인 ID를 최상위 키로 둡니다. 예를 들어 노드의 `label: sample-cloud.nodes.convert.label`은 해당 ID 아래의 `nodes.convert.label`을 참조합니다. 앱이 관리하는 `plugins.catalog` 접두어를 중복해서 넣지 않습니다.

특정 공급자의 버전 범위를 제한하려면 `plugin` 아래에 두 필드를 함께 작성합니다. 순환 의존과 선택된 버전의 불일치는 등록을 막습니다. 다른 플러그인의 함수를 직접 호출하지 않고 타입이 맞는 그래프 포트를 연결합니다.

```yaml
depends: [cloud-tools]
dependency_versions:
  cloud-tools: '>=1.2, <2'
```

### 파라미터와 캐시 키

파라미터 타입, 포트의 `requires`와 `tags`, 앱이 제공하는 타입의 저장 형태, 새 타입, 변환기, 외부 도구 노드, 뷰 위젯의 전체 목록은 [선언 참고](references/declarations.md)에 있습니다.

- 호스트는 노드 ID와 `version`, 플러그인 버전, 입력 결과의 해시, 기본값까지 채운 파라미터 전체로 캐시 키를 만듭니다. 같은 키의 결과가 있으면 다시 실행하지 않습니다. Python 노드는 잠금 파일 해시도 키에 들어갑니다. 입력 결과의 해시는 파일 내용이 아니라 그 결과를 만든 노드의 캐시 키로 정하므로, 앞 노드의 키가 같으면 내용이 달라져도 같은 입력으로 봅니다.
- 같은 입력과 파라미터에서 결과가 달라지도록 코드를 바꿨다면 노드 `version`을 올립니다. 플러그인 버전을 올려 배포하면 그 플러그인의 모든 결과가 다시 실행되지만, 노드 버전은 어느 노드의 결과가 바뀌었는지 기록하는 값이므로 함께 올립니다.
- 이미 배포한 노드에 파라미터를 더하면 기존 결과의 키가 모두 바뀌어 다시 실행됩니다. 기본값이 기존 동작과 같다면 그 파라미터에 `omit_default_from_key: true`를 달아, 값이 기본값일 때 키에서 빠지게 합니다. 이 표시를 단 파라미터의 기본값을 나중에 바꿀 때는 노드 버전을 올립니다.

```yaml
params:
  smooth: {type: bool, default: false, omit_default_from_key: true, label: sample-cloud.smooth}
```

- "제한 없음", "끔", "자동"을 0 같은 약속한 수로 나타내지 않습니다. 수 파라미터(`int`, `float`)에 `toggle`을 달면 체크박스와 수 칸이 한 줄로 보이고, 끄면 `ctx.param(name)`이 `None`을 돌려줍니다. `toggle.default`는 새 노드에서 켜져 있는지, `default`는 처음 켤 때의 수, `off_label`은 껐을 때 수 대신 보일 글의 번역 키(없으면 "끔")입니다. `min`은 켰을 때 뜻이 있는 가장 작은 값으로 둡니다.

```yaml
params:
  max_points: {type: int, min: 1, default: 1000000, toggle: {default: false, off_label: sample-cloud.no_limit}, label: sample-cloud.max_points}
```

```python
limit = ctx.param("max_points")   # 꺼져 있으면 None
if limit is not None:
    points = points[: int(limit)]
```

- 고른 값에 따라 쓰는 파라미터가 달라지면 `visible_when`으로 그 값일 때만 파라미터를 보입니다. `param`은 같은 노드의 enum이나 불리언 파라미터이고, `in`에는 그 파라미터의 값(enum은 `values`의 이름, 불리언은 `true`나 `false`)을 적습니다. 값이 `'true'`인 enum은 따옴표로 감쌉니다. 가리킨 파라미터에도 조건이 있으면 그 파라미터가 보일 때만 보입니다. 없는 파라미터, 맞지 않는 값, 순환은 등록 오류입니다.

```yaml
params:
  mode: {type: enum, values: [fixed, auto], default: fixed, label: sample-cloud.mode}
  count: {type: int, min: 1, default: 100, label: sample-cloud.count, visible_when: {param: mode, in: [fixed]}}
  refine: {type: bool, default: false, label: sample-cloud.refine}
  refine_steps: {type: int, min: 1, default: 10, label: sample-cloud.refine_steps, visible_when: {param: refine, in: [true]}}
```

- 노드 크기는 사용자가 크기를 바꿀 때만 바뀝니다. 앱은 노드를 처음 그릴 때 잰 크기(너비 320, 높이 480까지)로 노드를 굳히므로, 고른 값으로 파라미터가 더 보이거나 경로 목록이 늘어도 노드가 커지지 않고 노드 본문이 스크롤됩니다. 포트는 본문 위쪽에 고정되어 스크롤되지 않습니다. 사용자는 크기 조절 손잡이를 두 번 눌러 그 축(모서리는 두 축)을 내용에 맞출 수 있으며, 이때도 너비 640, 높이 960을 넘지 않습니다. 환경과 모델 받기 안내는 노드 본문이 아니라 노드 왼쪽 위의 준비 단추로 여는 창에 있고, 받는 동안의 진행은 노드 아래 띠로 보입니다. 자주 쓰는 파라미터를 앞에 두고, 방식마다 쓰는 파라미터가 많이 다르면 `visible_when`으로 지금 방식의 것만 보이게 해 스크롤을 줄이세요.
- 숨기기는 화면에서만 합니다. 숨은 파라미터도 값이 그래프에 남고 `ctx.param(name)`으로 그대로 들어오며 캐시 키에도 들어갑니다. 숨은 파라미터의 값이 틀리면 실행을 막지 않고 기본값으로 바꿔 넘기므로, 코드는 그 파라미터가 숨는 방식에서 그 값을 쓰지 않아야 합니다.
- 파일이나 폴더를 받는 파라미터는 `type: paths`이고 `select`에 `files`, `directory` 중 받을 것을 적습니다. 사용자가 바깥 파일이나 폴더를 고르면 앱이 바로 프로젝트의 `assets/`로 복사하고, "프로젝트에서…" 창과 탐색기에서 끌어 놓기로는 이미 프로젝트에 있는 파일을 넣습니다. 바깥 폴더는 `extensions`를 적었으면 바로 아래의 그 확장자 파일만, 적지 않았으면 하위 폴더까지 복사하므로, 노드가 읽을 확장자를 모두 적습니다. `extensions`(소문자, 점 없이, 선택)를 적으면 프로젝트 창에 그 확장자의 파일만 보이고, 파일 고르기 창에서도 그 확장자의 파일만 고를 수 있습니다. 노드 안의 `paths` 칸은 요약 한 줄(파일 수, 폴더 수와 안의 파일 수, 찾을 수 없는 경로 수)과 "파일 목록 관리…" 단추만 보이고, 추가, 빼기, 순서 바꾸기는 그 단추로 여는 창에서 합니다. 값의 순서는 사용자가 정한 순서 그대로 노드에 넘어갑니다. `core.ImageSet`(이나 그 하위 타입)을 내는 노드의 `paths` 칸은 `extensions`가 없거나 모두 사진(jpg, jpeg, png, tif, tiff, bmp, webp)일 때만 창에 사진 갤러리 탭이 생기고, 요약도 사진 수로 보입니다. 동영상처럼 사진이 아닌 확장자가 하나라도 있으면 창에는 항목마다 빼기 단추와 폴더 안의 파일 수가 보이는 경로 목록만 있습니다. 사진이 아닌 파일을 받는 칸에는 `extensions`를 꼭 적으세요.
- 그래프에는 `project:assets/videos/clip.mp4`처럼 프로젝트 기준 상대 경로로만 저장되고, 절대 경로 값은 실행되지 않습니다. Python 노드의 `ctx.param(name)`은 절대 경로로 풀린 값을 받으므로 코드는 `project:`를 몰라도 됩니다. 프로젝트 밖을 가리키는 값(`..`, 밖으로 나가는 링크)은 노드를 부르기 전에 호스트가 거부합니다. 캐시 키에는 저장된 값과 함께 파일의 크기와 수정 시각이 들어가므로, 같은 이름의 파일을 고치면 이 노드와 뒤 노드가 다시 실행됩니다. 폴더는 하위 폴더의 파일까지 모두 봅니다. 노드가 읽지 않는 파일이 바뀌어도 다시 실행되므로, 결과를 쓸 폴더나 자주 바뀌는 폴더를 고르게 하지 않습니다. 파라미터로 받지 않고 코드가 직접 여는 파일은 앱이 알지 못합니다.

```yaml
params:
  sources: {type: paths, select: [files, directory], extensions: [mp4, mov], label: sample-cloud.sources}
```

- 파라미터 이름을 바꿀 때는 기존 그래프가 깨지지 않게 이관을 선언합니다 ([편집기와 이관 예제](references/editor.md)).

### 사용자가 볼 사본 (에셋 폴더)

- 노드가 만든 파일을 사용자가 프로젝트 탐색기에서 보고 고치게 하려면 노드 YAML에 `asset_folder: true`를 적습니다. 실행할 때마다 호스트가 프로젝트의 `assets/workflows/<그래프 id>/<노드 id>/<실행 id>/` 폴더를 만들어 `ctx.asset_dir`로 줍니다. 선언하지 않은 노드는 늘 `None`입니다.
- 에셋 폴더는 사본을 두는 곳입니다. 다음 노드는 에셋 폴더가 아니라 출력 경로(`ctx.output_path(port)`, 캐시)의 결과를 받으므로, 출력은 지금처럼 출력 경로에 모두 쓰고, 사용자가 볼 파일만 에셋 폴더에 한 번 더 복사합니다. 사용자가 에셋 폴더의 파일을 지우거나 고쳐도 실행에는 영향이 없어야 합니다.
- 그 자리에 사용자가 둔 파일이나 폴더가 있거나 폴더를 만들지 못하면 `ctx.asset_dir`는 `None`이고, 호스트가 노드에 경고를 띄웁니다. 이때는 사본만 건너뛰고 노드는 정상으로 끝냅니다. 노드가 실패하면 호스트가 그 실행의 에셋 폴더를 지우고, 노드가 아무것도 두지 않은 빈 폴더도 지웁니다.
- 캐시가 맞아 노드가 다시 돌지 않은 실행에는 새 폴더가 생기지 않습니다. 학습 결과처럼 크고 자주 바뀌는 결과는 선언하지 마세요. 사용자는 미리보기 탭의 "에셋으로 저장…"으로 원할 때 복사합니다.
- Python 노드와 `entry`가 있는 외부 노드만 선언할 수 있습니다. 명령줄 틀만 쓰는 외부 노드는 폴더를 받을 자리가 없어 등록 오류입니다.

```yaml
asset_folder: true
```

```python
@plugin.node("masks")
def masks(ctx):
    out = ctx.output_path("masks")
    write_masks(out)                       # 다음 노드가 받는 결과
    if ctx.asset_dir is not None:          # 사용자가 볼 사본
        shutil.copytree(out, ctx.asset_dir / "masks")
    return {"masks": out}
```

### 진행과 지표 보내기

- 미리보기 뷰(노드의 `preview_view`)에는 `view = ctx.view()`로 보냅니다. 노드의 진행은 뷰가 아니라 `ctx.progress`로 알립니다. 노드 아래의 진행 띠와 뷰의 `progress` 위젯이 이 값을 함께 보입니다([실행 중인 노드](references/node-runtime.md)). 수치 하나는 `view.metric(위젯, 값)`, 손실처럼 반복마다 쌓이는 값은 `view.plot(위젯, 반복, 값, series=...)`를 씁니다.
- `ctx.metrics(반복, {이름: 값})`는 결과의 품질 지표(PSNR, SSIM 등)에만 씁니다. 호스트는 마지막으로 받은 값을 노드 결과의 지표로 기록하므로, 손실을 여기로 보내면 품질 지표를 덮어씁니다.
- 3DGS 학습 노드는 학습에 쓴 사진을 선언하면 학습 미리보기 탭에서 사진마다 그 시점의 렌더와 실제 사진을 비교할 수 있습니다. 노드가 왜곡을 편 COLMAP 모델(`colmap.Sparse`)을 받고, 결과 PLY가 그 모델과 같은 월드 좌표이면 됩니다. 노드 YAML에 아래처럼 적고 `preview_view: core.train_preview`를 쓰면, 호스트가 노드를 시작할 때(캐시에서 올 때도) 사진 목록을 보내므로 코드는 필요 없습니다. 평가 사진은 이름 순서로 둔 사진 중 0번부터 그 간격의 사진이며, 학습기가 실제로 빼는 사진과 같은 규칙이어야 합니다.

```yaml
preview_view: core.train_preview
training_views:
  cameras: sparse                   # colmap.Sparse 입력 포트 이름
  eval_split: {param: eval_every}   # 정수 파라미터, 또는 고정 간격 {every: 8}, 평가 사진이 없으면 생략
```

- 자기 뷰를 쓰는 노드는 뷰에 `{kind: training_views}` 위젯을 두면 같은 목록이 채워집니다. 뷰포트 위젯이 함께 있으면 사진 카드를 고를 때 뷰포트가 그 사진의 시점으로 옮겨 가고, "비교" 단추가 렌더와 사진을 나란히 보는 비교 창을 엽니다. 비교 창의 렌더 칸은 그 뷰의 뷰포트라 카메라 조작이 그대로 됩니다.
- 학습 노드가 아니어도 됩니다. 결과를 보이는 노드가 `colmap.Sparse` 선택 입력(`optional: true`)을 두고 `training_views.cameras`로 가리키면, 그 입력을 이었을 때만 목록이 채워집니다. 앱의 3DGS 결과 미리보기 노드(`core.preview_gaussians`)가 이 방식이며, 기본 뷰 `core.gaussians_preview`에도 `training_views` 위젯이 있습니다.
- 뷰포트 위젯이 있는 미리보기는 기본으로 장면을 바로 세워 보입니다. 앱은 노드가 **입력으로 직접 받은** `colmap.Sparse`의 카메라로 위쪽과 바닥을 추정하므로, 노드가 따로 보낼 것은 없습니다. 앞쪽 노드의 SfM 결과를 찾아 쓰지는 않아, 이 입력이 없으면 프로젝트 좌표계로 보입니다. 3DGS만 받는 노드의 미리보기도 바로 세우려면 `colmap.Sparse`를 선택 입력으로 두세요. 보기만 바뀌고 노드가 낸 파일은 그대로입니다. 그래서 3DGS와 `colmap.Sparse`는 받은 SfM 모델의 좌표 그대로 내세요. 노드가 좌표를 돌리거나 옮겨 내면 미리보기의 방향이 어긋나며, 사용자가 뷰의 좌표계 메뉴에서 직접 골라야 합니다.
- 노드가 내는 `core.ImageSet` 폴더에 `image_set.json` 옆으로 `rig.json`(한 rig의 여러 센서로 같은 순간에 찍은 사진임을 알리는 파일)이 있고 사진 목록과 맞으면, 기본 사진 미리보기와 사진 미리보기 노드가 코드 없이 "격자"(줄은 프레임, 칸은 센서)와 "방향 배치"(한 프레임의 사진을 센서 방향에 맞춰 펼친 그림 위에 놓음) 보기를 함께 보입니다. 센서마다 `yaw_deg`, `pitch_deg`(도)를 적어 두세요. 없으면 `cam_from_rig` 회전에서 방향을 구합니다. `rig.json`이 있는데 형식이 틀리거나 사진 목록과 맞지 않으면 노드가 `graph.validation_failed`로 실패합니다. 사진을 골라내는 노드는 `rig.json`도 함께 고치거나 빼야 합니다. 형식은 [선언 참고](references/declarations.md)에 있습니다.
- 3DGS 학습 노드는 이 규칙대로 보내 주는 `TrainingReport`를 씁니다([3DGS 학습 노드](references/training.md)).
- 반복마다 보내지 말고 구간 평균을 일정 간격으로 보냅니다. 예를 들어 전체 반복의 1/100마다와 마지막 반복에 보냅니다. "여기서 중단"을 지원하는 노드는 결과로 남긴 반복 이후에 잰 지표를 결과에 남기지 않습니다.

타입의 내부 형식까지 검사한다면 `types/*.yaml`의 `validator: plugin:summary`와 같은 이름을 등록합니다. 해당 패키지 권한에 `types`와 `validators`를 포함합니다. 아래 코드는 빈 파일을 거부하는 계약의 예입니다.

```python
@plugin.validator("summary")
def check_summary(ctx):
    if ctx.path.stat().st_size == 0:
        return ctx.invalid("sample-cloud.empty_summary")
    return ctx.valid()
```

일반 검사는 새로운 출력과 캐시 재사용 때 수행하므로 비용을 제한합니다. 전체 레코드를 읽는 작업은 같은 이름의 `@plugin.validator("summary", deep=True)`에 분리합니다. 잘못된 내용과 실행 환경의 오류를 구별합니다. 검증기는 출력 파일을 수정하지 않습니다.

## 설치와 전달

- 플러그인을 만들거나 고친 뒤에는 사용자에게 앱에서 할 일을 순서대로 알립니다: 개발용 폴더 연결, 권한 승인, 환경 받기, 파일을 고친 뒤의 "설치본 다시 확인". 새로 더한 권한은 이유도 함께 알립니다. 순서와 고친 것마다 할 일은 [개발 중 연결과 권한 승인](references/package.md#개발-중-연결과-권한-승인)에 있습니다.
- Slang 렌더러는 `renderer`에 인터페이스와 셰이더 경로, 진입점, 속성 및 파라미터를 선언하고 `shaders` 권한을 검토합니다. 필드 전체와 셰이더 예제는 [렌더러 참고](references/renderer.md)에 있습니다.
  - 조명을 읽는 렌더러(인터페이스 3판의 `per_splat`, `per_pixel`)는 `shadeScene`이 돌려주는 색을 씁니다. 이 색에는 라이트 목록, 고른 주변광과 주변광에 붙은 HDR 환경 맵의 split-sum 조명이 모두 들어 있으므로, 환경 맵을 따로 읽지 않아도 됩니다. `lighting().environment`가 `ENVIRONMENT_CUBE`면 환경 맵이 켜진 것이고, 환경 맵 텍스처와 기울기는 셰이더가 직접 다루지 않습니다(재질 값에 대한 기울기만 흐릅니다).
- 로컬 폴더는 `dir+file:./sample-cloud`, 아카이브는 `archive+file:./sample-cloud.zip`, Git은 `git+https://example.org/team/cloud.git@v1#plugins/sample-cloud`처럼 지정합니다. ZIP 또는 TAR 안의 상대 경로, manifest 위치와 링크를 확인합니다.
- 패키지 맨 위에 `README.md`를 두면 플러그인 창의 개요 탭에 보입니다. 선택 사항이며, 앞 16KB만 허용한 Markdown 요소로 보입니다. 원본 저장소, 논문, 참고한 구현의 링크와 사용법은 여기에 적습니다. `plugin.homepage`는 플러그인 자체의 페이지에만 씁니다. 링크는 사용자의 기본 브라우저에서 열립니다.
- `README.md`는 영어로 쓰고, 다른 언어는 `README.<언어>.md`(예: `README.ko.md`)로 같은 폴더에 둡니다. 앱은 지금 언어의 README를 보이고, 없으면 `README.md`를 보입니다. 언어별 README는 16개까지 읽습니다.
- 새로 배포할 때는 버전을 올립니다. 같은 버전이라도 코드가 바뀌면 해시가 달라져 다시 승인이 필요합니다. 사용자가 앱에서 새 버전을 확인하게 하려면 `updates`를 적습니다([manifest 참고](references/manifest.md)).
- 인터넷이 없는 PC에 전달할 때는 플러그인, 모델, Python 패키지를 담은 묶음 폴더를 만듭니다. 만드는 스크립트와 폴더 배치는 [오프라인 묶음](references/offline.md)에 있습니다.
- 패키지를 전달할 때는 설치 주소, 필요한 환경과 권한, 실행 예시, 검증한 앱 버전과 남은 제한을 기록합니다. 테스트할 수 있으면 새 환경의 등록, 취소, 잘못된 출력, 캐시 재사용과 사용자 요청 정밀 검사를 구분해 확인합니다.

새 패키지를 만들 때는 [노드, 타입, 검사 예제와 배포 절차](references/package.md)를 참고합니다. 노드가 실행 중에 앱과 주고받는 것은 [실행 중인 노드](references/node-runtime.md), YAML 필드와 값의 목록은 [선언 참고](references/declarations.md), manifest의 항목과 권한은 [manifest 참고](references/manifest.md)에 있습니다. 앱 없이 노드를 시험하는 방법도 실행 중인 노드 문서에 있습니다. 렌더링과 진행 화면의 경계도 같은 문서에서 확인할 수 있습니다.

3DGS를 학습하는 노드를 만들거나, CUDA 확장을 실행할 때 컴파일하거나, 학습 노드와 전용 렌더러를 한 패키지로 내려면 [3DGS 학습 노드](references/training.md)를 확인합니다. splat을 그리는 셰이더를 만들려면 [렌더러 참고](references/renderer.md)를 확인합니다.

프로젝트 문서 편집기를 만들거나 기존 노드의 파라미터 이름을 바꾸려면 [편집기와 이관 예제](references/editor.md)를 확인합니다. 대상 앱이 이 기능을 지원하는지 확인하고, 설치 전 사용자가 실행 코드와 권한을 검토할 수 있게 설명합니다.

콘텐츠 패널의 우클릭 "추가" 메뉴에 문서 만들기 항목이나 하위 메뉴를 넣으려면 같은 문서의 "추가 메뉴 항목"을 확인합니다. `create/*.yaml`에 선언하고 `create_items` 권한이 필요하며, 앱은 이름을 묻지 않고 기본 이름으로 바로 만듭니다. 씬 트리의 우클릭 "추가" 메뉴에는 `menu: scene`으로 앱의 씬 동작(가져오기, 그룹, 라이트, 카메라 경로, USD 참조)을 부르는 항목을 넣습니다.

앱 아래 상태 표시줄에 플러그인의 상태를 보이려면 [상태 표시줄 항목 예제](references/status-item.md)를 확인합니다. 갱신 함수는 `@plugin.status_item`으로 등록만 하고, 앱이 정한 간격과 사용자 동작에 따라 부릅니다. `python`과 `status_items` 권한이 모두 필요합니다.

탐색기의 파일, 폴더 아이콘이나 파일을 여는 화면을 정하려면 [파일 형식 등록 예제](references/file-types.md)를 확인합니다. `files`에 이름 패턴 규칙을 선언하고 `files` 권한(여는 화면은 `file_views` 권한도)이 필요하며, 다른 플러그인과 같은 패턴이면 사용자가 앱 설정에서 고릅니다. 흔한 형식에 보조 화면만 내려면 `alternative: true`로 "다른 방법으로 열기"에만 둡니다.

파일을 여는 보기나 편집 화면을 HTML로 만들려면 [파일 화면 예제](references/file-view.md)를 확인합니다. 화면은 격리된 iframe에서 돌고 앱과 `postMessage` 메시지로만 파일을 주고받으며, 쓰기는 앱 전체 실행 취소의 한 단계가 됩니다. 동영상처럼 큰 파일은 `content: url`로 그 파일만 읽는 읽기 전용 주소를 받아 `<video>`, `<audio>`로 흘려 받습니다. 컨테이너나 메타데이터를 직접 풀어야 하면 `range_reads: true`로 같은 주소를 범위 요청으로 읽습니다.

씬 편집 화면의 속성 옆에 도구 탭을 더해 고른 요소를 정렬하거나 옮기려면 [도구 탭 예제](references/tool-panel.md)를 확인합니다. `tool_panels`에 HTML을 선언하고 같은 이름의 권한이 필요하며, 뷰포트의 점 찍기와 요소의 변환을 `postMessage`로 앱에 부탁합니다.
