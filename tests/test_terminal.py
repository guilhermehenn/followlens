"""Aparência do terminal com e sem cor, Unicode e espaço."""

import io
import os
import re
import unittest
from contextlib import redirect_stderr
from unittest import mock

from apoio import SRC  # noqa: F401 (põe o src no caminho)

from followlens import console, terminal


class Tela(io.StringIO):
    def __init__(self, encoding="utf-8"):
        super().__init__()
        self._encoding = encoding

    @property
    def encoding(self):
        return self._encoding

    def isatty(self):
        return True


class Aparencia(unittest.TestCase):
    def desenhar(self, colunas=80, encoding="utf-8", env=None, **opcoes):
        tela = Tela(encoding)
        ambiente = {"COLUMNS": str(colunas), "TERM": "xterm", "WT_SESSION": "1", **(env or {})}
        with mock.patch.dict(os.environ, ambiente), mock.patch("sys.stdin", Tela("")), redirect_stderr(tela):
            for nome in ("NO_COLOR", "UI_ASCII"):
                if nome not in ambiente:
                    os.environ.pop(nome, None)
            ui = terminal.Terminal(output=tela, **opcoes)
            ui.banner()
            with mock.patch("builtins.input", lambda: ""):
                ui.menu()
            ui.guide()
            ui.warn("Um aviso comprido o bastante para precisar de mais de uma linha em qualquer largura de terminal.")
            ui.error("Deu errado.", "Faça isto para resolver o problema e depois tente outra vez, com calma.")
            ui.box("ok", "✓ Pronto", ["linha", "caminho/" * 20])
        return tela.getvalue()

    def test_linhas_cabem_na_largura(self):
        for colunas in (200, 80, 60, 50, 40):
            with self.subTest(colunas=colunas):
                texto = re.sub(r"\x1b\[[0-9;]*m", "", self.desenhar(colunas))
                longas = [linha for linha in texto.splitlines()
                          if terminal.text_width(linha) > min(colunas, 80) and "https://" not in linha
                          and "arraste o ZIP" not in linha]
                self.assertEqual(longas, [])
                self.assertEqual("╭" in texto, colunas >= 50)

    def test_caixas_tem_as_bordas_alinhadas(self):
        texto = re.sub(r"\x1b\[[0-9;]*m", "", self.desenhar())
        caixas = [linha for linha in texto.splitlines() if linha.strip()[:1] in tuple("╭│╰")]
        self.assertGreater(len(caixas), 10)
        self.assertEqual({terminal.text_width(linha) for linha in caixas}, {78})

    def test_cor_so_quando_o_terminal_aceita(self):
        self.assertIn("\x1b[32m", self.desenhar())
        for opcoes in ({"no_color": True}, {"plain": True}, {"env": {"NO_COLOR": "1"}}, {"env": {"TERM": "dumb"}}):
            with self.subTest(opcoes=opcoes):
                self.assertNotIn("\x1b", self.desenhar(**opcoes))

    def test_simbolos_para_cada_terminal(self):
        self.assertTrue(self.desenhar(encoding="ascii", no_color=True).lstrip().startswith("+--"))
        self.assertIn("+--", self.desenhar(env={"UI_ASCII": "1"}, no_color=True))
        classico = {"WT_SESSION": "", "TERM_PROGRAM": ""}
        with mock.patch.object(terminal.os, "name", "nt"), mock.patch.object(terminal, "is_terminal", lambda _: True):
            self.assertIn("┌─", self.desenhar(env=classico, no_color=True))
            self.assertIn("╭─", self.desenhar(no_color=True))

    def test_caminho_malicioso_nao_controla_a_tela(self):
        self.assertEqual(terminal.safe_text("a\x1b[2Jb\u202ec\n"), "a?[2Jb?c?")


class Console(unittest.TestCase):
    def test_linha_montada_tecla_a_tecla(self):
        tela, linha = [], []
        self.assertIsNone(console.feed_keys("C:\\y\bx.zip", linha, tela.append))
        self.assertEqual("".join(linha), "C:\\x.zip")
        self.assertIsNone(console.feed_keys(["\xe0", "K", "\x00", "H", "\x1b", "\x03"], linha, tela.append))
        self.assertEqual(console.feed_keys(["\r"], linha, tela.append), "C:\\x.zip")
        self.assertEqual((linha, tela[-1]), ([], "\r\n"))
        self.assertEqual(console.feed_keys(["\b", "\n"], [], None), "")

    def test_modos_do_console_nunca_falham(self):
        with console.clicks_ignored(), console.ansi_colors(False) as cores:
            self.assertFalse(cores)
        with console.ansi_colors(True) as cores:
            self.assertIsInstance(cores, bool)

    def test_arquivo_nao_e_terminal(self):
        with open(os.devnull) as nulo:
            self.assertFalse(console.is_terminal(nulo))
        self.assertFalse(console.is_terminal(None))


if __name__ == "__main__":
    unittest.main()
