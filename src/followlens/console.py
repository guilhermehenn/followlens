"""Modos do console e leitura do teclado, com as diferenças entre o Windows e os outros sistemas."""

import io
import os
import sys
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager

_STDIN, _STDOUT = -10, -11
_VIRTUAL_TERMINAL = 0x0004
_QUICK_EDIT = 0x0040
_EXTENDED_FLAGS = 0x0080


def is_terminal(stream) -> bool:
    """No Windows, isatty() também diz que sim para NUL. O console de verdade tem um modo."""
    if stream is None or not stream.isatty():
        return False
    if os.name != "nt":
        return True
    try:
        fd = stream.fileno()
    except (AttributeError, io.UnsupportedOperation):
        return True
    try:
        import ctypes
        import msvcrt
        from ctypes import wintypes

        handle = wintypes.HANDLE(msvcrt.get_osfhandle(fd))
        return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(wintypes.DWORD())))
    except (AttributeError, ImportError, OSError, ValueError, OverflowError):
        return False


@contextmanager
def _console_mode(stream: int, change: Callable[[int], int]) -> Iterator[bool]:
    """Troca o modo do console do Windows e devolve o anterior no fim. Diz se deu certo."""
    changed = False
    try:
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetStdHandle.argtypes = [wintypes.DWORD]
        kernel.GetStdHandle.restype = wintypes.HANDLE
        kernel.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        handle = kernel.GetStdHandle(stream)
        mode = wintypes.DWORD()
        if kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            changed = bool(kernel.SetConsoleMode(handle, change(mode.value)))
    except (AttributeError, ImportError, OSError, ValueError):
        pass
    try:
        yield changed
    finally:
        if changed:
            # A edição rápida só volta se a opção estendida vier junto.
            extended = _EXTENDED_FLAGS if stream == _STDIN and mode.value & _QUICK_EDIT else 0
            kernel.SetConsoleMode(handle, mode.value | extended)


@contextmanager
def ansi_colors(wanted: bool) -> Iterator[bool]:
    """O console clássico do Windows só entende cores ANSI depois de ligar o terminal virtual."""
    if not wanted or os.name != "nt":
        yield wanted
        return
    with _console_mode(_STDOUT, lambda mode: mode | _VIRTUAL_TERMINAL) as enabled:
        yield enabled


@contextmanager
def clicks_ignored() -> Iterator[None]:
    """No console clássico do Windows, um clique na janela pausa o programa sem avisar.

    Isso fica desligado enquanto o seletor está aberto ou a análise roda.
    """
    if os.name != "nt":
        yield
        return
    with _console_mode(_STDIN, lambda mode: (mode | _EXTENDED_FLAGS) & ~_QUICK_EDIT):
        yield


def typed_line(buffer: list[str], echo: bool = True) -> str | None:
    """Linha digitada até agora, sem esperar. None enquanto não houver Enter."""
    try:
        if os.name == "nt":
            import msvcrt

            keys = []
            while msvcrt.kbhit():
                keys.append(msvcrt.getwch())
            return feed_keys(keys, buffer, _show if echo else None)
        import select

        if select.select([sys.stdin], [], [], 0)[0]:
            return sys.stdin.readline().strip()
    except (ImportError, OSError, ValueError):
        pass
    return None


def _show(text: str) -> None:
    import msvcrt

    for char in text:
        msvcrt.putwch(char)


def feed_keys(keys: Iterable[str], buffer: list[str], echo: Callable[[str], object] | None = None) -> str | None:
    """Monta a linha tecla a tecla, porque o msvcrt não mostra nem edita o que é digitado."""
    keys = iter(keys)
    for key in keys:
        shown = ""
        if key in ("\x00", "\xe0"):
            next(keys, None)  # Setas e teclas de função vêm em dois códigos.
        elif key in ("\r", "\n"):
            line = "".join(buffer)
            buffer.clear()
            if echo:
                echo("\r\n")
            return line
        elif key == "\b" and buffer:
            buffer.pop()
            shown = "\b \b"
        elif key.isprintable():
            buffer.append(key)
            shown = key
        if echo and shown:
            echo(shown)
    return None


def discard_typed(buffer: list[str]) -> None:
    """Joga fora o que foi digitado sem Enter, para não cair na próxima pergunta."""
    try:
        if os.name == "nt":
            import msvcrt

            while msvcrt.kbhit():
                msvcrt.getwch()
            if buffer:
                _show("\r\n")
        else:
            import termios

            termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except (ImportError, OSError, ValueError):
        pass
