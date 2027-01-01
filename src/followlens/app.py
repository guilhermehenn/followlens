"""O fluxo do programa: escolher a origem, ler, gravar o relatório e abrir."""

import os
import re
import shlex
from dataclasses import dataclass
from datetime import date, tzinfo
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from .console import clicks_ignored
from .demo import DEMO_ACCOUNT, DEMO_DAY, sample
from .desktop import downloads_dir, has_display, home_dir, open_in_browser
from .errors import EXPECTED, explain
from .guide import EXPORT_URL
from .model import ReportError
from .picker import pick_path
from .reader import FILE_RX, MAX_DEPTH, OFFICIAL_FOLDER, analyze
from .report import save_report
from .terminal import Terminal

LEAVE = ("0", "q", "sair")


@dataclass(frozen=True, slots=True)
class Options:
    account: str = ""
    day: date | None = None
    tz: tzinfo | None = None
    output: Path | None = None
    open_report: bool = False


def generate(ui: Terminal, options: Options, source: Path | None) -> Path:
    """Lê a origem, ou os perfis fictícios sem uma, e devolve o caminho do relatório."""
    demo = source is None
    with clicks_ignored():
        if demo:
            account, day, results, source = DEMO_ACCOUNT, DEMO_DAY, sample(), Path.cwd()
        else:
            account, day = options.account, options.day
            source, depth = resolve_source(ui, source)
            results = analyze(source, depth)
        alternatives = tuple(folder for folder in (downloads_dir(), home_dir()) if folder)
        saved = save_report(source, results, options.output, account, day, options.tz, demo, alternatives)
    if saved.relocated:
        ui.warn("Esta pasta não aceita gravação. O relatório foi para outra, indicada abaixo.")
    ui.summary(saved, results, demo)
    return saved.path


def resolve_source(ui: Terminal, source: Path) -> tuple[Path, int]:
    source = source.expanduser().resolve()
    match = FILE_RX.fullmatch(source.name)
    if (match and match[3].lower() == "json" and source.is_file()
            and source.parent.name.casefold() == OFFICIAL_FOLDER):
        # Só vale dentro da pasta do Instagram: listas soltas em Downloads podem ser de contas diferentes.
        ui.info("Você escolheu uma das listas. Vou ler todas as que estão na mesma pasta.")
        return source.parent, 0
    return source, MAX_DEPTH


def clean_path(text: str) -> str:
    """Caminho colado ou arrastado para o terminal, sem as aspas e os escapes de cada sistema."""
    text = text.strip()
    if re.fullmatch(r"& (['\"]).+\1", text):  # PowerShell
        text = text[2:]
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    if text.casefold().startswith("file://"):
        url = urlsplit(text)
        if url.netloc in ("", "localhost") and url.path:
            return url2pathname(url.path)
    if os.name != "nt" and "\\" in text and not Path(text).exists():
        try:
            paths = shlex.split(text)
        except ValueError:
            return text
        if len(paths) == 1 and Path(paths[0]).expanduser().exists():
            return paths[0]
    return text


def choose_source(ui: Terminal, folder: bool, start: Path | None) -> Path | None:
    """Abre a janela do sistema. Se ela não abrir, pede o caminho aqui mesmo. None é desistir."""
    if has_display():
        ui.info("Abrindo a janela para escolher. Se ela não aparecer, procure na barra de tarefas ou no Dock. "
                "Ou pressione Enter aqui para digitar o caminho.")
    with clicks_ignored():
        picked = pick_path(folder, start or downloads_dir(), keyboard=ui.interactive)
    if picked.status == "ok":
        return Path(picked.path)
    if picked.status == "cancel":
        return None
    text = clean_path(picked.path)
    if not text:
        if not ui.interactive:
            raise ReportError("A janela para escolher o arquivo não abriu.", "Passe o caminho do ZIP como argumento.")
        text = clean_path(ui.ask("Arraste o ZIP ou a pasta para cá, ou cole o caminho (Enter volta)"))
    return Path(text) if text not in ("", "0") else None


def open_report(ui: Terminal, path: Path) -> bool:
    if open_in_browser(path):
        return True
    ui.warn("O navegador não abriu. Abra o arquivo pela pasta indicada acima.")
    return False


def show_guide(ui: Terminal) -> None:
    ui.guide()
    if ui.ask("Enter abre a página do Instagram no navegador, 0 volta") == "":
        if open_in_browser(EXPORT_URL):
            ui.ok("Página aberta. Quando o ZIP chegar, volte aqui e escolha 1.")
        else:
            ui.warn("O navegador não abriu. Copie o endereço acima.")


def after_report(ui: Terminal, path: Path, opened: bool) -> bool:
    """Diz se o usuário quer fazer outra análise."""
    while True:
        ui.line()
        ui.options([*([] if opened else [("Enter", "Abrir o relatório", "")]),
                    ("R", "Fazer outra análise", ""), ("0", "Sair", "")])
        choice = ui.ask("Escolha" + ("" if opened else " [Enter]")).casefold()
        if choice == "r":
            return True
        if choice in LEAVE or (not choice and (opened or open_report(ui, path))):
            return False
        if choice:
            ui.warn("Opção inválida.")


def run_menu(ui: Terminal, options: Options) -> int:
    """Repete o menu até o usuário sair. Um erro volta para o menu, com a explicação na tela."""
    last_folder: Path | None = None
    ui.banner()
    while True:
        choice = ui.menu()
        if choice.casefold() in LEAVE:
            return 0
        if choice in ("3", "?"):
            show_guide(ui)
            continue
        try:
            source = None
            if choice in ("1", "2"):
                source = choose_source(ui, choice == "2", last_folder)
                if source is None:
                    continue
            elif choice != "4":
                text = clean_path(choice)
                source = Path(text)
                if not text or (len(text) < 3 and not source.exists()):
                    ui.warn("Opção inválida. Digite um número da lista ou arraste o ZIP para cá.")
                    continue
            path = generate(ui, options, source)
        except EXPECTED as exc:
            ui.error(*explain(exc))
            continue
        if source:
            last_folder = path.parent
        opened = options.open_report and open_report(ui, path)
        if not after_report(ui, path, opened):
            return 0


def run_once(ui: Terminal, options: Options, source: Path | None, demo: bool, folder: bool) -> int:
    """Uma análise só, pedida pela linha de comando ou arrastando o ZIP sobre o iniciador."""
    ui.banner()
    if source is None and not demo:
        source = choose_source(ui, folder, None)
        if source is None:
            return 0
    path = generate(ui, options, None if demo else source)
    opened = options.open_report and open_report(ui, path)
    if options.open_report and not opened and ui.interactive and os.getenv("FOLLOWLENS_WAIT") == "1":
        ui.ask("Enter fecha esta janela")
    return 0
