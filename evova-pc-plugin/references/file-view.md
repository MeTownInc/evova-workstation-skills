# 파일 화면 예제

파일 화면은 플러그인 폴더의 HTML로 만든 보기나 편집 화면입니다. `plugin.yaml`의 `file_views`에 선언하고, `files` 규칙의 `view`로 어떤 파일을 열지 정합니다([파일 형식 등록 예제](file-types.md)). `files`와 `file_views` 권한이 필요합니다.

```yaml
plugin:
  id: text-preview
  version: 0.1.0
  license: MIT
permissions: [files, file_views]
files:
  - id: text
    patterns: ['*.txt']
    icon: text
    view: editor
file_views:
  - id: editor
    label: views.editor
    entry: view/index.html
    edits: true
```

## 화면이 열리는 곳

- 탐색기에서 파일을 누르거나, 우클릭 메뉴의 "열기"와 "다른 방법으로 열기"로 엽니다.
- 탐색기 밖에서 파일과 이어진 항목(그래프의 사진 갤러리, 노드 미리보기의 사진, 뷰의 `images`, `features`, `files` 위젯)을 우클릭해도 같은 메뉴가 나옵니다. 메뉴는 "열기", "다른 방법으로 열기", "탐색기에서 보기", "기본 앱으로 열기"입니다.
- 이 메뉴는 프로젝트 폴더 안의 파일에만 나옵니다. 노드가 사진이나 결과 파일을 뷰 위젯으로 보낼 때 프로젝트 안의 경로(노드 출력 폴더 등)를 쓰면 사용자가 그 파일을 플러그인 화면으로 열 수 있습니다. 프로젝트 밖의 파일은 열 수 없다는 안내만 나옵니다.
- 이 메뉴에는 따로 권한이 필요 없습니다. 파일 화면을 쓰는 데 필요한 `files`, `file_views` 권한만 있으면 됩니다.

## 실행 환경

- 앱은 화면을 탭 안의 격리된 iframe(`sandbox="allow-scripts"`)으로 띄웁니다. 화면에는 고유 출처가 없어 앱의 DOM, Node, 쿠키, `localStorage`에 닿지 못합니다.
- 화면의 파일은 `evova-plugin://<플러그인 id>/<경로>`로 불러옵니다. 상대 경로(`viewer.js`, `../locales/ko.json`)를 쓰면 됩니다. 화면의 출처가 없으므로 `<script type="module">`과 `fetch`는 CORS 요청이 되고, 앱이 이를 허용합니다.
- CSP가 플러그인 폴더의 파일만 허용합니다. 외부 CDN, 네트워크 요청, 인라인 `<script>`, 폼 전송, 다른 iframe은 동작하지 않습니다. 라이브러리는 플러그인 폴더에 넣습니다. 인라인 스타일과 `data:`, `blob:` 그림은 쓸 수 있고, wasm과 worker도 플러그인 폴더에서 불러올 수 있습니다.
- 내줄 수 있는 파일 형식은 HTML, JS, CSS, JSON, SVG, PNG, JPEG, WebP, GIF, wasm, woff2입니다. 앱에 들어 있는 플러그인으로 배포할 때는 HTML, JS, CSS, SVG만 넣을 수 있습니다.
- 고르지 않은 탭의 화면도 그대로 남아 있으므로 화면 상태를 따로 저장할 필요는 없습니다.

## 메시지

앱과는 `postMessage`로만 주고받습니다. 모든 메시지에 `evova: 1`을 넣고, 앱에 보낼 때 대상 출처는 `'*'`로 둡니다.

| 방향 | 메시지 | 설명 |
|---|---|---|
| 화면 → 앱 | `{type: 'ready'}` | 스크립트를 읽은 뒤 한 번 보냅니다. |
| 앱 → 화면 | `{type: 'init', file: {name, path, editable}, language, theme}` | `editable`은 `edits: true`이고 프로젝트가 읽기 전용이 아닐 때 참입니다. |
| 앱 → 화면 | `{type: 'content', bytes}` | 파일 내용 `ArrayBuffer`이며, 파일이 없으면 `null`입니다. 쓰기, 실행 취소, 다시 실행 뒤에도 다시 옵니다. |
| 앱 → 화면 | `{type: 'theme', theme}` | `theme.vars`는 `--color-surface` 같은 CSS 사용자 속성의 지금 값입니다. |
| 화면 → 앱 | `{type: 'write', id, bytes}` | 파일 전체를 새 내용으로 씁니다. `id`는 64자 이하 문자열입니다. |
| 앱 → 화면 | `{type: 'written', id, ok}` | 쓰기 결과입니다. |
| 화면 → 앱 | `{type: 'key', key, code, ctrlKey, metaKey, shiftKey, altKey}` | 화면이 쓰지 않는 단축키를 앱에 넘깁니다. Ctrl/Cmd 조합과 F1~F12만 받습니다. |

형식이 틀린 메시지와 다른 판의 메시지는 무시됩니다.

```js
// view/view.js (<script type="module" src="view.js">로 불러옴)
const area = document.querySelector('textarea');
const send = (data) => window.parent.postMessage({ evova: 1, ...data }, '*');
let writeId = 0;

window.addEventListener('message', (event) => {
  if (event.source !== window.parent || event.data?.evova !== 1) return;
  const data = event.data;
  if (data.type === 'init') {
    area.readOnly = !data.file.editable;
    for (const [name, value] of Object.entries(data.theme.vars)) {
      document.documentElement.style.setProperty(name, value);
    }
  } else if (data.type === 'content') {
    area.value = data.bytes === null ? '' : new TextDecoder().decode(data.bytes);
  }
});

area.addEventListener('change', () => {
  const bytes = new TextEncoder().encode(area.value).buffer;
  send({ type: 'write', id: String(++writeId), bytes });
});

window.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && ['z', 'y', 's'].includes(event.key.toLowerCase())) {
    event.preventDefault();
    const { key, code, ctrlKey, metaKey, shiftKey, altKey } = event;
    send({ type: 'key', key, code, ctrlKey, metaKey, shiftKey, altKey });
  }
});

send({ type: 'ready' });
```

## 쓰기와 실행 취소

- 쓰기는 이미 있는 파일에만 할 수 있고, 파일은 256 MiB까지 읽고 씁니다.
- 한 번의 `write`가 앱 전체 실행 취소의 한 단계입니다. 화면이 자기 실행 취소 기록을 따로 두지 말고, 실행 취소는 앱에 넘겨(`key` 메시지) 다시 오는 `content`로 화면을 갱신합니다. 입력마다 쓰지 말고 편집 단위(입력을 마칠 때, 끌기를 마칠 때)로 씁니다.
- 쓴 내용은 프로젝트를 저장할 때 디스크에 반영됩니다. 그 전에 오는 `content`는 저장하지 않은 내용입니다.
- 지금 내용과 같은 내용을 쓰면 이력에 남지 않습니다.

## 글과 테마

- 화면의 글은 플러그인의 `locales/<언어>.json`을 화면이 `fetch`로 읽어 씁니다. `init.language`의 언어가 없으면 기준 언어(`ko`)를 씁니다.
- 앱의 글꼴 파일은 화면에서 쓸 수 없습니다. `font-family: var(--font-family-ui, system-ui, sans-serif)`처럼 대체 글꼴을 함께 적습니다.
- `theme` 메시지를 받기 전과 받지 못한 토큰에 대비해 CSS 변수에 기본값을 적습니다.
- 해상도와 파일 크기처럼 짧은 정보 여럿을 한 줄에 보일 때는 가운뎃점(`·`) 같은 글자로 잇지 않고, 항목마다 요소를 두고 사이에 `--color-border` 색의 세로선을 긋습니다. 앱 화면과 같은 규칙입니다.
- 화면을 끌어 옮기는 보기라면 그림 요소에 `pointer-events: none`을 주고 `dragstart`를 막습니다. 그러지 않으면 끌기가 브라우저의 이미지 끌어 놓기로 바뀌어 화면이 옮겨지지 않습니다.
