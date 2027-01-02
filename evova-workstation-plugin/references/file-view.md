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
- 화면의 파일은 `evova-plugin://<플러그인 id>/~<버전>/<경로>`로 불러옵니다. 창마다 다른 버전을 쓸 수 있어 앱이 버전을 경로에 넣습니다. 상대 경로(`viewer.js`, `../locales/ko.json`)만 쓰고 `/`로 시작하는 경로는 쓰지 않습니다. 화면의 출처가 없으므로 `<script type="module">`과 `fetch`는 CORS 요청이 되고, 앱이 이를 허용합니다.
- 사용자가 다른 PC의 브라우저로 앱에 접속하면 같은 화면이 `evova-plugin://` 대신 HTTP 주소로 뜹니다. 주소를 직접 적지 말고 상대 경로를 쓰면 두 곳에서 똑같이 동작합니다.
- CSP가 플러그인 폴더의 파일만 허용합니다. 외부 CDN, 네트워크 요청, 인라인 `<script>`, 폼 전송(`submit` 이벤트도 오지 않음), 다른 iframe은 동작하지 않습니다. 라이브러리는 플러그인 폴더에 넣습니다. 인라인 스타일과 `data:`, `blob:` 그림은 쓸 수 있고, wasm과 worker도 플러그인 폴더에서 불러올 수 있습니다.
- 내줄 수 있는 파일 형식은 HTML, JS, CSS, JSON, SVG, PNG, JPEG, WebP, GIF, wasm, woff2입니다. 앱에 들어 있는 플러그인으로 배포할 때는 HTML, JS, CSS, SVG만 넣을 수 있습니다.
- 고르지 않은 탭의 화면도 그대로 남아 있으므로 화면 상태를 따로 저장할 필요는 없습니다.

## 메시지

앱과는 `postMessage`로만 주고받습니다. 모든 메시지에 `evova: 1`을 넣고, 앱에 보낼 때 대상 출처는 `'*'`로 둡니다.

| 방향 | 메시지 | 설명 |
|---|---|---|
| 화면 → 앱 | `{type: 'ready'}` | 스크립트를 읽은 뒤 한 번 보냅니다. |
| 앱 → 화면 | `{type: 'init', file: {name, path, editable}, language, theme}` | `editable`은 `edits: true`이고 프로젝트가 읽기 전용이 아닐 때 참입니다. |
| 앱 → 화면 | `{type: 'content', bytes}` | 파일 내용 `ArrayBuffer`이며, 파일이 없거나 256 MiB보다 크면 `null`입니다. 쓰기, 실행 취소, 다시 실행 뒤에도 다시 옵니다. `content: bytes`(기본) 화면에만 옵니다. |
| 앱 → 화면 | `{type: 'stream', url, size}` | `content: url` 화면에 `content` 대신 옵니다. `url`은 그 파일만 읽는 읽기 전용 주소이고 파일이 없으면 `null`, `size`는 바이트 수입니다. |
| 앱 → 화면 | `{type: 'active', active}` | 탭이 보이는지입니다. 고르지 않은 탭도 화면이 남아 있으므로, 소리나 애니메이션은 `false`일 때 멈춥니다. |
| 앱 → 화면 | `{type: 'theme', theme}` | `theme.vars`는 `--color-surface` 같은 CSS 사용자 속성의 지금 값입니다. 색, 간격, 반지름, 크기, 글꼴 토큰이 들어 있습니다. `theme.name`은 `light`나 `dark`입니다. 쓸 수 있는 이름은 아래 "글과 테마"에 있습니다. |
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

## 큰 파일과 동영상

동영상처럼 커서 내용 전체를 메시지로 받을 수 없는 파일은 `content: url`로 선언합니다. 화면은 `stream` 메시지의 주소를 `<video>`나 `<audio>`의 `src`로 씁니다.

```yaml
file_views:
  - id: player
    label: views.player
    entry: player/index.html
    content: url
```

```js
// player/player.js
const video = document.querySelector('video');
window.addEventListener('message', (event) => {
  if (event.source !== window.parent || event.data?.evova !== 1) return;
  const data = event.data;
  if (data.type === 'stream') {
    if (data.url === null) video.removeAttribute('src');
    else video.src = data.url;
  } else if (data.type === 'active' && !data.active) {
    video.pause();
  }
});
window.parent.postMessage({ evova: 1, type: 'ready' }, '*');
```

- 주소는 앱에서 `evova-file://<토큰>/<파일 이름>`, 브라우저 접속에서 HTTP 주소입니다. 모양에 기대지 말고 받은 `url`을 그대로 씁니다. 이 주소는 그 탭이 연 파일 하나만 읽습니다. 주소의 파일 이름을 바꿔도 다른 파일을 읽을 수 없습니다.
- 앱이 범위 요청(`Range`)에 206으로 답하므로 수 GB 파일도 처음부터 다 읽지 않고 탐색합니다. 쓰기 방법은 없고, `edits: true`와 함께 선언할 수 없습니다.
- 탭을 닫거나, 이 파일이 실행 취소 등으로 바뀌거나, 앱 창을 새로 고치면 주소가 무효가 됩니다. 파일이 바뀌면 새 주소로 `stream`이 다시 오므로, 보던 위치를 기억했다가 이어 보입니다. 저장하지 않은 변경이 있으면 그 내용(저장 전 사본)을 읽고, 지운 파일이면 `url`이 `null`입니다.
- 기본으로는 이 주소를 미디어 요소로만 읽을 수 있습니다. CSP가 `media-src`에만 허용하므로 `fetch`, `XMLHttpRequest`, `<img>`로는 읽지 못합니다.
- 큰 파일의 머리나 끝, 컨테이너 상자를 직접 해석해야 하면 화면 항목에 `range_reads: true`를 더합니다. 그러면 같은 주소를 범위 요청으로 읽을 수 있습니다. 읽을 수 있는 것은 여전히 그 탭의 파일 하나뿐입니다.

```js
// range_reads: true인 화면에서, 끝을 포함한 바이트 범위를 읽음
async function readRange(url, start, end) {
  const response = await fetch(url, { headers: { Range: `bytes=${start}-${end}` } });
  if (response.status !== 206) throw new Error(`범위 읽기 실패: ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
}
```

- 동영상 프레임을 WebGL 텍스처로 올리려면 `video.crossOrigin = 'anonymous'`를 `src`보다 먼저 정합니다. 없으면 `texImage2D`가 `SecurityError`를 냅니다.
- 앱 창의 화면은 보안 출처라 WebCodecs(`VideoDecoder`)를 쓸 수 있습니다. 브라우저로 접속한 화면은 HTTPS나 localhost가 아니면 `VideoDecoder`, 비동기 클립보드, `crypto.randomUUID`가 없으므로, 쓰기 전에 있는지 확인하고 대신 보일 것을 준비합니다. 어떤 코덱을 풀 수 있는지는 PC마다 다르므로 `VideoDecoder.isConfigSupported`로 확인하고, 안 되면 대신 보일 것을 준비합니다.
- 파일 전체가 작아 통째로 받아도 되면 `content: bytes`가 더 간단합니다.
- 재생할 수 있는 형식은 앱에 든 Chromium이 여는 것입니다. MP4, WebM, Matroska의 H.264, VP8, VP9, AV1은 재생되고, HEVC는 그 PC의 그래픽 드라이버가 하드웨어 디코딩을 지원할 때만 재생됩니다. `video` 요소의 `error` 이벤트로 재생하지 못한 것을 알리고, `loadedmetadata` 뒤 `videoWidth`가 0이면 소리만 나는 경우라 그것도 알립니다.
- 앱에 들어 있는 video-viewer 플러그인이 이 방식을 쓰고, pano-viewer는 `range_reads`로 Insta360 파일의 렌즈 보정과 렌즈별 트랙을 직접 읽습니다.

## 쓰기와 실행 취소

- 쓰기는 이미 있는 파일에만 할 수 있고, 파일은 256 MiB까지 읽고 씁니다.
- 한 번의 `write`가 앱 전체 실행 취소의 한 단계입니다. 화면이 자기 실행 취소 기록을 따로 두지 말고, 실행 취소는 앱에 넘겨(`key` 메시지) 다시 오는 `content`로 화면을 갱신합니다. 입력마다 쓰지 말고 편집 단위(입력을 마칠 때, 끌기를 마칠 때)로 씁니다.
- 쓴 내용은 프로젝트를 저장할 때 디스크에 반영됩니다. 그 전에 오는 `content`는 저장하지 않은 내용입니다.
- 지금 내용과 같은 내용을 쓰면 이력에 남지 않습니다.
- `written`과 그 쓰기로 다시 오는 `content`의 순서는 정해져 있지 않습니다. 쓰기가 끝나기 전에 온 `content`로 입력 중인 칸을 덮어쓰지 않게 합니다.
- 프로젝트를 저장하게 하는 메시지는 없습니다. 저장 단추를 만들지 말고, Ctrl+S를 `key` 메시지로 넘깁니다. 입력 중인 칸이 있으면 먼저 `write`를 보내고 `written`을 받은 뒤 넘깁니다.

## 글과 테마

- 화면의 글은 플러그인의 `locales/<언어>.json`을 화면이 `fetch`로 읽어 씁니다. `init.language`의 언어가 없으면 기준 언어(`ko`)를 씁니다.
- 앱의 글꼴 파일은 화면에서 쓸 수 없습니다. `font-family: var(--font-family-ui, system-ui, sans-serif)`처럼 대체 글꼴을 함께 적습니다.
- 색은 아래 토큰을 씁니다. 두 테마의 값이 이미 들어 있으므로 색을 두 벌 만들 필요가 없습니다.

| 쓰는 곳 | 토큰 |
|---|---|
| 바탕, 떠 있는 면, 들어간 면, 올린 줄 | `--color-surface`, `--color-surface-raised`, `--color-surface-sunken`, `--color-surface-hover` |
| 글, 흐린 글, 끈 글 | `--color-text`, `--color-text-secondary`, `--color-text-disabled` |
| 경계, 진한 경계, 초점 | `--color-border`, `--color-border-strong`, `--color-focus-ring` |
| 강조, 강조 위의 글, 고른 줄 | `--color-accent`, `--color-accent-hover`, `--color-on-accent`, `--color-selection` |
| 상태 | `--color-success`, `--color-warning`, `--color-danger`, `--color-info`. 끝에 `-surface`를 붙이면 바탕색입니다(`info` 제외) |
| 반지름, 높이 | `--radius-control`, `--radius-panel`, `--control-height-sm`, `--control-height-md` |
| 간격 | `--space-tight`, `--space-compact`, `--space-control-gap`, `--space-panel-gutter`, `--space-section` |
| 글꼴 | `--font-family-ui`, `--font-family-mono`, `--font-size-caption`, `--font-size-label`, `--font-size-body`, `--font-size-title` |

- 스크롤 막대와 입력란의 기본 모양도 맞추려면 `document.documentElement.style.colorScheme = theme.name`으로 정합니다.
- `theme` 메시지를 받기 전과 받지 못한 토큰에 대비해 CSS 변수에 기본값을 적습니다.
- 해상도와 파일 크기처럼 짧은 정보 여럿을 한 줄에 보일 때는 가운뎃점(`·`) 같은 글자로 잇지 않고, 항목마다 요소를 두고 사이에 `--color-border` 색의 세로선을 긋습니다. 앱 화면과 같은 규칙입니다.
- 화면을 끌어 옮기는 보기라면 그림 요소에 `pointer-events: none`을 주고 `dragstart`를 막습니다. 그러지 않으면 끌기가 브라우저의 이미지 끌어 놓기로 바뀌어 화면이 옮겨지지 않습니다.
