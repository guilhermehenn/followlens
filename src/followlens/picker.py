"""Janelas do sistema para escolher o ZIP ou a pasta, sempre em outro processo.

Uma janela aberta dentro do programa podia ficar escondida atrás do terminal e prender tudo,
até o Ctrl+C. Em outro processo, o terminal continua livre para fechar a janela e seguir.
"""

import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Mapping
from contextlib import suppress
from pathlib import Path
from typing import NamedTuple

from .console import discard_typed, typed_line
from .desktop import has_display

TITLE_ZIP = "FollowLens · Escolha o ZIP do Instagram"
TITLE_FOLDER = "FollowLens · Escolha a pasta da exportação"
# Ninguém cancela tão rápido: uma saída imediata é a janela que não abriu.
MIN_CANCEL = 0.5
# Um Enter repetido no menu não pode fechar a janela recém-aberta.
GRACE = 1.5
POLL = 0.1
DRAIN = 5.0

# Códigos de saída: 0 escolheu, 1 cancelou, 3 não há Tk, 4 a janela falhou.
TK_SCRIPT = r'''
import os, sys
try:
    import tkinter as tk
    from tkinter import filedialog
except Exception:
    sys.exit(3)
folder, title, start = sys.argv[1] == "folder", sys.argv[2], sys.argv[3] or None
if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
try:
    root = tk.Tk()
except Exception:
    sys.exit(3)
try:
    root.title(title)
    if os.name == "nt":
        # Uma janela de 1 px, transparente e sempre no topo, é a dona do diálogo. Sem ela, o
        # diálogo abre atrás do console. Perto do ponteiro, ele sai no monitor em uso.
        root.attributes("-alpha", 0.0)
        x, y = root.winfo_pointerxy()
        if x < 0 or y < 0:
            x, y = root.winfo_screenwidth() // 2, root.winfo_screenheight() // 3
        root.geometry(f"1x1+{x}+{y}")
    else:
        root.withdraw()
    root.attributes("-topmost", True)
    root.lift()
    root.update()
    try:
        root.focus_force()
    except tk.TclError:
        pass
    options = dict(parent=root, title=title, initialdir=start)
    if folder:
        chosen = filedialog.askdirectory(mustexist=True, **options)
    else:
        chosen = filedialog.askopenfilename(
            filetypes=[("ZIP do Instagram", "*.zip *.ZIP"), ("Todos os arquivos", "*")], **options)
except Exception:
    sys.exit(4)
if not isinstance(chosen, str) or not chosen:
    sys.exit(1)
sys.stdout.buffer.write(os.fsencode(chosen) + b"\0")
'''

# O próprio osascript abre a janela. Como não fala com outros apps, o macOS não pede permissão.
APPLESCRIPT = '''
on run argv
    set promptText to item 1 of argv
    set startPath to item 2 of argv
    set wantsFolder to (item 3 of argv) is "folder"
    try
        activate
    end try
    set startFolder to path to home folder
    if startPath is not "" then
        try
            set startFolder to (POSIX file startPath) as alias
        end try
    end if
    if wantsFolder then
        set chosen to choose folder with prompt promptText default location startFolder
    else
        set chosen to choose file with prompt promptText default location startFolder
    end if
    return POSIX path of chosen
end run
'''


class Pick(NamedTuple):
    """status é ok, cancel, unavailable ou interrupted.

    Em interrupted, path é o que foi digitado no terminal com a janela aberta.
    """

    status: str
    path: str = ""


class PickerCommand(NamedTuple):
    name: str
    argv: list[str]
    env: dict[str, str] | None = None


def picker_commands(folder: bool, start: Path | None = None, platform: str = sys.platform,
                    env: Mapping[str, str] = os.environ, which: Callable[[str], str | None] = shutil.which,
                    ) -> list[PickerCommand]:
    """Janelas a tentar, em ordem. Nenhuma, quando não há tela."""
    if not has_display(platform, env):
        return []
    title = TITLE_FOLDER if folder else TITLE_ZIP
    kind = "folder" if folder else "file"
    place = str(start or "")
    tk = PickerCommand("tk", [sys.executable, "-I", "-B", "-X", "utf8", "-c", TK_SCRIPT, kind, title, place])
    if platform.startswith("win"):
        return [tk]
    if platform == "darwin":
        osascript = which("osascript")
        native = [PickerCommand("osascript", [osascript, "-e", APPLESCRIPT, title, place, kind])] if osascript else []
        return [*native, tk]

    # Sem D-Bus, a acessibilidade do GTK segura a janela por vários segundos.
    child_env = None if env.get("DBUS_SESSION_BUS_ADDRESS") else {**env, "NO_AT_BRIDGE": "1"}
    native = []
    if zenity := which("zenity"):
        argv = [zenity, "--file-selection", "--title=" + title]
        if place:
            # O espaço depois da barra faz o zenity abrir dentro da pasta, e não na pasta de cima.
            argv.append("--filename=" + place.rstrip("/") + "/ ")
        argv += (["--directory"] if folder else
                 ["--file-filter=ZIP do Instagram | *.zip *.ZIP", "--file-filter=Todos os arquivos | *"])
        native.append(PickerCommand("zenity", argv, child_env))
    if kdialog := which("kdialog"):
        argv = [kdialog, "--title", title, "--getexistingdirectory" if folder else "--getopenfilename", place or "."]
        if not folder:
            argv.append("*.zip *.ZIP|ZIP do Instagram (*.zip)")
        desktop = (env.get("XDG_CURRENT_DESKTOP", "") + env.get("DESKTOP_SESSION", "")).upper()
        on_kde = "KDE" in desktop or "PLASMA" in desktop
        native.insert(0 if on_kde else len(native), PickerCommand("kdialog", argv, child_env))
    return [*native, tk]


def _stop(process: subprocess.Popen) -> None:
    try:
        process.kill()
        process.wait(timeout=3)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def _drain(stream, sink: list[bytes]) -> None:
    with stream, suppress(OSError, ValueError):
        sink.append(stream.read())


def _allow_foreground(pid: int) -> None:
    """O Windows só deixa a janela de outro processo vir para a frente com autorização."""
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(pid)
    except (AttributeError, ImportError, OSError, ValueError):
        pass


def run_picker(command: PickerCommand, keyboard: bool = False) -> Pick:
    """Espera a janela. Com keyboard, um Enter no terminal também a fecha.

    A espera usa poll e sleep, e não communicate ou wait com prazo: no Windows com Python 3.10,
    um Ctrl+C durante esses dois só volta depois que a janela fecha.
    """
    started = time.monotonic()
    typed: list[str] = []
    out: list[bytes] = []
    err: list[bytes] = []
    try:
        process = subprocess.Popen(command.argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, env=command.env)
    except (OSError, ValueError):
        return Pick("unavailable")
    try:
        readers = [threading.Thread(target=_drain, args=pipe, daemon=True)
                   for pipe in ((process.stdout, out), (process.stderr, err))]
        for reader in readers:
            reader.start()
        _allow_foreground(process.pid)
        while process.poll() is None:
            time.sleep(POLL)
            if not keyboard:
                continue
            waiting = time.monotonic() - started < GRACE
            line = typed_line(typed, echo=not waiting)
            if waiting:
                typed.clear()
            elif line is not None:
                _stop(process)
                return Pick("interrupted", line)
        elapsed = time.monotonic() - started
        for reader in readers:
            reader.join(DRAIN)
        if keyboard:
            discard_typed(typed)
    except KeyboardInterrupt:
        _stop(process)
        return Pick("interrupted")
    except BaseException:
        _stop(process)
        raise
    return _outcome(command.name, process.returncode, b"".join(out), b"".join(err).lower(), elapsed)


def _outcome(name: str, code: int, out: bytes, err: bytes, elapsed: float) -> Pick:
    """Traduz a saída de cada janela, que usa o código 1 tanto para cancelar quanto para falhar."""
    if code == 0:
        if name == "tk":
            path = out.partition(b"\0")[0] if b"\0" in out else b""
        else:
            path = out.removesuffix(b"\n").removesuffix(b"\r")
        return Pick("ok", os.fsdecode(path)) if path.strip() else Pick("unavailable")
    if name == "osascript":
        canceled = code == 1 and b"-128" in err
    else:
        no_screen = b"open display" in err or b"connect to display" in err
        canceled = code == 1 and elapsed >= MIN_CANCEL and not no_screen
    return Pick("cancel" if canceled else "unavailable")


def pick_path(folder: bool = False, start: Path | None = None, commands: list[PickerCommand] | None = None,
              keyboard: bool = False) -> Pick:
    """Tenta uma janela de cada vez, até uma abrir."""
    for command in picker_commands(folder, start) if commands is None else commands:
        result = run_picker(command, keyboard)
        if result.status != "unavailable":
            return result
    return Pick("unavailable")
