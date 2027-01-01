"""O caminho de quem abre o atalho: menu, janela, erros, guia e abertura do relatório."""

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from apoio import CasoComPasta, exportacao

from followlens import app, cli, desktop, report
from followlens.guide import EXPORT_URL
from followlens.picker import Pick


class Tela(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True


class Menu(CasoComPasta):
    def setUp(self):
        super().setUp()
        self.abertos = []
        self.navegador_abre = True
        for alvo, valor in (("has_display", lambda: True), ("open_in_browser", self._abrir)):
            troca = mock.patch.object(app, alvo, valor)
            troca.start()
            self.addCleanup(troca.stop)

    def _abrir(self, endereco):
        self.abertos.append(endereco)
        return self.navegador_abre

    def rodar(self, teclas, *args, janelas=(), env=None):
        """Digita as teclas e simula a resposta de cada janela de escolha."""
        janelas = iter(janelas)
        self.pedidos = []

        def janela(folder, start, keyboard):
            self.pedidos.append((folder, start))
            resposta = next(janelas)
            if isinstance(resposta, BaseException):
                raise resposta
            return resposta

        tela, erros = Tela(), Tela()
        anterior = os.getcwd()
        os.chdir(self.pasta)
        try:
            with mock.patch.object(app, "pick_path", janela), mock.patch("sys.stdin", Tela(teclas)), \
                    mock.patch.dict(os.environ, {"COLUMNS": "80", "NO_COLOR": "1", **(env or {})}), \
                    redirect_stdout(tela), redirect_stderr(erros):
                self.codigo = cli.main(list(args))
        finally:
            os.chdir(anterior)
        return tela.getvalue() + erros.getvalue()

    def relatorios(self):
        return sorted(self.pasta.rglob("*.html"))

    def test_sair_e_opcao_invalida(self):
        tela = self.rodar("9\nx\n0\n")
        self.assertEqual(self.codigo, 0)
        self.assertEqual(tela.count("Opção inválida"), 2)
        self.assertEqual(tela.count("O que você quer fazer?"), 3)
        self.assertEqual(tela.count("suas conexões do Instagram"), 1)
        self.assertEqual(self.relatorios(), [])

    def test_fim_da_entrada_vale_como_sair(self):
        self.rodar("")
        self.assertEqual(self.codigo, 0)

    def test_guia_abre_a_pagina_do_instagram_so_com_enter(self):
        for opcao in ("3", "?"):
            self.rodar(f"{opcao}\n0\n0\n")
            self.assertEqual(self.abertos, [])
        tela = self.rodar("3\n\n0\n")
        self.assertEqual(self.abertos, [EXPORT_URL])
        for trecho in ("Como exportar do Instagram", "“Seguidores e seguindo”", "“Desde o início”", "Página aberta"):
            self.assertIn(trecho, " ".join(tela.split()))
        self.assertEqual(tela.count("O que você quer fazer?"), 2)

    def test_exemplo_abre_com_enter_e_repete_se_o_navegador_falhar(self):
        self.navegador_abre = False
        tela = self.rodar("4\n\n\n0\n")
        self.assertEqual(self.codigo, 0)
        self.assertEqual(len(self.abertos), 2)
        self.assertEqual(tela.count("O navegador não abriu"), 2)
        self.assertEqual(len(self.relatorios()), 1)
        self.assertEqual(self.abertos[0], self.relatorios()[0])

    def test_zip_escolhido_na_janela_e_pasta_lembrada(self):
        origem = self.zip(exportacao())
        tela = self.rodar("1\nr\n\n0\n", janelas=[Pick("ok", str(origem)), Pick("cancel")])
        self.assertIn("Relatório pronto", tela)
        self.assertIn("@conta.teste · exportação de 03/02/2025", tela)
        self.assertIn(str(self.pasta), tela)
        self.assertEqual(self.pedidos[0], (False, desktop.downloads_dir()))
        self.assertEqual(self.pedidos[1], (False, self.pasta))

    def test_zip_arrastado_direto_para_o_menu(self):
        origem = self.zip(exportacao())
        for texto in (str(origem), f'"{origem}"', f"& '{origem}'", origem.as_uri()):
            with self.subTest(texto=texto):
                self.assertIn("Relatório pronto", self.rodar(f"{texto}\n0\n"))
        self.assertEqual(len(self.relatorios()), 4)

    @unittest.skipUnless(os.name == "posix", "escape do terminal POSIX")
    def test_caminho_com_escapes_do_terminal(self):
        pasta = self.pasta / "Exemplo (1)"
        pasta.mkdir()
        (pasta / "close_friends.json").write_text('["amiga"]', encoding="utf-8")
        self.assertIn("Relatório pronto", self.rodar("Exemplo\\ \\(1\\)\n0\n"))
        literal = self.pasta / r"Exemplo\ \(1\)"
        literal.mkdir()
        (literal / "close_friends.json").write_text('["amiga"]', encoding="utf-8")
        self.rodar(literal.name + "\n0\n")
        self.assertEqual(len(list(literal.glob("*.html"))), 1)

    def test_janela_que_nao_abre_pede_o_caminho(self):
        origem = self.extraida(exportacao())
        for resposta in (Pick("unavailable"), Pick("interrupted")):
            with self.subTest(resposta=resposta):
                tela = self.rodar(f"2\n{origem}\n0\n", janelas=[resposta])
                self.assertIn("Arraste o ZIP ou a pasta para cá", tela)
                self.assertIn("Relatório pronto", tela)
                self.assertTrue(self.pedidos[0][0])
        tela = self.rodar("2\n\n0\n", janelas=[Pick("unavailable")])
        self.assertEqual(tela.count("O que você quer fazer?"), 2)

    def test_caminho_digitado_com_a_janela_aberta(self):
        origem = self.zip(exportacao())
        tela = self.rodar("1\n0\n", janelas=[Pick("interrupted", str(origem))])
        self.assertIn("Relatório pronto", tela)
        self.assertNotIn("cole o caminho", tela)

    def test_caminho_vazio_nao_vira_a_pasta_atual(self):
        self.extraida(exportacao())
        tela = self.rodar('""\n1\n""\n1\n\n0\n', janelas=[Pick("unavailable"), Pick("interrupted", " ")])
        self.assertIn("Opção inválida", tela)
        self.assertEqual(self.codigo, 0)
        self.assertEqual(self.relatorios(), [])

    def test_caminho_da_janela_e_usado_como_veio(self):
        origem = self.pasta / "Instagram "
        if os.name == "nt":
            self.skipTest("o Windows não aceita espaço no fim do nome")
        origem.mkdir()
        (origem / "close_friends.json").write_text('["amiga"]', encoding="utf-8")
        self.assertIn("Relatório pronto", self.rodar("2\n0\n", janelas=[Pick("ok", str(origem))]))

    def test_erro_volta_ao_menu_com_o_que_fazer(self):
        ruim = self.pasta / "ruim.zip"
        ruim.write_bytes(b"incompleto")
        tela = self.rodar(f"{ruim}\n{self.pasta / 'nao-existe.zip'}\n0\n")
        self.assertEqual(self.codigo, 0)
        self.assertEqual(tela.count("Não deu certo"), 2)
        self.assertEqual(tela.count("O que fazer:"), 2)
        self.assertIn("Confira se o download terminou", tela)
        self.assertEqual(tela.count("O que você quer fazer?"), 3)

    def test_ctrl_c_sai_com_130(self):
        self.assertIn("Interrompido", self.rodar("1\n", janelas=[KeyboardInterrupt()]))
        self.assertEqual(self.codigo, 130)

    def test_lista_escolhida_le_so_a_pasta_dela(self):
        origem = self.extraida(exportacao())
        lista = origem / "connections/followers_and_following/followers_1.json"
        extra = lista.parent / "copia"
        extra.mkdir()
        (extra / "followers_2.json").write_text(json.dumps(["intruso"]), encoding="utf-8")
        tela = self.rodar("1\n0\n", janelas=[Pick("ok", str(lista))])
        self.assertIn("Vou ler todas as que estão na mesma pasta", tela)
        (relatorio,) = self.relatorios()
        self.assertNotIn("intruso", relatorio.read_text(encoding="utf-8"))

    def test_lista_solta_em_outra_pasta_e_recusada(self):
        (self.pasta / "followers_1.json").write_text("[]", encoding="utf-8")
        tela = self.rodar("1\n0\n", janelas=[Pick("ok", str(self.pasta / "followers_1.json"))])
        self.assertIn("fora da pasta da exportação", tela)

    def test_arrastar_sobre_o_atalho_so_segura_a_janela_se_algo_falhar(self):
        origem = self.zip(exportacao())
        for abre, espera, segura in ((True, "1", False), (False, "1", True), (False, "", False)):
            with self.subTest(abre=abre, espera=espera):
                self.navegador_abre = abre
                tela = self.rodar("\n", "--abrir", "--", str(origem), env={"FOLLOWLENS_WAIT": espera})
                self.assertEqual(self.codigo, 0)
                self.assertEqual("Enter fecha esta janela" in tela, segura)

    def test_pasta_pela_linha_de_comando(self):
        origem = self.extraida(exportacao())
        self.rodar("", "--pasta", janelas=[Pick("ok", str(origem))])
        self.assertTrue(self.pedidos[0][0])
        self.rodar("", "--pasta", janelas=[Pick("cancel")])
        self.assertEqual(self.codigo, 0)
        self.assertEqual(len(self.relatorios()), 1)

    def test_pasta_sem_permissao_usa_outra_e_avisa(self):
        origem = self.zip(exportacao())
        destino = self.pasta / "Downloads"
        destino.mkdir()
        original = report.create_file

        def criar(caminho, numbered):
            if caminho.parent == self.pasta:
                raise PermissionError(13, "negado")
            return original(caminho, numbered)

        with mock.patch.object(report, "create_file", criar), mock.patch.object(app, "downloads_dir", lambda: destino):
            tela = self.rodar(f"{origem}\n0\n")
        self.assertIn("não aceita gravação", tela)
        self.assertEqual(self.relatorios(), [destino / "FollowLens-conta.teste-2025-02-03.html"])


if __name__ == "__main__":
    unittest.main()
