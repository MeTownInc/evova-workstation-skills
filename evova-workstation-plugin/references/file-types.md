# 파일 형식 등록 예제

플러그인은 `plugin.yaml`의 `files`에 파일 이름 패턴마다 탐색기 아이콘과 파일을 여는 화면을 선언합니다. 선언만으로 등록하므로 Python 코드가 없는 플러그인도 쓸 수 있습니다.

```yaml
plugin:
  id: my-viewer
  version: 0.1.0
  license: MIT
permissions: [files, file_views]
files:
  - id: image
    patterns: ["*.png", "*.jpg", "*.jpeg"]
    icon: icons/image.svg
    view: viewer
    label: files.image
  - id: cache
    target: folder
    patterns: [__pycache__]
    icon: folder
file_views:
  - id: viewer
    label: views.viewer
    entry: viewer/index.html
    edits: false
```

```json
{
  "my-viewer": {
    "files": { "image": "이미지" },
    "views": { "viewer": "이미지 보기" }
  }
}
```

## 규칙

- `id`는 소문자로 시작하는 영문 소문자, 숫자, `_`, `-`이고 manifest 안에서 겹치지 않아야 합니다.
- `target`은 `file`(기본) 또는 `folder`입니다. 폴더 규칙은 아이콘만 정하고 `view`를 쓸 수 없습니다.
- `patterns`는 1~32개의 파일 이름 glob입니다. 이름 전체에 맞추고 대소문자를 가리지 않습니다. `*`는 아무 글자 여럿, `?`는 글자 하나이며, `/` 같은 폴더 구분자는 쓸 수 없습니다.
- 규칙마다 `icon`이나 `view` 중 하나 이상이 있어야 합니다. 규칙은 64개까지입니다.
- `alternative: true`인 규칙의 화면은 탐색기에서 누를 때 열리지 않고 우클릭 "다른 방법으로 열기"에만 보입니다. 다른 플러그인이 이미 여는 흔한 형식(`*.jpg`, `*.mp4`)에 보조 화면(예: "360으로 보기")을 낼 때 씁니다. `view`가 있어야 하고 `icon`은 쓸 수 없으며, 아래의 충돌에 들지 않습니다.
- `icon`은 앱 내장 아이콘 이름(`image`, `video`, `panorama`, `json`, `text`, `yaml`, `file`, `folder`, `code` 등)이나 플러그인 폴더 안의 `.svg` 경로입니다.
  - SVG는 64 KiB 이하여야 하고, 앱은 이미지로만 그리므로 SVG 안의 스크립트와 외부 참조는 동작하지 않습니다.
  - SVG의 색은 그대로 보입니다. 밝은 테마와 어두운 테마에서 모두 보이는 색을 씁니다. 테마 글자 색을 따르게 하려면 내장 아이콘 이름을 씁니다.
- `view`는 같은 manifest의 `file_views` id입니다. `label`은 플러그인 번역 키이고, 설정 창의 파일 형식 목록에 보입니다.
- `file_views`는 16개까지이고, `entry`는 플러그인 폴더 안의 `.html`입니다. `edits: true`는 파일을 고쳐 저장하는 편집기라는 뜻입니다.
- `content`는 화면이 파일 내용을 받는 방식입니다. `bytes`(기본)는 내용 전체를 메시지로 받고(256 MiB까지), `url`은 그 파일만 읽는 읽기 전용 주소를 받습니다. `url`은 `edits: true`와 함께 쓸 수 없습니다. 자세한 내용은 [파일 화면 예제](file-view.md)의 "큰 파일과 동영상"에 있습니다.
- `range_reads: true`는 `content: url` 화면이 그 주소를 `fetch` 범위 요청으로도 읽겠다는 선언입니다(기본 `false`). 동영상 컨테이너나 파일 끝의 메타데이터를 직접 풀 때 씁니다.
- 파일 화면의 실행 환경과 메시지는 [파일 화면 예제](file-view.md)에 있습니다. 탐색기에서 파일을 누르면 그 파일을 여는 화면으로 열고, 우클릭 "다른 방법으로 열기"에서 다른 화면을 고를 수 있습니다.

## 권한

- 규칙을 쓰려면 `files` 권한을 사용자가 승인해야 합니다.
- 여는 화면을 쓰려면 `file_views` 권한도 승인해야 합니다. 파일 화면은 플러그인의 HTML과 스크립트를 앱 안에서 돌리므로 설치 검토에서 실행 코드로 표시됩니다. `file_views`를 승인하지 않으면 규칙의 아이콘만 쓰입니다.

## 우선순위와 충돌

- 이름에 맞는 규칙이 여럿이면 더 구체적인 패턴(와일드카드가 아닌 글자가 많은 패턴)이 앞섭니다. `*.notes.json`은 다른 플러그인의 `*.json`보다 앞섭니다. 자기 형식만 가리키는 구체적인 패턴을 쓰면 충돌을 피할 수 있습니다.
- 같은 패턴이면 플러그인 규칙이 앱의 기본 규칙(이미지, 동영상, JSON, 텍스트, YAML 아이콘)보다 앞섭니다.
- `alternative: true` 규칙은 기본 화면을 정하지 않으므로 충돌이 아닙니다.
- 둘 이상의 플러그인이 같은 패턴에 아이콘이나 여는 화면을 정하면 사용자가 앱 설정의 "파일" 쪽에서 하나를 고릅니다. 고르기 전에는 플러그인 id 순으로 첫 플러그인의 것이 쓰입니다.
- 앱도 같은 목록에 기본 규칙을 둡니다. 씬(`*.usd`, `*.usda`, `*.usdc`, `*.usdz`, `*.scene.json`)과 그래프(`*.workflow.yaml`)는 앱 편집기로 열고, 이미지, 동영상, JSON, 텍스트, YAML은 아이콘만 정합니다. 앱에 들어 있는 image-viewer와 video-viewer 플러그인이 이미지와 동영상을 여는 화면을 정하고, pano-viewer가 Insta360 `.insp`, `.insv`를 열며 2:1 사진과 동영상에 "360으로 보기"를 `alternative`로 냅니다.
- 프로젝트 문서로 등록된 파일(씬, 그래프, 플러그인 편집기 문서)은 늘 문서 편집기로 열립니다. 플러그인 규칙이 맞으면 아이콘은 플러그인 것이 쓰이고, 플러그인 파일 화면은 우클릭 "다른 방법으로 열기"에만 보입니다. 플러그인 화면으로 씬이나 그래프 편집기를 대신할 수는 없습니다.
