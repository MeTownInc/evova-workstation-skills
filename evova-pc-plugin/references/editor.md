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
from evova_pc_plugin_sdk import Editor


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

호스트가 입력과 저장, 실행 취소를 처리합니다. 평면 JSON 값은 `ui.values`로 읽습니다. 한 번에 위젯 128개까지 구성할 수 있습니다. 각 요청은 새 워커에서 처리되므로 이전 요청의 전역 변수에 의존하지 않습니다. 버튼 요청에서만 `ui.set`으로 값 변경을 제안합니다. 문서가 그 사이 바뀌면 응답을 적용하지 않습니다.

프로젝트 안에서 새 문서를 만들고 입력한 뒤 저장합니다. 다시 연 뒤 지우기 버튼을 누르고 실행 취소 한 번으로 두 값이 복원되는지 확인합니다. 공급자 없이 프로젝트를 열어도 문서가 유지되는지 확인합니다.

## 기존 노드의 파라미터 이름 변경

숫자 파일 예제의 `count`를 `quantity`로 변경한다면 노드 YAML의 해당 부분을 다음과 같이 작성하고 워커의 조회 키도 `quantity`로 변경합니다.

```yaml
param_migrations:
  - rename: { count: quantity }
params:
  quantity: {type: int, min: 1, max: 1000, default: 3, label: sample-cloud.count}
```

기존 그래프에서 판을 생략한 노드는 1판입니다. 한 단계가 추가되어 현재 파라미터는 2판이 됩니다. 이후 변경은 기존 단계를 유지하고 끝에 추가합니다. 이관은 이름 변경에 한정합니다. 단위나 타입이 바뀌면 새 이름에 기존 값을 그대로 적용해도 되는지 먼저 판단합니다. 값 변환이 필요하면 별도 변환 절차를 마련합니다.

앱에서 사용자가 이관을 선택하면 한 그래프의 변경을 함께 실행 취소할 수 있습니다. 이전 키와 새 키가 동시에 있는 경우, 공급자가 사라진 경우, 더 최신 문서를 이전 공급자로 열었을 때를 구분해 확인합니다.
