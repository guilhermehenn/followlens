"""Linha de comando: argumentos, códigos de saída e erros."""

import argparse
import os
import re
import sys
from datetime import date, timedelta, timezone
from pathlib import Path

from . import __version__
from .app import Options, run_menu, run_once
from .console import ansi_colors
from .errors import EXPECTED, explain
from .model import ReportError
from .profiles import handle
from .terminal import Terminal, safe_text

OK, FAILED, USAGE, INTERRUPTED = 0, 1, 2, 130


# O argparse só fala inglês.
TRANSLATIONS = (
    (r"^unrecognized arguments: ", "opção desconhecida: "),
    (r"^argument (\S+?)(?:/\S+)?: expected one argument$", r"falta o valor de \1"),
    (r"^argument (\S+?)(?:/\S+)?: ignored explicit argument .*$", r"\1 não recebe um valor"),
    (r"^argument (?:ZIP ou pasta|(\S+?)(?:/\S+)?): ", r""),
)


class Help(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, "uso: ")


class Parser(argparse.ArgumentParser):
    def error(self, message: str):
        for pattern, text in TRANSLATIONS:
            message = re.sub(pattern, text, message)
        self.exit(USAGE, f"FollowLens: {safe_text(message)}\nVeja as opções com --ajuda.\n")


def input_path(value: str) -> Path:
    if not value.strip():
        raise argparse.ArgumentTypeError("o caminho do ZIP ou da pasta está vazio")
    return Path(value)


def output_path(value: str) -> Path:
    if not value.strip() or os.path.basename(value) in ("", ".", ".."):
        raise argparse.ArgumentTypeError("o destino precisa ser um arquivo .html")
    return Path(value)


def account_name(value: str) -> str:
    account = handle(value)
    if not account:
        raise argparse.ArgumentTypeError("usuário inválido. Use o @ do Instagram")
    return account


def iso_date(value: str) -> date:
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("data inválida. Use AAAA-MM-DD, como 2026-05-16")


def time_zone(value: str) -> timezone | None:
    """None é o fuso do computador."""
    if value.lower() == "local":
        return None
    if value.upper() == "UTC":
        return timezone.utc
    match = re.fullmatch(r"([+-])([0-9]{2}):([0-5][0-9])", value)
    offset = timedelta(hours=int(match[2]), minutes=int(match[3])) if match else None
    if offset is None or offset > timedelta(hours=14):
        raise argparse.ArgumentTypeError("fuso inválido. Use local, UTC ou um deslocamento como -03:00")
    return timezone(offset if match[1] == "+" else -offset)


def get_parser() -> Parser:
    parser = Parser(
        prog="followlens", add_help=False, allow_abbrev=False, formatter_class=Help,
        usage="followlens [ZIP ou pasta] [opções]",
        description="Compara quem segue você com quem você segue, a partir da exportação do Instagram em JSON.",
        epilog="Sem argumentos, abre o menu. Códigos de saída: 0 deu certo, 1 não deu certo, "
               "2 opção inválida, 130 interrompido com Ctrl+C.",
    )
    if hasattr(parser, "color"):
        parser.color = False
    origin = parser.add_argument_group("origem")
    origin.add_argument("source", nargs="?", metavar="ZIP ou pasta", type=input_path,
                        help="ZIP enviado pelo Instagram ou pasta já extraída")
    origin.add_argument("--pasta", action="store_true", help="abre a janela para escolher uma pasta")
    origin.add_argument("--demo", action="store_true", help="gera um exemplo com perfis fictícios")

    result = parser.add_argument_group("relatório")
    result.add_argument("--abrir", action="store_true", help="abre o relatório no navegador")
    result.add_argument("-o", "--saida", metavar="ARQUIVO", type=output_path,
                        help="grava neste arquivo .html, sem substituir outro")
    result.add_argument("--usuario", metavar="@", type=account_name,
                        help="@ da conta, se o ZIP foi renomeado")
    result.add_argument("--data", metavar="AAAA-MM-DD", type=iso_date,
                        help="dia da exportação, se o ZIP foi renomeado")
    result.add_argument("--fuso", metavar="FUSO", type=time_zone, default="-03:00",
                        help="local, UTC ou ±HH:MM (padrão: -03:00)")

    other = parser.add_argument_group("outras opções")
    other.add_argument("--como-exportar", action="store_true", help="mostra como pedir os dados ao Instagram")
    other.add_argument("--sem-cor", action="store_true", help="sem cores (ou a variável NO_COLOR)")
    other.add_argument("--simples", action="store_true", help="texto simples, para leitores de tela")
    other.add_argument("--versao", "--version", action="version", version=f"FollowLens {__version__}",
                       help="mostra a versão")
    other.add_argument("--ajuda", "--help", "-h", action="help", help="mostra esta ajuda")
    return parser


def join_negative_zone(argv: list[str]) -> list[str]:
    """O argparse leria o valor de "--fuso -03:00" como outra opção."""
    joined: list[str] = []
    for arg in argv:
        if joined and joined[-1] == "--fuso" and re.fullmatch(r"-[0-9]+:[0-9]+", arg):
            joined[-1] += "=" + arg
        else:
            joined.append(arg)
    return joined


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = get_parser()
    args = parser.parse_args(join_negative_zone(argv))
    if args.demo and (args.source or args.pasta or args.usuario or args.data):
        parser.error("use --demo sem ZIP, --pasta, --usuario ou --data")
    if args.source and args.pasta:
        parser.error("use --pasta ou um caminho, não os dois")
    return args


def run(args: argparse.Namespace, ui: Terminal) -> int:
    if args.como_exportar:
        ui.guide()
        return OK
    options = Options(args.usuario or "", args.data, args.fuso, args.saida, args.abrir)
    has_origin = args.source or args.demo or args.pasta
    if not has_origin and not ui.interactive:
        raise ReportError("Falta o ZIP.", "Passe o caminho do ZIP ou da pasta, ou use --demo.")
    if has_origin or args.saida:
        return run_once(ui, options, args.source, args.demo, args.pasta)
    return run_menu(ui, options)


def run_cli(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    try:
        args = parse_args(argv)
    finally:
        if sys.stdout is not None:
            sys.stdout.flush()  # --ajuda e --versao saem daqui; um pipe fechado precisa aparecer agora.
    ui = Terminal(plain=args.simples, no_color=args.sem_cor)
    with ansi_colors(ui.colors) as ui.colors:
        try:
            return run(args, ui)
        except BrokenPipeError:
            raise
        except KeyboardInterrupt:
            ui.line()
            ui.warn("Interrompido.")
            return INTERRUPTED
        except EXPECTED as exc:
            ui.error(*explain(exc))
            return FAILED


def main(argv: list[str] | None = None) -> int:
    try:
        return run_cli(sys.argv[1:] if argv is None else argv)
    except BrokenPipeError:
        # Quem lia a saída já saiu. Sem isto, o Python ainda reclamaria ao encerrar.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return FAILED
