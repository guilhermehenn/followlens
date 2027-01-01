"""O que depende do sistema do usuário: pastas, tela e navegador."""

import os
import re
import subprocess
import sys
import webbrowser
from collections.abc import Mapping
from pathlib import Path


def has_display(platform: str = sys.platform, env: Mapping[str, str] = os.environ) -> bool:
    """No Linux, uma sessão SSH não tem tela. No Windows e no macOS, sempre há."""
    return platform.startswith(("win", "darwin")) or bool(env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"))


def open_in_browser(target: Path | str) -> bool:
    """Abre um arquivo ou um endereço no navegador padrão."""
    if not has_display() and not os.environ.get("BROWSER"):
        # Sem tela, o Python abriria um navegador de texto dentro deste terminal.
        return False
    try:
        if sys.platform == "win32":
            os.startfile(target)  # Em um endereço file://, o Windows se perde com os acentos da pasta.
            return True
        if sys.platform == "darwin":
            # O webbrowser do Python 3.14 pede a permissão de Automação para abrir um arquivo.
            return subprocess.run(["/usr/bin/open", target], stderr=subprocess.DEVNULL).returncode == 0
        return webbrowser.open_new_tab(target.as_uri() if isinstance(target, Path) else target)
    except (webbrowser.Error, OSError):
        return False


def home_dir() -> Path | None:
    try:
        return Path.home()
    except (KeyError, RuntimeError, OSError):
        return None


def downloads_dir(home: Path | None = None, platform: str = sys.platform) -> Path | None:
    """Pasta de downloads, mesmo que tenha sido movida ou tenha o nome traduzido."""
    home = home or home_dir()
    if home is None:
        return None
    candidates = [home / "Downloads", home]
    if platform.startswith("win"):
        candidates.insert(0, _windows_downloads())
    elif platform != "darwin":
        candidates.insert(0, _xdg_downloads(home))
    for folder in candidates:
        try:
            if folder and folder.is_dir():
                return folder
        except OSError:
            continue
    return None


def _xdg_downloads(home: Path) -> Path | None:
    config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / "user-dirs.dirs"
    try:
        text = config.read_text(encoding="utf-8", errors="replace")[:65536]
    except OSError:
        return None
    match = re.search(r'^XDG_DOWNLOAD_DIR="([^"\n]*)"', text, re.M)
    folder = Path(match[1].replace("$HOME", str(home))) if match else None
    # Apontar para a própria pasta pessoal é o jeito do XDG de dizer que não há pasta de downloads.
    return folder if folder and folder.is_absolute() and folder != home else None


def _windows_downloads() -> Path | None:
    """O Windows deixa mover Downloads para o OneDrive ou para outro disco."""
    try:
        import ctypes
        import uuid
        from ctypes import wintypes

        shell32, ole32 = ctypes.windll.shell32, ctypes.windll.ole32
        folder_id = ctypes.create_string_buffer(uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le, 16)
        found = ctypes.c_wchar_p()
        shell32.SHGetKnownFolderPath.argtypes = [ctypes.c_char_p, wintypes.DWORD, wintypes.HANDLE,
                                                 ctypes.POINTER(ctypes.c_wchar_p)]
        shell32.SHGetKnownFolderPath.restype = ctypes.c_long
        if shell32.SHGetKnownFolderPath(folder_id, 0, None, ctypes.byref(found)) != 0:
            return None
        try:
            return Path(found.value) if found.value else None
        finally:
            ole32.CoTaskMemFree(found)
    except (AttributeError, ImportError, OSError, ValueError):
        return None
