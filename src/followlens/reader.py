"""Leitura das listas de conexões do Instagram, direto do ZIP ou de uma pasta extraída.

Só os arquivos das listas são abertos. Nada é extraído para o disco.
"""

import errno
import json
import os
import re
import stat
import zipfile
import zlib
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO, NamedTuple

from .model import KINDS, PENDING, Accounts, Profile, ReportError, Results, br
from .profiles import profile_rows

MIB = 1024 * 1024
MAX_FILE = 64 * MIB
MAX_TOTAL = 128 * MIB
MAX_RECORDS = 200_000
MAX_FILES = 250_000
MAX_PARTS = 2_000
MAX_DEPTH = 8

OFFICIAL_FOLDER = "followers_and_following"
FILE_RX = re.compile(r"(" + "|".join(map(re.escape, KINDS)) + r")(?:_([0-9]+))?\.(json|html?)", re.I | re.ASCII)

_JUNCTION = 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT

NEW_EXPORT = ("Peça uma nova exportação com “Seguidores e seguindo”, “Desde o início” e “JSON”. "
              "O passo a passo está na opção 3 do menu.")
WRONG_FILE = ("Confira se é o ZIP do Instagram: o nome começa com “instagram-”. Se for ele mesmo, peça uma nova "
              "exportação com “Seguidores e seguindo”, como mostra a opção 3 do menu.")
ORIGINAL_ZIP = "Use o ZIP original, do jeito que o Instagram enviou."
EXTRACTED_FOLDER = f"Extraia o ZIP e escolha a pasta {OFFICIAL_FOLDER}."
ONE_YEAR = 366 * 86_400


class Part(NamedTuple):
    kind: str
    number: int
    source: Path | zipfile.ZipInfo


class Selection(NamedTuple):
    """Listas de uma única pasta. ignored conta as listas achadas em outras pastas."""

    parts: dict[str, list[Part]]
    folder: str
    ignored: int


def is_link(info: os.stat_result) -> bool:
    """Link simbólico ou, no Windows, junção de pasta.

    Só a marca da junção vale: os arquivos do OneDrive também são "pontos de nova análise", sem serem links.
    """
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == _JUNCTION


def disk_entries(root: Path, depth: int = MAX_DEPTH) -> Iterator[tuple[str, Path]]:
    """Listas dentro de uma pasta, sem seguir links nem entrar em pastas ocultas."""
    root = root.resolve()
    pending = [(root, 0)]
    visited = 0
    while pending:
        folder, level = pending.pop()
        try:
            listing = os.scandir(folder)
        except PermissionError:
            if folder == root:
                raise
            continue
        with listing:
            for item in listing:
                visited += 1
                if visited > MAX_FILES:
                    raise ReportError("A pasta tem arquivos demais.", f"Escolha só a pasta {OFFICIAL_FOLDER}.")
                if item.name.startswith(".") or item.name.casefold() == "__macosx" or item.is_symlink():
                    continue
                if item.is_dir(follow_symlinks=False):
                    if level < depth and not is_link(item.stat(follow_symlinks=False)):
                        pending.append((Path(item.path), level + 1))
                elif FILE_RX.fullmatch(item.name):
                    info = item.stat(follow_symlinks=False)
                    path = Path(item.path)
                    if stat.S_ISREG(info.st_mode) and not is_link(info) and path.resolve().is_relative_to(root):
                        yield path.relative_to(root).as_posix(), path


def zip_entries(archive: zipfile.ZipFile) -> Iterator[tuple[str, zipfile.ZipInfo]]:
    if len(archive.infolist()) > MAX_FILES:
        raise ReportError("O ZIP tem arquivos demais.", EXTRACTED_FOLDER)
    for info in archive.infolist():
        name = info.filename
        if info.is_dir() or not FILE_RX.fullmatch(name.rsplit("/", 1)[-1]):
            continue
        folders = PurePosixPath(name).parts
        if any(folder.casefold() == "__macosx" for folder in folders):
            continue
        if (name.startswith("/") or "\\" in name or ":" in name or ".." in folders
                or info.orig_filename != name or stat.S_ISLNK(info.external_attr >> 16)):
            raise ReportError("O ZIP tem uma lista com caminho inválido.", ORIGINAL_ZIP)
        if not any(folder.startswith(".") for folder in folders):
            yield name, info


def select_parts(entries: Iterable[tuple[str, Path | zipfile.ZipInfo]]) -> Selection:
    """Fica com uma pasta só, para nunca misturar duas contas ou duas exportações."""
    folders: dict[PurePosixPath, list[Part]] = {}
    found_html = False
    count = 0
    for name, source in entries:
        path = PurePosixPath(name)
        kind, number, extension = FILE_RX.fullmatch(path.name).groups()
        if extension.lower() != "json":
            found_html = True
            continue
        count += 1
        if count > MAX_PARTS or len(number or "") > 6:
            raise ReportError("As listas têm partes em excesso ou com numeração inválida.", ORIGINAL_ZIP)
        folders.setdefault(path.parent, []).append(Part(kind.lower(), int(number or 1), source))
    if not folders:
        if found_html:
            raise ReportError("Esta exportação veio em HTML, e o FollowLens lê só JSON.", NEW_EXPORT)
        raise ReportError("Nenhuma lista de seguidores foi encontrada.", WRONG_FILE)

    candidates = list(folders)
    if len(candidates) > 1:
        candidates = [folder for folder in folders if folder.name.casefold() == OFFICIAL_FOLDER]
        if len(candidates) != 1:
            raise ReportError("Há listas em mais de uma pasta, talvez de contas diferentes.",
                              f"Escolha só a pasta {OFFICIAL_FOLDER} da conta que você quer ver.")
    chosen = candidates[0]

    parts: dict[str, list[Part]] = {kind: [] for kind in KINDS}
    for part in sorted(folders[chosen], key=lambda part: part.number):
        parts[part.kind].append(part)
    for kind, items in parts.items():
        if len({part.number for part in items}) < len(items):
            raise ReportError(f"Há partes repetidas na lista {KINDS[kind]}.", ORIGINAL_ZIP)
    return Selection(parts, chosen.as_posix(), count - len(folders[chosen]))


@contextmanager
def open_list(part: Part, archive: zipfile.ZipFile | None) -> Iterator[BinaryIO]:
    source = part.source
    too_big = ReportError(f"Uma parte da lista {KINDS[part.kind]} passa de {MAX_FILE // MIB} MiB.", ORIGINAL_ZIP)
    if isinstance(source, zipfile.ZipInfo):
        if source.flag_bits & 1:
            raise ReportError("O ZIP está protegido por senha.", EXTRACTED_FOLDER)
        if source.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise ReportError("O ZIP usa uma compactação incomum.", EXTRACTED_FOLDER)
        if source.file_size > MAX_FILE:
            raise too_big
        with archive.open(source) as stream:
            yield stream
        return
    flags = os.O_RDONLY
    for name in ("O_BINARY", "O_NOFOLLOW", "O_NONBLOCK"):
        flags |= getattr(os, name, 0)
    with os.fdopen(os.open(source, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if info.st_size > MAX_FILE:
            raise too_big
        if not stat.S_ISREG(info.st_mode) or is_link(info):
            raise ReportError("A pasta tem uma lista que não é um arquivo comum.", ORIGINAL_ZIP)
        yield stream


_JSON_SPACE = re.compile(r"[ \n\t\r]*")
_ARRAY_COMMA = re.compile(r"[ \n\t\r]*,[ \n\t\r]*")
_ARRAY_START = re.compile(r'(?:\{[ \n\t\r]*"([a-z_]+)"[ \n\t\r]*:[ \n\t\r]*)?\[')


def _reject_constant(_: str) -> None:
    raise ValueError("NaN e Infinity não existem no JSON")


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Uma chave repetida esconderia dados: o Python ficaria só com a última."""
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Chave JSON repetida")
    return values


_DECODER = json.JSONDecoder(parse_constant=_reject_constant, object_pairs_hook=_unique_fields)


def document_rows(text: str, kind: str) -> Iterator[object]:
    """Decodifica um registro por vez, sem montar na memória a lista inteira."""
    wrappers = ("relationships_" + kind, kind)
    if kind == PENDING:
        wrappers += ("relationships_follow_requests_sent", "relationships_follow_requests_pending")

    start = _JSON_SPACE.match(text).end()
    match = _ARRAY_START.match(text, start)
    if match and (not match[1] or match[1] in wrappers):
        pos = _JSON_SPACE.match(text, match.end()).end()
        if not text.startswith("]", pos):
            while True:
                row, pos = _DECODER.raw_decode(text, pos)
                yield row
                comma = _ARRAY_COMMA.match(text, pos)
                if not comma:
                    pos = _JSON_SPACE.match(text, pos).end()
                    break
                pos = comma.end()
        if not text.startswith("]", pos):
            raise ValueError("Lista sem fechamento")
        end = _JSON_SPACE.match(text, pos + 1).end()
        if match[1]:
            if text.startswith(",", end):
                extra = _DECODER.decode("{" + text[end + 1:])
                if not extra or any(key in extra for key in wrappers):
                    raise ValueError("Listas repetidas")
                return
            if not text.startswith("}", end):
                raise ValueError("Objeto sem fechamento")
            end = _JSON_SPACE.match(text, end + 1).end()
        if end != len(text):
            raise ValueError("Conteúdo depois da lista")
        return

    # Formatos menos comuns: um perfil solto ou metadados antes da lista.
    document = _DECODER.decode(text)
    if isinstance(document, dict):
        keys = [key for key in wrappers if key in document]
        if len(keys) > 1:
            raise ValueError("Listas repetidas")
        if keys:
            document = document[keys[0]]
    if isinstance(document, list):
        yield from document
    elif isinstance(document, dict) and not document.keys().isdisjoint(
            ("label_values", "string_list_data", "username")):
        yield document
    else:
        raise ReportError(f"A lista {KINDS[kind]} está em um formato que o FollowLens não conhece.", NEW_EXPORT)


@dataclass(slots=True)
class ReadBudget:
    """Limites somados de todas as listas: um ZIP malicioso não esgota a memória."""

    remaining: int = MAX_TOTAL
    records: int = 0

    def consume_record(self) -> None:
        self.records += 1
        if self.records > MAX_RECORDS:
            raise ReportError(f"A exportação passa do limite de {br(MAX_RECORDS)} registros.")


def load_part(part: Part, archive: zipfile.ZipFile | None, budget: ReadBudget) -> Iterator[object]:
    allowed = min(MAX_FILE, budget.remaining)
    with open_list(part, archive) as stream:
        raw = stream.read(allowed + 1)
    if len(raw) > allowed:
        raise ReportError(f"As listas passam do limite de {MAX_FILE // MIB} MiB por arquivo "
                          f"ou de {MAX_TOTAL // MIB} MiB no total.")
    budget.remaining -= len(raw)
    try:
        text = raw.decode("utf-8-sig")
        del raw
        # Poucos MiB de "[{}],[{}]…" viram alguns GiB de objetos. Um perfil de verdade usa até uns 10.
        if text.count("{") + text.count("[") > 10 * MAX_RECORDS:
            raise ReportError(f"A lista {KINDS[part.kind]} passa do limite de {br(MAX_RECORDS)} registros.")
        yield from document_rows(text, part.kind)
    except (ValueError, RecursionError):
        raise ReportError(f"JSON inválido na lista {KINDS[part.kind]}, parte {part.number}.",
                          "Confira se o download terminou e baixe o ZIP de novo.") from None


def read_kind(items: list[Part], archive: zipfile.ZipFile | None, budget: ReadBudget) -> tuple[Accounts, int, int]:
    people: Accounts = {}
    skipped = duplicates = 0
    for part in items:
        for row in load_part(part, archive, budget):
            for entry in profile_rows(row):
                budget.consume_record()
                if entry is None:
                    skipped += 1
                    continue
                user, profile = entry
                previous = people.get(user)
                if previous is not None:
                    duplicates += 1
                    profile = Profile(max(profile.stamp, previous.stamp), previous.name or profile.name)
                people[user] = profile
    return people, skipped, duplicates


def looks_like_last_year(lists: dict[str, Accounts | None]) -> bool:
    """O Instagram exporta só o último ano se o período não for trocado, e a comparação sai errada."""
    stamps = [profile.stamp for kind in ("followers", "following")
              for profile in (lists[kind] or {}).values() if profile.stamp]
    return len(stamps) >= 10 and max(stamps) - min(stamps) <= ONE_YEAR


def read_lists(selection: Selection, archive: zipfile.ZipFile | None) -> Results:
    parts, folder, ignored = selection
    result = Results(dict.fromkeys(KINDS))
    missing = result.unavailable
    absent = []
    budget = ReadBudget()
    for kind, label in KINDS.items():
        items = parts[kind]
        if not items:
            missing[kind] = f"A exportação não trouxe a lista {label}. Ela pode estar vazia no Instagram."
            absent.append(label)
            continue
        if [part.number for part in items] != list(range(1, len(items) + 1)):
            missing[kind] = f"A lista {label} está incompleta: falta uma das partes numeradas."
            continue

        people, skipped, duplicates = read_kind(items, archive, budget)
        if skipped and not people:
            missing[kind] = f"A lista {label} não tem nenhum @ válido."
            continue
        if skipped:
            result.partial.add(kind)
            detail = "1 registro sem @ válido" if skipped == 1 else f"{br(skipped)} registros sem @ válido"
            result.warnings.append(
                f"* Resultado parcial: a lista {label} tem {detail}. Números com asterisco contam só os perfis lidos.")
        if duplicates:
            detail = "1 registro repetido" if duplicates == 1 else f"{br(duplicates)} registros repetidos"
            result.warnings.append(f"A lista {label} tinha {detail}. Cada @ foi contado uma vez.")
        result.lists[kind] = people

    no_comparison = "followers" in missing or "following" in missing
    if no_comparison and "close_friends" in missing and PENDING in missing:
        raise ReportError("A exportação não tem dados suficientes para nenhuma das listas.", NEW_EXPORT)
    if absent:
        result.warnings.append("A exportação não trouxe " + " nem ".join(absent) + ".")
    result.warnings.extend(text for kind, text in missing.items() if parts[kind])
    if no_comparison:
        result.warnings.append("Para comparar, exporte “Seguidores e seguindo” com o período “Desde o início”.")
    elif looks_like_last_year(result.lists):
        result.warnings.append(
            "Todas as datas cabem em um ano. Se a sua conta é mais antiga, a exportação veio só com o último ano "
            "e a comparação está errada: exporte de novo com o período “Desde o início”.")
    if ignored:
        files = "1 lista de outra pasta ficou" if ignored == 1 else f"{br(ignored)} listas de outras pastas ficaram"
        result.warnings.append(f"A análise usou só a pasta {folder}. {files} de fora.")
    return result


def analyze(source: Path, depth: int = MAX_DEPTH) -> Results:
    if source.is_dir():
        return read_lists(select_parts(disk_entries(source, depth)), None)
    if not source.is_file():
        raise ReportError("Este caminho não é um ZIP nem uma pasta." if source.exists() else
                          "Não há nada neste caminho.", "Confira o caminho e tente de novo.")
    extension = source.suffix.lower()
    if extension in {".html", ".htm", ".json"}:
        if not FILE_RX.fullmatch(source.name):
            raise ReportError("Este arquivo não é a exportação do Instagram.", "Escolha o ZIP que o Instagram enviou.")
        if extension != ".json":
            raise ReportError("Esta exportação veio em HTML, e o FollowLens lê só JSON.", NEW_EXPORT)
        raise ReportError("Este arquivo é só uma das listas, fora da pasta da exportação.",
                          "Escolha o ZIP do Instagram ou a pasta com todas as listas.")
    try:
        with zipfile.ZipFile(source) as archive:
            return read_lists(select_parts(zip_entries(archive)), archive)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, NotImplementedError, zlib.error,
            UnicodeError, RuntimeError, ValueError, OSError) as exc:
        if isinstance(exc, OSError) and exc.errno != errno.EINVAL:  # EINVAL: o ZIP aponta para fora dele mesmo.
            raise
        raise ReportError("Não foi possível ler o ZIP.",
                          "Confira se o download terminou e baixe o arquivo de novo.") from None
