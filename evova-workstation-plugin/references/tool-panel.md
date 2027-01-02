# 도구 탭 예제

도구 탭은 씬 편집 화면의 속성 탭 옆에 더하는 HTML 화면입니다. 고른 요소를 보고, 뷰포트에서 점을 찍고, 요소를 옮기거나 돌리거나 크기를 바꿀 수 있습니다. 앱에 들어 있는 "정렬" 탭(두 점 스케일, 바닥 맞추기, 원점 지정)이 이 방식입니다.

```yaml
plugin:
  id: drop-tool
  version: 0.1.0
  license: MIT
permissions: [tool_panels]
tool_panels:
  - id: drop
    label: panels.drop
    entry: panel/index.html
```

- `tool_panels`는 16개까지입니다. `label`은 탭 이름의 번역 키이고, `entry`는 플러그인 폴더 안의 `.html`입니다.
- `tool_panels` 권한이 필요합니다. 플러그인의 스크립트를 앱 안에서 돌리므로 설치 검토에서 실행 코드로 표시됩니다.
- 탭은 플러그인을 켜면 생기고 끄면 없어집니다. 사용자가 다른 자리로 옮길 수 있으므로 좁은 폭과 넓은 폭에서 모두 읽히게 만듭니다.
- 실행 환경, CSP, 글과 테마 규칙은 [파일 화면](file-view.md)과 같습니다. 격리된 iframe에서는 `<form>` 제출이 막히므로 단추의 `click`과 입력란의 Enter를 직접 받습니다.

## 메시지

모든 메시지에 `evova: 1`을 넣고, 앱에 보낼 때 대상 출처는 `'*'`로 둡니다. 형식이 틀린 메시지는 무시됩니다.

| 방향 | 메시지 | 설명 |
|---|---|---|
| 화면 → 앱 | `{type: 'ready'}` | 스크립트를 읽은 뒤 한 번 보냅니다. |
| 앱 → 화면 | `{type: 'init', language, theme}` | 언어를 바꾸면 다시 옵니다. |
| 앱 → 화면 | `{type: 'theme', theme}` | `theme.vars`는 `--color-surface` 같은 CSS 사용자 속성의 지금 값입니다. |
| 앱 → 화면 | `{type: 'active', active}` | 탭이 보이는지입니다. |
| 앱 → 화면 | `{type: 'scene', editable, up_axis, selection}` | 씬이나 선택이 바뀔 때마다 옵니다. `up_axis`는 `'Y'`나 `'Z'`, `selection`은 `{id, name, world}`나 `null`입니다. `world`는 월드 변환(열 우선 16개 값)입니다. |
| 화면 → 앱 | `{type: 'pick_start', prompt}` | 점 찍기를 시작하거나 안내 글(1~200자)을 바꿉니다. 글은 뷰포트 위에 취소 단추와 함께 보입니다. |
| 앱 → 화면 | `{type: 'picked', point, viewer}` | 뷰포트를 클릭할 때마다 옵니다. `point`는 `{position, node, in_selection}`이고 표면이 없으면 `null`입니다. `in_selection`은 고른 요소나 그 아래 요소를 맞혔는지, `viewer`는 카메라 위치입니다. |
| 화면 → 앱 | `{type: 'pick_stop'}` | 점 찍기를 끝냅니다. |
| 앱 → 화면 | `{type: 'pick_ended'}` | 사용자가 취소했거나, 다른 탭이 점 찍기를 시작했거나, 편집하는 씬이 바뀌었습니다. 점을 다 찍고 표시만 남은 단계에서 Esc를 눌러도 옵니다. 진행 중이던 단계와 표시를 지웁니다. |
| 화면 → 앱 | `{type: 'markers', points, connect}` | 뷰포트에 표시할 월드 좌표의 점(256개까지)입니다. `connect`가 참이면 선으로 잇습니다. 빈 목록을 보내면 지웁니다. |
| 화면 → 앱 | `{type: 'transform', id, node, matrix}` | 요소 `node`의 월드 변환 앞에 행렬(열 우선, 마지막 행 0, 0, 0, 1)을 곱합니다. `id`는 화면이 정하는 1~128자 문자열이고 `transformed`에 그대로 돌아옵니다. |
| 앱 → 화면 | `{type: 'transformed', id, ok, error}` | 결과입니다. `error`는 `read_only`, `missing`, `unsupported`, `rejected` 가운데 하나입니다. |
| 화면 → 앱 | `{type: 'key', key, code, ctrlKey, metaKey, shiftKey, altKey}` | 화면이 쓰지 않는 단축키를 앱에 넘깁니다. Ctrl/Cmd 조합과 F1~F12만 받습니다. |

- 좌표는 월드 좌표이고 단위는 미터입니다.
- `transform` 한 번이 앱 전체 실행 취소의 한 단계입니다. 부모 아래 요소도 월드 기준으로 계산하면 앱이 로컬 변환으로 바꿉니다. 부모의 크기가 축마다 달라 위치, 회전, 크기로 나타낼 수 없으면 `unsupported`입니다. 에셋 파일은 바뀌지 않습니다.
- 클릭의 답은 조금 늦게 올 수 있습니다. 점을 찍는 중에 다른 도구나 단계로 바꾸면 `pick_stop`을 보낸 뒤 `pick_start`를 보내, 앞 클릭의 답이 새 단계에 들어가지 않게 합니다.
- `transform`을 보낸 뒤 `transformed`가 올 때까지는 같은 변환을 다시 보내지 않습니다. 두 번 보내면 두 번 적용됩니다.
- `editable`이 거짓이면(읽기 전용으로 연 프로젝트) 점 찍기와 변환이 거절됩니다. 단추를 꺼 둡니다.
- 초점이 화면 안에 있으면 앱은 Esc를 받지 못하고, `key` 메시지로도 넘길 수 없습니다. 점을 찍는 중이면 화면이 `keydown`의 Esc에서 직접 `pick_stop`을 보냅니다.
- 탭을 옮겨도 점 찍기는 저절로 끝나지 않습니다. `active: false`를 받으면 `pick_stop`을 보내, 뷰포트의 클릭이 다시 요소 선택이 되게 합니다.
- `pick_ended`에는 이유가 없습니다. 거리 재기처럼 잰 값을 남기는 도구는 표시만 지우고 값을 남겨도 되지만, 씬이 바뀐 것일 수 있으므로 남긴 점을 새 씬에 이어 쓰지 않습니다.

## 예: 찍은 점의 높이를 0으로 내리기

```js
// panel/panel.js (<script type="module" src="panel.js">로 불러옴)
const button = document.querySelector('button');
const send = (data) => window.parent.postMessage({ evova: 1, ...data }, '*');
let scene = { editable: false, up_axis: 'Z', selection: null };
let requestId = 0;

button.addEventListener('click', () => send({ type: 'pick_start', prompt: '바닥에 닿을 점을 클릭하세요.' }));

window.addEventListener('message', (event) => {
  if (event.source !== window.parent || event.data?.evova !== 1) return;
  const data = event.data;
  if (data.type === 'scene') {
    scene = data;
    button.disabled = !scene.editable || scene.selection === null;
  } else if (data.type === 'picked' && data.point?.in_selection && scene.selection !== null) {
    const matrix = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
    const up = scene.up_axis === 'Z' ? 2 : 1;
    matrix[12 + up] = -data.point.position[up];
    send({ type: 'pick_stop' });
    send({ type: 'transform', id: String(++requestId), node: scene.selection.id, matrix });
  }
});

send({ type: 'ready' });
```

- 여러 점을 찍는 도구는 찍은 점마다 `markers`를 다시 보내고, 끝나거나 취소되면 빈 목록을 보냅니다. 도구를 쓰는 동안 고른 요소가 바뀌면 단계를 처음으로 되돌립니다.
- 실제 배포본의 글은 `locales/<언어>.json`에 두고 화면이 읽어 씁니다.
