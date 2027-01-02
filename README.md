# evova-workstation 스킬

3D Gaussian Splatting 학습과 뷰어 앱 evova-workstation의 플러그인을 만들 때 쓰는 AI 코딩 도구용 스킬입니다. Claude Code와 Codex에서 쓸 수 있습니다.

| 스킬 | 하는 일 |
|---|---|
| `evova-workstation-plugin` | 플러그인 패키지를 새로 만들거나 고치고 검토합니다. 그래프 노드, Python 노드, 3DGS 학습, Slang 렌더러, 변환기, 편집기, 번역, 오프라인 묶음을 다룹니다 |

## 설치

Node.js가 있으면 플러그인을 만들 폴더에서 실행합니다. 모든 프로젝트에서 쓰려면 끝에 `-g`를 붙입니다.

```bash
npx skills add MeTownInc/evova-workstation-skills
```

직접 넣으려면 이 저장소의 `evova-workstation-plugin` 폴더를 통째로 복사합니다.

| 도구 | 모든 프로젝트 | 한 프로젝트 |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `<프로젝트>/.claude/skills/` |
| Codex | `~/.agents/skills/` | `<프로젝트>/.agents/skills/` |

## 사용

만들 것을 설명하면 스킬이 쓰입니다.

> evova-workstation에서 PLY의 노이즈 점을 지우는 노드 플러그인을 만들어줘

직접 부르려면 Claude Code에서는 `/evova-workstation-plugin`, Codex에서는 `$evova-workstation-plugin`을 입력합니다.

만든 플러그인은 앱의 플러그인 창에서 개발용으로 폴더를 연결해 시험합니다. Python 플러그인은 개발 의존성으로 SDK를 받아 자동 완성과 타입 검사를 씁니다.

```bash
uv add --dev evova-workstation-plugin==0.1.0
```

## 라이선스

[MIT](LICENSE)
