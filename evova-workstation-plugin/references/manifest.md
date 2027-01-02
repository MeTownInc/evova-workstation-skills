# manifest 참고: 전체 항목, 권한, 요구 사항, 업데이트, 꺼지는 이유

`plugin.yaml`의 최상위 항목을 모았습니다. 모르는 항목이나 오타가 있으면 manifest 전체가 오류입니다. YAML 1.2 규칙으로 읽으므로 불리언은 `true`와 `false`만 됩니다.

## 최상위 항목

| 항목 | 내용 |
|---|---|
| `plugin` | `id`, `version`, `license`가 필요합니다. `api_version`, `name`, `description`, `homepage`, `depends`, `dependency_versions`는 선택입니다 |
| `permissions` | 쓰는 기능의 목록입니다. 아래 "권한"을 봅니다 |
| `runtime` | 프로세스를 띄우는 플러그인만 둡니다. `kind: python`이나 `kind: external`([선언 참고](declarations.md))입니다. 렌더러, 파일 화면, 뷰만 있으면 적지 않습니다 |
| `requirements` | OS와 GPU 조건입니다. 아래 "요구 사항"을 봅니다 |
| `downloads` | 사용자가 받을 환경 크기, 모델([실행 중인 노드](node-runtime.md)), 실행 파일([선언 참고](declarations.md))입니다 |
| `nodes`, `types`, `converters`, `views`, `create` | 정의 파일의 경로 목록입니다. 적지 않으면 같은 이름의 폴더에 있는 `*.yaml`을 읽습니다(`nodes/*.yaml` 등). `*`는 파일 이름에만 쓸 수 있습니다 |
| `renderer` | 셰이더 렌더러입니다([렌더러 참고](renderer.md)) |
| `output` | `renderer`에 결과를 그릴 렌더러 플러그인의 id를 적습니다 |
| `capabilities` | `train`, `live_snapshot`, `server_render`(모두 기본 `false`)입니다. `train: true`면 결과를 볼 방법으로 `renderer`나 `output.renderer`가 있어야 합니다. 표준 3DGS를 내는 학습기는 `output: {renderer: std3dgs}`로 적습니다 |
| `editors`, `status_items` | [문서 편집기](editor.md)와 [상태 표시줄 항목](status-item.md)입니다. Python 플러그인만 씁니다 |
| `files`, `file_views`, `tool_panels` | [파일 형식](file-types.md), [파일 화면](file-view.md), [도구 탭](tool-panel.md)입니다 |
| `updates` | 새 버전을 찾을 곳입니다. 아래 "업데이트 확인"을 봅니다 |

- `id`는 64자까지이고 `core`는 쓸 수 없습니다. 노드, 타입, 변환기, 뷰, 추가 메뉴 항목의 id는 모두 `<플러그인 id>.`로 시작해야 합니다.
- `version`은 `1.2.3` 형식의 semver입니다.

### 번역 키 적는 법

자리마다 짧은 키와 전체 키가 다릅니다. 어느 쪽이든 글은 `locales/ko.json`의 플러그인 id 아래에 있어야 합니다.

| 자리 | 적는 키 | 예 |
|---|---|---|
| `plugin.name`, `plugin.description` | 점이 없으면 앱이 id를 붙입니다. 점이 있으면 전체 키로 봅니다 | `name`, `sample-cloud.info.name` |
| manifest의 `editors`, `status_items`, `files`, `file_views`, `tool_panels` | id를 뺀 키 | `views.viewer` |
| manifest의 `renderer.params`, `downloads.models` | 전체 키 | `sample-cloud.models.small` |
| `nodes`, `types`, `converters`, `views`, `create`의 YAML | 전체 키 | `sample-cloud.nodes.convert.label` |

## 권한

`permissions`에는 플러그인이 실제로 제공하는 기능을 모두 적습니다. 빠진 것이 있으면 플러그인이 `plugin.capability_missing`으로 꺼집니다. 목록에 없는 이름이나 겹친 이름은 manifest 오류입니다.

| 권한 | 필요한 때 |
|---|---|
| `python` | `runtime.kind: python`일 때 |
| `tools` | `runtime.kind: external`이거나, 노드가 `tools`나 `optional_tools`를 쓰거나, `downloads.tools`를 선언할 때 |
| `nodes` | 노드나 변환기를 정의할 때 |
| `commands` | 노드에 `commands`가 있을 때 (`stop_early`도 포함) |
| `types` | 타입을 정의할 때 |
| `validators` | 타입에 `validator: plugin:…`을 적을 때 |
| `views` | `views/*.yaml`을 정의할 때. 앱의 뷰를 `preview_view`로 쓰기만 하면 필요 없습니다 |
| `create_items` | `create/*.yaml`을 정의할 때 |
| `shaders` | `renderer`가 있을 때 |
| `editors`, `status_items`, `files`, `file_views`, `tool_panels` | 같은 이름의 항목을 선언할 때 |

`permissions`를 아예 적지 않아도 등록은 되고 사용자가 승인할 기능도 똑같이 보입니다. 하지만 의도하지 않은 기능이 섞여도 알 수 없으므로 늘 적습니다. 이 권한은 앱에 등록하는 기능을 정할 뿐, Python 코드의 파일과 네트워크 접근을 막지 않습니다.

## 요구 사항

```yaml
requirements:
  os: [windows, linux]
  arch: [x86_64]
  backend: [cuda]
  cuda: '13.0'
  min_compute_capability: '7.5'
  min_vram_gb: 8
```

| 항목 | 뜻 |
|---|---|
| `os`, `arch` | 지원하는 것의 목록입니다. `windows`, `linux`와 `x86_64`, `aarch64`를 씁니다. 적지 않으면 모두입니다 |
| `backend` | 모두 있어야 하는 GPU 기능입니다. `vulkan`(앱이 쓰는 GPU 장치. Windows에서 D3D12로 그릴 때도 만족함), `cuda`, `ray_tracing` |
| `cuda` | 드라이버가 지원해야 하는 CUDA 버전입니다. `backend`에 `cuda`가 있어야 적을 수 있습니다 |
| `min_compute_capability` | NVIDIA GPU의 세대입니다. 작은따옴표로 감싼 `'8.6'` 형식입니다 |
| `min_vram_gb` | 카드의 제품 용량으로 적습니다. 드라이버가 떼어 두는 몫을 생각해 앱이 5%까지 모자란 것은 받아들입니다 |
| `diagnostic` | `true`면 사용자가 동의한 뒤 `@plugin.compatibility` 함수를 실행합니다. 60초 안에 `True`를 돌려줘야 켜집니다 |
| `cxx_compiler` | 실행할 때 컴파일하는 플러그인만 적습니다([학습 노드](training.md)) |

- CUDA가 없을 때 CPU로도 도는 플러그인은 `cuda`를 요구하지 않습니다. 요구하면 AMD와 Intel GPU가 있는 PC에서 꺼집니다.
- `cuda`만 적으면 화면을 내장 그래픽이 그리는 노트북에서도 NVIDIA GPU가 따로 있으면 켜집니다. `[cuda, vulkan]`처럼 함께 적으면 한 GPU가 둘 다 만족해야 하므로, 화면을 그리는 GPU도 NVIDIA여야 합니다.
- 확인할 수 없는 값(NVIDIA 드라이버가 없는 PC의 VRAM 등)은 끄지 않고 경고합니다.

## 업데이트 확인

`updates`를 적으면 플러그인 창에 업데이트 확인 단추가 생깁니다. 앱은 목록만 조회하며 플러그인의 코드를 실행하지 않습니다.

```yaml
updates:
  kind: git_tags
  address: git+https://example.org/team/cloud.git#plugins/sample-cloud
  preview: false        # true면 시험판(1.2.0-beta.1)도 봄
```

| `kind` | 찾는 곳 |
|---|---|
| `git_tags` | Git의 버전 태그(`1.2.0`, `v1.2.0`) |
| `git_branch` | `branch`에 적은 브랜치. 없으면 설치 주소의 것, 그것도 없으면 기본 브랜치 |
| `github_release` | GitHub 공개 릴리스의 태그 |
| `svn` | 저장소의 최신 리비전 |
| `https` | `address`의 JSON 배열. 항목마다 `version`, `address`(https), `sha256`(압축을 푼 패키지 내용의 해시) |
| `local` | 설치한 로컬 폴더나 압축 파일 |
| `none` | 확인하지 않음 (적지 않은 것과 같음) |

`address`를 생략하면 설치한 주소에서 찾습니다.

## 플러그인이 꺼지거나 노드가 실행되지 않을 때

플러그인 창은 꺼진 이유를 문장으로 보입니다. 사용자가 전한 문장이나 코드에서 원인을 찾을 때 봅니다.

| 코드 | 원인과 고치는 법 |
|---|---|
| `plugin.manifest_invalid` | 모르는 항목, 오타, 범위를 벗어난 값입니다. 메시지의 `reason`에 항목 이름이 있습니다 |
| `plugin.locales_invalid` | `locales/ko.json`이 없거나, 번역 키가 그 파일에 없거나, 최상위 키가 플러그인 id 하나가 아닙니다 |
| `plugin.registry_invalid` | 노드, 타입, 뷰의 YAML이 잘못되었습니다. id의 접두어, 없는 `preview_view`, 모르는 타입을 확인합니다 |
| `plugin.capability_missing` | 쓰는 기능이 `permissions`에 없습니다 |
| `plugin.license_missing` | `plugin.license`가 없습니다 |
| `plugin.approval_required` | 오류가 아닙니다. 사용자가 권한을 허용해야 합니다 |
| `plugin.package_mismatch` | 패키지의 파일을 모두 읽지 못했거나 내용이 바뀌었습니다. 폴더 안에 심볼릭 링크나 정션이 있거나 파일과 폴더가 20,000개를 넘으면 개발용 연결에서도 이 이유로 꺼집니다. 개발용 연결에서 파일을 고친 뒤 노드를 실행할 때 나왔다면 "설치본 다시 확인"을 누릅니다([개발 중 연결](package.md#개발-중-연결과-권한-승인)). 데이터셋 링크와 학습 결과를 플러그인 폴더 밖에 둡니다 (`.git`, `.svn`, `.venv`, `__pycache__`, `node_modules`는 세지 않음) |
| `plugin.requirement_*` | `requirements`가 이 PC에 맞지 않습니다 |
| `plugin.dependency_missing` | `depends`에 적은 플러그인이 없거나 꺼져 있습니다 |
| `plugin.tool_unknown` | 노드가 앱도 모르고 선언하지도 않은 실행 파일을 씁니다 |
| `plugin.shader_compile_failed`, `plugin.interface_mismatch` | 셰이더 오류이거나 `renderer.interface`를 앱이 지원하지 않습니다 |
| `plugin.sdk_too_old` | `runtime.sdk`가 앱에 든 SDK보다 높습니다 |
| `plugin.jit_requires_dev_mode` | `runtime.jit: true`인 플러그인을 설치했습니다. 개발용 연결로만 켜집니다 |
| `python.env_missing`, `python.env_stale` | 환경을 받지 않았거나 `uv.lock`이 바뀌었습니다. 노드에서 "환경 받기"를 누릅니다 |
| `python.entry_unknown` | 노드 YAML의 `entry`와 `@plugin.node(...)`의 이름이 다르거나, 그 함수를 등록하는 모듈을 진입점이 가져오지 않습니다 |
| `python.output_invalid`, `graph.output_missing` | 노드가 선언한 출력을 모두 돌려주지 않았거나 파일이 없거나 작업 폴더 밖입니다([실행 중인 노드](node-runtime.md)의 "돌려주는 값") |
| `graph.validation_failed` | 결과가 타입의 형식에 맞지 않습니다. `reason`에 이유가 있습니다([선언 참고](declarations.md)의 "앱이 제공하는 타입") |
| `python.plugin_exception` | 코드에서 잡지 않은 예외가 났습니다. 실행 로그에 traceback이 있습니다 |
| `python.plugin_crashed`, `python.plugin_hung` | 프로세스가 죽었거나 응답하지 않았습니다([실행 중인 노드](node-runtime.md)의 "응답 없음과 다시 시작") |
