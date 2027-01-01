"""Grava o relatório: um único arquivo HTML, com estilos, fontes e código dentro dele."""

import base64
import errno
import hashlib
import html
import json
import os
import re
from collections.abc import Iterator
from contextlib import suppress
from datetime import date, datetime, tzinfo
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple, TextIO

from . import __version__
from .guide import EXPORT_URL, STEPS
from .model import Category, ReportError, Results, categories, date_br
from .profiles import handle

WEB = Path(__file__).with_name("web")
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
EXPORT_NAME_RX = re.compile(
    r"instagram[-_]([a-zA-Z0-9_.]{1,30})[-_]([0-9]{4}[-_][0-9]{2}[-_][0-9]{2})(?=$|[. _-])", re.I | re.ASCII)
# Cada lote vira texto de uma vez. Grande demais, ocupa memória; pequeno demais, repete marcação.
BATCH = 1024


class SavedReport(NamedTuple):
    path: Path
    groups: list[Category]
    mutual: int | None
    account: str
    day: date
    date_label: str
    relocated: bool


class ReportRow(NamedTuple):
    """Uma linha de <template class="profiles">, lida por report.js nesta mesma ordem."""

    user: str
    name: str
    stamp: int
    iso: str
    label: str


def asset(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


def font(weight: int) -> str:
    return base64.b64encode((WEB / f"inter-{weight}.woff2").read_bytes()).decode("ascii")


def csp_hash(code: str) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(code.encode("utf-8")).digest()).decode("ascii")


def date_short(day: date) -> str:
    return f"{day.day} {MONTHS[day.month - 1]} {day.year:04d}"


@lru_cache(maxsize=512)
def _day_texts(day: date) -> tuple[str, str]:
    return day.isoformat(), date_short(day)


def report_row(user: str, group: Category, tz: tzinfo | None) -> ReportRow:
    profile = group.source[user]
    name = profile.name if group.key in ("amigos", "pendentes") else ""
    if group.key == "amigos" or not profile.stamp:
        return ReportRow(user, name, 0, "", "")
    try:
        moment = datetime.fromtimestamp(profile.stamp, tz)
        iso, label = _day_texts(moment.date())
        if group.key == "pendentes":
            iso = (moment if tz else moment.astimezone()).isoformat(timespec="seconds")
    except (ValueError, OSError, OverflowError):
        return ReportRow(user, name, 0, "", "")  # Cada sistema aceita uma faixa de datas.
    return ReportRow(user, name, profile.stamp, iso, label)


def static_row(row: ReportRow, demo: bool) -> str:
    """Linha para quando não há JavaScript, como na prévia de arquivos do celular."""
    name = f" <bdi>{html.escape(row.name)}</bdi>" if row.name else ""
    hour = " · " + row.iso[11:16] if len(row.iso) > 10 else ""
    when = f' <time datetime="{row.iso}">{row.label}{hour}</time>' if row.iso else ""
    user = f"@{row.user}" if demo else (
        f'<a href="https://www.instagram.com/{row.user}/" target="_blank" rel="noopener noreferrer">@{row.user}</a>')
    return f'<li data-u="{row.user}">{user}{name}{when}</li>\n'


def tab_html(group: Category) -> str:
    return (f'<a class="tab" id="show-{group.key}" href="#{group.key}" aria-controls="{group.key}">'
            f'<span class="tab-name">{group.title}</span><span class="tab-count">{group.count}</span></a>\n')


def section_html(group: Category, tz: tzinfo | None, demo: bool) -> Iterator[str]:
    zone = ""
    if group.key == "pendentes" and group.people:
        zone = f" · {html.escape('horário deste computador' if tz is None else str(tz).replace('-', '−'))}"
    state = "" if group.people else ' data-unavailable="true"' if group.people is None else ' data-empty="true"'
    yield (f'<section class="listing" id="{group.key}" aria-labelledby="show-{group.key}"{state}>\n'
           f'<h2><span class="print-name">{group.title} ({group.count}) · </span>{group.description}{zone}</h2>\n')
    if not group.people:
        yield f'<p class="nobody">{html.escape(group.empty_text)}</p>\n</section>\n'
        return
    yield ('<div class="table">\n'
           f'<div class="columns" aria-hidden="true"><span>Perfil</span><span>{group.column}</span></div>\n'
           f'<ol class="page" role="list" aria-label="{group.title}"></ol>\n')
    for start in range(0, len(group.people), BATCH):
        rows = [report_row(user, group, tz) for user in group.people[start:start + BATCH]]
        data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        yield f'<template class="profiles">{html.escape(data, quote=False)}</template>\n'
        yield f'<noscript><ol role="list" start="{start + 1}">\n'
        yield "".join(static_row(row, demo) for row in rows)
        yield "</ol></noscript>\n"
    yield "</div>\n</section>\n"


def guide_html() -> str:
    steps = "".join(f"<li><h3>{step.title}</h3><p>{step.text}</p></li>\n" for step in STEPS)
    return (f'<p class="guide-link"><a href="{EXPORT_URL}" target="_blank" rel="noopener noreferrer">'
            f'{EXPORT_URL.removeprefix("https://")}</a></p>\n<ol role="list">\n{steps}</ol>')


def write_html(out: TextIO, results: Results, saved: SavedReport, tz: tzinfo | None, demo: bool) -> None:
    followers, following, mutual = results.totals(saved.mutual)
    account = "@" + saved.account if saved.account else ""
    css = asset("report.css").replace("{{FONT_400}}", font(400)).replace("{{FONT_600}}", font(600))
    js = asset("report.js")
    warnings = results.warnings
    if demo:
        warnings = ["Este é um exemplo. Os perfis são fictícios e não abrem no Instagram."]
    fields = {
        "VERSION": __version__,
        "TITLE": " · ".join(filter(None, ("FollowLens", account, date_br(saved.day)))),
        "HEADING": account or "Suas conexões",
        "DATE_LABEL": saved.date_label, "DATE_ISO": saved.day.isoformat(), "DATE": date_short(saved.day),
        "FOLLOWERS": followers, "FOLLOWING": following, "MUTUAL": mutual,
        "WARNINGS": "".join(f"<p>{html.escape(text)}</p>" for text in warnings),
        "TABS": "".join(map(tab_html, saved.groups)),
        "GUIDE": guide_html(),
        "LINKS": "off" if demo else "on",
        "CSS": css, "CSS_HASH": csp_hash(css), "JS": js, "JS_HASH": csp_hash(js),
        "FONT_LICENSE": asset("OFL.txt").replace("--", "—"),
    }
    # Em uma passada só, um nome como "{{JS}}" não vira marcação. As listas vão aos poucos para o disco.
    for index, piece in enumerate(re.split(r"\{\{([A-Z_0-9]+)\}\}", asset("report.html"))):
        if index % 2 == 0:
            out.write(piece)
        elif piece == "SECTIONS":
            for group in saved.groups:
                out.writelines(section_html(group, tz, demo))
        else:
            out.write(fields[piece])


def export_info(source: Path) -> tuple[str, date | None]:
    """Conta e data que o Instagram põe no nome do ZIP, como instagram-perfil-2026-05-16-AbC.zip."""
    if source.is_dir():
        for part in ("followers_and_following", "connections"):
            if source.name.lower() == part:
                source = source.parent
    match = EXPORT_NAME_RX.match(source.name)
    if not match:
        return "", None
    try:
        day = date.fromisoformat(match[2].replace("_", "-"))
    except ValueError:
        day = None
    return handle(match[1]), day


def create_file(path: Path, numbered: bool) -> tuple[Path, TextIO]:
    """Cria um arquivo que só o dono lê, sem nunca substituir outro."""
    for copy in range(1, 10_001):
        target = path if copy == 1 else path.with_name(f"{path.stem}-{copy}.html")
        try:
            return target, open(target, "x", encoding="utf-8", newline="\n",
                                opener=lambda name, flags: os.open(name, flags, 0o600))
        except FileExistsError:
            if not numbered:
                raise ReportError("Já existe um arquivo com esse nome.",
                                  "Escolha outro nome ou tire o -o para o FollowLens numerar as cópias.") from None
    raise ReportError("Há cópias demais deste relatório na pasta.", "Apague as antigas ou escolha outro nome com -o.")


def open_target(folder: Path, filename: str, alternatives: tuple[Path, ...]) -> tuple[Path, TextIO, bool]:
    """Se a pasta não aceita gravação, tenta as alternativas."""
    try:
        return *create_file(folder / filename, numbered=True), False
    except OSError as exc:
        if not isinstance(exc, PermissionError) and exc.errno != errno.EROFS:
            raise
        for other in alternatives:
            try:
                return *create_file(other / filename, numbered=True), True
            except OSError:
                continue
        raise


def save_report(source: Path, results: Results, output: Path | None, account: str, export_day: date | None,
                tz: tzinfo | None, demo: bool = False, alternatives: tuple[Path, ...] = ()) -> SavedReport:
    """Grava o HTML depois que toda a leitura deu certo. Se a gravação falha, não deixa um arquivo pela metade."""
    groups, mutual = categories(results)
    found_account, found_day = ("", None) if demo else export_info(source)
    account = account or found_account
    known_day = export_day or found_day
    day = known_day or datetime.now(tz).date()
    date_label = "Exemplo de" if demo else "Exportação de" if known_day else "Gerado em"

    relocated = False
    if output:
        output = output.expanduser().absolute()
        if output.suffix.lower() != ".html":
            raise ReportError("O relatório precisa terminar em .html.", "Exemplo: -o \"minhas conexões.html\"")
        if not output.parent.is_dir():
            raise ReportError("A pasta de destino não existe.", "Crie a pasta antes ou escolha outra.")
        path, stream = create_file(output, numbered=False)
    else:
        filename = "FollowLens-Exemplo.html" if demo else f"FollowLens-{account or 'conexoes'}-{day.isoformat()}.html"
        path, stream, relocated = open_target(source if source.is_dir() else source.parent, filename, alternatives)
    saved = SavedReport(path, groups, mutual, account, day, date_label, relocated)
    try:
        with stream:
            write_html(stream, results, saved, tz, demo)
    except BaseException:
        with suppress(OSError):
            path.unlink()
        raise
    return saved
