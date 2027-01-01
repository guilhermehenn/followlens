"""Janelas de escolha: ordem por sistema, retorno dos diálogos, Ctrl+C e pasta de Downloads.

Nenhum teste abre uma janela. Os diálogos são processos fictícios do próprio Python.
"""

import _thread
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from apoio import CasoComPasta

from followlens import desktop, picker
from followlens.picker import Pick, PickerCommand


def falso(codigo, nome="falso"):
    """Diálogo fictício: um Python curto que imita a saída de zenity, osascript ou Tk."""
    return PickerCommand(nome, [sys.executable, "-I", "-B", "-X", "utf8", "-c", codigo])


class OrdemDosSeletores(unittest.TestCase):
    def comandos(self, platform, env=None, existentes=("zenity", "kdialog", "osascript"), pasta=False):
        return picker.picker_commands(pasta, Path("/inicio"), platform=platform, env=env or {},
                                      which=lambda nome: f"/usr/bin/{nome}" if nome in existentes else None)

    def test_macos_usa_dialogo_nativo_sem_pedir_automacao(self):
        comandos = self.comandos("darwin")
        self.assertEqual([c.name for c in comandos], ["osascript", "tk"])
        argv = comandos[0].argv
        self.assertEqual(argv[-3:], [picker.TITLE_ZIP, str(Path("/inicio")), "file"])
        script = argv[2]
        self.assertIn("choose file", script)
        self.assertIn("activate", script)
        # Enviar eventos a outro aplicativo exigiria a permissão de Automação do macOS.
        self.assertNotIn("tell application", script)
        pasta = self.comandos("darwin", pasta=True)[0].argv
        self.assertEqual(pasta[-1], "folder")

    def test_macos_sem_osascript_tenta_tk(self):
        self.assertEqual([c.name for c in self.comandos("darwin", existentes=())], ["tk"])

    def test_windows_usa_tk_em_processo_separado(self):
        comandos = self.comandos("win32")
        self.assertEqual([c.name for c in comandos], ["tk"])
        self.assertEqual(comandos[0].argv[:6], [sys.executable, "-I", "-B", "-X", "utf8", "-c"])
        self.assertEqual(comandos[0].argv[-3:], ["file", picker.TITLE_ZIP, str(Path("/inicio"))])

    def test_linux_sem_tela_nao_tenta_janela(self):
        self.assertEqual(self.comandos("linux", env={}), [])
        self.assertEqual(self.comandos("linux", env={"WAYLAND_DISPLAY": "wayland-0"})[0].name, "zenity")

    def test_linux_prioriza_o_dialogo_da_area_de_trabalho(self):
        gnome = self.comandos("linux", env={"DISPLAY": ":0", "XDG_CURRENT_DESKTOP": "ubuntu:GNOME"})
        kde = self.comandos("linux", env={"DISPLAY": ":0", "XDG_CURRENT_DESKTOP": "KDE"})
        so_kde = self.comandos("linux", env={"DISPLAY": ":0"}, existentes=("kdialog",))
        self.assertEqual([c.name for c in gnome], ["zenity", "kdialog", "tk"])
        self.assertEqual([c.name for c in kde], ["kdialog", "zenity", "tk"])
        self.assertEqual([c.name for c in so_kde], ["kdialog", "tk"])

    def test_zenity_abre_dentro_da_pasta_inicial(self):
        arquivo = self.comandos("linux", env={"DISPLAY": ":0"})[0].argv
        self.assertIn("--filename=" + str(Path("/inicio")).rstrip("/") + "/ ", arquivo)
        self.assertIn("--file-filter=ZIP do Instagram | *.zip *.ZIP", arquivo)
        self.assertNotIn("--directory", arquivo)
        pasta = self.comandos("linux", env={"DISPLAY": ":0"}, pasta=True)[0].argv
        self.assertIn("--directory", pasta)
        self.assertIn("--title=" + picker.TITLE_FOLDER, pasta)

    def test_ponte_de_acessibilidade_so_e_desligada_sem_sessao(self):
        sem = self.comandos("linux", env={"DISPLAY": ":0"})[0]
        com = self.comandos("linux", env={"DISPLAY": ":0", "DBUS_SESSION_BUS_ADDRESS": "unix:x"})[0]
        self.assertEqual(sem.env["NO_AT_BRIDGE"], "1")
        self.assertIsNone(com.env)


class RetornoDosDialogos(unittest.TestCase):
    def test_caminho_com_acentos_e_espacos(self):
        caminho = os.path.join(tempfile.gettempdir(), "Exportação (1)", "instagram çã.zip")
        codigo = f"import sys; sys.stdout.buffer.write({caminho!r}.encode('utf-8') + b'\\n')"
        self.assertEqual(picker.run_picker(falso(codigo)), Pick("ok", caminho))

    def test_protocolo_do_tk_termina_em_nulo(self):
        codigo = "import sys; sys.stdout.buffer.write(b'/pasta/com\\nquebra.zip\\0')"
        self.assertEqual(picker.run_picker(falso(codigo, "tk")), Pick("ok", "/pasta/com\nquebra.zip"))
        self.assertEqual(picker.run_picker(falso("print('/sem/terminador')", "tk")).status, "unavailable")

    def test_cancelamento_e_falha_ao_abrir(self):
        lento = "import sys, time; time.sleep(0.7); sys.exit(1)"
        self.assertEqual(picker.run_picker(falso(lento)).status, "cancel")
        self.assertEqual(picker.run_picker(falso(lento, "tk")).status, "cancel")
        with mock.patch.object(picker, "MIN_CANCEL", 30):  # Sem depender da velocidade do computador.
            self.assertEqual(picker.run_picker(falso("import sys; sys.exit(1)")).status, "unavailable")
        sem_tela = ("import sys, time; time.sleep(0.7); "
                    "sys.stderr.write('Gtk-WARNING: Failed to open display'); sys.exit(1)")
        self.assertEqual(picker.run_picker(falso(sem_tela)).status, "unavailable")
        self.assertEqual(picker.run_picker(falso("import sys; sys.exit(3)", "tk")).status, "unavailable")
        self.assertEqual(picker.run_picker(falso("print('')")).status, "unavailable")
        inexistente = PickerCommand("zenity", [os.path.join(tempfile.gettempdir(), "nao-existe-fl")])
        self.assertEqual(picker.run_picker(inexistente).status, "unavailable")

    def test_seletor_que_quebra_ou_devolve_lixo(self):
        # No Windows, abort() pode abrir o relatório de erros e travar a automação.
        quebra = "import os; os._exit(-1073741819)" if os.name == "nt" else "import os; os.abort()"
        self.assertEqual(picker.run_picker(falso(quebra)).status, "unavailable")
        self.assertEqual(picker.run_picker(falso(quebra, "tk")).status, "unavailable")
        enorme = "import sys; sys.stdout.write('x' * 5_000_000)"
        resultado = picker.run_picker(falso(enorme))
        self.assertEqual((resultado.status, len(resultado.path)), ("ok", 5_000_000))
        if os.name != "nt":
            # Bytes que não formam UTF-8 voltam ao mesmo nome de arquivo do disco.
            lixo = "import sys; sys.stdout.buffer.write(b'/tmp/nome-\\xff\\xfe.zip\\n')"
            resultado = picker.run_picker(falso(lixo))
            self.assertEqual(os.fsencode(resultado.path), b"/tmp/nome-\xff\xfe.zip")

    def test_osascript_distingue_cancelar_de_erro(self):
        cancelou = "import sys; sys.stderr.write('execution error: User canceled. (-128)'); sys.exit(1)"
        erro = "import sys; sys.stderr.write('execution error: (-1743)'); sys.exit(1)"
        self.assertEqual(picker.run_picker(falso(cancelou, "osascript")).status, "cancel")
        self.assertEqual(picker.run_picker(falso(erro, "osascript")).status, "unavailable")

    def test_ctrl_c_encerra_o_seletor_sem_esperar_a_janela(self):
        with tempfile.TemporaryDirectory() as temp:
            marca = Path(temp) / "ainda-vivo"
            codigo = f"import time, pathlib; time.sleep(2.5); pathlib.Path({str(marca)!r}).touch()"
            timer = threading.Timer(0.6, _thread.interrupt_main)
            inicio = time.monotonic()
            timer.start()
            try:
                resultado = picker.run_picker(falso(codigo))
            finally:
                timer.cancel()
            self.assertEqual(resultado.status, "interrupted")
            self.assertLess(time.monotonic() - inicio, 2.0)
            time.sleep(2.8)
            self.assertFalse(marca.exists(), "o processo do seletor continuou vivo")

    def test_ctrl_c_nao_depende_do_prazo_do_subprocess(self):
        # No Windows, o Python 3.10 transforma o prazo vencido de communicate ou wait
        # em espera sem fim quando o Ctrl+C chega. A espera do seletor não usa esse caminho.
        original = subprocess.Popen._wait

        def como_no_python_310(processo, timeout):
            return original(processo, None if timeout is not None and timeout < 0 else timeout)

        with mock.patch.object(subprocess.Popen, "_wait", como_no_python_310), \
                mock.patch.object(subprocess.Popen, "communicate",
                                  side_effect=AssertionError("communicate durante a espera do seletor")):
            self.test_ctrl_c_encerra_o_seletor_sem_esperar_a_janela()

    def test_enter_no_terminal_fecha_o_seletor_depois_da_carencia(self):
        linhas = iter([""] * 1000)
        espera = "import time; time.sleep(20)"
        with mock.patch.object(picker, "typed_line", lambda buffer, echo: next(linhas)):
            inicio = time.monotonic()
            resultado = picker.run_picker(falso(espera), keyboard=True)
            tempo = time.monotonic() - inicio
        self.assertEqual(resultado, Pick("interrupted", ""))
        # Um Enter repetido no menu não fecha a janela recém-aberta.
        self.assertGreaterEqual(tempo, picker.GRACE)
        self.assertLess(tempo, picker.GRACE + 3)
        with mock.patch.object(picker, "typed_line", lambda buffer, echo: "/caminho/digitado.zip"):
            self.assertEqual(picker.run_picker(falso(espera), keyboard=True),
                             Pick("interrupted", "/caminho/digitado.zip"))
        with mock.patch.object(picker, "typed_line", lambda buffer, echo: self.fail("teclado lido sem permissão")):
            self.assertEqual(picker.run_picker(falso("print('/a.zip')")), Pick("ok", "/a.zip"))

    def test_tenta_o_proximo_seletor_so_quando_o_anterior_nao_abre(self):
        ok = falso("print('/escolhido.zip')")
        indisponivel = falso("import sys; sys.exit(2)")
        cancelado = falso("import sys, time; time.sleep(0.7); sys.exit(1)")
        self.assertEqual(picker.pick_path(commands=[indisponivel, ok]), Pick("ok", "/escolhido.zip"))
        self.assertEqual(picker.pick_path(commands=[cancelado, ok]).status, "cancel")
        self.assertEqual(picker.pick_path(commands=[]).status, "unavailable")


FALSO_TK = r'''
import os, sys, types
chamadas = []
class TclError(Exception):
    pass
class Tk:
    def __init__(self):
        if os.environ.get("FALHA_TK"):
            raise TclError("sem tela")
    def winfo_pointerxy(self):
        chamadas.append("ponteiro")
        return (-1, -1) if os.environ.get("SEM_PONTEIRO") else (400, 300)
    def __getattr__(self, nome):
        def registrar(*args, **kwargs):
            chamadas.append(nome)
            return 800
        return registrar
def escolher(**opcoes):
    chamadas.append("dialogo:" + str(opcoes.get("initialdir")))
    sys.stderr.write(" ".join(chamadas))
    return os.environ.get("ESCOLHA", "")
filedialog = types.SimpleNamespace(askopenfilename=escolher, askdirectory=escolher)
sys.modules["tkinter"] = types.SimpleNamespace(Tk=Tk, TclError=TclError, filedialog=filedialog)
sys.modules["tkinter.filedialog"] = filedialog
'''


class ScriptDoTk(unittest.TestCase):
    """Executa o script real do Tk com uma biblioteca falsa, inclusive no Windows e no macOS."""

    def executar(self, escolha="", pasta=False, **env):
        comando = [sys.executable, "-I", "-B", "-X", "utf8", "-c", FALSO_TK + picker.TK_SCRIPT,
                   "folder" if pasta else "file", picker.TITLE_ZIP, "/inicio"]
        return subprocess.run(comando, capture_output=True, timeout=30,
                              env={**os.environ, "ESCOLHA": escolha, **env})

    def test_devolve_o_caminho_e_prepara_a_janela_dona(self):
        resultado = self.executar("/tmp/exportação.zip")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stdout, "/tmp/exportação.zip".encode() + b"\0")
        chamadas = resultado.stderr.decode()
        self.assertIn("dialogo:/inicio", chamadas)
        self.assertIn("lift", chamadas)
        if os.name == "nt":
            self.assertIn("ponteiro", chamadas)
            self.assertIn("geometry", chamadas)
            self.assertNotIn("withdraw", chamadas)
            self.assertEqual(self.executar("/x.zip", SEM_PONTEIRO="1").returncode, 0)
        else:
            self.assertIn("withdraw", chamadas)

    def test_cancelar_e_tk_indisponivel(self):
        self.assertEqual(self.executar("").returncode, 1)
        self.assertEqual(self.executar("x", FALHA_TK="1").returncode, 3)
        self.assertEqual(self.executar("/pasta", pasta=True).returncode, 0)


class Downloads(CasoComPasta):
    def test_pasta_de_downloads_traduzida_do_xdg(self):
        casa = self.pasta
        self.assertEqual(desktop.downloads_dir(casa, "linux"), casa)
        (casa / "Downloads").mkdir()
        self.assertEqual(desktop.downloads_dir(casa, "linux"), casa / "Downloads")
        (casa / "Transferências").mkdir()
        (casa / ".config").mkdir()
        (casa / ".config/user-dirs.dirs").write_text(
            '# comentário\nXDG_DOWNLOAD_DIR="$HOME/Transferências"\n', encoding="utf-8")
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": ""}):
            self.assertEqual(desktop.downloads_dir(casa, "linux"), casa / "Transferências")
            self.assertEqual(desktop.downloads_dir(casa, "darwin"), casa / "Downloads")
            (casa / ".config/user-dirs.dirs").write_text('XDG_DOWNLOAD_DIR="$HOME/"\n', encoding="utf-8")
            self.assertEqual(desktop.downloads_dir(casa, "linux"), casa / "Downloads")

    def test_pasta_deste_computador_existe(self):
        pasta = desktop.downloads_dir()
        self.assertTrue(pasta is None or pasta.is_dir(), pasta)

    @unittest.skipIf(sys.platform in ("win32", "darwin"), "só o Linux roda sem sessão gráfica")
    def test_sem_tela_o_navegador_nao_abre_dentro_do_terminal(self):
        with mock.patch.dict(os.environ), mock.patch("webbrowser.open_new_tab") as abrir:
            for nome in ("DISPLAY", "WAYLAND_DISPLAY", "BROWSER"):
                os.environ.pop(nome, None)
            self.assertFalse(desktop.has_display())
            self.assertFalse(desktop.open_in_browser("https://exemplo.invalid"))
            abrir.assert_not_called()


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("osacompile"), "requer o macOS")
class ScriptDoMac(CasoComPasta):
    def test_applescript_compila(self):
        resultado = subprocess.run(["osacompile", "-o", str(self.pasta / "x.scpt"), "-e", picker.APPLESCRIPT],
                                   capture_output=True, text=True, timeout=60)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


if __name__ == "__main__":
    unittest.main()
