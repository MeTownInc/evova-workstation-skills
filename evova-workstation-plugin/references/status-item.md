# 상태 표시줄 항목 예제

Python 플러그인은 앱 아래 상태 표시줄에 항목을 더할 수 있습니다. 플러그인은 갱신 함수를 등록만 하고, 부르는 때는 앱이 정합니다. 이 기능이 없는 앱 버전에서는 `status_items`가 있는 manifest를 거부하므로, 대상 앱이 지원하는지 먼저 확인합니다.

## 선언

```yaml
plugin:
  id: sample-queue
  api_version: 1
  version: 0.1.0
  license: MIT
  name: name
permissions: [python, status_items]
status_items:
  - id: queue             # 전역 ID는 sample-queue.queue
    label: status.queue   # 항목 이름 번역 키이며, 자세히 보기의 제목이 됨
    interval_ms: 2000     # 선택: 기본 2000, 1000 이상 600000 이하
    side: end             # 선택: start 또는 end(기본)
runtime:
  kind: python
  python: '3.11'
  sdk: 0.1.0
  lockfile: uv.lock
  entry: sample_queue.status:plugin
```

- Python 플러그인만 항목을 8개까지 선언할 수 있습니다. ID는 소문자로 시작하는 소문자, 숫자, 하이픈이고 한 플러그인 안에서 겹치지 않습니다.
- 사용자가 `python`과 `status_items`를 모두 승인하고 플러그인이 켜져 있어야 항목이 보입니다. Python 환경이 아직 없으면 항목 자리에 경고 점과 이름만 보이고, 누르면 "환경 받기" 안내가 뜹니다. 환경이 준비되어야 갱신 함수를 부릅니다.
- 정해진 필드 외의 키를 넣으면 manifest 검사에서 거부합니다.

## 갱신 함수

```python
from evova_workstation_plugin import Plugin, StatusItem

plugin = Plugin()
paused = False
jobs: list[str] = []


@plugin.status_item("queue")
def queue(ui: StatusItem) -> None:
    global paused
    if ui.action == "paused":
        paused = ui.values["paused"] is True
    if ui.action == "clear":
        jobs.clear()
    ui.show("status.count", tone="warning" if paused else "neutral", count=len(jobs))
    ui.label("status.detail", count=len(jobs))
    ui.toggle("paused", "status.paused", value=paused)
    ui.button("clear", "status.clear")
```

```json
{
  "sample-queue": {
    "name": "작업 대기열",
    "status": {
      "queue": "작업 대기열",
      "count": "대기 {{count}}개",
      "detail": "기다리는 작업이 {{count}}개 있습니다.",
      "paused": "일시 정지",
      "clear": "대기열 비우기"
    }
  }
}
```

- 앱은 전역 루프 하나에서 `interval_ms`마다 갱신 함수를 부릅니다. 플러그인은 스레드, 타이머, 무한 루프를 만들지 않습니다. 항목마다 따로 돌기 때문에 느린 항목이 다른 항목이나 앱을 늦추지 않습니다. 앞 갱신이 끝나야 다음 갱신을 하므로 호출이 겹치지 않습니다.
- 플러그인마다 상태용 워커 프로세스 하나가 계속 떠 있고, 그 플러그인의 항목이 차례로 씁니다. 모듈 변수의 상태는 갱신 사이에 남지만, 워커가 다시 뜨면 사라집니다. 노드 실행과는 다른 프로세스이므로 노드와 상태를 나누려면 파일 같은 바깥 저장소를 씁니다.
- 갱신 한 번은 5초 안에 끝내야 합니다. 첫 갱신만 워커를 띄우는 시간을 포함해 60초까지 기다립니다. 무거운 import는 함수 안에서 늦게 하지 말고 모듈을 불러올 때 합니다. 시간을 넘기거나 예외가 나면 앱이 워커를 끄고 항목에 상태를 읽을 수 없다고 표시합니다. 다음 갱신에서 워커를 새로 띄웁니다.
- 반드시 `ui.show(번역 키, tone=..., **값)`를 한 번 불러 표시줄 글을 정합니다. `tone`은 `neutral`, `success`, `warning`, `danger`입니다. 글은 번역 키와 `{{이름}}` 자리에 넣을 값(문자열, 유한한 숫자, 참, 거짓, 16개까지)으로만 보냅니다. 문장을 코드에서 만들지 않습니다.
- 항목 칸은 기본으로 글에 맞는 폭이고, 320px을 넘는 글은 말줄임표로 잘립니다. `ui.width(em)`으로 칸 폭을 글자 크기 단위(em, 2~40, 한글 한 글자가 약 1em)로 정할 수 있고, 갱신마다 바꿀 수 있습니다. 부르지 않거나 `ui.width(None)`이면 글에 맞는 폭입니다. 값이 자주 바뀌어 옆 항목이 흔들리는 항목에 쓰고, 범위를 벗어나면 `ValueError`입니다.
- `side: start`는 왼쪽 영역, `side: end`는 오른쪽 영역에 놓입니다. 앱은 칸의 지금 폭으로 들어갈 항목 수를 정하므로, 창이 좁아 자리가 모자라면 영역 뒤쪽 항목부터 숨기고 "+n"으로 남은 개수만 보입니다. 표시줄 글은 짧게 쓰고 자세한 내용은 자세히 보기에 둡니다.
- 자세히 보기는 `ui.label`(글 한 줄), `ui.toggle`(스위치), `ui.button`으로 32개까지 채웁니다. 아무것도 넣지 않으면 항목을 눌러도 창이 열리지 않습니다. 스위치와 버튼의 키는 겹치지 않아야 합니다.
- 스위치를 바꾸거나 버튼을 누르면 앱이 갱신 함수를 곧바로 다시 부릅니다. `ui.action`이 그 키이고, `ui.values`에 자세히 보기의 스위치 값이 들어 있습니다(바꾼 스위치는 새 값). 주기 갱신에서는 `ui.action`이 `None`입니다. 스위치의 보이는 값은 플러그인이 다음 결과의 `value`로 정하므로 상태를 플러그인이 기억합니다.
- 임의 HTML, 스크립트, CSS, 이벤트 속성은 보낼 수 없습니다. SDK와 앱이 모두 형식을 검사합니다.

## 확인

- SDK 단위 테스트에서는 `plugin.render_status({"entry": "queue", "action": None, "values": {}})`로 결과를 바로 확인할 수 있습니다.
- 앱에서는 개발용으로 연결한 뒤 권한을 승인하고, 상태 표시줄 항목을 눌러 "환경 받기"로 Python 환경을 받습니다. 항목이 간격마다 바뀌는지, 스위치와 버튼이 곧바로 반영되는지, 예외를 냈을 때 읽을 수 없음 표시가 되는지 확인합니다.
