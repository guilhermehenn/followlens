"""Proteções prometidas no SECURITY.md: limites, arquivos maliciosos e gravação interrompida."""

import errno
import stat
import subprocess
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from apoio import PASTA_OFICIAL, CasoComPasta, exportacao, seguido, seguidor

from followlens import desktop, reader, report
from followlens.demo import sample
from followlens.model import ReportError


class Leitura(CasoComPasta):
    def recusado(self, trecho, funcao, *args):
        with self.assertRaises(ReportError) as erro:
            funcao(*args)
        self.assertIn(trecho, erro.exception.cause)

    def test_zip_com_senha(self):
        caminho = self.zip(exportacao())
        dados = bytearray(caminho.read_bytes())
        for marca, campo in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            inicio = dados.find(marca)
            while inicio >= 0:
                dados[inicio + campo] |= 1
                inicio = dados.find(marca, inicio + 4)
        caminho.write_bytes(dados)
        self.recusado("protegido por senha", reader.analyze, caminho)

    def test_listas_que_viram_gigabytes_na_memoria(self):
        bomba = b'{"meta":[' + b"[{}]," * 1_100_000 + b'[{}]],"close_friends":["a"]}'
        caminho = self.zip({"close_friends.json": bomba})
        self.assertLess(caminho.stat().st_size, 1_000_000)
        self.recusado("passa do limite", reader.analyze, caminho)

    def test_limite_somado_das_listas(self):
        lista = self.pasta / "close_friends.json"
        lista.write_text('["amiga", "amigo"]', encoding="utf-8")
        parte = reader.Part("close_friends", 1, lista)
        self.assertEqual(list(reader.load_part(parte, None, reader.ReadBudget())), ["amiga", "amigo"])
        self.recusado("no total", lambda: list(reader.load_part(parte, None, reader.ReadBudget(remaining=10))))

    def test_zip_que_aponta_para_fora_dele(self):
        caminho = self.zip(exportacao())
        with mock.patch.object(zipfile.ZipFile, "open", side_effect=OSError(errno.EINVAL, "offset")):
            self.recusado("ler o ZIP", reader.analyze, caminho)
        with mock.patch.object(zipfile.ZipFile, "open", side_effect=OSError(errno.EIO, "disco")), \
                self.assertRaises(OSError):
            reader.analyze(caminho)

    def test_arquivo_do_onedrive_nao_e_link(self):
        for marca, link in ((0x9000601A, False), (0xA0000003, True), (0, False)):  # OneDrive, junção, comum
            with self.subTest(marca=hex(marca)):
                info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400, st_reparse_tag=marca)
                self.assertIs(reader.is_link(info), link)
        self.assertTrue(reader.is_link(SimpleNamespace(st_mode=stat.S_IFLNK)))

    def test_nome_so_no_titulo(self):
        dados = {"followers.json": [], "following.json": {"relationships_following": [
            {"title": "so_no_titulo", "string_list_data": [{"timestamp": 1735689600}]}]}}
        self.assertEqual(list(reader.analyze(self.zip(dados)).lists["following"]), ["so_no_titulo"])

    def test_parcial_quando_so_seguindo_tem_registro_invalido(self):
        dados = {"followers.json": [seguidor("a")], "following.json": {"relationships_following": [
            seguido("b"), {"title": "??", "string_list_data": []}]}}
        resultado = self.analisar(self.zip(dados))
        for trecho in ("Seguidores: 1\n", "Seguindo: 1*", "Conexões mútuas: 0*"):
            self.assertIn(trecho, resultado.stdout)


class Gravacao(CasoComPasta):
    def test_falha_no_meio_nao_deixa_relatorio_pela_metade(self):
        def quebra(out, *_):
            out.write("<!doctype html>")
            raise OSError(errno.ENOSPC, "cheio")

        with mock.patch.object(report, "write_html", quebra), self.assertRaises(OSError):
            report.save_report(self.pasta, sample(), None, "", None, None)
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_nome_de_pasta_do_zip_nao_vira_html(self):
        caminho = self.pasta / "instagram.zip"
        with zipfile.ZipFile(caminho, "w") as arquivo:
            arquivo.writestr("<img src=x onerror=alert(1)>/" + PASTA_OFICIAL + "close_friends.json", '["a"]')
            arquivo.writestr("outra/close_friends.json", '["b"]')
        self.assertEqual(self.analisar(caminho).returncode, 0)
        html = self.saida.read_text(encoding="utf-8")
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", html)
        self.assertNotIn("<img", html)


class Navegador(unittest.TestCase):
    """Um caminho com acento chega inteiro ao sistema, sem virar endereço."""

    arquivo = Path.cwd() / "João" / "relatório.html"

    def setUp(self):
        tela = mock.patch.object(desktop, "has_display", lambda: True)
        tela.start()
        self.addCleanup(tela.stop)

    def test_windows_recebe_o_caminho(self):
        with mock.patch.object(desktop.sys, "platform", "win32"), \
                mock.patch.object(desktop.os, "startfile", create=True) as abrir:
            self.assertTrue(desktop.open_in_browser(self.arquivo))
            abrir.assert_called_once_with(self.arquivo)
            abrir.side_effect = OSError("sem programa")
            self.assertFalse(desktop.open_in_browser(self.arquivo))

    def test_mac_usa_o_open(self):
        for codigo in (0, 1):
            with self.subTest(codigo=codigo), mock.patch.object(desktop.sys, "platform", "darwin"), \
                    mock.patch.object(desktop.subprocess, "run",
                                      return_value=subprocess.CompletedProcess([], codigo)) as abrir:
                self.assertIs(desktop.open_in_browser(self.arquivo), codigo == 0)
                self.assertEqual(abrir.call_args.args[0], ["/usr/bin/open", self.arquivo])

    def test_linux_recebe_o_endereco(self):
        with mock.patch.object(desktop.sys, "platform", "linux"), \
                mock.patch.object(desktop.webbrowser, "open_new_tab", return_value=True) as abrir:
            self.assertTrue(desktop.open_in_browser(self.arquivo))
            abrir.assert_called_once_with(self.arquivo.as_uri())


if __name__ == "__main__":
    unittest.main()
