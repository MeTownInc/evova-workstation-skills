# 프로젝트 편집기와 노드 이관

## Python 문서 편집기

[숫자 파일 예제](package.md)의 패키지에 작업 계획을 편집하는 문서 형식을 추가합니다. 기존 `plugin.yaml`의 권한 목록에 `editors`를 더하고 최상위에 다음 선언을 둡니다. Python 진입점은 기존 값을 유지합니다.

```yaml
editors:
  - id: plan
    label: plan_title
    extension: .plan.json
```

기존 워커에서 같은 `plugin`에 편집기 콜백을 등록합니다. 전역 이름은 `sample-cloud.plan`입니다.

```python
from evova_workstation_plugin import Editor


@plugin.editor("plan")
def plan(ui: Editor) -> None:
    ui.label("plan_title")
    ui.text("subject", "subject")
    ui.slider("samples", "samples", minimum=1, maximum=50, step=1, default=5)
    ui.toggle("reviewed", "reviewed")
    ui.button("clear", "clear")
    if ui.action == "clear":
        ui.set("subject", "")
        ui.set("reviewed", False)
```

각 언어의 `locales/*.json`에 있는 `sample-cloud` 객체에 다음 키를 추가합니다. 한국어 예제입니다.

```json
{
  "plan_title": "작업 계획",
  "subject": "작업 이름",
  "samples": "표본 수",
  "reviewed": "검토 완료",
  "clear": "작업 이름과 검토 상태 지우기"
}
```

호스트가 입력과 저장, 실행 취소를 처리합니다. 평면 JSON 값은 `ui.values`로 읽습니다. 한 번에 위젯 128개, 글 하나에 4,096자까지 구성할 수 있습니다. 쓸 수 있는 위젯은 위 예의 `label`, `text`, `slider`, `toggle`, `button`이 전부입니다. `extension`은 `.이름.json` 형식이고 `.scene.json`은 앱이 씁니다. 편집기는 32개까지 선언합니다. 각 요청은 새 워커에서 처리되므로 이전 요청의 전역 변수에 의존하지 않습니다. 버튼 요청에서만 `ui.set`으로 값 변경을 제안합니다. 문서가 그 사이 바뀌면 응답을 적용하지 않습니다.

### 노드에서 문서 읽기

문서 파일은 다음 모양의 JSON입니다. 편집기의 값은 `values` 안에 있습니다. 한 번도 바꾸지 않은 위젯의 값은 없을 수 있으므로 기본값을 정해 읽습니다.

```json
{
  "format": 1,
  "id": "3f0c6c1e-6f5e-4d0c-9d61-0f2f4f1f6a55",
  "editor": "sample-cloud.plan",
  "values": { "subject": "현관", "samples": 8, "reviewed": true }
}
```

문서를 받는 전용 포트나 파라미터는 없습니다. `paths` 파라미터로 받고, 파일이 자기 편집기의 문서인지 확인합니다. `extensions`는 마지막 점 뒤만 비교하므로 `plan.json`이 아니라 `json`으로 적습니다.

```yaml
params:
  plans: {type: paths, select: [files], extensions: [json], label: sample-cloud.plans}
```

```python
import json
from pathlib import Path
from typing import Any

from evova_workstation_plugin import NodeError


def read_plan(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text("utf-8"))
    if document.get("editor") != "sample-cloud.plan":
        raise NodeError("sample-cloud.not_a_plan", {"name": path.name})
    return document["values"]
```

- 편집기에서 바꾼 값은 프로젝트를 저장할 때 파일에 쓰입니다. 노드는 파일을 읽으므로 저장한 뒤 실행해야 합니다.
- 캐시 키에는 파일의 내용이 들어가지 않습니다. 문서를 고쳐 저장한 뒤에는 "이 노드부터 다시 실행"을 골라야 한다고 노드 설명에 적습니다.

### 추가 메뉴 항목

사용자는 콘텐츠 패널을 우클릭해 "추가" 메뉴에서 문서를 만듭니다. 앱은 편집기마다 항목을 자동으로 만들지 않으므로, 편집기를 둔 플러그인은 항목을 선언해야 사용자가 문서를 만들 수 있습니다. 권한 목록에 `create_items`를 더하고 `create/plan.yaml`을 둡니다. 다른 패턴을 쓰려면 manifest 최상위에 `create: [menus/*.yaml]`처럼 적습니다.

```yaml
id: sample-cloud.plan           # <플러그인 id>.<이름>
label: sample-cloud.plan_title  # locales의 전체 키
icon: file                      # 선택, 앱 내장 아이콘 이름
create:
  document: plugin
  editor: plan                  # 같은 플러그인의 편집기 id
  default_name: New Plan        # 확장자를 뺀 파일 이름, 번역하지 않음
```

- 항목을 누르면 이름을 묻지 않고 우클릭한 폴더에 `New Plan.plan.json`을 바로 만들고 엽니다. 같은 이름이 있으면 `New Plan 1`, `New Plan 2`처럼 번호를 붙입니다. 사용자는 이동 명령으로 이름을 바꿉니다.
- `default_name`은 1~64자의 파일 이름이어야 합니다. 앞뒤 공백, 끝의 점, `/ \ : * ? " < > |`와 제어 문자는 받지 않습니다.
- 앱 내장 폴더와 파일 항목 아래, 구분선 뒤에 놓입니다. 씬은 `order` 10, 그래프는 20, 셰이더 그래프는 30이고 적지 않으면 0이라 맨 앞에 옵니다. 뒤에 두려면 `order: 100`처럼 적습니다.
- `document`는 `plugin`(같은 플러그인의 편집기 문서), `scene`(씬), `graph`(학습 그래프), `shader`(셰이더 그래프, `*.shader.yaml`) 중 하나입니다. `editor`는 `plugin`일 때만 적습니다.
- 여러 항목을 묶으려면 `create` 대신 `items`를 둡니다. 하위 항목의 `id`는 그 메뉴 안에서만 겹치지 않으면 되고, `order`는 맨 위 항목에만 씁니다. 하위 메뉴는 3단계, 메뉴 하나에 32개까지입니다.

```yaml
id: sample-cloud.templates
label: sample-cloud.templates
items:
  - {id: plan, label: sample-cloud.plan_title, create: {document: plugin, editor: plan, default_name: New Plan}}
  - {id: scene, label: sample-cloud.scene, create: {document: scene, default_name: Survey Scene}}
```

- 편집기를 쓸 수 없으면(플러그인이 꺼짐, 권한 승인 전) 그 항목은 보이지 않고, 보일 항목이 없는 하위 메뉴도 숨깁니다. Python 환경이 아직 없으면 항목은 보이고 문서도 만들 수 있지만, 문서를 열면 편집기 대신 "환경 받기" 안내가 뜨고 환경을 다 받으면 편집기로 바뀝니다. 앱은 `label` 키가 기준 언어 파일에 없거나 `editor`가 `editors`에 없으면 플러그인을 등록하지 않습니다.

씬 문서의 씬 트리에도 우클릭 "추가" 메뉴가 있습니다. 같은 `create/*.yaml`에 맨 위 항목의 `menu: scene`을 적으면 그 메뉴에 들어가고, 항목은 `create` 대신 `scene` 동작을 가집니다. 씬 편집은 앱의 명령이라 동작은 앱이 정한 것만 고를 수 있습니다: `import`(파일 가져오기 창), `group`(그룹), `light`(라이트, `light: directional | point | ambient`), `camera_path`(카메라 경로), `usd_reference`(USD 참조 창). 새 노드는 사용자가 고른 그룹 아래에 들어갑니다. 같은 `create_items` 권한을 씁니다.

```yaml
id: sample-cloud.lights
menu: scene                     # 맨 위 항목에만 적음, 없으면 콘텐츠 메뉴
label: sample-cloud.lights
items:
  - {id: sun, label: sample-cloud.sun, scene: {action: light, light: directional}}
  - {id: fill, label: sample-cloud.fill, scene: {action: light, light: ambient}}
```

- 콘텐츠 메뉴 항목에 `scene`을 쓰거나 씬 메뉴 항목에 `create`를 쓰면, 또는 `light` 동작에 종류가 없으면 앱이 플러그인을 등록하지 않습니다.

프로젝트 안에서 추가 메뉴로 새 문서를 만들고 입력한 뒤 저장합니다. 다시 연 뒤 지우기 버튼을 누르고 실행 취소 한 번으로 두 값이 복원되는지 확인합니다. 공급자 없이 프로젝트를 열어도 문서가 유지되는지 확인합니다.

## 기존 노드의 파라미터 이름 변경

숫자 파일 예제의 `count`를 `quantity`로 변경한다면 노드 YAML의 해당 부분을 다음과 같이 작성하고 워커의 조회 키도 `quantity`로 변경합니다.

```yaml
param_migrations:
  - rename: { count: quantity }
params:
  quantity: {type: int, min: 1, max: 1000, default: 3, label: sample-cloud.count}
```

기존 그래프에서 판을 생략한 노드는 1판입니다. 한 단계가 추가되어 현재 파라미터는 2판이 됩니다. 이후 변경은 기존 단계를 유지하고 끝에 추가합니다. 이관은 이름 변경에 한정합니다. 단위나 타입이 바뀌면 새 이름에 기존 값을 그대로 적용해도 되는지 먼저 판단합니다. 값 변환이 필요하면 별도 변환 절차를 마련합니다.

- 이관은 저절로 되지 않습니다. 옛 그래프는 그대로 열리지만 실행 전 검사에서 막히고, 사용자가 그래프의 "파라미터 이관"을 누르면 그래프 전체의 이름이 한 번에 바뀝니다. 한 번에 실행 취소할 수 있습니다.
- 결과가 그대로면 노드 `version`은 올리지 않습니다. 파라미터의 판은 `param_migrations`의 단계 수로 정해지고 노드 `version`과 별개입니다.
- 이름을 가리키는 다른 곳도 새 이름으로 바꿉니다: `visible_when`, `training_views.eval_split`, 모델의 `used_by.params`, `optional_tools`의 `when`.
- 이전 키와 새 키가 동시에 있는 경우, 공급자가 사라진 경우, 더 최신 문서를 이전 공급자로 열었을 때를 구분해 확인합니다.
