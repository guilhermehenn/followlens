#!/usr/bin/env python3
"""Monta o pacote de quem usa o FollowLens: dist/followlens-X.Y.Z.zip.

O ZIP leva o próprio código de src/, sem nenhuma transformação. Com o mesmo Python, ele sai
idêntico toda vez. A cópia dist/followlens.zip existe para o link fixo de download do README.
"""

import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
FOLDER = "followlens"
WINDOWS = ("FollowLens.bat", "LEIA-ME.txt")
EXECUTABLE = ("FollowLens.command", "FollowLens.sh")
LAUNCHERS_AND_DOCS = (*WINDOWS, *EXECUTABLE, "LICENSE")
CODE = {".py", ".html", ".css", ".js", ".txt", ".woff2"}
BINARY = ".woff2"


def version() -> str:
    text = (ROOT / "src/followlens/__init__.py").read_text(encoding="utf-8")
    return re.search(r'^__version__ = "(.+)"$', text, re.M)[1]


def changelog(release: str) -> tuple[tuple[int, int, int], str]:
    """Data e notas da versão. A data também vai nos arquivos do ZIP, no lugar da hora da montagem."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    section = re.search(rf"^## \[{re.escape(release)}\] - (\d+)-(\d+)-(\d+)\n(.*?)(?=^## |^\[[^]]+\]: |\Z)",
                        text, re.M | re.S)
    if not section:
        raise SystemExit(f"Falta a seção \"## [{release}] - AAAA-MM-DD\" no CHANGELOG.md.")
    return tuple(map(int, section.groups()[:3])), section[4].strip()


def package_files() -> dict[str, bytes]:
    paths = [ROOT / name for name in LAUNCHERS_AND_DOCS]
    paths += sorted(path for path in (ROOT / "src").rglob("*")
                    if path.suffix in CODE and ".egg-info" not in str(path))
    files = {}
    for path in paths:
        name = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        if path.suffix != BINARY:
            data = data.replace(b"\r\n", b"\n")
            if name in WINDOWS:
                data = data.replace(b"\n", b"\r\n")
        files[name] = data
    return files


def build(release: str) -> Path:
    day, _ = changelog(release)
    DIST.mkdir(exist_ok=True)
    package = DIST / f"followlens-{release}.zip"
    with ZipFile(package, "w") as archive:
        for name, data in package_files().items():
            entry = ZipInfo(f"{FOLDER}/{name}", (*day, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name in EXECUTABLE else 0o100644) << 16
            archive.writestr(entry, data, ZIP_DEFLATED, 9)
    copy = shutil.copyfile(package, DIST / "followlens.zip")
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    (DIST / "SHA256SUMS.txt").write_bytes(f"{digest}  {package.name}\n{digest}  {copy.name}\n".encode("ascii"))
    return package


def release_notes(release: str) -> str:
    """Notas do CHANGELOG. Na página de Releases cada quebra de linha aparece, então os parágrafos são unidos."""
    lines: list[str] = []
    for line in changelog(release)[1].splitlines():
        starts_block = not line.strip() or re.match(r"\s*([-*+] |\d+\. |[#>|])", line)
        if starts_block or not lines or not lines[-1] or re.match(r"[#|]", lines[-1]):
            lines.append(line)
        else:
            lines[-1] += " " + line.strip()
    package = f"followlens-{release}.zip"
    return "\n".join(lines) + f"""

---

Confira o download: o SHA-256 de `{package}` deve ser igual ao do `SHA256SUMS.txt`.
Verify the download: the SHA-256 of `{package}` should match `SHA256SUMS.txt`.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--versao", action="store_true", help="só mostra a versão do código")
    action.add_argument("--notas", action="store_true", help="só mostra as notas da versão")
    args = parser.parse_args()
    release = version()
    if args.versao:
        print(release)
    elif args.notas:
        sys.stdout.reconfigure(encoding="utf-8")
        print(release_notes(release), end="")
    else:
        package = build(release)
        print(f"{package.relative_to(ROOT).as_posix()}  {package.stat().st_size:,} bytes".replace(",", "."))


if __name__ == "__main__":
    main()
