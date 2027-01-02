# 오프라인 묶음: 인터넷이 없는 PC에 플러그인 전달하기

플러그인 ZIP에는 모델과 Python 패키지가 들어 있지 않습니다. 인터넷이 없는 PC에 전달하려면 이 파일들을 함께 담은 묶음 폴더를 만듭니다. 받는 사람은 플러그인 창의 "받은 파일" 탭에서 "오프라인 묶음 가져오기…"로 그 폴더를 고릅니다.

## 만들기 전에 확인할 것

- 묶음은 운영체제마다 따로 만듭니다. Windows용 묶음은 Linux에서 가져올 수 없습니다(`plugin.offline_pack_platform`).
- `uv.lock`의 모든 패키지에 대상 운영체제용 wheel이 있어야 합니다. 설치할 때 소스에서 빌드하는 패키지, git 의존성, 소스 폴더 의존성은 담을 수 없습니다. 플러그인 폴더에 넣어 둔 `.whl`은 담을 수 있습니다. 운영체제마다 다른 `.whl`이면 대상에 맞는 것만 담습니다.
- `runtime.jit: true`인 플러그인(실행할 때 CUDA 확장을 컴파일함)은 담을 수 없습니다. 확장을 미리 빌드한 wheel로 바꿔야 합니다.
- 노드가 실행 중에 스스로 받는 파일은 묶음에 들어가지 않습니다. 필요한 파일은 모두 manifest의 `downloads.models`와 `downloads.tools`에 선언합니다. 선언한 도구는 묶음에 함께 들어갑니다.
- 파일을 건네는 것은 재배포입니다. 모델, 도구, 패키지의 라이선스가 재배포를 허락하는지 직접 확인합니다. PyTorch의 CUDA 패키지에는 NVIDIA의 재배포 조건이 붙습니다. 스크립트가 만드는 `LICENSES.txt`는 manifest에 적힌 것만 모으므로, 공개 배포에는 충분하지 않습니다.

## 만들기

인터넷이 되는 PC에서 [make_offline_pack.py](../scripts/make_offline_pack.py)를 실행합니다. 대상 PC와 운영체제가 달라도 됩니다. Python 본체는 스크립트를 돌리는 uv가 아는 최신 판을 받으므로, 앱에 든 것과 같은 uv(지금은 0.13.10)를 `--uv`로 줍니다. 버전이 다르면 대상 PC에서 Python 본체를 찾지 못할 수 있습니다.

```console
uv run --script scripts/make_offline_pack.py ./sample-cloud --platform windows-x86_64 --output ./sample-cloud-offline --model small
```

| 인자 | 내용 |
|---|---|
| 플러그인 폴더 | `plugin.yaml`이 있는 폴더. 여러 개를 적으면 한 묶음에 담고, 겹치는 파일은 하나만 둡니다 |
| `--platform` | `windows-x86_64`나 `linux-x86_64` |
| `--output` | 묶음 폴더. 이미 받은 파일은 다시 받지 않습니다 |
| `--model` | 넣을 모델 ID. 여러 번 적을 수 있고, 적지 않으면 모두 넣습니다 |
| `--no-model` | 모델을 넣지 않습니다 |
| `--file` | 직접 받아 둔 파일. 앱이 제공하는 도구(`colmap`, `ffmpeg` 등)의 압축 파일을 넣을 때 씁니다. 앱이 고정한 파일과 해시가 같아야 도구로 설치됩니다 |
| `--uv` | 쓸 uv 실행 파일 |

패키지 수와 크기는 플러그인마다 다릅니다. PyTorch를 쓰는 플러그인은 Windows에서 20~45개에 약 2 GB, Linux에서 40~60개에 2~3 GB이고(Linux는 CUDA 라이브러리가 따로 나뉘어 있음), 모델은 따로 더해집니다.

## 배치

스크립트 없이 만들 때는 이 구조를 따릅니다. 여러 묶음을 합칠 때는 `store/`와 `plugins/`의 내용을 한 폴더로 모읍니다.

```text
sample-cloud-offline/
  pack.json
  LICENSES.txt                       받는 사람이 읽을 라이선스 목록 (앱은 읽지 않음)
  plugins/
    sample-cloud-0.1.0.zip           앱에서 "ZIP/TAR에서 설치…"로도 설치되는 패키지
  store/
    0a4067b11ce1e23d/                파일 SHA-256의 앞 16자 (소문자)
      info.json
      model.safetensors
    5f2c…/
      info.json
      numpy-2.4.6-cp311-cp311-win_amd64.whl
```

`pack.json`에는 `format`(지금은 1)과 `platform`이 필요합니다. `plugins`는 사람이 읽는 목록입니다.

```json
{"format": 1, "platform": "windows-x86_64", "plugins": ["sample-cloud-0.1.0"]}
```

`info.json`은 파일 하나를 설명합니다.

```json
{"kind": "file", "name": "model.safetensors", "sha256": "0a4067b11ce1e23d5229203f11c718a823060d15a4b23fa2372a7d4b77cbbc60", "size": 184305280}
```

| 필드 | 내용 |
|---|---|
| `kind` | `file`(모델과 도구), `wheel`(Python 패키지), `python`(Python 본체) |
| `name` | 같은 폴더에 있는 파일 이름. wheel은 원래 이름을 그대로 씁니다(uv가 이름으로 고름). `info.json`, `content`, `download.part`, `rejected.json`, `rejected.bin`과 겹치거나 `content-`로 시작하면 앞에 `file-`을 붙입니다 |
| `sha256`, `size` | 파일 전체의 해시(소문자 64자)와 바이트 수 |
| `mirror_path` | `kind: python`에만 적습니다. uv가 Python을 받는 주소의 마지막 두 마디입니다(예: `20261124/cpython-3.11.18+20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz`) |

앱은 복사하면서 해시를 다시 계산하고, 하나라도 맞지 않으면 멈춥니다(`plugin.offline_pack_invalid`). 그 전에 복사한 파일은 남으므로, 묶음을 고쳐 다시 가져오면 이어집니다.

## 받는 쪽에서 일어나는 일

1. 앱이 파일을 받은 파일 저장소로 복사합니다. 이미 있는 파일은 건너뜁니다. 지금 앱이 쓰는 도구의 압축 파일이 있으면 풀어서 설치합니다.
2. 묶음의 플러그인마다 평소처럼 설치 확인 창이 뜹니다. 같은 내용의 플러그인을 이미 설치했으면 건너뜁니다.
3. 권한을 허용하고 노드에서 "환경 받기"나 "모델 받기"를 누릅니다. 라이선스 동의를 받은 뒤 인터넷 대신 저장소의 파일을 씁니다. 모델만 받는다면 단추에 "모델 쓰기 (이미 받은 파일)"로 보입니다.

환경은 저장소에 `uv.lock`의 wheel이 있으면 인터넷 없이 만듭니다. 빠진 패키지가 있으면 인터넷에서 받으려 하므로, 오프라인 PC에서는 환경 만들기가 실패하고 로그에 빠진 이름이 남습니다.

## 전달 전 확인

- 네트워크를 끈 깨끗한 PC나 가상 머신에서 가져오기, 권한 허용, 환경 만들기, 모델 받기, 노드 실행을 차례로 해 봅니다.
- 노드가 실행 중에 네트워크를 쓰지 않는지 확인합니다. 라이브러리가 토크나이저나 설정 파일을 몰래 받는 경우가 많습니다. Hugging Face 라이브러리는 `HF_HUB_OFFLINE=1`을 켜고 시험하면 바로 드러납니다.
- 플러그인의 `uv.lock`이나 모델을 바꿨으면 묶음도 다시 만듭니다.
