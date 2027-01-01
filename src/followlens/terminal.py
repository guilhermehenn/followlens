"""Aparência do terminal: banner, menu, mensagens, resumo e caixas.

As cores são as do próprio terminal (ANSI), e não valores fixos: elas acompanham o tema de quem usa.
Sem cor, sem Unicode ou com a saída em um arquivo, o texto continua completo.
"""

import os
import shutil
import sys
import textwrap
import unicodedata
from collections.abc import Sequence
from typing import NamedTuple

from . import __version__
from .console import is_terminal
from .guide import EXPORT_URL, STEPS
from .model import Results, date_br
from .report import SavedReport

_CODES = {"bold": "1", "accent": "32", "ok": "32", "warn": "33", "error": "31",
          "dim": "90" if os.name == "nt" else "2"}


class Glyphs(NamedTuple):
    ok: str
    error: str
    info: str
    arrow: str
    brand: str
    line: str
    side: str
    corners: str


_FULL = Glyphs("✓", "✗", "›", "→", "●", "─", "│", "╭╮╰╯")
# O console clássico do Windows usa fontes sem os símbolos acima.
_CLASSIC = Glyphs("√", "×", "›", "→", "●", "─", "│", "┌┐└┘")
_ASCII = Glyphs("ok", "x", ">", "->", "*", "-", "|", "++++")


def safe_text(value: object) -> str:
    """Troca por ? os caracteres de controle que um caminho poderia usar para alterar a tela."""
    return "".join("?" if unicodedata.category(char) in {"Cc", "Cf", "Cs"} else char for char in str(value))


def text_width(text: str) -> int:
    return sum(0 if unicodedata.combining(char) else 2 if unicodedata.east_asian_width(char) in "WF" else 1
               for char in text)


def _glyphs(stream) -> Glyphs:
    try:
        "✓─╭›".encode(getattr(stream, "encoding", None) or "ascii")
    except (UnicodeError, LookupError):
        return _ASCII
    if os.getenv("UI_ASCII") == "1":
        return _ASCII
    if os.name == "nt" and not (os.getenv("WT_SESSION") or os.getenv("TERM_PROGRAM")):
        return _CLASSIC
    return _FULL


class Terminal:
    def __init__(self, plain: bool = False, no_color: bool = False, output=None):
        self.out = sys.stdout if output is None else output
        self.tty = is_terminal(self.out)
        self.interactive = self.tty and is_terminal(sys.stdin)
        self.rich = self.tty and not plain and os.getenv("TERM") != "dumb"
        self.colors = self.rich and not no_color and not os.getenv("NO_COLOR")
        self.glyphs = _glyphs(self.out)
        self.width = max(20, min(78, shutil.get_terminal_size((80, 24)).columns - 2))
        self.boxes = self.rich and self.width >= 48

    # Peças

    def paint(self, text: str, *roles: str) -> str:
        if not self.colors:
            return text
        return f"\033[{';'.join(_CODES[role] for role in roles)}m{text}\033[0m" if text else ""

    def line(self, text: str = "") -> None:
        if self.out is not None:
            print(("  " if text and self.rich else "") + text, file=self.out, flush=True)

    def wrap(self, text: object, indent: str = "", first: str | None = None, role: str = "") -> None:
        """Quebra nas palavras. first é o começo da primeira linha, já com a cor."""
        available = max(16, self.width - 2 - text_width(indent)) if self.tty else 10_000
        for index, part in enumerate(textwrap.wrap(safe_text(text), available, break_on_hyphens=False) or [""]):
            self.line((first if index == 0 and first is not None else indent)
                      + (self.paint(part, role) if role else part))

    def title(self, text: str) -> None:
        self.line()
        self.line(self.paint(text, "bold"))

    def box(self, role: str, title: str, lines: Sequence[str]) -> None:
        """Caixa com o título na borda. Sem espaço para ela, vira texto comum."""
        self.line()
        if not self.boxes:
            self.line(self.paint(title, role, "bold"))
            for text in lines:
                self.wrap(text)
            return
        parts = [part for text in lines
                 for part in textwrap.wrap(safe_text(text), self.width - 6, break_on_hyphens=False) or [""]]
        self._frame(role, title, [(part, part) for part in parts])

    def _frame(self, role: str, title: str, rows: Sequence[tuple[str, str]]) -> None:
        """Cada linha vem duas vezes: sem cor, para medir, e com cor, para mostrar."""
        glyphs, inner = self.glyphs, self.width - 6
        head = f" {title} " if title else ""
        self.line(self.paint(glyphs.corners[0] + glyphs.line, role) + self.paint(head, role, "bold")
                  + self.paint(glyphs.line * (inner + 1 - text_width(head)) + glyphs.corners[1], role))
        side = self.paint(glyphs.side, role)
        for plain, painted in rows:
            self.line(f"{side} {painted}{' ' * (inner - text_width(plain))} {side}")
        self.line(self.paint(glyphs.corners[2] + glyphs.line * (inner + 2) + glyphs.corners[3], role))

    # Mensagens

    def info(self, text: str) -> None:
        self.wrap(text, "    ", "  " + self.paint(self.glyphs.info, "dim") + " ")

    def ok(self, text: str) -> None:
        mark = self.glyphs.ok
        self.wrap(text, " " * (len(mark) + 3), "  " + self.paint(mark, "ok") + " ")

    def warn(self, text: str) -> None:
        self.wrap(text, "    ", "  " + self.paint("!", "warn") + " ")

    def error(self, cause: str, action: str = "") -> None:
        """Fora do terminal, uma linha no stderr, para outro programa poder ler."""
        if not self.rich or not is_terminal(sys.stderr):
            if sys.stderr is not None:
                print("FollowLens: " + safe_text(" ".join(filter(None, (cause, action)))), file=sys.stderr, flush=True)
            return
        self.box("error", f"{self.glyphs.error} Não deu certo", [cause])
        if action:
            self.line(self.paint("O que fazer:", "bold"))
            self.wrap(action, "     ", f"  {self.paint(self.glyphs.arrow, 'accent')}  ")

    # Perguntas

    def ask(self, question: str) -> str:
        """Resposta sem espaços nas pontas. O fim da entrada vale como sair."""
        if self.out is None:
            return "0"
        self.line()
        mark = self.glyphs.info if self.rich else ">"
        self.out.write(("  " if self.rich else "") + f"{self.paint(question, 'bold')} {mark} ")
        self.out.flush()
        try:
            return input().strip()
        except EOFError:
            self.line()
            return "0"

    def options(self, rows: Sequence[tuple[str, str, str]]) -> None:
        """Opções de um menu: tecla, título e explicação. A primeira é a recomendada."""
        keys = max(len(key) for key, _, _ in rows)
        titles = max(len(title) for _, title, _ in rows) + 3
        for index, (key, title, detail) in enumerate(rows):
            fits = bool(detail) and self.width >= 5 + keys + titles + len(detail)
            name = title.ljust(titles) if fits else title
            row = f"  {self.paint(key.ljust(keys), 'accent')}  {self.paint(name, 'bold') if index == 0 else name}"
            self.line(row + self.paint(detail, "dim") if fits else row)

    # Telas

    def banner(self) -> None:
        if not self.boxes:
            self.line(f"FollowLens {__version__}")
            return
        name, about = "FollowLens", " · suas conexões do Instagram"
        detail = f"versão {__version__} · tudo fica neste computador"
        self.line()
        self._frame("dim", "", [
            (f"●  {name}{about}", f"{self.paint(self.glyphs.brand, 'accent')}  {self.paint(name, 'bold')}{about}"),
            (f"   {detail}", f"   {self.paint(detail, 'dim')}"),
        ])

    def menu(self) -> str:
        self.title("O que você quer fazer?")
        self.line()
        self.options([
            ("1", "Escolher o ZIP", "o arquivo que o Instagram enviou"),
            ("2", "Escolher a pasta", "se o ZIP já foi extraído"),
            ("3", "Como exportar", "passo a passo no Instagram, do início ao fim"),
            ("4", "Ver um exemplo", "relatório com perfis fictícios"),
            ("0", "Sair", ""),
        ])
        return self.ask("Escolha [1] ou arraste o ZIP para cá") or "1"

    def guide(self) -> None:
        self.title("Como exportar do Instagram")
        self.wrap("Só você consegue pedir estes dados, e o FollowLens nunca pede a sua senha.", role="dim")
        self.line()
        self.line(self.paint(EXPORT_URL, "accent"))
        for number, step in enumerate(STEPS, 1):
            self.line()
            self.line(f"  {self.paint(str(number), 'accent')}  {self.paint(step.title, 'bold')}")
            self.wrap(step.text, "     ")

    def summary(self, saved: SavedReport, results: Results, demo: bool) -> None:
        followers, following, mutual = results.totals(saved.mutual)
        groups = [[("Seguidores", followers), ("Seguindo", following), ("Conexões mútuas", mutual)],
                  [(group.title, group.count) for group in saved.groups]]
        self.title("Resumo")
        size = max(len(value) for rows in groups for _, value in rows)
        for rows in groups:
            self.line()
            for label, value in rows:
                self.line(f"  {label.ljust(28)}{self.paint(value.rjust(size), 'bold')}"
                          if self.tty else f"{label}: {value}")
        if results.warnings:
            self.title("Avisos")
            for warning in results.warnings:
                self.warn(warning)

        account = "@" + saved.account if saved.account else "Sua conta"
        when = saved.date_label[0].lower() + saved.date_label[1:]
        self.box("ok", ("" if not self.rich else self.glyphs.ok + " ")
                 + ("Exemplo pronto" if demo else "Relatório pronto"),
                 [f"{account} · {when} {date_br(saved.day)}", saved.path.name])
        # O caminho fica inteiro em uma linha, para poder ser copiado.
        self.line(self.paint("Pasta  ", "dim") + safe_text(saved.path.parent))
        if not demo:
            self.wrap("O arquivo tem as suas listas completas. Não publique nem envie para ninguém.", role="dim")
