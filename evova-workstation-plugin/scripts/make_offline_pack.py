# /// script
# requires-python = ">=3.11"
# dependencies = ["packaging>=24", "pyyaml>=6"]
# ///
"""플러그인을 인터넷이 없는 PC에 설치할 오프라인 묶음 폴더를 만듦.

플러그인 패키지, 모델, 선언한 실행 파일, Python 본체와 패키지(wheel)를 모아 해시로 이름 붙인 저장소에 둠.
묶음의 구조는 references/offline.md를 따름.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml
from packaging.markers import Marker
from packaging.requirements import Requirement
from packaging.tags import Tag, compatible_tags, cpython_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

PACK_FORMAT = 1
CHUNK_SIZE = 1024 * 1024
# 저장소가 스스로 쓰는 이름이며, 이름이 겹치는 파일에는 앞에 `file-`을 붙임.
RESERVED_NAMES = {"info.json", "download.part", "content", "rejected.json", "rejected.bin"}
# 저장소 폴더 이름에 쓰는 SHA-256 앞부분의 길이이며, 앱의 저장소와 같아야 함.
KEY_LENGTH = 16
DOWNLOAD_WORKERS = 4
# 배포하지 않는 폴더임.
SKIPPED_DIRS = {".git", ".svn", ".venv", "__pycache__", "node_modules", ".ruff_cache", ".pytest_cache"}
# 앱이 지원하는 glibc 범위이며, 높은 것부터 고름.
LINUX_GLIBC_MINORS = range(39, 4, -1)

PLATFORMS: dict[str, dict[str, str]] = {
    "windows-x86_64": {
        "sys_platform": "win32",
        "platform_system": "Windows",
        "platform_machine": "AMD64",
        "os_name": "nt",
    },
    "linux-x86_64": {
        "sys_platform": "linux",
        "platform_system": "Linux",
        "platform_machine": "x86_64",
        "os_name": "posix",
    },
}


class PackError(Exception):
    """묶음을 만들 수 없는 이유임."""


@dataclass(frozen=True)
class Item:
    """저장소에 넣을 파일 하나임."""

    name: str
    sha256: str
    kind: str
    url: str | None = None
    path: Path | None = None
    size: int | None = None
    # uv가 Python 본체를 찾는 미러 안의 경로임.
    mirror_path: str | None = None


@dataclass
class Pack:
    """만드는 중인 묶음임."""

    items: dict[str, Item] = field(default_factory=dict[str, Item])
    notices: list[str] = field(default_factory=list[str])

    def add(self, item: Item) -> None:
        self.items.setdefault(item.sha256, item)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def platform_tags(platform: str, python: tuple[int, int]) -> dict[Tag, int]:
    """이 플랫폼에서 설치할 수 있는 wheel 태그이며, 값이 작을수록 먼저 고름."""
    if platform == "windows-x86_64":
        names = ["win_amd64"]
    else:
        # PEP 600 이전의 이름은 같은 glibc 버전 바로 뒤에 둠.
        legacy = {17: "manylinux2014_x86_64", 12: "manylinux2010_x86_64", 5: "manylinux1_x86_64"}
        names: list[str] = []
        for minor in LINUX_GLIBC_MINORS:
            names.append(f"manylinux_2_{minor}_x86_64")
            if minor in legacy:
                names.append(legacy[minor])
        names.append("linux_x86_64")
    interpreter = f"cp{python[0]}{python[1]}"
    tags = [*cpython_tags(python, platforms=names), *compatible_tags(python, interpreter, names)]
    ranks: dict[Tag, int] = {}
    for rank, tag in enumerate(tags):
        ranks.setdefault(tag, rank)
    return ranks


def parse_requirement(line: str) -> Requirement:
    """내보낸 requirements의 한 줄이며, 플러그인 폴더의 wheel은 이름 없이 상대 경로로 나옴."""
    if not line.startswith("./"):
        return Requirement(line)
    path, _, marker = line.partition(" ; ")
    name = parse_wheel_filename(urllib.parse.unquote(path.rsplit("/", 1)[-1]))[0]
    return Requirement(f"{name} @ file:///{path}" + (f" ; {marker}" if marker else ""))


def locked_packages(uv: str, plugin: Path) -> list[Requirement]:
    """잠금 파일의 런타임 패키지이며, 플랫폼 조건(marker)이 붙어 있음."""
    result = subprocess.run(
        [
            *(uv, "export", "--frozen", "--no-dev", "--no-emit-project", "--no-hashes"),
            *("--no-header", "--no-annotate", "--no-config", "--project", str(plugin)),
        ],
        check=False,
        capture_output=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise PackError(f"uv.lock을 읽지 못함: {result.stderr.strip()}")
    lines = [line.strip() for line in result.stdout.splitlines()]
    return [parse_requirement(line) for line in lines if line and not line.startswith("#")]


def wheel_items(uv: str, plugin: Path, platform: str, python: tuple[int, int]) -> list[Item]:
    """이 플랫폼에서 설치할 wheel을 잠금 파일에서 고름."""
    environment = {
        **PLATFORMS[platform],
        "python_version": f"{python[0]}.{python[1]}",
        "python_full_version": f"{python[0]}.{python[1]}.0",
        "implementation_name": "cpython",
        "platform_python_implementation": "CPython",
        "extra": "",
    }
    lock = tomllib.loads((plugin / "uv.lock").read_text(encoding="utf-8"))
    packages: dict[tuple[str, str], dict[str, Any]] = {}
    for package in lock["package"]:
        # 플랫폼마다 출처가 다른 패키지는 이름과 버전이 같은 항목이 여럿이므로, 이 플랫폼의 것만 남김.
        markers = package.get("resolution-markers", [])
        if not markers or any(Marker(text).evaluate(environment) for text in markers):
            packages[canonicalize_name(package["name"]), package.get("version", "")] = package
    ranks = platform_tags(platform, python)
    items: list[Item] = []
    for requirement in locked_packages(uv, plugin):
        marker: Marker | None = requirement.marker
        if marker is not None and not marker.evaluate(environment):
            continue
        name = canonicalize_name(requirement.name)
        if requirement.url is None:
            version = str(requirement.specifier).removeprefix("==")
            package = packages.get((name, version))
        else:
            # 플러그인 폴더에 넣은 wheel은 버전 대신 경로로 나오므로 이름으로 찾음.
            package = next((value for key, value in packages.items() if key[0] == name), None)
            version = package.get("version", "") if package else ""
        if package is None or "git" in package["source"]:
            raise PackError(f"{requirement.name}: wheel로 잠근 패키지가 아님 (git이나 소스 폴더)")
        best: tuple[int, dict[str, Any], str] | None = None
        for wheel in package.get("wheels", []):
            source = wheel.get("url") or wheel.get("path") or wheel.get("filename")
            filename = urllib.parse.unquote(source.rsplit("/", 1)[-1])
            rank = min(
                (ranks[tag] for tag in parse_wheel_filename(filename)[3] if tag in ranks),
                default=None,
            )
            if rank is not None and (best is None or rank < best[0]):
                best = (rank, wheel, filename)
        if best is None:
            raise PackError(f"{requirement.name} {version}: {platform}용 wheel이 없음 (설치할 때 빌드하는 패키지)")
        _, wheel, filename = best
        local: str | None = None
        if "path" in wheel:
            # 플러그인 폴더의 wheel 폴더를 색인으로 쓰면(`format = "flat"`) 경로가 그 폴더 기준임.
            local = f"{package['source']['registry']}/{wheel['path']}"
        elif "url" not in wheel:
            local = package["source"].get("path")
        items.append(
            Item(
                name=filename,
                # 배포처가 해시를 주지 않은 wheel은 비워 두고, 넣을 때 파일에서 구함.
                sha256=wheel.get("hash", "").removeprefix("sha256:"),
                kind="wheel",
                url=wheel.get("url"),
                path=plugin / local if local else None,
                size=wheel.get("size"),
            )
        )
    return items


def python_item(uv: str, platform: str, python: str, scratch: Path) -> Item:
    """플러그인이 쓰는 Python 본체이며, 고정한 uv가 받는 것과 같은 파일임."""
    os_name = platform.split("-", 1)[0]
    result = subprocess.run(
        [
            *(uv, "python", "list", python, "--all-platforms", "--show-urls", "--no-config"),
            *("--managed-python", "--output-format", "json"),
        ],
        check=True,
        capture_output=True,
        encoding="utf-8",
        # 이 PC에 설치된 Python 대신 받는 주소가 나오게 빈 폴더를 보게 함.
        env={**os.environ, "UV_PYTHON_INSTALL_DIR": str(scratch / "no-python")},
    )
    for entry in json.loads(result.stdout):
        if (
            entry["implementation"] == "cpython"
            and entry["variant"] == "default"
            and entry["os"] == os_name
            and entry["arch"] == "x86_64"
            and entry["libc"] in ("gnu", "none")
            and entry["url"]
        ):
            url: str = entry["url"]
            tag, filename = (urllib.parse.unquote(part) for part in url.rsplit("/", 2)[-2:])
            path = scratch / filename
            download(url, path)
            return Item(
                name=filename,
                sha256=file_sha256(path),
                kind="python",
                path=path,
                url=url,
                mirror_path=f"{tag}/{filename}",
            )
    raise PackError(f"uv가 받을 수 있는 {platform}용 Python {python}이 없음")


def with_hash(item: Item, scratch: Path) -> Item:
    """잠금 파일에 해시가 없는 wheel을 받아 해시를 채움."""
    if item.sha256:
        return item
    path = item.path
    if path is None:
        path = scratch / item.name
        print(f"확인: {item.name}은(는) uv.lock에 해시가 없어 받은 파일을 그대로 믿음")
        download(item.url or "", path)
    return replace(item, path=path, sha256=file_sha256(path))


def model_items(manifest: dict[str, Any], chosen: list[str] | None) -> list[Item]:
    """manifest의 모델 파일이며, `chosen`이 있으면 그 모델만 고름."""
    models = (manifest.get("downloads") or {}).get("models") or []
    if chosen is not None:
        unknown = set(chosen) - {model["id"] for model in models}
        if unknown:
            raise PackError(f"manifest에 없는 모델: {', '.join(sorted(unknown))}")
        models = [model for model in models if model["id"] in chosen]
    return [
        Item(
            name=Path(file["name"]).name,
            sha256=file["sha256"],
            kind="file",
            url=file["url"],
            size=file["size"],
        )
        for model in models
        for file in model["files"]
    ]


def tool_items(manifest: dict[str, Any], platform: str) -> list[Item]:
    """manifest에 선언한 실행 파일이며, 이 플랫폼용이 없는 도구는 알리고 건너뜀."""
    items: list[Item] = []
    for tool in (manifest.get("downloads") or {}).get("tools") or []:
        file = tool["platforms"].get(platform)
        if file is None:
            print(f"확인: 도구 {tool['id']}에는 {platform}용 파일이 없음")
            continue
        name = urllib.parse.unquote(urllib.parse.urlsplit(file["url"]).path.rsplit("/", 1)[-1])
        items.append(Item(name=name, sha256=file["sha256"], kind="file", url=file["url"], size=file["size"]))
    return items


def used_tools(manifest: dict[str, Any], plugin: Path) -> set[str]:
    """manifest와 노드 YAML이 쓰는 도구 가운데 스스로 선언하지 않은, 앱이 제공하는 도구임."""
    used = set((manifest.get("runtime") or {}).get("tools") or [])
    for pattern in manifest.get("nodes") or ["nodes/*.yaml"]:
        for path in plugin.glob(pattern):
            node = yaml.safe_load(path.read_text(encoding="utf-8"))
            used.update(node.get("tools") or [], node.get("optional_tools") or {})
    declared = (manifest.get("downloads") or {}).get("tools") or []
    return used - {tool["id"] for tool in declared}


def download(url: str, target: Path) -> None:
    if not url.startswith("https://"):
        raise PackError(f"https 주소가 아님: {url}")
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "offline-pack"})
    with urllib.request.urlopen(request) as response, part.open("wb") as stream:
        shutil.copyfileobj(response, stream, CHUNK_SIZE)
    part.replace(target)


def store_item(store: Path, item: Item) -> int:
    """파일을 저장소에 넣고 해시를 확인함. 이미 있으면 다시 받지 않음."""
    folder = store / item.sha256[:KEY_LENGTH]
    reserved = item.name.lower() in RESERVED_NAMES or item.name.lower().startswith("content-")
    name = f"file-{item.name}" if reserved else item.name
    target = folder / name
    if not (target.is_file() and file_sha256(target) == item.sha256):
        folder.mkdir(parents=True, exist_ok=True)
        if item.path is not None:
            shutil.copyfile(item.path, target)
        elif item.url is not None:
            download(item.url, target)
        if file_sha256(target) != item.sha256:
            target.unlink()
            raise PackError(f"{item.name}: 받은 파일이 고정한 SHA-256과 다름")
    size = target.stat().st_size
    info: dict[str, Any] = {
        "kind": item.kind,
        "name": name,
        "sha256": item.sha256,
        "size": size,
    }
    if item.mirror_path is not None:
        info["mirror_path"] = item.mirror_path
    (folder / "info.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return size


def archive_plugin(plugin: Path, target: Path) -> None:
    """플러그인 폴더를 앱이 설치할 수 있는 ZIP으로 묶음."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(plugin.rglob("*")):
            relative = path.relative_to(plugin)
            if path.is_file() and not SKIPPED_DIRS.intersection(relative.parts):
                archive.write(path, relative.as_posix())


def collect(pack: Pack, args: argparse.Namespace, plugin: Path, scratch: Path) -> str:
    manifest = yaml.safe_load((plugin / "plugin.yaml").read_text(encoding="utf-8"))
    meta = manifest["plugin"]
    name = f"{meta['id']}-{meta['version']}"
    runtime = manifest.get("runtime") or {}
    pack.notices.append(f"{name}: {meta.get('license', '라이선스를 적지 않음')}")
    if runtime.get("kind") == "python":
        if runtime.get("jit"):
            raise PackError(f"{name}: 실행할 때 컴파일하는(jit) 플러그인은 묶을 수 없음")
        major, minor = str(runtime["python"]).split(".")[:2]
        wheels = wheel_items(args.uv, plugin, args.platform, (int(major), int(minor)))
        if not wheels:
            print(f"확인: {name}의 uv.lock에는 {args.platform}에서 설치할 패키지가 없음")
        for item in wheels:
            pack.add(with_hash(item, scratch))
        pack.add(python_item(args.uv, args.platform, str(runtime["python"]), scratch))
    for item in model_items(manifest, [] if args.no_model else args.model):
        pack.add(item)
    for item in tool_items(manifest, args.platform):
        pack.add(item)
    downloads = manifest.get("downloads") or {}
    for part in (downloads.get("environment") or {}).get("licenses") or []:
        pack.notices.append(f"  {part['component']}: {part['license']} {part['url']}")
    for model in downloads.get("models") or []:
        if not args.no_model and (args.model is None or model["id"] in args.model):
            pack.notices.append(
                f"  모델 {model['id']}: {model['license']} ({model['commercial_use']}) {model['license_url']}"
            )
    for tool in downloads.get("tools") or []:
        pack.notices.append(f"  도구 {tool['id']} {tool['version']}: {tool['license']} {tool['source']}")
    for tool in sorted(used_tools(manifest, plugin)):
        print(f"확인: {name}은(는) 앱의 도구 {tool}을(를) 씀. --file로 그 압축 파일을 넣어야 함")
    archive_plugin(plugin, args.output / "plugins" / f"{name}.zip")
    return name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plugin", type=Path, nargs="*", help="plugin.yaml이 있는 폴더")
    parser.add_argument("--platform", choices=sorted(PLATFORMS), required=True)
    parser.add_argument("--output", type=Path, required=True, help="묶음 폴더")
    parser.add_argument("--uv", default="uv", help="앱과 같은 버전의 uv")
    parser.add_argument("--model", action="append", help="넣을 모델 id (여러 번, 없으면 모두)")
    parser.add_argument("--no-model", action="store_true", help="모델을 넣지 않음")
    parser.add_argument("--file", type=Path, action="append", default=[], help="받아 둔 도구 압축 파일이나 모델")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    scratch = args.output / ".work"
    scratch.mkdir(parents=True, exist_ok=True)
    pack = Pack()
    try:
        plugins = [collect(pack, args, plugin.resolve(), scratch) for plugin in args.plugin]
        for path in args.file:
            pack.add(Item(name=path.name, sha256=file_sha256(path), kind="file", path=path))
        store = args.output / "store"
        with ThreadPoolExecutor(DOWNLOAD_WORKERS) as workers:
            sizes = list(workers.map(lambda item: store_item(store, item), pack.items.values()))
    except (PackError, OSError, subprocess.CalledProcessError) as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    index = {"format": PACK_FORMAT, "platform": args.platform, "plugins": plugins}
    (args.output / "pack.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (args.output / "LICENSES.txt").write_text("\n".join(pack.notices) + "\n", encoding="utf-8", newline="\n")
    shutil.rmtree(scratch)
    print(f"파일 {len(sizes)}개, {sum(sizes) / 1e9:.2f} GB: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
