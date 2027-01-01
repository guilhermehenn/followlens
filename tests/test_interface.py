"""O relatório em um navegador de verdade: teclado, seletores, busca, tema, impressão e celular.

Opcional. Precisa do Playwright: pip install playwright && python -m playwright install chromium
NAVEGADORES="chromium firefox webkit" roda nos três.
"""

import os
import unittest

from apoio import CasoComPasta, amigo, executar, seguido, seguidor

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None

NAVEGADORES = os.environ.get("NAVEGADORES", "chromium").split()
DIA = 86_400
LARGURAS = (320, 390, 768, 1024, 1440)


@unittest.skipUnless(sync_playwright, "requer o Playwright")
class Interface(CasoComPasta):
    navegador_nome = "chromium"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        opcoes = {}
        if cls.navegador_nome == "chromium" and os.environ.get("CHROMIUM"):
            opcoes["executable_path"] = os.environ["CHROMIUM"]
        cls.navegador = getattr(cls.playwright, cls.navegador_nome).launch(**opcoes)
        cls.addClassCleanup(cls.navegador.close)

    def abrir(self, origem=None, ancora="", **contexto):
        """Abre o relatório e falha se a página errar ou tentar acessar a rede."""
        args = [origem] if origem else ["--demo"]
        if not self.saida.exists():
            resultado = executar(*args, "-o", self.saida, cwd=self.pasta)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
        contexto = self.navegador.new_context(**{"viewport": {"width": 1200, "height": 800}, **contexto})
        self.addCleanup(contexto.close)
        pagina = contexto.new_page()
        self.problemas = []
        pagina.on("pageerror", lambda erro: self.problemas.append(str(erro)))
        pagina.on("console", lambda msg: self.problemas.append(msg.text) if msg.type == "error" else None)
        pagina.on("request", lambda pedido: self.problemas.append(pedido.url)
                  if not pedido.url.startswith(("file:", "data:")) else None)
        self.addCleanup(lambda: self.assertEqual(self.problemas, []))
        pagina.goto(self.saida.as_uri() + ancora)
        return pagina

    def conta(self, quantos=60):
        return self.zip({
            "followers_1.json": [seguidor(f"perfil_{i:03}", 1735689600 - i * DIA * 20) for i in range(quantos)],
            "following.json": {"relationships_following": [seguido("perfil_000"), seguido("so_sigo")]},
            "close_friends.json": [amigo("ana.acoes", "Ações & Cia"), amigo("bia", "Álvaro <b>"), amigo("sem.nome")],
        })

    @staticmethod
    def usuarios(pagina):
        return pagina.locator(".listing:not([hidden]) .page .user bdi").all_text_contents()

    def texto(self, pagina, seletor):
        return pagina.locator(seletor).first.inner_text()

    def test_seletor_proprio_com_mouse_e_teclado(self):
        pagina = self.abrir(self.conta())
        self.assertEqual(pagina.locator("select").count(), 0)
        ordem = pagina.locator("#order button")
        lista = pagina.locator("#order ul")
        ordem.click()
        self.assertTrue(lista.is_visible())
        self.assertEqual(ordem.get_attribute("aria-expanded"), "true")
        pagina.locator("#order li", has_text="@ de A a Z").click()
        self.assertFalse(lista.is_visible())
        self.assertEqual(ordem.get_attribute("aria-label"), "Ordem: @ de A a Z")
        self.assertEqual(self.usuarios(pagina)[0], "@perfil_001")
        self.assertEqual(pagina.evaluate("document.activeElement.closest('.select').id"), "order")

        pagina.keyboard.press("ArrowDown")
        pagina.keyboard.press("End")
        ativo = ordem.get_attribute("aria-activedescendant")
        self.assertEqual(pagina.locator(f"#{ativo}").inner_text(), "@ de Z a A")
        pagina.keyboard.press("Escape")
        self.assertEqual(ordem.get_attribute("aria-label"), "Ordem: @ de A a Z")
        pagina.keyboard.press("Enter")
        pagina.keyboard.type("mais an")
        pagina.keyboard.press("Enter")
        self.assertEqual(self.usuarios(pagina)[0], "@perfil_059")

        ordem.click()
        pagina.locator("h1").click()
        self.assertFalse(lista.is_visible())

    def test_quantidade_e_paginas(self):
        pagina = self.abrir(self.conta())
        self.assertEqual(self.texto(pagina, ".toolbar .range"), "1–25 de 59")
        proxima = pagina.locator(".toolbar [data-go='1']")
        proxima.click()
        proxima.click()
        self.assertEqual(self.texto(pagina, ".toolbar .range"), "51–59 de 59")
        self.assertTrue(proxima.is_disabled())
        pagina.locator("#size button").click()
        pagina.locator("#size li", has_text="50 por página").click()
        self.assertEqual(self.texto(pagina, ".toolbar .range"), "51–59 de 59")
        pagina.locator("#size button").click()
        pagina.locator("#size li", has_text="Todos").click()
        self.assertEqual(len(self.usuarios(pagina)), 59)
        self.assertEqual(self.texto(pagina, ".toolbar .range"), "59 perfis")
        pagina.locator("#to-top").click()
        self.assertEqual(pagina.evaluate("scrollY"), 0)

    def test_busca_de_cada_aba(self):
        pagina = self.abrir(self.conta())
        pagina.keyboard.press("/")
        pagina.keyboard.type("PERFIL_01")
        self.assertEqual(len(self.usuarios(pagina)), 10)
        pagina.locator("#show-amigos").click()
        busca = pagina.locator("#query")
        self.assertEqual(busca.input_value(), "")
        for termo, achados in (("acoes", ["@ana.acoes"]), ("ALVARO", ["@bia"]), ("@alvaro", []), ("<b>", ["@bia"])):
            with self.subTest(termo=termo):
                busca.fill(termo)
                self.assertEqual(self.usuarios(pagina), achados)
        busca.fill("nada")
        self.assertTrue(pagina.locator(".nothing").is_visible())
        pagina.locator("#reset").click()
        self.assertEqual(len(self.usuarios(pagina)), 3)
        pagina.locator("#show-seguem").click()
        self.assertEqual(busca.input_value(), "PERFIL_01")
        busca.press("Escape")
        self.assertEqual(self.texto(pagina, ".toolbar .range"), "1–25 de 59")

    def test_abas_pelo_teclado_pelo_endereco_e_pelo_historico(self):
        pagina = self.abrir(self.conta(), "#amigos")
        aba = pagina.locator("[role=tab][aria-selected=true] .tab-name")
        self.assertEqual(aba.inner_text(), "Melhores Amigos")
        pagina.locator("#show-amigos").focus()
        pagina.keyboard.press("ArrowLeft")
        self.assertEqual(aba.inner_text(), "Sigo, mas não me seguem")
        self.assertTrue(pagina.url.endswith("#sigo"))
        pagina.keyboard.press("Home")
        pagina.go_back()
        self.assertEqual(aba.inner_text(), "Sigo, mas não me seguem")
        pagina.locator("#show-pendentes").click()
        self.assertFalse(pagina.locator(".toolbar").is_visible())
        self.assertIn("não trouxe", pagina.locator("#pendentes").inner_text())

    def test_link_do_perfil_ocupa_a_linha_toda(self):
        pagina = self.abrir(self.conta())
        link = pagina.locator(".page li a").first
        self.assertEqual(link.get_attribute("href"), "https://www.instagram.com/perfil_001/")
        self.assertEqual((link.get_attribute("target"), link.get_attribute("rel")), ("_blank", "noopener noreferrer"))
        linha = pagina.locator(".page li").first.bounding_box()
        alvo = pagina.evaluate("([x, y]) => document.elementFromPoint(x, y).closest('a')?.href",
                               [linha["x"] + linha["width"] - 30, linha["y"] + linha["height"] / 2])
        self.assertEqual(alvo, "https://www.instagram.com/perfil_001/")

    def test_guia_abre_fecha_e_devolve_o_foco(self):
        pagina = self.abrir()
        guia = pagina.locator("#guide")
        for fechar in (lambda: pagina.keyboard.press("Escape"), lambda: pagina.locator("#close-guide").click(),
                       lambda: pagina.mouse.click(5, 5)):
            pagina.locator("#open-guide").click()
            self.assertTrue(guia.is_visible())
            self.assertIn("“Desde o início”", guia.inner_text())
            fechar()
            self.assertFalse(guia.is_visible())
            self.assertEqual(pagina.evaluate("document.activeElement.id"), "open-guide")
        self.assertEqual(guia.locator("a").first.get_attribute("href"),
                         "https://accountscenter.instagram.com/info_and_permissions/dyi/")

    def test_tema_do_sistema_e_troca_manual(self):
        fundo = "getComputedStyle(document.documentElement).backgroundColor"
        claro, escuro = self.abrir(color_scheme="light"), self.abrir(color_scheme="dark")
        self.assertNotEqual(claro.evaluate(fundo), escuro.evaluate(fundo))
        claro.locator("#theme").click()
        self.assertEqual(claro.evaluate(fundo), escuro.evaluate(fundo))
        self.assertEqual(claro.locator("#theme").get_attribute("aria-label"), "Usar o tema claro")

    def test_nada_passa_da_largura_da_tela(self):
        pagina = self.abrir(self.conta())
        for largura in LARGURAS:
            pagina.set_viewport_size({"width": largura, "height": 720})
            for lista in ("seguem", "sigo", "amigos", "pendentes"):
                with self.subTest(largura=largura, lista=lista):
                    pagina.locator(f"#show-{lista}").click()
                    sobra = pagina.evaluate("document.documentElement.scrollWidth - innerWidth")
                    self.assertLessEqual(sobra, 0)
        pagina.set_viewport_size({"width": 320, "height": 480})
        pagina.locator("#show-seguem").click()
        pagina.locator("#size button").click()
        caixa = pagina.locator("#size ul").bounding_box()
        self.assertGreaterEqual(caixa["x"], 0)
        self.assertLessEqual(caixa["x"] + caixa["width"], 320)

    def test_impressao_leva_tudo_e_a_tela_volta(self):
        pagina = self.abrir(self.conta())
        pagina.locator("#query").fill("perfil_01")
        pagina.emulate_media(media="print")
        expect(pagina.locator("#seguem .page li")).to_have_count(59)
        self.assertEqual(pagina.locator("#amigos .page li").count(), 3)
        self.assertFalse(pagina.locator(".toolbar").is_visible())
        pagina.emulate_media(media="screen")
        expect(pagina.locator("#seguem .page li")).to_have_count(10)
        self.assertEqual(pagina.locator("#amigos .page li").count(), 0)

    def test_sem_javascript_as_listas_continuam_visiveis(self):
        pagina = self.abrir(self.conta(), java_script_enabled=False)
        self.assertEqual(pagina.locator(".listing li").count(), 63)
        self.assertFalse(pagina.locator(".toolbar").is_visible())
        self.assertFalse(pagina.locator("#open-guide").is_visible())
        self.assertTrue(pagina.locator(".listing li a", has_text="ana.acoes").is_visible())

    def test_rotulos_para_leitor_de_tela(self):
        pagina = self.abrir(self.conta())
        sem_nome = pagina.evaluate("""() => [...document.querySelectorAll('button, a, input')]
            .filter(el => el.checkVisibility() && !(el.getAttribute('aria-label') || el.textContent.trim()))
            .map(el => el.outerHTML)""")
        self.assertEqual(sem_nome, [])
        repetidos = pagina.evaluate("""() => { const ids = [...document.querySelectorAll('[id]')].map(el => el.id);
            return ids.filter((id, i) => ids.indexOf(id) !== i); }""")
        self.assertEqual(repetidos, [])

    def test_conta_grande_continua_rapida(self):
        pagina = self.abrir(self.extraida({"close_friends.json": [f"perfil_{i}" for i in range(50_000)]}))
        tempo = pagina.evaluate("""() => { const q = document.querySelector('#query'); const t = performance.now();
            for (const termo of ['9', '99', '999']) { q.value = termo; q.dispatchEvent(new Event('input')); }
            return performance.now() - t; }""")
        self.assertLess(tempo, 1000)
        self.assertEqual(len(self.usuarios(pagina)), 25)


if sync_playwright:
    for nome in NAVEGADORES[1:]:
        globals()[f"Interface_{nome}"] = type(f"Interface_{nome}", (Interface,), {"navegador_nome": nome})
    Interface.navegador_nome = NAVEGADORES[0]

if __name__ == "__main__":
    unittest.main()
