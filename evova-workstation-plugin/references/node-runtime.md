# 실행 중인 노드: 진행, 실패, 모델, 중단

Python 노드의 실행 함수가 받는 `ctx`(`RunContext`)로 앱과 주고받는 방법입니다. 예제는 [숫자 파일 예제](package.md)의 `sample-cloud` 패키지에 노드를 더하는 형태입니다.

| 하려는 일 | 쓰는 것 |
|---|---|
| 노드 아래 진행 띠와 남은 시간 채우기 | `ctx.progress` |
| 취소에 응답하기 | `ctx.check_cancelled()`, `ctx.cancelled` |
| 실패 이유를 번역된 문장으로 보이기 | `NodeError` |
| 개발용 기록 남기기 | `ctx.log(...)` |
| 사용자가 받은 모델 가중치 쓰기 | `downloads.models`, `ctx.model(id)` |
| 실행 파일(FFmpeg나 스스로 선언한 도구) 부르기 | 노드의 `tools`, `ctx.run_tool(id, args)` |
| SfM 결과의 사진 폴더 찾기 | `ctx.sparse(port)` ([3DGS 학습 노드](training.md)) |
| 학습 손실과 품질 지표 보이기 | `TrainingReport` ([3DGS 학습 노드](training.md)) |
| "여기서 중단"과 이어 하기 | `ctx.stop_requested`, `ctx.finish_early`, `ctx.checkpoint`, `ctx.resume` |
| 만드는 중의 결과 보이기 | `ctx.snapshot`, `ctx.view()` |
| Windows의 한글 경로를 C++ 라이브러리에 넘기기 | `ctx.ascii_path(path)` |

## 폴더

| 이름 | 용도 |
|---|---|
| `ctx.output_path(port)` | 다음 노드가 받는 결과를 쓰는 곳입니다 |
| `ctx.work_dir` | 이번 실행의 작업 폴더입니다. 결과와 함께 캐시에 남으므로, 큰 임시 파일은 끝나기 전에 지웁니다 |
| `ctx.snapshot_dir` | `ctx.snapshot`으로 알릴 파일을 쓰는 곳입니다 |
| `ctx.cache_dir` | 실행과 플러그인 버전을 넘어 남길 파일을 두는 곳입니다. 앱 밖(단위 테스트 등)에서는 `None`입니다 |
| `ctx.project_dir` | 프로젝트 폴더입니다. 읽을 때만 쓰고, 여기에 직접 쓰지 않습니다 |
| `ctx.asset_dir` | 사용자가 볼 사본을 두는 곳입니다. `asset_folder: true`를 선언했을 때만 있습니다 |

## 돌려주는 값

노드 함수는 출력 포트 이름에서 경로로 가는 `dict`를 돌려줍니다. 아무것도 돌려주지 않으면(`None`) 모든 포트가 `ctx.output_path(port)`에 있는 것으로 봅니다.

- 선언한 출력 포트를 모두 넣고, 경로는 작업 폴더(`ctx.work_dir`) 안이어야 합니다. 아니면 `python.output_invalid`로 실패합니다.
- `ctx.output_path(port)`의 부모 폴더는 직접 만듭니다.

## 진행

`ctx.progress`는 노드 전체를 나타내는 작업입니다. 작업을 어떻게 나누는지와 마친 양만 알리면, 비율 합치기와 남은 시간 계산은 앱이 합니다. 백분율이나 남은 시간을 직접 계산하지 않습니다.

- `set_total(n)`은 같은 무게의 단계 `n`개(또는 개수 `n`개)로, `set_weights([0.2, 0.8])`은 무게가 다른 단계로 나눕니다. 아무것도 부르지 않으면 끝을 모르는 작업으로 보입니다.
- `step(키, total=...)`은 지금 단계를 하는 자식 작업을 엽니다. `with` 블록이 정상으로 끝나면 그 단계를 마칩니다. 오류로 빠져나가면 닫히지 않아, 멈춘 자리가 화면에 남습니다. 문장에 넣을 값은 키 다음에 `dict`로 주고(`step(키, {"name": ...})`), `total` 대신 `weights=[...]`로 나눌 수도 있습니다. `with`를 쓰지 않으면 `finish()`로 닫습니다.
- `subtask(키)`는 닫아도 단계를 마치지 않는 자식입니다. 부모가 마친 수를 직접 세면서 지금 하는 일을 자세히 보일 때 씁니다.
- `advance(k)`는 `k`개를 마쳤다고, `set_done(k)`는 지금까지 `k`개를 마쳤다고 알립니다. 도구가 비율만 알려 주면 `set_fraction(0~1)`을 씁니다. SDK가 보내는 횟수를 줄이므로 반복마다 불러도 됩니다.
- 키는 플러그인 ID로 시작하는 번역 키입니다. 다른 키는 앱이 버립니다. 전체 개수를 정한 작업의 문장에는 `{{done}}`과 `{{total}}`을 쓸 수 있고, 값은 앱이 채웁니다.

실행 중에는 노드 미리보기의 `progress` 위젯도 이 진행을 그대로 보이므로, `view.progress(...)`를 따로 보내지 않습니다.

## 실패, 취소, 로그

- 사용자가 고칠 수 있는 실패는 `NodeError("<플러그인 ID>.<이름>", {값})`으로 냅니다. 앱은 플러그인 번역의 `errors.<이름>`에서 문장을 찾고 `{{값 이름}}` 자리를 채웁니다. 번역이 없으면 사용자는 코드만 봅니다.
- 타입 검증기의 `ctx.invalid("<플러그인 ID>.<키>")`는 규칙이 다릅니다. `errors`를 붙이지 않고 적은 키 그대로 찾습니다.
- 다시 하면 될 수 있는 실패(순간적인 장치 오류 등)에만 `retryable=True`를 줍니다. 앱이 설정된 횟수까지 플러그인을 다시 띄웁니다. 잘못된 입력처럼 다시 해도 같은 실패에는 쓰지 않습니다.
- `ctx.check_cancelled()`는 취소되었으면 `CancelledError`를 냅니다. 오래 걸리는 반복마다 부르고, `except Exception`으로 삼키지 않습니다. `CancelledError`는 `NodeError`의 하위 클래스라 `except NodeError`에도 걸리므로, 잡았다면 다시 냅니다.
- `ctx.log(문장, "warning")`은 실행 기록에 남는 개발용 줄이고 번역하지 않습니다. 사용자가 꼭 알아야 하는 것은 로그로만 남기지 않습니다. `print`와 stderr의 출력도 같은 로그에 남습니다.
- `NodeError`가 아닌 예외는 `python.plugin_exception`이 되고 traceback은 로그에만 남습니다. 예상할 수 있는 실패는 `NodeError`로 바꿉니다.

### 응답 없음과 다시 시작

SDK가 1초마다 살아 있다는 신호를 보냅니다. 기본 설정에서 10초 동안 신호가 없으면 앱은 플러그인이 멈춘 것으로 보고 프로세스를 다시 띄웁니다. 비정상 종료도 마찬가지이며, 5번까지 다시 한 뒤 노드가 실패합니다. 두 값은 사용자가 바꿀 수 있습니다.

- 신호는 Python 스레드가 보냅니다. C, C++ 확장이 GIL을 쥔 채 오래 계산하면 일하는 중인데도 멈춘 것으로 봅니다. 직접 만드는 확장은 긴 계산 동안 GIL을 놓습니다(pybind11은 `py::gil_scoped_release`). 고칠 수 없는 라이브러리는 `subprocess`나 `multiprocessing`의 `spawn`으로 다른 프로세스에서 부릅니다.
- 진입점 모듈을 읽는 시간은 120초까지입니다. torch처럼 무거운 모듈은 노드 함수 안에서 가져옵니다.
- 다시 시작한 횟수는 `ctx.attempt`(처음은 0)이고, 알려 둔 체크포인트가 있으면 `ctx.resume`으로 들어옵니다. 출력 폴더에 앞 시도의 파일이 남아 있을 수 있다고 보고 씁니다.

## 예제: 단계가 둘인 노드

`nodes/histogram.yaml`은 사진의 파일 크기를 세는 노드입니다.

```yaml
id: sample-cloud.histogram
version: 1
runtime: python
entry: sample-cloud.histogram
category: evaluate
label: sample-cloud.nodes.histogram.label
inputs:
  images: {type: core.ImageSet, label: sample-cloud.nodes.histogram.images}
outputs:
  report: {type: core.File, label: sample-cloud.nodes.histogram.report}
params:
  bin_kb: {type: int, min: 1, max: 100000, default: 500, label: sample-cloud.nodes.histogram.bin_kb}
```

`core.ImageSet`은 폴더이고, 안의 `image_set.json`에 사진 목록이 있습니다. 사진이 이 폴더 안에 있다고 가정하지 않고 목록의 경로를 씁니다.

`sample_cloud/histogram.py`:

```python
import json
from collections import Counter
from pathlib import Path

from evova_workstation_plugin import NodeError, RunContext


def image_paths(folder: Path, project: Path) -> list[Path]:
    """사진 목록을 읽고, 프로젝트 기준 경로를 절대 경로로 바꿈."""
    data = json.loads((folder / "image_set.json").read_text("utf-8"))
    return [project / item["path"] for item in data["images"]]


def histogram(ctx: RunContext) -> dict[str, str]:
    bin_bytes = int(ctx.param("bin_kb", 500)) * 1024
    root = ctx.progress
    root.set_weights([0.9, 0.1])

    images = image_paths(ctx.input_path("images"), ctx.project_dir)
    counts: Counter[int] = Counter()
    with root.step("sample-cloud.stages.measure", total=len(images)) as measure:
        for image in images:
            ctx.check_cancelled()
            if not image.is_file():
                raise NodeError("sample-cloud.image_missing", {"path": str(image)})
            counts[image.stat().st_size // bin_bytes] += 1
            measure.advance()

    with root.step("sample-cloud.stages.write"):
        report = ctx.output_path("report")
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(sorted(counts.items())), "utf-8")
    ctx.log(f"사진 {len(images)}장, 구간 {len(counts)}개")
    return {"report": str(report)}
```

`sample_cloud/worker.py`에 `from sample_cloud.histogram import histogram`을 더하고 `plugin.node("sample-cloud.histogram")(histogram)`으로 등록합니다. `locales/ko.json`에는 다음 키를 더합니다.

```json
{
  "sample-cloud": {
    "nodes": {
      "histogram": {
        "label": "사진 크기 분포",
        "images": "사진",
        "report": "결과",
        "bin_kb": "구간 크기 (KB)"
      }
    },
    "stages": {
      "measure": "사진 재기 {{done}}/{{total}}",
      "write": "결과 쓰기"
    },
    "errors": {
      "image_missing": "사진을 찾을 수 없습니다: {{path}}"
    }
  }
}
```

## 모델 가중치 받기

모델은 패키지에 넣거나 노드가 직접 받지 않습니다. manifest에 선언하면 앱이 라이선스 동의를 받고, 받은 파일의 크기와 SHA-256을 확인합니다. 노드에는 "모델 받기" 단추가 저절로 생깁니다.

```yaml
downloads:
  environment:                      # 환경의 크기 추정과 구성 요소의 라이선스
    size_mb: 4900                   # 받을 크기로 보임. wheel들의 크기 합을 MiB로 어림해 적음 (OS마다 다르면 큰 쪽)
    licenses:
      - component: PyTorch
        license: BSD-3-Clause
        url: 'https://github.com/pytorch/pytorch/blob/main/LICENSE'
  models:
    - id: small                     # 소문자, 숫자, _, -
      name: sample-cloud.models.small
      license: Apache-2.0
      license_url: 'https://example.org/LICENSE'
      source: 'https://example.org/model'
      commercial_use: allowed       # allowed, research_only, unclear
      dir: models/small-1a2b3c      # 플러그인 캐시 폴더 기준
      files:
        - name: model.safetensors
          url: 'https://example.org/model/resolve/1a2b3c/model.safetensors'
          size: 184305280
          sha256: 0a4067b11ce1e23d5229203f11c718a823060d15a4b23fa2372a7d4b77cbbc60
      used_by:                      # 노드와 파라미터 값이 모두 맞으면 이 모델이 필요함
        - {node: sample-cloud.segment, params: {model: small}}
```

- 주소는 `https`이고, 내용이 바뀌지 않는 주소(커밋을 고정한 주소)를 씁니다. `resolve/main`이나 `releases/latest`처럼 늘 최신 파일을 주는 주소는 배포처가 파일을 바꾸는 순간 모든 사용자의 받기가 막히므로 쓰지 않습니다.
- 받은 파일의 해시가 다르면 앱은 그 파일을 쓰지 않고, 배포처의 파일이 바뀌었을 수 있다고 알립니다. 사용자가 두 해시를 보고 동의하면 그 파일을 임시로 쓸 수 있습니다. 이때 `ctx.model`은 선언한 이름으로 바뀐 파일의 경로를 주고, 결과의 캐시 키는 고정한 파일과 나뉩니다. 플러그인이 해시를 고쳐 새로 배포하면 임시 파일은 쓰이지 않습니다. 코드에서 파일 크기나 해시를 다시 확인하지 않습니다.
- 받은 파일은 해시로 저장합니다. 다른 플러그인이 같은 파일(같은 SHA-256)을 이미 받았으면 다시 받지 않고, 받는 중이면 그 진행을 함께 보입니다. `dir`과 파일 이름은 플러그인마다 달라도 됩니다. 캐시 폴더의 모델 파일은 저장소와 하드 링크로 이어져 있으므로 노드가 내용을 고치면 다른 플러그인의 파일도 바뀝니다. 읽기만 합니다.
- 모델 버전을 바꿀 때는 `dir`도 바꿔 옛 파일과 섞이지 않게 합니다.
- `commercial_use`는 가중치 라이선스를 직접 확인하고 적습니다. 코드와 가중치의 라이선스는 다른 경우가 많습니다. 밝혀져 있지 않으면 `unclear`입니다. 더 알릴 것은 `note`에 번역 키로 적습니다.
- `used_by`의 `node`는 이 플러그인의 노드여야 합니다. `params`를 비우면 그 노드는 늘 이 모델이 필요합니다.

노드에서는 선언한 ID로 찾습니다. `Model.dir`은 모델 폴더이고 `Model.files`는 manifest에 적은 순서의 파일 경로입니다. 받지 않은 모델이면 `ctx.model`이 `plugin.model_missing`으로 실패하고 앱이 받기 단추를 보입니다.

```python
from pathlib import Path

from evova_workstation_plugin import RunContext


def weights(ctx: RunContext) -> Path:
    return ctx.model(str(ctx.param("model", "small"))).files[0]
```

## 외부 실행 파일 쓰기

SDK 0.1.1부터 씁니다(`runtime.sdk: 0.1.1`). 앱이 제공하는 `colmap`, `brush`, `ffmpeg`나 [`downloads.tools`에 선언한 실행 파일](declarations.md#실행-파일-선언하기)을 노드 YAML에 적고, 권한에 `tools`를 넣습니다. PATH에 있는 프로그램을 부르지 않습니다. 사용자 PC에 없거나 버전이 다를 수 있습니다.

```yaml
tools: [ffmpeg]                     # 꼭 필요함. 받지 않았으면 앱이 실행 전에 알림
optional_tools:                     # 없어도 도는 도구 (선택)
  meshtool:
    description: sample-cloud.nodes.export.meshtool
    when: [{param: mesh, in: [true]}]   # 이 값일 때만 받기를 권함 (선택)
```

```python
from evova_workstation_plugin import RunContext


def export(ctx: RunContext) -> dict[str, str]:
    out = ctx.output_path("frames")
    out.mkdir(parents=True, exist_ok=True)
    ctx.run_tool("ffmpeg", ["-y", "-i", ctx.input_path("video"), out / "%06d.png"])
    if ctx.param("mesh") and ctx.find_tool("meshtool") is not None:
        ctx.run_tool("meshtool", ["--input", out], cwd=ctx.work_dir)
    return {"frames": str(out)}
```

- `ctx.run_tool`은 끝날 때까지 기다리며 출력을 줄마다 실행 로그에 남깁니다. 취소하면 도구를 멈춥니다. 종료 코드가 0이 아니면 앱이 번역하는 오류로 노드가 실패합니다.
- `on_line=`에 함수를 주면 출력 한 줄마다 불러 줍니다. 출력에서 진행률을 읽어 `ctx.progress`에 넘길 때 씁니다.
- 프로세스를 직접 다뤄야 하면 `ctx.tool(id)`의 `program`(경로)과 `environment()`(환경 변수)를 `subprocess`에 넘깁니다. 이때는 취소와 종료를 직접 처리합니다.
- 받지 않은 선택 도구는 `ctx.find_tool(id)`가 `None`을 돌려줍니다. `when`이 맞지 않는 도구는 받았어도 `None`입니다.
- 도구의 버전은 노드의 캐시 키에 들어가므로, 버전을 올리면 노드가 다시 실행됩니다. `ctx.log`로 버전을 따로 남길 때는 `ctx.tool(id).version`을 씁니다.
- Windows에서 한글 경로를 읽지 못하는 도구에는 `ctx.ascii_path(path)`로 바꾼 경로를 넘깁니다.

## "여기서 중단"과 이어 하기

취소는 결과를 버리지만, "여기서 중단"은 지금까지의 결과로 노드를 성공으로 끝냅니다. 노드 YAML에 `commands`를 적은 노드만 받고, 권한에 `commands`가 필요합니다.

```yaml
preview_view: core.train_preview
commands:
  stop_early: {}
```

`stop_early`는 앱이 정한 이름이고 `ctx.stop_requested`로만 알 수 있습니다. 앱의 학습 미리보기(`core.train_preview`)에는 이 단추가 이미 있습니다.

```python
from pathlib import Path

from evova_workstation_plugin import RunContext

SNAPSHOT_EVERY = 1000
CHECKPOINT_EVERY = 5000


class Trainer:
    """실제 학습기 대신 쓰는 자리임."""

    def step(self) -> float:
        return 0.0

    def load(self, path: Path) -> None: ...

    def save(self, path: Path) -> None:
        path.write_bytes(b"state")

    def export_ply(self, path: Path) -> None:
        path.write_bytes(b"ply\n")


def train(ctx: RunContext) -> dict[str, str]:
    total = int(ctx.param("iterations", 30000))
    trainer = Trainer()
    start = 0
    if ctx.resume is not None:
        trainer.load(ctx.resume.checkpoint)
        start = ctx.resume.iteration

    checkpoint = ctx.work_dir / "checkpoint.pt"

    def save(iteration: int) -> None:
        # 다 쓴 파일만 알리도록 다른 이름으로 쓴 뒤 바꿈.
        partial = checkpoint.with_suffix(".partial")
        trainer.save(partial)
        partial.replace(checkpoint)
        ctx.checkpoint(checkpoint, iteration)

    ctx.progress.set_label("sample-cloud.stages.train")
    ctx.progress.set_total(total)
    ctx.progress.set_done(start)
    view = ctx.view()
    losses: list[float] = []
    for iteration in range(start + 1, total + 1):
        ctx.check_cancelled()
        losses.append(trainer.step())
        ctx.progress.set_done(iteration)
        if iteration % max(total // 100, 1) == 0 or iteration == total:
            view.plot("loss", iteration, sum(losses) / len(losses), series="loss")
            losses.clear()
        if ctx.stop_requested and iteration < total:
            save(iteration)
            ctx.finish_early(iteration, total)
            break
        if iteration % SNAPSHOT_EVERY == 0 and iteration < total:
            snapshot = ctx.snapshot_dir / f"{iteration:06d}.ply"
            trainer.export_ply(snapshot)
            ctx.snapshot(snapshot, iteration, total)
        if iteration % CHECKPOINT_EVERY == 0 and iteration < total:
            save(iteration)

    model = ctx.output_path("model")
    model.parent.mkdir(parents=True, exist_ok=True)
    trainer.export_ply(model)
    return {"model": str(model)}
```

- 멈춘 결과는 끝까지 마친 결과와 다른 것으로 캐시됩니다. 같은 그래프를 다시 실행하면 마지막에 알린 체크포인트가 `ctx.resume`으로 들어와 남은 반복을 이어 갑니다. 파라미터를 바꾸면 처음부터 다시 합니다.
- `ctx.resume`은 앱이 죽은 플러그인을 다시 띄웠을 때도 들어옵니다. 그래서 체크포인트는 중단할 때만이 아니라 중간에도 알립니다. 취소하거나 `NodeError`로 실패한 실행의 체크포인트는 다음 실행에 넘어오지 않습니다(`retryable=True`로 앱이 바로 다시 띄울 때는 넘어옵니다). 메모리 부족 같은 오류의 안내에 "이어서 한다"고 적지 않습니다.
- 체크포인트는 **작업 폴더(`ctx.work_dir`) 안의 파일이나 폴더**여야 하고, 다 쓴 뒤에 알립니다. 이미 알린 파일에 바로 덮어쓰면 쓰는 도중에 죽었을 때 이어 갈 것이 없어지므로, 위 예처럼 다른 이름으로 쓴 뒤 바꿉니다. 폴더는 반복마다 새 이름으로 만들고, 새것을 알린 뒤 앞의 것을 지웁니다.
- 끝까지 마친 실행의 작업 폴더는 통째로 캐시에 남습니다. 다시 쓰지 않는 체크포인트와 중간 파일은 끝나기 전에 지웁니다. "여기서 중단"한 실행에서는 앱이 체크포인트를 옮기므로 지우지 않습니다.
- `ctx.finish_early`를 부르지 않고 일찍 끝내면 다 마친 결과로 캐시되어, 다시 실행해도 이어 가지 않습니다.
- 체크포인트에는 옵티마이저와 난수 상태처럼 이어 가는 데 필요한 것을 모두 담습니다.

## 만드는 중의 결과 보이기

- 학습 노드는 `ctx.snapshot(path, iteration, total)`을 씁니다. PLY를 `ctx.snapshot_dir` 안에 다 쓴 뒤 알리면 미리보기의 뷰포트에 나타납니다. 다른 폴더의 파일은 무시합니다. 스냅샷은 최근 2개만 남으므로 다른 용도로 다시 읽지 않습니다. 학습을 마친 결과를 보낼 때 `final=True`를 주면 미리보기의 "씬에 추가"가 켜집니다. `view.set_splats`에도 같은 인자가 있습니다.
- 그 밖의 노드는 `view = ctx.view()`의 `view.set_splats(ply)`(3DGS)나 `view.set_sparse(folder)`(COLMAP 모델 폴더)로 자기 뷰의 뷰포트에 보입니다. 파일은 `ctx.snapshot_dir`에 두고(작업 폴더의 것은 실행이 끝나면 보이지 않음), 보낸 뒤 바로 고치거나 지우지 않습니다. 반복마다가 아니라 몇 초 간격으로 보냅니다.
- `view.images(...)`로 보내는 새 그림은 `ctx.snapshot_dir`에 둡니다. 이미 프로젝트에 있는 사진은 그 경로를 그대로 보냅니다. 작업 폴더는 노드가 끝나면 이름이 바뀌어, 그 안의 그림은 실행 뒤에 보이지 않습니다.
- `ctx.metrics`, `view.metric`, `view.plot`은 NaN과 무한대를 보내지 않고 건너뜁니다.
- pycolmap의 증분식 매핑은 `SparseSnapshots`가 다 쓴 스냅샷만 골라 보냅니다. 폴더를 `ctx.snapshot_dir` 아래에 만들고 매핑 콜백마다 `poll`을 부릅니다. 이 도우미는 자기 폴더의 오래된 스냅샷을 지우므로 다른 파일을 함께 두지 않습니다.

```python
from evova_workstation_plugin import RunContext, SparseSnapshots


def map_images(ctx: RunContext, image_count: int) -> None:
    snapshots = SparseSnapshots(ctx.snapshot_dir / "mapping")
    view = ctx.view()
    options: dict[str, object] = {
        "snapshot_path": str(ctx.ascii_path(snapshots.directory)),
        "snapshot_frames_freq": SparseSnapshots.frames_per_snapshot(image_count),
    }

    def on_image_registered() -> None:
        ctx.check_cancelled()
        snapshots.poll(view)

    run_mapping(options, on_image_registered)
    snapshots.poll(view, finished=True)


def run_mapping(options: dict[str, object], callback: object) -> None:
    """pycolmap 매핑을 부르는 자리임."""
```

- 위젯의 내용을 비우려면 `view.clear(위젯)`을 부릅니다. 그래프의 선을 처음부터 다시 그리거나 뷰포트를 비울 때 씁니다.
- 사용자가 누르는 단추는 뷰의 `button` 위젯과 노드의 `commands`로 만듭니다. `stop_early`가 아닌 이름은 `ctx.poll_commands()`가 받은 순서대로 돌려줍니다.

## Windows의 한글 경로

pycolmap처럼 경로를 시스템 코드 페이지로 푸는 C, C++ 라이브러리는 프로젝트 경로에 한글이 있으면 파일을 열지 못합니다. 이런 라이브러리에 넘기는 경로는 `ctx.ascii_path(path)`로 바꿉니다.

```python
database = str(ctx.ascii_path(ctx.work_dir / "database.db"))   # C++ 라이브러리에 넘기는 경로
report = ctx.output_path("report")                              # Python에서 여는 경로는 그대로
```

- 프로젝트, 작업, 입력, 출력, 캐시 폴더 아래의 경로를 바꿉니다. 바꿀 필요가 없으면(다른 OS, ASCII 경로) 받은 경로를 그대로 돌려주므로 OS를 확인하지 않고 늘 부릅니다.
- 폴더만 바꾸고 파일 이름은 바꾸지 않습니다. 앱의 사진 가져오기는 이름에 ASCII가 아닌 글자가 있는 사진을 ASCII 이름의 사본으로 넘깁니다. 노드가 직접 만드는 파일도 이런 라이브러리가 읽는다면 ASCII 이름으로 씁니다.
- 노드가 돌려주는 출력 경로에는 쓰지 않습니다.
- 개발 PC가 Linux나 macOS면 드러나지 않습니다. Windows에서 한글이 든 프로젝트 폴더로 한 번 실행해 확인합니다.

## 앱 없이 시험하기

노드 함수는 `RunContext`를 직접 만들어 pytest로 부를 수 있습니다. 앱에 보낸 알림은 `emit`에 준 함수로 들어옵니다. 아래는 위의 사진 크기 분포 노드를 시험하는 예입니다.

```python
import json
import threading
from pathlib import Path
from typing import Any

from evova_workstation_plugin import Artifact, RunContext

from sample_cloud.histogram import histogram


def make_context(
    root: Path, params: dict[str, Any], inputs: dict[str, Artifact], outputs: dict[str, str]
) -> tuple[RunContext, list[tuple[str, dict[str, Any]]]]:
    sent: list[tuple[str, dict[str, Any]]] = []
    work = root / "work"
    snapshots = root / "snapshots"
    work.mkdir()
    snapshots.mkdir()
    ctx = RunContext(
        entry="test",
        node_id="node",
        params=params,
        inputs=inputs,
        outputs={port: Artifact(type_id, work / "data" / port) for port, type_id in outputs.items()},
        work_dir=work,
        snapshot_dir=snapshots,
        project_dir=root,
        resume=None,
        attempt=0,
        emit=lambda method, message: sent.append((method, message)),
        cancel_event=threading.Event(),
    )
    return ctx, sent


def test_histogram(tmp_path: Path) -> None:
    photo = tmp_path / "assets" / "a.jpg"
    photo.parent.mkdir()
    photo.write_bytes(b"x" * 2048)
    images = tmp_path / "images"
    images.mkdir()
    entry = {"path": "assets/a.jpg", "sha256": "0" * 64, "size": 2048}
    (images / "image_set.json").write_text(json.dumps({"version": 1, "images": [entry]}), "utf-8")

    ctx, sent = make_context(
        tmp_path, {"bin_kb": 1}, {"images": Artifact("core.ImageSet", images)}, {"report": "core.File"}
    )
    result = histogram(ctx)

    assert json.loads(Path(result["report"]).read_text("utf-8")) == [[2, 1]]
    assert any(method == "log" for method, _ in sent)
```

- 앱은 파라미터의 기본값을 모두 채워 넘기지만, 시험에서는 준 값만 들어 있습니다.
- 취소는 `cancel_event`를 `set()`한 뒤 부르고 `CancelledError`가 나는지 봅니다. 이어 하기는 `resume=Resume(checkpoint, iteration)`을 넘깁니다.
- 문서 편집기는 `plugin.render_editor({"entry": "plan", "values": {}, "action": None})`, 상태 항목은 `plugin.render_status(...)`로 시험합니다.
- 검증기는 `plugin.check`로 시험합니다. 마지막 인자는 취소 신호이고, 통과하면 결과의 `code`가 `None`입니다.

```python
import threading
from pathlib import Path

from evova_workstation_plugin import ValidationContext

from sample_cloud.worker import plugin


def test_empty_summary_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "summary.json"
    path.write_bytes(b"")
    context = ValidationContext(path, "sample-cloud.Summary", 1, False, threading.Event())
    assert plugin.check("summary", context).code == "sample-cloud.empty_summary"
```

- 진입점에 노드가 모두 등록됐는지는 `plugin.entries`(속성, 이름 목록)로 봅니다.
- YAML 선언, 번역 키, 권한은 이 방법으로 확인되지 않습니다. 앱의 플러그인 창에서 개발용으로 연결해 등록되는지 봅니다.
