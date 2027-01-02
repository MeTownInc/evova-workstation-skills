# 3DGS 학습 노드

사진과 SfM 결과로 splat을 학습하는 Python 노드를 만들 때 쓰는 것입니다. 진행, 체크포인트, "여기서 중단"은 [실행 중인 노드](node-runtime.md)를 따릅니다.

## 노드 선언

```yaml
id: sample-train.train
version: 1
runtime: python
entry: sample-train.train
category: train
preview_view: core.train_preview
training_views: {cameras: sparse, eval_split: {param: eval_every}}
label: sample-train.nodes.train.label
inputs:
  sparse:
    type: colmap.Sparse
    requires: {camera_model: [PINHOLE, SIMPLE_PINHOLE], undistorted: ['true']}
    label: sample-train.nodes.train.sparse
outputs:
  model: {type: core.GaussianModel, schema: std3dgs, label: sample-train.nodes.train.model}
params:
  iterations: {type: int, min: 1, max: 1000000, default: 30000, label: sample-train.nodes.train.iterations}
  eval_every: {type: int, min: 2, max: 1000, default: 8, toggle: {default: true}, label: sample-train.nodes.train.eval_every}
```

- "여기서 중단" 단추를 두려면 노드에 `commands: {stop_early: {}}`를 더하고, [실행 중인 노드](node-runtime.md)처럼 `ctx.stop_requested`를 봐 체크포인트를 남기고 끝냅니다. 명령만 선언하면 단추를 눌러도 멈추지 않습니다.
- `eval_split`의 파라미터가 꺼져 있으면(`toggle`) 평가 사진이 없는 것으로 봅니다. 코드는 `ctx.param("eval_every")`가 `None`인지 확인합니다.
- `eval_split`은 이름 순서로 0번부터 그 간격의 사진을 평가 사진으로 봅니다. 학습기의 나누는 규칙이 다르면 앱이 다른 사진에 "평가"를 표시하므로 맞춥니다. 이름 순서는 모델에 등록된 사진 전체의 이름을 문자 코드로 비교한 순서이고(Python의 `sorted`와 같음), 쓰지 않을 사진을 빼기 전에 나눕니다.
- 핀홀 카메라만 다루는 학습기는 `requires`에 `undistorted: ['true']`도 적습니다. SfM 노드는 카메라 모델이 파라미터에 따라 달라져 `camera_model` 태그를 밝히지 않으므로, `camera_model`만 적으면 왜곡을 펴지 않은 결과가 그대로 이어지고 실행할 때에야 실패합니다. `undistorted`가 있으면 앱이 연결할 때 왜곡 보정 노드를 넣을지 묻습니다. 왜곡 모델을 직접 다루는 학습기는 적지 않습니다.
- 결과 PLY의 좌표는 SfM 결과와 같아야 합니다. 학습기가 장면을 옮기거나 크기를 바꾸면 저장할 때 되돌립니다. 열과 값은 [표준 3DGS PLY](declarations.md)를 따릅니다. 낮은 SH 차수로 학습했으면 `f_rest_`는 그 차수의 개수만 적습니다.
- 마지막 결과는 `ctx.snapshot(..., final=True)`로도 보냅니다. "여기서 중단"으로 끝난 결과도 같습니다.

## 사진과 카메라 읽기

`ctx.sparse(port)`는 `colmap.Sparse` 입력의 `path`(모델 파일 폴더), `image_dir`(사진 폴더의 절대 경로), `camera_model`, `undistorted`를 돌려줍니다. 기록이 없거나 틀리면 앱이 번역하는 오류로 실패합니다.

- 모델 파일은 SDK가 읽지 않습니다. `pycolmap`을 쓰거나 직접 읽고, `.bin`과 `.txt`를 모두 받습니다.
- 사진은 `sparse.image_dir / <모델의 사진 이름>`입니다. 이름에 하위 폴더가 들어 있을 수 있습니다.
- `requires`가 있어도 카메라 모델을 한 번 더 확인합니다. 앞 노드가 태그를 밝히지 않으면 앱이 연결을 막지 않습니다.
- 학습 크기로 사진을 줄이면 초점 거리와 주점도 같은 비율로 줄입니다. 주점을 사진 가운데로 가정하는 학습기가 많으니, 왜곡을 편 사진에서는 어긋날 수 있습니다.

### 마스크를 받을 때

`core.MaskSet`을 선택 입력으로 받아 0인 곳을 손실에서 뺄 수 있습니다. 다음에 주의합니다.

- 마스크는 **원본 사진**의 것입니다. 왜곡 보정은 사진만 펴고 마스크는 펴지 않으며, 편 사진을 `core.ImageSet`으로 꺼내 마스크를 새로 만들 수도 없습니다. `undistorted: ['true']`인 입력과 함께 쓰면, 크기가 같더라도 마스크가 사진과 조금씩 어긋납니다. 처음부터 왜곡이 없는 사진이 아니라면, 왜곡 모델을 직접 다루는 학습기에서 원본 사진과 함께 쓰거나 노드 설명에 이 제한을 적습니다.
- 마스크 이름은 `core.ImageSet`의 공통 부모 폴더 기준이고, 모델의 사진 이름은 `sparse.image_dir` 기준입니다. 두 이름이 맞지 않으면 추측하지 말고 오류로 알립니다.
- 마스크의 크기는 EXIF 회전을 적용하지 않은 원본 픽셀과 같습니다. 사진도 회전하지 않고 읽습니다.
- SSIM처럼 둘레 픽셀을 보는 손실은 평균에서 빼는 것만으로는 부족합니다. 빼는 곳의 두 그림을 같은 값으로 채운 뒤 계산합니다.

## 손실과 품질 지표

`TrainingReport`가 학습 미리보기(`core.train_preview`)의 위젯을 채웁니다. 손실은 전체 반복의 1/100(최소 10반복)마다 평균해 보냅니다.

```python
from evova_workstation_plugin import NodeError, Plugin, RunContext, TrainingReport

plugin = Plugin()


class Trainer:
    """실제 학습기 대신 쓰는 자리임."""

    splats = 1000

    def step(self) -> float:
        return 0.1

    def evaluate(self) -> tuple[dict[str, float], int]:
        return {"psnr": 30.0, "ssim": 0.95}, 12


@plugin.node("sample-train.train")
def train(ctx: RunContext) -> dict[str, str]:
    sparse = ctx.sparse("sparse")
    if sparse.camera_model not in ("PINHOLE", "SIMPLE_PINHOLE"):
        raise NodeError("sample-train.camera_unsupported", {"model": sparse.camera_model})
    iterations = int(ctx.param("iterations", 30000))
    trainer = Trainer()
    report = TrainingReport(ctx, iterations)
    ctx.progress.set_total(iterations)
    for iteration in range(1, iterations + 1):
        ctx.check_cancelled()
        report.loss(iteration, trainer.step())
        ctx.progress.set_done(iteration)
        if iteration % 1000 == 0:
            report.splats(trainer.splats)
    values, views = trainer.evaluate()
    report.metrics(iterations, values, views)

    model = ctx.output_path("model")
    model.parent.mkdir(parents=True, exist_ok=True)
    model.write_bytes(b"ply\n")
    return {"model": str(model)}
```

- GPU에 있는 손실을 반복마다 `float()`로 가져오면 학습이 느려집니다. GPU에서 더해 두었다가 `report.loss_due(iteration)`이 참일 때 `report.loss(iteration, 평균, count=더한 수)`로 한 번에 넘깁니다.
- "여기서 중단"처럼 간격 사이에서 끝나면 `report.flush(iteration)`으로 남은 평균을 보냅니다.
- SDK 0.1.1부터 한 간격의 손실이 모두 NaN이나 무한대면 `report.loss`와 `report.flush`가 `train.diverged` 오류로 노드를 실패시킵니다. 손실이 정상이어도 모델 값이 깨질 수 있으니, 스냅샷, 체크포인트와 결과를 쓰기 전에 파라미터가 모두 유한한지도 확인하고 아니면 자기 오류 코드로 실패시킵니다. 깨진 모델로 끝까지 학습하면 결과가 정상으로 캐시되고 화면에는 아무것도 보이지 않습니다.
- `report.metrics`는 `psnr`, `ssim`, `lpips` 가운데 잰 것을 받습니다. 학습 사진으로 쟀으면 `held_out=False`를 넘깁니다. 마지막으로 보낸 값이 노드 결과의 품질 지표로 남습니다. 지표 아래의 글을 바꾸려면 `note`에 자기 번역 키(`sample-train.…`)를 넘기고, 글에는 `{{views}}`와 `{{iteration}}`을 쓸 수 있습니다.

## torch와 CUDA 버전 고르기

`pyproject.toml`에서 torch를 CUDA 버전별 색인에 고정하고, manifest의 `requirements.cuda`에 같은 버전을 적습니다. 색인을 정하지 않으면 Windows에서는 CPU용 torch를 받게 됩니다.

```toml
[project]
name = "sample-train"
version = "0.1.0"
requires-python = "==3.11.*"
dependencies = ["torch==2.13.0"]

[tool.uv]
package = false
environments = [
  "sys_platform == 'linux' and platform_machine == 'x86_64'",
  "sys_platform == 'win32' and platform_machine == 'AMD64'",
]

[tool.uv.sources]
torch = { index = "pytorch" }

[[tool.uv.index]]
name = "pytorch"
url = "https://download.pytorch.org/whl/cu130"
explicit = true
```

| 색인 | `requirements.cuda` | 쓸 수 있는 GPU |
|---|---|---|
| `cu126` | `'12.6'` | 오래된 GPU까지 (Maxwell 이후) |
| `cu128` | `'12.8'` | RTX 50 포함. torch 2.12부터는 이 색인에 없습니다 |
| `cu130` | `'13.0'` | compute capability 7.5(Turing) 이후. 드라이버 580 이상이 필요합니다 |

- 새 플러그인은 `cu130`을 권합니다. 여러 플러그인이 같은 torch를 쓰면 받은 파일을 함께 써서 디스크를 아낍니다.
- 앱은 `uv.lock` 그대로 설치하고 사용자의 uv 설정을 읽지 않으므로, 색인은 꼭 `pyproject.toml`에 적습니다. `environments`를 적어야 다른 OS에서 만든 잠금 파일에 두 OS의 wheel이 모두 들어갑니다.
- 사용자 PC에는 컴파일러가 없다고 봅니다. 설치할 때 소스에서 빌드하는 패키지(wheel이 없는 sdist, C++ 확장이 든 git 의존성)는 실패할 수 있으므로 `uv sync --no-build`로 확인합니다. git 의존성은 늘 소스에서 만들므로 이 확인에서 걸립니다. 순수 Python이면 `--no-build` 없이 설치되지만 오프라인 묶음에는 담지 못합니다.
- 자기 폴더의 모듈은 앱이 바로 가져오므로 `package = false`로 둡니다.

### 미리 빌드한 wheel 넣기

래스터라이저에는 torch와 CUDA 버전에 맞는 wheel이 PyPI에 없거나, 설치는 되어도 처음 쓸 때 컴파일하는 것이 있습니다. gsplat 1.5.3의 PyPI wheel이 그렇습니다. 컴파일러가 없는 PC에서 쓰려면 미리 빌드한 wheel을 플러그인 폴더에 넣고 잠급니다.

```toml
[project]
name = "sample-train"
version = "0.1.0"
requires-python = "==3.11.*"
dependencies = ["torch==2.13.0", "sample-rasterizer==1.0"]

[tool.uv.sources]
sample-rasterizer = [
  { path = "wheels/sample_rasterizer-1.0-cp311-cp311-win_amd64.whl", marker = "sys_platform == 'win32'" },
  { path = "wheels/sample_rasterizer-1.0-cp311-cp311-manylinux_2_28_x86_64.whl", marker = "sys_platform == 'linux'" },
]
```

- 확장은 빌드할 때의 torch와 Python에 묶입니다. torch를 `==`로 고정하고, 올릴 때 확장도 다시 빌드합니다.
- 컴파일 없이 도는지는 `CUDA_HOME`과 컴파일러가 없는 PC에서 노드를 끝까지 돌려 확인합니다. 가져오기(import)만 되는지 봐서는 모자랍니다.
- Linux의 glibc나 libstdc++ 최소 버전을 적는 manifest 필드는 없습니다. wheel의 `manylinux_2_xx` 태그를 실제보다 낮게 적지 않으면 glibc가 오래된 PC에서는 환경을 받을 때 바로 실패합니다. libstdc++는 태그로 막지 못하므로, 지원하는 배포판을 README에 적고 확장을 가져오지 못하면 그 까닭을 알리는 `NodeError`를 냅니다.
- wheel은 패키지 ZIP에 들어가므로 압축을 푼 플러그인이 한도(1 GiB, 파일 20,000개)를 넘지 않게 하고, 바이너리의 라이선스와 고지를 함께 넣습니다.

## 실행할 때 CUDA 확장 컴파일하기

학습기에 자기 CUDA 코드가 있으면 가장 좋은 방법은 미리 빌드한 wheel을 `uv.lock`으로 받게 하는 것입니다. 그러면 일반 설치로 쓸 수 있습니다. 개발 중이거나 연구용이면 처음 실행할 때 `torch.utils.cpp_extension.load`로 컴파일할 수 있습니다.

```yaml
runtime:
  kind: python
  python: '3.11'
  sdk: 0.1.0
  lockfile: uv.lock
  entry: sample_train.worker:plugin
  jit: true            # 실행할 때 컴파일함. 앱은 개발용 연결에서만 켬
requirements:
  backend: [cuda]
  cuda: '13.0'
  min_compute_capability: '7.5'
  min_vram_gb: 6
  cxx_compiler:        # nvcc가 받는 C++ 컴파일러
    windows:
      - { family: msvc, version: '>=14.20, <14.50' }
    linux:
      - { family: gcc, version: '<16' }
```

`requirements.cxx_compiler`는 다음 규칙을 따릅니다.

- OS마다 목록을 두며 그중 하나만 맞으면 됩니다. 앱은 먼저 적은 종류에서 가장 새 버전을 고르고, 여러 MSVC 도구가 나란히 깔려 있으면 범위에 맞는 것을 씁니다. Linux에서 `CXX`로 정한 컴파일러가 맞으면 그것을 먼저 씁니다.
- 적지 않은 OS에서는 컴파일러가 필요 없다는 뜻입니다. 지원하지 않는 OS는 `requirements.os`로 막습니다.
- `family`는 Windows에서 `msvc`, Linux에서 `gcc`와 `clang`만 쓸 수 있습니다. `version`은 생략할 수 있습니다. MSVC는 제품 이름이나 `_MSC_VER`가 아니라 도구 버전으로 적습니다. Visual Studio 2019는 14.2x, 2022는 14.3x와 14.4x, 2026은 14.5x입니다.
- 맞는 것이 없어도 플러그인은 꺼지지 않습니다. 플러그인 창에 경고가 보이고, 컴파일하는 노드만 `plugin.cxx_compiler_missing`이나 `plugin.cxx_compiler_mismatch`로 실패합니다.
- CUDA 없이 C++만 컴파일하는 노드는 SDK 0.1.1부터 `prepare_cxx_build()`를 부릅니다. 고른 컴파일러의 환경을 맞추고 종류(`family`), 버전(`version`), 실행 파일(`path`)을 돌려주므로, 컴파일러마다 다른 옵션을 정할 수 있습니다. 선언이 없으면 Windows에서는 가장 새 Visual Studio를 쓰고, Linux에서는 아무것도 바꾸지 않고 `None`을 돌려줍니다. `prepare_cuda_build()`는 이것을 스스로 부릅니다.

```python
import subprocess
from pathlib import Path

from evova_workstation_plugin import prepare_cxx_build


def compile_tool(source: Path, output: Path) -> None:
    compiler = prepare_cxx_build()
    if compiler is None:
        raise RuntimeError("requirements.cxx_compiler를 선언해야 함")
    if compiler.family == "msvc":
        command = [str(compiler.path), "/nologo", "/O2", "/EHsc", str(source), f"/Fe:{output}"]
    else:
        command = [str(compiler.path), "-O2", str(source), "-o", str(output)]
    subprocess.run(command, check=True)
```

nvcc는 PC에 깔린 것을 기대하지 않고 PyPI 패키지로 받습니다. torch의 CUDA 버전과 같은 버전으로 모두 맞춥니다. CUDA 13.0이면 다음과 같습니다.

```toml
dependencies = [
  "torch==2.13.0",               # cu130 색인에서 받음
  "ninja==1.13.0",
  "setuptools==80.9.0",
  "nvidia-cuda-nvcc==13.0.*",
  "nvidia-cuda-cccl==13.0.*",    # thrust, cub 헤더
  "nvidia-nvvm==13.0.*",
  "nvidia-cuda-crt==13.0.*",
  "nvidia-cuda-runtime==13.0.*", # cudart 헤더와 링크 라이브러리
]
```

노드에서 torch 확장을 읽기 전에 `prepare_cuda_build`를 부릅니다. 받은 패키지로 `CUDA_HOME`을 만들고 컴파일 결과 폴더와 GPU 종류를 환경 변수로 정합니다. 개발자가 nvcc가 든 CUDA Toolkit을 `CUDA_HOME`으로 정했으면 그것을 씁니다. PC에 깔린 CUDA Toolkit(`CUDA_PATH`)은 torch와 버전이 다를 수 있어 패키지가 없을 때만 씁니다. C++ 컴파일러의 환경도 함께 맞춥니다(SDK 0.1.1부터).

```python
from pathlib import Path
from typing import Any

from evova_workstation_plugin import RunContext, prepare_cuda_build

NATIVE = Path(__file__).parent / "native"


def load_extension(ctx: RunContext) -> Any:
    import torch
    from torch.utils import cpp_extension

    major, minor = torch.cuda.get_device_capability(0)
    for key, value in prepare_cuda_build(f"{major}.{minor}").items():
        ctx.log(f"{key}={value}")
    return cpp_extension.load(
        name="sample_train_native",
        sources=[str(NATIVE / "ext.cpp"), str(NATIVE / "kernel.cu")],
        extra_cuda_cflags=["-O3"],
    )
```

- C++ 컴파일러는 PC의 것을 씁니다. Linux는 nvcc가 지원하는 GCC(CUDA 13.0은 15 이하), Windows는 Visual Studio의 C++ 도구가 필요합니다. `requirements.cxx_compiler`와 README에 적습니다.
- Windows에서 컴파일하려면 다음도 맞춥니다.
  - Visual Studio 2026은 CUDA 13.4 이상의 nvcc만 받습니다. torch cu130을 쓰면서 Visual Studio 2026을 지원하려면 위의 다섯 패키지를 Windows에서만 13.5로 올리고, `cxx_compiler`의 범위도 `<14.60`으로 넓힙니다. Linux의 torch는 런타임을 13.0으로 고정하므로 그대로 둡니다. 다섯 패키지의 CUDA 버전이 서로 다르면 CUDA 헤더가 컴파일을 거부합니다.

    ```toml
    "nvidia-cuda-nvcc==13.0.*; sys_platform == 'linux'",
    "nvidia-cuda-nvcc==13.5.*; sys_platform == 'win32'",
    # CCCL은 CUDA 13.5에 맞는 패키지의 번호가 13.3.5임
    "nvidia-cuda-cccl==13.0.*; sys_platform == 'linux'",
    "nvidia-cuda-cccl==13.3.5.*; sys_platform == 'win32'",
    ```

  - Thrust, CUB, libcu++를 쓰는 코드는 `extra_cuda_cflags`에 `["-Xcompiler", "/Zc:preprocessor"]`를 더합니다.
  - 소스 경로에 한글처럼 ASCII가 아닌 글자가 있으면 ninja가 소스를 찾지 못합니다. torch가 ninja 파일을 시스템 코드 페이지로 쓰기 때문입니다. 이럴 때는 소스를 `TORCH_EXTENSIONS_DIR` 아래에 복사해 그 사본을 컴파일합니다. `shutil.copy2`처럼 수정 시각을 지키는 복사를 써야 매번 다시 컴파일하지 않습니다.
- 컴파일 오류는 길기 때문에 `ctx.log(..., "error")`로 남기고, 노드에는 로그를 보라는 짧은 `NodeError`를 냅니다.
- 컴파일 결과는 플러그인 환경에 남아 두 번째 실행부터는 바로 읽습니다. 환경을 다시 받으면 다시 컴파일합니다.
- 예전 CUDA 코드가 새 GCC에서 `uint32_t`나 `uintptr_t`를 찾지 못하면 `#include <cstdint>`를 더합니다.
- 다른 저장소의 CUDA 코드를 넣기 전에 라이선스를 확인합니다. 3DGS 연구 코드에는 비상업 라이선스가 많으므로 패키지의 `license`와 README에 밝히고, 원본 주소, 커밋, 고친 점을 적어 둡니다.

## 전용 렌더러와 함께 내기

표준 3DGS와 다른 열을 학습하면 그 PLY를 그리는 렌더러를 같은 패키지에 넣습니다.

```yaml
capabilities: {train: true, live_snapshot: true, server_render: false}
output:
  renderer: sample-train      # 이 플러그인의 렌더러로 미리보기와 결과를 그림
renderer:
  interface: 1
  shader: shaders/sample_train.slang
  entry_point: preprocessSampleTrain
  # 이하 렌더러 참고
```

- 출력 포트의 `schema`에 플러그인 ID처럼 겹치지 않는 이름을 적습니다. 표준 3DGS만 받는 노드에 잘못 이어지는 것을 막습니다. 결과를 그리는 렌더러를 같은 플러그인에 넣었다면 `schema`를 플러그인 ID와 같게 적습니다. 미리보기 노드가 실행하기 전부터 그 렌더러를 후보로 보입니다.
- 렌더러는 학습할 때의 래스터라이저와 **같은 식**으로 그려야 합니다. 색의 범위, SH의 방향, 픽셀을 자르는 기준이 특히 자주 어긋납니다. 학습한 모델을 두 쪽에서 같은 시점과 배경으로 그려 PSNR을 재 봅니다. 40 dB보다 낮으면 식이 다른지 의심합니다.
- PLY에 남지 않는 학습 옵션 가운데 그림을 바꾸는 것은 렌더러 파라미터로도 두고, 노드 설명에 두 값을 맞추라고 적습니다.
