"""Linha de comando: opções, códigos de saída e o arquivo de exemplo."""

import base64
import hashlib
import os
import re
import subprocess
import sys
import unittest

from apoio import SRC, CasoComPasta, Relatorio, executar

from followlens import __version__

EXEMPLO = "FollowLens-Exemplo.html"


class LinhaDeComando(CasoComPasta):
    def rodar(self, *args, status=0, **opcoes):
        resultado = executar(*args, cwd=self.pasta, **opcoes)
        self.assertEqual(resultado.returncode, status, resultado.stdout + resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertNotIn("\033", resultado.stdout + resultado.stderr)
        return resultado

    def arquivos(self):
        return sorted(caminho.name for caminho in self.pasta.iterdir())

    def test_versao_e_ajuda(self):
        self.assertEqual(self.rodar("--versao").stdout.strip(), f"FollowLens {__version__}")
        ajuda = self.rodar("--ajuda").stdout
        self.assertTrue(ajuda.startswith("uso: followlens"), ajuda)
        for opcao in ("--demo", "--abrir", "--pasta", "--fuso", "--como-exportar", "--simples", "--sem-cor"):
            self.assertIn(opcao, ajuda)
        self.assertEqual(self.arquivos(), [])

    def test_como_exportar_mostra_o_passo_a_passo(self):
        texto = self.rodar("--como-exportar").stdout
        for trecho in ("https://accountscenter.instagram.com/", "“Desde o início”", "“JSON”", "“Iniciar exportação”"):
            self.assertIn(trecho, texto)

    def test_sem_origem_e_sem_terminal_explica_o_que_falta(self):
        for args in ((), ("--abrir",), ("-o", "teste.html")):
            for entrada in (subprocess.DEVNULL, subprocess.PIPE):
                with self.subTest(args=args, entrada=entrada):
                    self.assertIn("Falta o ZIP", self.rodar(*args, status=1, stdin=entrada).stderr)
        self.assertEqual(self.arquivos(), [])

    def test_exemplo_nao_tem_link_para_perfis(self):
        resultado = self.rodar("--demo", "-o", "Meu relatório.html")
        self.assertIn("Exemplo pronto", resultado.stdout)
        self.assertIn("Meu relatório.html", resultado.stdout)
        html = (self.pasta / "Meu relatório.html").read_text(encoding="utf-8")
        pagina = Relatorio(html)
        self.assertEqual([len(linhas) for linhas in pagina.listas.values()], [166, 42, 36, 5])
        self.assertFalse([links for linhas in pagina.listas.values() for _, links in linhas if links])
        self.assertIn('data-links="off"', html)
        self.assertIn(f'content="FollowLens {__version__}"', html)

    def test_relatorio_so_executa_o_proprio_codigo(self):
        self.rodar("--demo")
        html = (self.pasta / EXEMPLO).read_text(encoding="utf-8")
        for tag in ("style", "script"):
            self.assertEqual(html.count(f"<{tag}>"), 1)
            conteudo = html.partition(f"<{tag}>")[2].partition(f"</{tag}>")[0]
            soma = base64.b64encode(hashlib.sha256(conteudo.encode("utf-8")).digest()).decode("ascii")
            self.assertIn(f"{tag}-src 'sha256-{soma}'", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotRegex(html, r'\sstyle="|\son[a-z]+="|(?:src|@import)[=(\s]+["\']?https?:')
        enderecos = set(re.findall(r'href="(https?://[^/"]+)', html))
        self.assertEqual(enderecos, {"https://accountscenter.instagram.com"})

    def test_nunca_substitui_um_arquivo(self):
        for nome in (EXEMPLO, "outro.html"):
            (self.pasta / nome).write_bytes(b"anterior")
        self.rodar("--demo")
        self.assertIn("Já existe", self.rodar("--demo", "-o", "outro.html", status=1).stderr)
        self.assertEqual((self.pasta / EXEMPLO).read_bytes(), b"anterior")
        self.assertEqual((self.pasta / "outro.html").read_bytes(), b"anterior")
        self.assertEqual(self.arquivos(), ["FollowLens-Exemplo-2.html", EXEMPLO, "outro.html"])

    def test_opcoes_invalidas_saem_com_2_e_explicam_em_portugues(self):
        for args, trecho in (
            (("--xis",), "opção desconhecida: --xis"),
            (("--data",), "falta o valor de --data"),
            (("--demo=1",), "--demo não recebe um valor"),
            (("--demo", "x.zip"), "--demo sem ZIP"),
            (("--demo", "--pasta"), "--demo sem ZIP"),
            (("--demo", "--data", "2026-05-16"), "--demo sem ZIP"),
            (("--pasta", "."), "não os dois"),
            (("--demo", "--fuso=+14:01"), "fuso"),
            (("--demo", "--fuso", "-14:01"), "fuso"),
            (("--data", "2026-02-29", "."), "data"),
            (("--data=", "."), "data"),
            (("--usuario=", "."), "usuário"),
            (("--usuario", "../x", "."), "usuário"),
            (("",), "vazio"), (("   ",), "vazio"),
            (("--demo", "-o", "pasta.html/"), ".html"),
            (("--demo", "-o", "pasta.html" + os.sep), ".html"),
        ):
            with self.subTest(args=args):
                erro = self.rodar(*args, status=2).stderr
                self.assertIn(trecho, erro)
                self.assertNotRegex(erro, r"argument|expected|unrecognized")
        self.assertEqual(self.arquivos(), [])

    def test_destino_invalido_sai_com_1(self):
        for destino, trecho in (("outro.txt", ".html"), ("ausente/x.html", "pasta de destino")):
            with self.subTest(destino=destino):
                self.assertIn(trecho, self.rodar("--demo", "-o", destino, status=1).stderr)
        self.assertEqual(self.arquivos(), [])

    def test_fuso_negativo_com_espaco_ou_igual(self):
        self.rodar("--demo", "--fuso", "-03:00", "-o", "a.html")
        self.rodar("--demo", "--fuso=-03:00", "-o", "b.html")
        self.assertEqual((self.pasta / "a.html").read_bytes(), (self.pasta / "b.html").read_bytes())

    def test_controles_nao_chegam_ao_terminal(self):
        erro = self.rodar("--opcao\x1b[31m\ntexto\u202e", status=2).stderr
        self.assertNotIn("\u202e", erro)
        self.assertNotIn("\ntexto", erro)

    def test_datas_com_ano_de_quatro_digitos(self):
        (self.pasta / "close_friends.json").write_text("[]", encoding="utf-8")
        resultado = self.rodar(".", "--data", "0001-12-01", "-o", "cedo.html")
        self.assertIn("exportação de 01/12/0001", resultado.stdout)
        self.assertIn('datetime="0001-12-01"', (self.pasta / "cedo.html").read_text(encoding="utf-8"))

    def test_sem_data_conhecida_usa_o_dia_da_geracao(self):
        (self.pasta / "close_friends.json").write_text("[]", encoding="utf-8")
        self.assertIn("gerado em", self.rodar(".", "-o", "hoje.html").stdout)

    @unittest.skipUnless(os.name == "posix", "pipe fechado no POSIX")
    def test_pipe_fechado_encerra_sem_ruido(self):
        leitura, escrita = os.pipe()
        os.close(leitura)
        with os.fdopen(escrita, "wb") as saida:
            for opcao in ("--demo", "--ajuda", "--versao"):
                with self.subTest(opcao=opcao):
                    resultado = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(SRC), opcao],
                                               cwd=self.pasta, stdout=saida, stderr=subprocess.PIPE,
                                               stdin=subprocess.DEVNULL, timeout=30)
                    self.assertEqual((resultado.returncode, resultado.stderr), (1, b""))


if __name__ == "__main__":
    unittest.main()
