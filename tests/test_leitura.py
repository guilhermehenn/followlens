"""Leitura da exportação e conteúdo do relatório, de ponta a ponta."""

import json
import os
import unittest
import zipfile
from datetime import datetime
from urllib.parse import urlsplit

from apoio import LISTAS, CasoComPasta, Relatorio, amigo, executar, exportacao, seguido, seguidor


class Leitura(CasoComPasta):
    def conferir(self, origem, seguem, sigo, amigos, pendentes=()):
        resultado = self.analisar(origem)
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        html = self.saida.read_text(encoding="utf-8")
        self.assertNotIn("nao-incluir.invalid", html)
        pagina = Relatorio(html)
        for lista, usuarios in zip(LISTAS, (seguem, sigo, amigos, pendentes), strict=True):
            linhas = pagina.listas[lista]
            self.assertCountEqual([usuario for usuario, _ in linhas], usuarios, lista)
            self.assertEqual([perfil[0] for perfil in pagina.perfis[lista]], [usuario for usuario, _ in linhas], lista)
            for usuario, (link,) in linhas:
                url = urlsplit(link["href"])
                self.assertEqual((url.scheme, url.netloc, url.path), ("https", "www.instagram.com", f"/{usuario}/"))
                self.assertFalse(url.query or url.fragment)
                self.assertEqual((link["target"], link["rel"]), ("_blank", "noopener noreferrer"))
        return pagina

    def test_arquivo_oficial_e_amigos_independentes(self):
        dados = exportacao()
        dados["blocked_profiles.json"] = {"relationships_blocked_users": [seguidor("so_bloqueado")]}
        dados["removed_suggestions.json"] = b"arquivo irrelevante, sequer e JSON"
        pagina = self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"],
                               ["em.comum", "outro_perfil"])
        self.assertIn("Ações & Cia", "".join(pagina.texto))
        self.assertNotIn("so_bloqueado", self.saida.read_text(encoding="utf-8"))

    def test_pasta_variantes_de_estrutura_e_datas_ausentes(self):
        dados = {
            "followers.json": {"relationships_followers": [seguidor("beta", None)]},
            "following.json": [{"string_list_data": [
                {"href": "https://www.instagram.com/_u/gama/"}
            ]}],
            "close_friends.json": {"relationships_close_friends": [seguidor("delta", None)]},
        }
        self.conferir(self.extraida(dados), ["beta"], ["gama"], ["delta"])

    def test_partes_duplicatas_e_maiusculas(self):
        dados = exportacao()
        dados["followers_2.json"] = [seguidor("AMOSTRA_1"), seguidor("AMOSTRA_2"), seguidor("beta")]
        dados["following.json"]["relationships_following"].extend([seguido("teste"), seguido("teste")])
        dados["close_friends.json"].append(amigo("em.comum"))
        self.conferir(self.zip(dados), ["amostra_1", "beta"], ["teste"],
                      ["em.comum", "outro_perfil"])

    def test_somente_mutuos_e_amigos_vazios(self):
        dados = {"followers_1.json": [seguidor("igual")],
                 "following.json": {"relationships_following": [seguido("igual")]},
                 "close_friends.json": []}
        self.conferir(self.zip(dados), [], [], [])

    def test_amigos_ausentes(self):
        dados = exportacao()
        del dados["close_friends.json"]
        self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"], [])

    def test_ausencia_de_seguidores_preserva_so_amigos(self):
        dados = exportacao()
        del dados["followers_1.json"]
        self.conferir(self.zip(dados), [], [], ["em.comum", "outro_perfil"])

    def test_lacuna_na_numeracao_impede_comparacao_incompleta(self):
        dados = exportacao()
        dados["followers_3.json"] = [seguidor("terceira_parte")]
        self.conferir(self.zip(dados), [], [], ["em.comum", "outro_perfil"])

    def test_sem_dados_suficientes_para_qualquer_lista(self):
        self.recusar(self.zip({"followers_1.json": [seguidor("amostra")]}), "dados suficientes")

    def test_nome_com_marcacao_e_exibido_como_texto(self):
        nome = "<teste-qa>Café & chá</teste-qa>"
        dados = exportacao()
        dados["close_friends.json"] = [amigo("perfil_qa", nome)]
        pagina = self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"], ["perfil_qa"])
        self.assertNotIn("teste-qa", pagina.tags)
        self.assertIn(nome, "".join(pagina.texto))

    def test_caminho_que_nao_existe(self):
        self.recusar(self.pasta / "ausente.zip", "Não há nada neste caminho")

    def test_zip_invalido(self):
        zip_ruim = self.pasta / "incompleto.zip"
        zip_ruim.write_bytes(b"zip incompleto")
        self.recusar(zip_ruim, "ler o ZIP")

    def test_json_invalido(self):
        self.recusar(self.zip({"followers_1.json": b"[{", "following.json": b'{"incompleto":'}), "JSON inválido")

    def test_nao_sobrescreve_arquivo_existente(self):
        original = b"arquivo local que precisa ser preservado"
        self.saida.write_bytes(original)
        self.analisar(self.zip(exportacao()))
        self.assertEqual(self.saida.read_bytes(), original)

    def test_nome_automatico_numera_as_copias_e_protege_o_arquivo(self):
        origem = self.zip(exportacao())
        for sufixo in ("", "-2"):
            resultado = executar(origem, cwd=self.pasta)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            arquivo = self.pasta / f"FollowLens-conta.teste-2025-02-03{sufixo}.html"
            texto = arquivo.read_text(encoding="utf-8")
            self.assertIn("<h1 tabindex=\"-1\">@conta.teste</h1>", texto)
            self.assertIn("Exportação de <time datetime=\"2025-02-03\">3 fev 2025</time>", texto)
            if os.name == "posix":
                self.assertEqual(arquivo.stat().st_mode & 0o077, 0)

    def test_duas_contas_nao_se_misturam(self):
        origem = self.zip(exportacao())
        with zipfile.ZipFile(origem, "a") as z:
            z.writestr("outra/connections/followers_and_following/followers_1.json", "[]")
        self.recusar(origem, "mais de uma pasta")

    def test_pasta_oficial_tem_prioridade_sobre_listas_soltas(self):
        origem = self.zip(exportacao())
        with zipfile.ZipFile(origem, "a") as z:
            z.writestr("outro/followers_1.json", json.dumps([seguidor("nao-incluir.invalid")]))
            z.writestr("outro/following.json", "[]")
        pagina = self.conferir(origem, ["amostra_1"], ["amostra_2"], ["em.comum", "outro_perfil"])
        self.assertIn("só a pasta connections/followers_and_following. 2 listas de outras pastas ficaram de fora",
                      "".join(pagina.texto))

    def test_arquivo_solto_orienta_para_a_exportacao(self):
        for nome, trecho in (("followers_1.html", "só JSON"), ("followers_1.json", "só uma das listas"),
                             ("FollowLens-conta.html", "não é a exportação"), ("notas.json", "não é a exportação")):
            with self.subTest(nome=nome):
                arquivo = self.pasta / nome
                arquivo.write_text("[]", encoding="utf-8")
                self.recusar(arquivo, trecho)

    def test_exportacao_em_html_orienta_para_json(self):
        resultado = self.recusar(self.zip({"followers_1.html": b"<html></html>"}), "só JSON")
        self.assertIn("“Desde o início”", resultado.stderr)

    def test_rotulos_ptbr_e_codificacao(self):
        dados = exportacao()
        dados["close_friends.json"] = [{"label_values": [
            {"label": "Nome de usuário", "value": "@Alfa"},
            {"label": "Nome", "value": "Ações e café".encode().decode("latin1")},
        ]}]
        dados["followers_1.json"] = b"\xef\xbb\xbf" + json.dumps(dados["followers_1.json"]).encode()
        pagina = self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"], ["alfa"])
        self.assertIn("Ações e café", "".join(pagina.texto))

    def test_contas_invalidas_e_campo_url_externo(self):
        dados = exportacao()
        dados["close_friends.json"] += [
            amigo("../outro"), amigo(".."), amigo("fora/da/lista"),
            {"string_list_data": [{"href": "https://instagram.com.outro.invalid/alguem"}]},
        ]
        pagina = self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"],
                               ["em.comum", "outro_perfil"])
        self.assertIn("parcial", "".join(pagina.texto).lower())

    def test_dados_parecidos_com_marcadores(self):
        dados = exportacao()
        nome = "{{JS}} {{FONT_NORMAL}} {{SECTIONS}}"
        dados["close_friends.json"] = [amigo("teste", nome)]
        pagina = self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"], ["teste"])
        self.assertIn(nome, "".join(pagina.texto))

    def test_caminho_invalido_no_zip(self):
        origem = self.zip(exportacao())
        with zipfile.ZipFile(origem, "a") as z:
            z.writestr("../followers_2.json", "[]")
        self.recusar(origem, "caminho inválido")
        self.assertFalse((self.pasta.parent / "followers_2.json").exists())

    def test_conta_data_e_fuso_configuraveis(self):
        origem = self.extraida(exportacao())
        resultado = self.analisar(origem, "--usuario", "@Outra.conta", "--data", "2025-04-17", "--fuso=-03:00")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        pagina = self.saida.read_text(encoding="utf-8")
        self.assertIn("<title>FollowLens · @outra.conta · 17/04/2025</title>", pagina)
        self.assertIn('datetime="2024-12-31"', pagina)

    def test_pendentes_enviados_separados_dos_recebidos_e_recentes(self):
        dados = exportacao()
        pedido = amigo("na_espera", "João da Silva")
        pedido["timestamp"] = 1735689600
        dados["pending_follow_requests.json"] = [pedido]
        dados["recent_follow_requests.json"] = [pedido, amigo("ja_resolvido")]
        dados["follow_requests_you've_received.json"] = amigo("recebido_so")
        pagina = self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"],
                               ["em.comum", "outro_perfil"], ["na_espera"])
        texto = self.saida.read_text(encoding="utf-8")
        self.assertIn("João da Silva", "".join(pagina.texto))
        self.assertIn('datetime="2024-12-31T21:00:00-03:00"', texto)
        self.assertNotIn("recebido_so", texto)
        self.assertNotIn("ja_resolvido", texto)

    def test_pedido_unico_com_objeto_sem_nome(self):
        self.conferir(self.zip({"pending_follow_requests.json": amigo("aguarda")}), [], [], [], ["aguarda"])

    def test_pendentes_antigos_em_pasta(self):
        dados = {"pending_follow_requests.json": {
            "relationships_follow_requests_sent": [seguidor("antes", None), seguido("outra_conta")]
        }}
        self.conferir(self.extraida(dados), [], [], [], ["antes", "outra_conta"])

    def test_pendentes_ausentes_nao_sao_estimados_pelos_recentes(self):
        dados = exportacao()
        dados["recent_follow_requests.json"] = [amigo("historico_so")]
        self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"], ["em.comum", "outro_perfil"])
        relatorio = self.saida.read_text(encoding="utf-8")
        self.assertIn('id="pendentes" aria-labelledby="show-pendentes" data-unavailable="true"', relatorio)
        self.assertNotIn("historico_so", relatorio)

    def test_pendentes_vazios(self):
        dados = {"pending_follow_requests.json": []}
        self.conferir(self.zip(dados), [], [], [])
        relatorio = self.saida.read_text(encoding="utf-8")
        self.assertIn('id="pendentes" aria-labelledby="show-pendentes" data-empty=', relatorio)
        self.assertIn("Você não tinha pedidos pendentes", relatorio)

    def test_pendentes_divididos_ordenados_e_sem_repeticao(self):
        dados = {"pending_follow_requests_1.json": [seguidor("uma", 1735689600), seguidor("duas", 1735690100)],
                 "pending_follow_requests_2.json": [seguidor("UMA", 1735690500), seguidor("sem_data", None)]}
        pagina = self.conferir(self.zip(dados), [], [], [], ["uma", "duas", "sem_data"])
        self.assertEqual([x[0] for x in pagina.listas["pendentes"]], ["uma", "duas", "sem_data"])

    def test_lacuna_em_pendentes_preserva_outras_listas(self):
        dados = exportacao()
        dados["pending_follow_requests_2.json"] = [amigo("arquivo_incompleto")]
        self.conferir(self.zip(dados), ["amostra_1"], ["amostra_2"], ["em.comum", "outro_perfil"])
        self.assertIn("incompleta", self.saida.read_text(encoding="utf-8"))

    def test_nome_de_pedido_e_texto_seguro(self):
        dados = {"pending_follow_requests.json": [amigo("pendente", "Ana <tag-falsa> & Cia")]}
        pagina = self.conferir(self.zip(dados), [], [], [], ["pendente"])
        self.assertNotIn("tag-falsa", pagina.tags)
        self.assertIn("Ana <tag-falsa> & Cia", "".join(pagina.texto))

    def test_registro_misto_marca_parcial_inclusive_nos_mutuos(self):
        origem = self.zip({
            "followers.json": [{"string_list_data": [{"value": "um"}, {"value": "??"}, None]}],
            "following.json": ["um", "dois"],
        })
        resultado = self.analisar(origem)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        for trecho in ("2 registros sem @ válido", "Seguidores: 1*", "Conexões mútuas: 1*",
                       "Me seguem, mas não sigo: 0*", "Sigo, mas não me seguem: 1*"):
            self.assertIn(trecho, resultado.stdout)
        html = self.saida.read_text(encoding="utf-8")
        self.assertIn("<dt>Seguidores</dt><dd>1*</dd>", html)
        self.assertIn('<span class="tab-count">0*</span>', html)

    def test_limite_de_registros_inclui_subitens_invalidos(self):
        dados = [{"string_list_data": [{"value": "valido"}] + [None] * 200_000}]
        self.recusar(self.zip({"close_friends.json": dados}), "200.000")

    def test_limite_de_registros_antes_de_remover_duplicados(self):
        dados = {"followers.json": ["a"] * 100_000, "following.json": ["b"] * 100_000}
        self.conferir(self.zip(dados), ["a"], ["b"], [])
        self.saida.unlink()
        dados["close_friends.json"] = ["c"]
        self.recusar(self.zip(dados), "200.000")

    def test_json_com_metadados_e_delimitadores_no_texto(self):
        nome = 'Vírgula, ]}, "aspas" e [texto]'
        dados = {
            "close_friends.json": {"meta": {"tags": []}, "close_friends": [amigo("nome", nome)]},
            "pending_follow_requests.json": {"pending_follow_requests": ["azul"], "meta": [42]},
            "followers.json": b'\t[\r\n "beta", "gama"\n]\t ',
            "following.json": b'{ "relationships_following" : [ ] }\n',
        }
        pagina = self.conferir(self.zip(dados), ["beta", "gama"], [], ["nome"], ["azul"])
        self.assertIn(nome, "".join(pagina.texto))

    def test_json_invalido_apos_itens_validos_nao_deixa_html(self):
        for conteudo in (
            b'["primeiro",]', b'["primeiro" "outro"]', b'["primeiro"]{}',
            b'["primeiro", NaN]', b'["primeiro", Infinity]', b'["primeiro", -Infinity]',
            b'{"close_friends":["primeiro"]', b'{"close_friends":[], }',
            b'{"close_friends":[],"relationships_close_friends":[]}',
            b'{"close_friends":["primeiro"]} trailing', b'["primeiro", "\xff"]',
        ):
            with self.subTest(conteudo=conteudo):
                resultado = self.recusar(self.zip({"close_friends.json": conteudo}), "JSON inválido")
                self.assertNotIn("primeiro", resultado.stderr)

    def test_perfis_semelhantes_a_html_ou_entidades(self):
        nome = '</template></noscript><tag-falsa> &amp; &#123; "A"'
        entrada = self.zip({"close_friends.json": [amigo("exemplo", nome)]})
        pagina = self.conferir(entrada, [], [], ["exemplo"])
        self.assertNotIn("tag-falsa", pagina.tags)
        self.assertIn(nome, "".join(pagina.texto))
        self.assertEqual(pagina.perfis["amigos"][0][1], nome)

    def test_mesmos_usuarios_em_varios_lotes(self):
        usuarios = [f"usuario_{i:05d}" for i in range(2051)]
        pagina = self.conferir(self.zip({"followers.json": usuarios, "following.json": []}),
                               usuarios, [], [])
        self.assertEqual([item[0] for item in pagina.perfis["seguem"]], usuarios)

    def test_horario_aninhado_em_milissegundos_e_fuso_local(self):
        pedido = {"username": "teste", "string_list_data": [{"timestamp": "1735689600000"}]}
        entrada = self.zip({"pending_follow_requests.json": [pedido]})
        resultado = self.analisar(entrada, "--fuso=local")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        pagina = Relatorio(self.saida.read_text(encoding="utf-8"))
        usuario, _, segundos, iso, _ = pagina.perfis["pendentes"][0]
        self.assertEqual(usuario, "teste")
        self.assertEqual(segundos, 1735689600)
        momento = datetime.fromisoformat(iso)
        self.assertIsNotNone(momento.utcoffset())
        self.assertEqual(momento.timestamp(), segundos)

    def test_partes_repetidas_sem_sufixo_e_1(self):
        self.recusar(self.zip({"followers.json": [], "followers_1.json": [], "following.json": []}), "repetidas")

    def test_ocultos_nao_misturam_outros_perfis(self):
        origem = self.zip(exportacao())
        with zipfile.ZipFile(origem, "a") as arquivo:
            arquivo.writestr(".backup/followers.json", '["outro"]')
            arquivo.writestr("__MACOSX/close_friends.json", '["outro"]')
        self.conferir(origem, ["amostra_1"], ["amostra_2"], ["em.comum", "outro_perfil"])

    def test_pasta_ignora_links_simbolicos(self):
        origem = self.extraida({"pending_follow_requests.json": ["ok"]})
        lista = origem / "connections" / "followers_and_following" / "close_friends.json"
        externo = self.pasta / "externo.json"
        externo.write_text('["excluido"]', encoding="utf-8")
        try:
            lista.symlink_to(externo)
        except (OSError, NotImplementedError):
            self.skipTest("O sistema não permite criar links aqui")
        self.conferir(origem, [], [], [], ["ok"])
        self.assertNotIn("excluido", self.saida.read_text(encoding="utf-8"))

    def test_zip_com_link_simbolico(self):
        origem = self.zip(exportacao())
        with zipfile.ZipFile(origem, "a") as arquivo:
            link = zipfile.ZipInfo("connections/followers_and_following/followers_2.json")
            link.create_system = 3
            link.external_attr = 0o120777 << 16
            arquivo.writestr(link, "[]")
        self.recusar(origem, "inválido")

    def test_mais_de_duas_mil_partes(self):
        self.recusar(self.zip({f"followers_{i}.json": [] for i in range(1, 2002)}), "excesso")

    def test_parte_acima_do_limite_em_pasta(self):
        origem = self.extraida({"close_friends.json": []})
        lista = origem / "connections" / "followers_and_following" / "close_friends.json"
        with lista.open("r+b") as arquivo:
            arquivo.truncate(64 * 1024 * 1024 + 1)
        self.recusar(origem, "64 MiB")

    def test_chaves_repetidas_independem_da_ordem_e_dos_escapes(self):
        for dados in (
            b'{"meta":0,"followers":["um"],"followers":["dois"]}',
            br'{"follow\u0065rs":["um"],"followers":["dois"]}',
            b'[{"username":"um","username":"dois"}]',
            b'{"followers":["um"],"meta":{"a":1,"a":2}}',
        ):
            with self.subTest(dados=dados):
                self.recusar(self.zip({"followers.json": dados, "following.json": []}), "JSON inválido")

    def test_username_explicito_preserva_outros_registros_sem_copiar_dados(self):
        dados = [{"username": "alfa", "name": "Nome A", "timestamp": 1735689600,
                  "string_list_data": [{"value": "ALFA"}, {"value": "beta"}, None]}]
        pagina = self.conferir(self.zip({"pending_follow_requests.json": dados}),
                               [], [], [], ["alfa", "beta"])
        self.assertEqual(pagina.perfis["pendentes"][0][:3], ["alfa", "Nome A", 1735689600])
        self.assertEqual(pagina.perfis["pendentes"][1][:3], ["beta", "", 0])
        texto = "".join(pagina.texto)
        self.assertIn("1 registro sem @ válido", texto)
        self.assertNotIn("registro repetido", texto)

    def test_rotulo_com_mais_de_um_perfil_respeita_limite(self):
        registro = amigo("alfa", "Nome A")
        registro["string_list_data"] = [{"value": "alfa"}] + [None] * 200_000
        self.recusar(self.zip({"close_friends.json": [registro]}), "200.000")

    def test_urls_incompletas_e_controles_nao_fabricam_perfis(self):
        dados = ["https://www.instagram.com/_u/", "https://www.instagram.com/jo\nao/",
                 "https://instagram.com/\tperfil/", ".inicio", "fim.",
                 "https://instagram.com/_u/conta.ok/?origem=teste"]
        pagina = self.conferir(self.zip({"close_friends.json": dados}), [], [], ["conta.ok"])
        self.assertIn("5 registros sem @ válido", "".join(pagina.texto))

    def test_avisa_quando_a_exportacao_parece_ser_so_do_ultimo_ano(self):
        aviso, dia = "Todas as datas cabem em um ano", 86_400
        for intervalo, avisa in ((30 * dia, True), (60 * dia, False)):
            with self.subTest(intervalo=intervalo):
                self.saida.unlink(missing_ok=True)
                dados = {"followers.json": [seguidor(f"perfil_{i}", 1735689600 - i * intervalo) for i in range(12)],
                         "following.json": {"relationships_following": []}}
                resultado = self.analisar(self.zip(dados))
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(aviso in resultado.stdout, avisa)

    def test_lista_que_nao_veio_na_exportacao_e_explicada(self):
        dados = exportacao()
        del dados["close_friends.json"]
        resultado = self.analisar(self.zip(dados))
        self.assertIn("A exportação não trouxe Melhores Amigos nem Pedidos pendentes.", resultado.stdout)
        self.assertIn("Ela pode estar vazia no Instagram.", self.saida.read_text(encoding="utf-8"))

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                     "permissões POSIX de um usuário comum")
    def test_subpasta_sem_permissao_nao_impede_a_leitura(self):
        origem = self.extraida({"close_friends.json": ["amiga"]})
        protegida = origem / "protegida"
        protegida.mkdir()
        protegida.chmod(0)
        self.addCleanup(protegida.chmod, 0o700)
        self.assertEqual(self.analisar(origem).returncode, 0)


if __name__ == "__main__":
    unittest.main()
