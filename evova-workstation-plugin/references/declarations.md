# 선언 참고: 파라미터, 포트, 타입, 변환기, 외부 도구, 뷰

YAML 선언의 전체 필드와 값입니다. 모르는 필드는 오류이므로 오타가 있으면 플러그인이 등록되지 않습니다. `label`과 `description`은 모두 번역 키이고, 키는 `locales/ko.json`에 반드시 있어야 합니다. `description`의 문장은 Markdown이며 (i) 도움말로 보입니다.

## 파라미터

모든 파라미터는 `label`, `description`, `omit_default_from_key`, `visible_when`을 함께 쓸 수 있습니다. `int`와 `float`에는 끌 수 있다는 표시인 `toggle`도 쓸 수 있습니다.

| `type` | 필드 | `ctx.param(name)`의 값 |
|---|---|---|
| `int` | `default`(필수), `min`, `max` | `int` |
| `float` | `default`(필수), `min`, `max` | `float`이지만 정수로 올 수 있으므로 `float(...)`로 감쌈 |
| `bool` | `default`(필수) | `bool` |
| `string` | `default`(없으면 빈 문자열) | `str`. 형식은 노드가 직접 검사함 |
| `enum` | `values`(필수), `default`(필수), `value_labels`, `value_descriptions` | `values`의 이름 (`str`) |
| `paths` | `select`(필수), `extensions` | 절대 경로의 목록 |

- `toggle: {default: <불리언>, off_label: <번역 키>}`를 단 파라미터는 끄면 `ctx.param(name)`이 `None`입니다. `toggle.default`(필수)는 새 노드에서 켜져 있는지, `off_label`(선택)은 껐을 때 수 대신 보일 글입니다. 캐시 키에는 끈 상태가 `null`로 들어갑니다. 다른 타입의 파라미터에 적거나, 외부 도구 노드의 `args`에서 `{param.<이름>}`으로 쓰면 등록 오류입니다.
- `value_labels`와 `value_descriptions`는 값 이름에서 번역 키로 가는 맵입니다. 적지 않은 값은 이름 그대로 보입니다. `'true'`, `'false'`처럼 불리언으로 읽히는 이름은 따옴표로 감쌉니다.
- 설명에는 그 선택이 무엇을 바꾸는지, 언제 고르는지와 시간, 품질의 맞바꿈을 적습니다.
- 앱의 일부 노드에 있는 코드 입력(`type: code`)은 앱 내장 노드 전용입니다. 플러그인 노드에 적으면 등록 오류입니다.

```yaml
params:
  model:
    type: enum
    values: [small, large]
    default: small
    label: sample-cloud.nodes.segment.model
    value_labels:
      small: sample-cloud.nodes.segment.model_small
      large: sample-cloud.nodes.segment.model_large
    value_descriptions:
      small: sample-cloud.nodes.segment.model_small_help
      large: sample-cloud.nodes.segment.model_large_help
  threshold: {type: float, min: 0, max: 1, default: 0.5, label: sample-cloud.nodes.segment.threshold}
  prompt: {type: string, default: '', label: sample-cloud.nodes.segment.prompt}
```

## 노드의 그 밖의 필드

| 필드 | 뜻 |
|---|---|
| `description` | 노드의 (i) 도움말 번역 키입니다 |
| `tags` | 노드 검색에만 쓰는 낱말입니다. 번역하지 않으므로 한국어와 영어를 함께 적습니다 |
| `cache` | 기본은 `true`입니다. 바깥에 무언가를 쓰는 노드처럼 매번 실행해야 하면 `false`로 둡니다. 입력과 파라미터가 그대로면 뒤 노드는 다시 돌지 않습니다 |
| `preview_view` | "미리보기" 단추가 여는 뷰입니다. 없으면 첫 출력 포트의 타입에 맞는 앱의 기본 미리보기가 열립니다 |
| `commands` | 뷰의 단추가 보낼 수 있는 명령입니다 (이름 → `{label}`) |
| `deprecated` | `true`면 노드 목록에 보이지 않고, 이미 저장한 그래프에서만 계속 동작합니다. 노드를 없애거나 새 ID로 바꿀 때 한동안 이렇게 남깁니다 |
| `asset_folder`, `training_views`, `param_migrations` | 본 가이드와 [편집기와 이관 예제](editor.md)를 참고합니다 |

## 포트

| 필드 | 뜻 |
|---|---|
| `type` | 타입 ID입니다. 필수입니다 |
| `label`, `description` | 포트 이름과 (i) 도움말의 번역 키입니다 |
| `optional` | 입력을 잇지 않아도 됩니다. 이때 `ctx.inputs`에 그 이름이 없으므로 `"masks" in ctx.inputs`로 확인한 뒤 읽습니다 |
| `requires` | 입력이 받는 태그 값입니다 (태그 → 값 목록) |
| `tags` | 출력에 늘 붙는 태그입니다 (태그 → 값) |
| `schema` | 3DGS PLY의 속성 구성 이름입니다. 양쪽에 모두 있으면 같아야 이어집니다. 표준 3DGS는 `std3dgs`이고, 표준과 다른 열을 내는 노드는 자기 플러그인 ID처럼 겹치지 않는 이름을 적습니다 |
| `type_version` | 그 버전의 타입만 받습니다. 없으면 모두 받습니다 |

```yaml
inputs:
  sparse:
    type: colmap.Sparse
    requires: {camera_model: [PINHOLE, SIMPLE_PINHOLE], undistorted: ['true']}
    label: sample-cloud.nodes.train.sparse
  masks: {type: core.MaskSet, optional: true, label: sample-cloud.nodes.train.masks}
outputs:
  model: {type: core.GaussianModel, schema: std3dgs, label: sample-cloud.nodes.train.model}
```

- 앱은 출력에 선언된 태그만 `requires`와 비교합니다. 출력에 그 태그가 없으면 연결을 막지 않으므로, 꼭 필요한 조건은 노드가 입력 파일에서 직접 확인하고 `NodeError`로 알립니다. 예를 들어 카메라 모델이 파라미터에 따라 달라지는 SfM 노드는 `camera_model` 태그를 붙이지 않습니다.
- 태그 값은 문자열입니다. `'true'`처럼 따옴표로 감쌉니다.
- `colmap.Sparse`를 받는 학습 노드가 왜곡 없는 사진만 읽는다면 위 예처럼 적습니다. 사용자가 왜곡이 남은 결과를 이으려 하면 앱이 왜곡을 펴는 변환기를 권합니다.

## 앱이 제공하는 타입

| 타입 | 저장 형태 |
|---|---|
| `core.ImageSet` | 폴더. `image_set.json`의 `images[].path`가 프로젝트 기준 상대 경로입니다. 사진이 폴더 안에 있지 않을 수 있습니다. 내는 방법은 아래 "사진 묶음을 내는 노드"에 있습니다 |
| `core.MaskSet` | 폴더. 사진마다 `<사진 이름>.png`(8비트 회색, 255는 쓰는 곳, 0은 무시하는 곳)입니다. `a/b.jpg`의 마스크는 `a/b.jpg.png`이고, 사진 이름은 `core.ImageSet` 경로들의 공통 부모 폴더 기준입니다 |
| `colmap.Sparse` | 폴더. COLMAP 모델 파일(`cameras`, `images`, `points3D`의 `.bin`이나 `.txt`)과 `sparse.json`입니다. 카메라, 사진, 점이 하나도 없는 모델은 검사에서 실패합니다 |
| `core.GaussianModel` | PLY 파일 하나. 열 구성은 포트의 `schema`마다 다릅니다. 표준 구성은 아래 "표준 3DGS PLY"에 있습니다 |
| `core.GaussianCompressedPly`, `core.GaussianSpz`, `core.GaussianSog`, `core.GaussianGltf`, `core.GaussianUsd` | 파일 하나 |
| `core.Mesh` | 파일 하나 |
| `core.File`, `core.Directory` | 형식을 정하지 않은 파일이나 폴더. 실험할 때 쓰며, 앱은 "타입 미검증 연결"로 보입니다. 저장 형태(파일이나 폴더)가 같으면 자기 타입의 출력도 이 입력에 이어집니다 |
| `core.SfmReconstruction`, `core.Gaussians` | 저장 형태가 없는 특성입니다. 입력에만 쓰며, 이 특성을 가진 타입을 모두 받습니다 |
| `core.Any` | 무엇이든 받는 입력용 타입입니다. 출력에는 쓰지 않습니다 |

### 표준 3DGS PLY

`core.GaussianModel`의 PLY가 모두 이 구성은 아닙니다. 아래는 포트에 `schema: std3dgs`를 적었을 때 지켜야 하는 구성이고, 앱의 표준 렌더러와 학습기도 이 구성을 씁니다. `vertex` 요소에 다음 열을 둡니다. 열은 이름으로 찾으므로 순서는 상관없습니다.

| 열 | 값 |
|---|---|
| `x`, `y`, `z` | 중심 |
| `f_dc_0..2` | SH 0차 계수. 화면의 색은 `0.28209479 × f_dc + 0.5`입니다 |
| `f_rest_0..` | SH 1차 이상의 계수. 채널마다 이어서 R 전부, G 전부, B 전부의 순서입니다. 1차면 9개, 2차면 24개, 3차면 45개이고, 0차면 적지 않습니다 |
| `opacity` | sigmoid를 적용하기 **전**의 값(logit) |
| `scale_0..2` | 축마다 표준편차의 자연로그 |
| `rot_0..3` | 회전 quaternion `w, x, y, z`. 정규화하지 않아도 됩니다 |

- 열이 다르거나, 열 이름은 같아도 값의 뜻이 다르면(로그를 씌우지 않은 크기 등) `std3dgs`로 적지 않습니다. 자기 `schema` 이름을 적고, 그 열을 읽는 [렌더러](renderer.md)를 함께 냅니다. 열의 이름과 뜻은 플러그인이 정하고 README에 적습니다.
- 3DGS를 받는 노드는 입력에도 자기가 읽는 `schema`를 적습니다. 상대 포트가 `schema`를 밝히지 않으면 다른 구성도 이어질 수 있으므로, 필요한 열이 있는지 확인하고 없으면 빠진 열 이름을 알리는 오류를 냅니다. 모르는 열은 지우지 않고 그대로 옮깁니다.
- 쓸 때는 `binary_little_endian`, `float`로 씁니다. 읽을 때는 big endian, ASCII, `double`, `nx`처럼 남는 열도 올 수 있습니다. 다른 도구가 만든 파일을 사용자가 이을 수 있기 때문입니다.
- 실행 뒤의 검사는 파일이 `ply`로 시작하는지만 봅니다. 열이 빠지거나 값이 NaN인 파일도 통과하므로 노드가 직접 확인합니다. 점이 0개인 파일도 통과하지만 화면에는 아무것도 보이지 않습니다.
- 출력 포트는 빠짐없이 돌려줘야 하므로, 고른 점만 내는 포트는 고른 점이 없을 때 점이 0개인 PLY를 냅니다. 가짜 점을 넣지 않습니다.

```python
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


def write_gaussian_ply(path: Path, columns: dict[str, NDArray[np.float32]]) -> None:
    """열 이름마다 길이가 같은 1차원 배열을 받아 씀."""
    count = len(columns["x"])
    rows = np.empty(count, dtype=[(name, "<f4") for name in columns])
    for name, values in columns.items():
        rows[name] = values
    header = ["ply", "format binary_little_endian 1.0", f"element vertex {count}"]
    header += [f"property float {name}" for name in columns]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as file:
        file.write(("\n".join([*header, "end_header"]) + "\n").encode("ascii"))
        rows.tofile(file)
```

### SfM 결과의 사진 위치

`sparse.json`의 형식입니다. 모델의 사진 이름은 `image_root` 기준 상대 경로이고, `base`가 `project`면 프로젝트 폴더, `artifact`면 이 결과 폴더가 시작점입니다. `colmap.Sparse`를 읽는 노드는 사진 폴더를 추측하지 말고 이 값을 씁니다. Python에서는 `ctx.sparse(port)`가 이 파일을 읽어 줍니다.

```json
{
  "version": 1,
  "camera_model": "PINHOLE",
  "undistorted": true,
  "image_root": {"base": "artifact", "path": "images"},
  "images": 120,
  "points": 45210
}
```

### 사진 묶음을 내는 노드

앞 노드의 사진에서 골라내거나 순서를 바꾸는 노드는 사진을 복사하지 않고 목록만 새로 씁니다. `images`의 항목을 그대로 옮기면 해시와 원래 이름도 함께 남습니다.

```python
import json
from typing import Any

from evova_workstation_plugin import NodeError, RunContext


def keep_every(ctx: RunContext) -> dict[str, str]:
    data: dict[str, Any] = json.loads((ctx.input_path("images") / "image_set.json").read_text("utf-8"))
    data["images"] = data["images"][:: int(ctx.param("every", 2))]
    if not data["images"]:
        raise NodeError("sample-cloud.no_images")
    out = ctx.output_path("images")
    out.mkdir(parents=True, exist_ok=True)
    (out / "image_set.json").write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    return {"images": str(out)}
```

```json
{
  "version": 1,
  "images": [
    {"path": "assets/room/0001.jpg", "sha256": "0a4067b11ce1e23d5229203f11c718a823060d15a4b23fa2372a7d4b77cbbc60", "size": 2483120}
  ]
}
```

| 필드 | 뜻 |
|---|---|
| `images[].path` | 프로젝트 기준 상대 경로(`/` 구분). 프로젝트 안에 있는 파일이어야 합니다 |
| `images[].sha256`, `size` | 파일의 해시(소문자)와 바이트 수. 필수입니다 |
| `images[].original_name` | 앱이 사본의 이름을 ASCII로 바꿨을 때의 원래 이름 (선택) |
| `images[].video`, `videos` | 동영상에서 뽑은 프레임이면 `{source, time}`(`videos`의 순번과 시각 초)과 `[{path, duration}]` (선택) |

- 사진이 한 장도 없거나 가리킨 파일이 없으면 `graph.validation_failed`로 실패합니다.
- 색 보정처럼 **새 사진 파일을 만드는** 노드는 `core.ImageSet`으로 낼 수 없습니다. 작업 폴더는 노드가 끝나면 이름이 바뀌어 `path`로 가리킬 수 없고, 앱이 새 사진을 둘 자리를 아직 주지 않습니다. 프로젝트 폴더에 직접 쓰는 방법으로 피하지 말고, 사용자에게 이 제한을 알립니다.

한 rig의 여러 센서로 찍은 사진이면 같은 폴더에 `rig.json`을 둡니다. 입력에 이 파일이 있으면 골라낸 사진에 맞춰 `frames`를 고쳐 함께 냅니다.

```json
{
  "version": 1,
  "kind": "dual_fisheye",
  "image_root": "assets/rig",
  "ref_sensor": "front",
  "pose_accuracy": "calibrated",
  "sensors": [
    {
      "id": "front",
      "camera": {"model": "PINHOLE", "width": 1600, "height": 1600, "params": [800, 800, 800, 800]},
      "cam_from_rig": {"rotation": [1, 0, 0, 0], "translation": [0, 0, 0]},
      "yaw_deg": 0, "pitch_deg": 0
    }
  ],
  "frames": [{"id": "000001", "images": {"front": "assets/rig/front/000001.jpg"}}]
}
```

- 사진의 경로는 `<image_root>/<센서 id>/<이름>`이고, 한 프레임의 사진은 센서마다 이름이 같아야 합니다.
- 목록의 사진은 모두 정확히 한 프레임에 들어가야 합니다. 사진이 없는 센서는 프레임에서 빼고, 사진이 하나도 없는 프레임은 지웁니다.
- `ref_sensor`의 `cam_from_rig`는 단위 변환이어야 합니다. `rotation`은 `[w, x, y, z]`, `translation`은 미터이고 rig 좌표에서 센서 좌표로 가는 변환입니다.
- `pose_accuracy`는 `exact`(계산으로 만든 가상 카메라)나 `calibrated`(측정한 값)입니다. 센서에 `lens`, 프레임에 `time`, `source`, `source_frame`을 더 적을 수 있고, 다른 필드는 오류입니다.

## 새 타입

```yaml
id: sample-cloud.DepthSparse
version: 1
kind: format
storage: directory
extends: colmap.Sparse
validator: plugin:depth_sparse
label: sample-cloud.types.depth_sparse
```

- `kind`는 파일 형식이면 `format`, 분류만 나타내면 `trait`입니다. `format`에는 `storage`(`file`이나 `directory`)가 필요합니다.
- `extends`는 이미 있는 타입에 데이터를 더할 때 씁니다. 원래 타입을 받는 노드에 그대로 이어지므로, 원래 형식을 온전히 지키고 파일만 더해야 합니다.
- `validator: plugin:<이름>`은 `format`에만 쓸 수 있고, 이름은 소문자로 시작하는 소문자, 숫자, `_`입니다. 일반 검사는 60초, 정밀 검사는 30분 안에 끝나야 합니다. 검사 함수의 `ctx`에는 `path`, `type_id`, `version`, `deep`, `cancelled`가 있고, 오래 걸리는 검사는 `ctx.cancelled`를 확인해 일찍 끝냅니다. 거부할 때는 `ctx.invalid("sample-cloud.bad_row", row=3)`처럼 번역 키와 글의 `{{row}}`에 들어갈 값을 넘깁니다.
- `implements: [core.Gaussians]`는 그 특성을 받는 노드에 이어지게 합니다. 특성을 받는 노드도 형식마다 읽는 코드가 필요하므로, 앱의 노드가 새 형식을 읽지는 못합니다. 앱의 노드에 이으려면 앱이 읽는 타입으로 바꾸는 변환기를 함께 냅니다.

## 변환기

한 타입을 다른 타입으로 바꾸는 노드입니다. `converters/*.yaml`에 선언하고 권한은 `nodes`입니다. 앱은 팔레트의 "변환"에 보이고, 바로 이을 수 없는 두 포트를 이으려 할 때 사이에 넣도록 권합니다.

```yaml
id: sample-cloud.depth_to_ply
version: 1
kind: converter
runtime: python
entry: sample-cloud.depth_to_ply
from: sample-cloud.DepthSparse
to: core.GaussianModel
lossless: false
loss: sample-cloud.converters.depth_to_ply.loss
label: sample-cloud.converters.depth_to_ply.label
```

- Python에서는 노드와 똑같이 `@plugin.node("sample-cloud.depth_to_ply")`로 등록합니다. 입력 포트 이름은 `input`, 출력은 `output`이고 파라미터는 없습니다.
- 잃는 정보가 있으면 `lossless: false`와 `loss`(무엇을 잃는지 적은 번역 키)를 적습니다. 앱이 고르는 창에서 경고로 보입니다.
- 왜곡을 펴는 것처럼 태그가 바뀌면 `sets_tags: {undistorted: 'true'}`로 알립니다.
- 앱은 변환기 하나로 이어지는 경우만 권합니다.

## 외부 도구 노드

앱이 받아 주는 실행 파일을 Python 없이 부르는 노드입니다. manifest에 `runtime`을 `kind: external`로 적고, 권한에 `tools`를 넣습니다. 도구는 앱이 제공하는 `colmap`, `brush`, `ffmpeg`와 manifest에 [스스로 선언한 실행 파일](#실행-파일-선언하기)을 쓸 수 있습니다. 앱의 도구는 받아 주지 않는 플랫폼도 있습니다(Linux의 `colmap`). 앱의 `ffmpeg`는 LGPL 빌드라 `libx264` 같은 GPL 인코더가 없습니다.

```yaml
plugin:
  id: sample-tools
  api_version: 1
  version: 0.1.0
  name: name
  description: description
  license: MIT
permissions: [nodes, tools]
runtime:
  kind: external
  tools: [ffmpeg]
```

```yaml
id: sample-tools.frames
version: 1
runtime: external
tool: ffmpeg
args: ['-y', '-i', '{input.video}', '-vf', 'fps={param.fps}', '{output.frames}/%06d.png']
category: input
label: sample-tools.nodes.frames.label
inputs:
  video: {type: core.File, label: sample-tools.nodes.frames.video}
outputs:
  frames: {type: core.Directory, label: sample-tools.nodes.frames.frames}
params:
  fps: {type: float, min: 0.1, max: 60, default: 2, label: sample-tools.nodes.frames.fps}
```

- `args`에서 `{input.<포트>}`, `{output.<포트>}`, `{param.<이름>}`, `{work_dir}`를 실행할 때 채웁니다. 폴더 타입의 출력 폴더는 앱이 미리 만들고, 파일 타입의 출력은 확장자 없는 경로이므로 그 경로 그대로 써야 합니다. 셸을 거치지 않으므로 따옴표나 `&&`는 쓸 수 없고, 인자마다 목록의 항목 하나로 적습니다.
- 실행 파일을 한 번만 부르고 종료 코드로 성공을 판단합니다. 진행률, 여러 단계, 조건에 따라 달라지는 인자, 잇지 않은 선택 입력은 다루지 못합니다. 이런 것이 필요하면 Python 노드로 만듭니다.
- `entry`는 적지 않습니다. 앱에 든 구현을 고르는 필드라 다른 패키지에서는 쓸 수 없습니다.

### 실행 파일 선언하기

앱이 제공하지 않는 실행 파일은 `downloads.tools`에 선언합니다. 사용자가 노드에서 라이선스와 배포처를 보고 받으면, 앱이 크기와 SHA-256을 확인하고 풀어 둡니다. 외부 도구 노드와 [Python 노드](node-runtime.md#외부-실행-파일-쓰기)가 모두 쓸 수 있습니다.

```yaml
runtime:
  kind: external
  tools: [meshtool]
downloads:
  tools:
    - id: meshtool                  # 소문자, 숫자, _, -
      version: 2.3.0
      license: AGPL-3.0-only        # SPDX 식별자
      source: 'https://example.org/meshtool'
      platforms:                    # windows-x86_64, linux-x86_64 가운데 하나 이상
        windows-x86_64:
          url: 'https://example.org/releases/2.3.0/meshtool-windows.zip'
          size: 52428800
          sha256: 0a4067b11ce1e23d5229203f11c718a823060d15a4b23fa2372a7d4b77cbbc60
          archive: zip              # zip, tar, tar.gz, tar.xz, none(압축하지 않은 파일 하나)
          strip_components: 1       # 압축 파일의 맨 위 폴더 하나를 떼어 냄 (기본 0)
          executable: bin/meshtool.exe
          exclude: ['*.pdb']        # 풀지 않을 파일 (선택)
          env: {MESHTOOL_DATA: '{dir}/share'}   # {dir}은 푼 폴더 (선택)
        linux-x86_64:
          url: 'https://example.org/releases/2.3.0/meshtool-linux'
          size: 48234496
          sha256: 5f2c67b11ce1e23d5229203f11c718a823060d15a4b23fa2372a7d4b77cbbc60
          archive: none
          executable: meshtool
```

- 노드 YAML에는 선언한 `id`를 그대로 적습니다(`tool: meshtool`). 플러그인 id를 앞에 붙이지 않습니다. 앱의 도구와 이름이 같으면 선언한 것을 씁니다. 다른 플러그인이 선언한 도구는 쓸 수 없습니다.
- 어디에도 없는 도구를 적으면 플러그인이 `plugin.tool_unknown`으로 꺼집니다.
- 폴더에 풀면 바로 실행되는 배포물만 됩니다. 설치 프로그램(`.msi`, `setup.exe`)과 관리자 권한이 필요한 것은 쓸 수 없습니다. Linux의 실행 파일이 쓰는 시스템 라이브러리는 앱이 받지 않으므로 정적 빌드나 라이브러리를 함께 담은 배포물을 고릅니다.
- 주소는 버전이 고정된 릴리스 파일을 씁니다. `releases/latest`처럼 내용이 바뀌는 주소는 배포처가 새 파일을 올리는 순간 받기가 막힙니다.
- `license`는 그 실행 파일의 라이선스입니다. 도구를 다른 프로세스로 실행해도 배포와 이용 조건은 지켜야 하므로 직접 확인하고 적습니다.
- 선언하지 않은 플랫폼에서는 노드가 쓸 수 없다고 보입니다. 플러그인 전체가 한 운영체제에서만 돌면 `requirements.os`도 적습니다.

## 렌더 뷰의 위젯

`views/*.yaml`에 위젯을 적은 순서대로 보입니다. 위젯 ID는 소문자로 시작하는 소문자, 숫자, `_`입니다. 모든 위젯은 `label`, `description`, `area`(`main`, `side`, `bottom`)를 가질 수 있습니다.

| `kind` | 내용 | 추가 필드 | Python에서 채우기 |
|---|---|---|---|
| `viewport` | 3DGS나 SfM 결과의 3D 화면 (뷰에 하나만) | | `ctx.snapshot`, `view.set_splats`, `view.set_sparse` |
| `progress` | 노드의 진행 | | `ctx.progress`를 그대로 보임 |
| `metric` | 이름과 수치 하나 | `format`: `number`(기본), `integer`, `percent`(0~1), `duration`(초) | `view.metric(id, 값)` |
| `plot` | 선 그래프 | `series: [{id, label}]`, `log_scale` | `view.plot(id, x, y, series=...)` |
| `images` | 사진 목록 | | `view.images(id, [...])`, `view.image(id, path)` |
| `text` | Markdown 문장 | `text`: 처음에 보일 번역 키 | `view.text(id, 키, {값})` |
| `button` | 노드에 명령 보내기 | `command`: 노드의 `commands`에 있는 이름 | `ctx.poll_commands()`, `ctx.stop_requested` |
| `training_views` | 학습 사진과 렌더의 비교 | | 노드의 `training_views` 선언으로 앱이 채움 |
| `timeline` | 카메라 경로의 재생 | `source: camera_track` | 앱이 채움. 다른 뷰의 씬을 보는 뷰에만 둠 |
| `files`, `features` | 파일 목록, SfM 특징점 | | SDK에 채우는 함수가 없음. 앱의 기본 미리보기가 씀 |

```yaml
id: sample-cloud.train_view
title: sample-cloud.views.train.title
widgets:
  viewport: {kind: viewport}
  progress: {kind: progress, label: sample-cloud.views.train.progress}
  stop: {kind: button, command: stop_early, label: sample-cloud.views.train.stop}
  splats: {kind: metric, format: integer, label: sample-cloud.views.train.splats}
  loss:
    kind: plot
    label: sample-cloud.views.train.loss
    log_scale: true
    series: [{id: loss, label: sample-cloud.views.train.loss}]
  renders: {kind: images, label: sample-cloud.views.train.renders}
```

앱은 노드가 끝나거나 결과가 캐시에서 올 때, 뷰에 아래 ID의 위젯이 있으면 출력으로 채웁니다. 코드는 필요 없습니다. 출력 포트를 적은 순서로 보고, 위젯마다 처음 맞는 출력만 씁니다.

| 위젯 ID | 출력 타입 | 내용 |
|---|---|---|
| `viewport` | 3DGS, `colmap.Sparse` | 3D 화면. 3DGS면 "씬에 추가"도 켜집니다 |
| `splats` (`metric`) | `core.GaussianModel` | splat 수 |
| `cameras`, `points` (`metric`) | `colmap.Sparse` | 등록된 사진 수, 점 수 |
| `features` (`features`) | `colmap.Sparse` | 사진과 특징점 |
| `images` (`images`) | `core.ImageSet` | 사진 목록 |
| `files` (`files`) | 그 밖의 타입 | 파일 목록 |

- 3DGS를 내는 후처리 노드는 `viewport` 위젯만 두면 됩니다. 같은 파일을 `ctx.snapshot_dir`에 복사해 `view.set_splats`로 보낼 필요가 없습니다. 3DGS 출력이 둘이면 보일 것을 먼저 적습니다.
- 위 ID에 노드가 다른 내용을 보내면 끝날 때 출력으로 바뀝니다. 다른 사진을 보이는 `images` 위젯이라면 ID를 `rejected_photos`처럼 다르게 짓습니다.
- 노드가 `ctx.view()`로 직접 보낸 내용(수치, 그래프, 글, 사진)은 결과와 함께 캐시에 남아, 다음 실행에서 노드가 캐시에서 와도 다시 보입니다. `ctx.snapshot_dir`에 만든 사진은 사용자가 처음 실행의 기록을 지우면 보이지 않으므로, 꼭 남겨야 하는 그림은 출력으로 냅니다.
- `button`은 노드가 실행 중일 때만 누를 수 있습니다. 실행이 끝난 뒤 보기를 바꾸는 단추로는 쓸 수 없습니다. 전과 후처럼 여러 3DGS를 바꿔 보게 하려면 모두 출력으로 내어 사용자가 미리보기 노드를 하나씩 잇게 합니다.
- 표와 막대그래프 위젯은 없습니다. 사진마다의 값은 `ViewImage`의 설명으로, 분포는 `plot`에 칸마다 양쪽 끝 점 두 개를 보내 계단 모양으로 그립니다. x가 같은 점을 여러 개 보내도 됩니다.
- `plot`은 선마다 점 2,000개까지 보이고, 넘으면 사이의 점을 솎습니다. `images`는 한 번에 2,000장 이하로 보냅니다. 목록 전체가 1 MiB를 넘으면 그 변경이 버려집니다.
- `text`의 글은 값을 넣은 뒤 Markdown으로 읽습니다. 파일 이름처럼 밖에서 온 값의 `*`나 `_`는 서식이 될 수 있습니다.
- `scene`은 보통 적지 않습니다. 뷰포트가 있으면 자기 씬(`own`), 없으면 `none`입니다. `scene: {ref: core.edit}`는 사용자가 편집 중인 씬을 다른 카메라로 보는 뷰입니다.
- `view.images`에는 프로젝트 안의 파일이면 복사하지 않고 그 경로를 그대로 보냅니다(입력 사진은 `ctx.project_dir / item["path"]`). 큰 사진은 앱이 줄여 보입니다. 새로 만든 그림은 `ctx.snapshot_dir`에 다 쓴 뒤 보냅니다. 작업 폴더의 파일은 실행이 끝나면 보이지 않습니다 ([실행 중인 노드](node-runtime.md)의 "만드는 중의 결과 보이기"). 설명은 `ViewImage(path, caption)`로 붙이며 번역하지 않습니다.
- 단추를 둔 뷰를 쓰는 노드는 그 명령을 `commands`에 모두 선언해야 합니다.
- 3DGS 학습 노드는 새 뷰를 만들기 전에 앱의 `core.train_preview`로 충분한지 봅니다. 뷰포트, 진행, "여기서 중단", 사진 비교가 이미 있고, `loss`(선 이름도 `loss`), `splats`, `psnr`, `ssim`, `lpips` 위젯을 채우면 됩니다. 지표의 변화를 보이는 선 그래프 `psnr_history`(선 `psnr`)와 `similarity_history`(선 `ssim`, `lpips`), 지표 아래의 글 `metrics_note`도 있습니다.
