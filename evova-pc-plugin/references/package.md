# 숫자 파일을 생성하는 예제

본 가이드의 `sample-cloud` 패키지에서 정수 하나를 4바이트로 기록합니다. manifest의 권한을 `[python, nodes, types, validators]`로 변경합니다. 플러그인 루트를 Python 프로젝트로 만들고 아래 예시의 라이선스와 배포 정보를 실제 패키지에 맞춰 조정합니다.

## 프로젝트

`pyproject.toml`을 작성하고 해당 폴더에서 `uv lock`으로 잠금 파일을 생성합니다.

```toml
[project]
name = "sample-cloud"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = []
```

`types/count.yaml`은 형식과 일반 검사를 연결합니다.

```yaml
id: sample-cloud.Count
version: 1
kind: format
storage: file
label: sample-cloud.count
validator: plugin:count
```

`nodes/create.yaml`의 정수 파라미터는 앱에서 기본 입력 위젯으로 표시합니다.

```yaml
id: sample-cloud.create
version: 1
runtime: python
entry: sample-cloud.create
category: preprocess
label: sample-cloud.create
outputs:
  result: {type: sample-cloud.Count, label: sample-cloud.count}
params:
  count: {type: int, min: 1, max: 1000, default: 3, label: sample-cloud.count}
```

`sample_cloud/__init__.py`는 빈 파일로 두고 `sample_cloud/worker.py`에 진입점을 작성합니다.

```python
from evova_pc_plugin_sdk import Plugin

plugin = Plugin()


@plugin.node("sample-cloud.create")
def create(ctx):
    result = ctx.output_path("result")
    result.parent.mkdir(parents=True, exist_ok=True)
    value = int(ctx.param("count", 3))
    result.write_bytes(value.to_bytes(4, "little"))
    return {"result": str(result)}


@plugin.validator("count")
def size(ctx):
    if ctx.path.stat().st_size != 4:
        return ctx.invalid("sample-cloud.invalid_size")
    return ctx.valid()


@plugin.validator("count", deep=True)
def range_check(ctx):
    if ctx.path.stat().st_size != 4:
        return ctx.invalid("sample-cloud.invalid_size")
    value = int.from_bytes(ctx.path.read_bytes(), "little")
    if not 1 <= value <= 1000:
        return ctx.invalid("sample-cloud.invalid_range")
    return ctx.valid()
```

`locales/ko.json`의 예입니다. 다른 언어도 같은 키를 유지합니다.

```json
{
  "sample-cloud": {
    "name": "숫자 파일",
    "description": "작은 정수 파일을 생성합니다.",
    "create": "숫자 생성",
    "count": "개수",
    "invalid_size": "파일 크기가 4바이트여야 합니다.",
    "invalid_range": "개수는 1에서 1000 사이여야 합니다."
  }
}
```

## 미리보기와 렌더러

진행 화면이 필요하면 `views` 권한을 추가하고 노드에 `preview_view: sample-cloud.progress`를 지정합니다. 아래는 `views/progress.yaml`의 예입니다. 번역 파일에도 `progress` 키를 추가합니다.

```yaml
id: sample-cloud.progress
title: sample-cloud.progress
widgets:
  progress: {kind: progress, label: sample-cloud.progress}
```

노드의 `preview_view`로 지정한 뷰는 노드의 "미리보기" 버튼으로 열립니다. 어느 노드의 `preview_view`도 아닌 뷰(예: 씬의 카메라 경로를 재생하는 뷰)는 앱 탐색기의 가상 레일에 있는 "렌더 뷰" 목록에 나타나고, 사용자가 누를 때마다 파일 탭과 같은 줄에 새 탭으로 열립니다. 탭마다 인스턴스가 따로 있어 같은 뷰를 여러 개 열 수 있습니다.

장면용 렌더러를 제공할 때는 독립 패키지로 시작해 `shaders` 권한을 선언합니다. 아래는 manifest의 일부입니다. 실제 셰이더 코드와 사용 중인 인터페이스에 맞는 속성 슬롯이 있어야 합니다. Python 노드와 달리 렌더러의 실행은 앱의 GPU 코어가 담당합니다.

```yaml
renderer:
  interface: 1
  shader: shaders/cloud.slang
  entry_point: prepareCloud
  compositing: sorted_alpha
  properties:
    required: [x, y, z]
```

## 확인과 배포

- 개발 연결에서 등록 목록과 두 언어의 표시를 확인합니다. 정수 3의 결과는 바이트 순서대로 `03 00 00 00`입니다.
- 테스트용 독립 사본에 3바이트를 주면 일반 검사에서 실패해야 합니다. 0을 4바이트로 기록하면 크기 검사를 통과하고 정밀 검사에서 실패합니다. 실제 프로젝트의 캐시는 직접 편집하지 않습니다.
- 배포 폴더에 선언, 모듈, 언어 파일, 잠금 파일과 라이선스를 포함합니다. 폴더 설치와 깨끗한 환경에서 ZIP 설치를 각각 확인합니다. ZIP의 SHA-256과 앱이 표시하는 패키지 내용 해시는 별도의 값입니다.
- 태그로 배포할 때는 버전, 태그와 고정 커밋을 함께 기록합니다. 저장소에 접근할 수 없는 사용자에게는 동등한 오프라인 패키지를 제공합니다.
