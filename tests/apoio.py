"""O que os testes compartilham: execução do programa, exportações fictícias e leitura do relatório."""

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SRC = RAIZ / "src"
sys.path.insert(0, str(SRC))

LISTAS = ("seguem", "sigo", "amigos", "pendentes")
PASTA_OFICIAL = "connections/followers_and_following/"


def seguidor(usuario, data=1735689600):
    item = {"href": f"https://www.instagram.com/{usuario}", "value": usuario}
    if data is not None:
        item["timestamp"] = data
    return {"title": "", "media_list_data": [], "string_list_data": [item]}


def seguido(usuario):
    return {"title": usuario, "string_list_data": [
        {"href": f"https://www.instagram.com/_u/{usuario}", "timestamp": 1735689600}]}


def amigo(usuario, nome=None):
    campos = [{"label": "URL", "value": "https://nao-incluir.invalid/perfil-externo"},
              {"label": "Username", "value": usuario}]
    if nome is not None:
        campos.append({"label": "Name", "value": nome})
    return {"media": [], "timestamp": 1735689600, "label_values": campos}


def exportacao():
    return {
        "followers_1.json": [seguidor("amostra_1"), seguidor("em.comum")],
        "following.json": {"relationships_following": [seguido("amostra_2"), seguido("em.comum")]},
        "close_friends.json": [amigo("em.comum", "Ações & Cia"), amigo("outro_perfil")],
    }


def executar(*args, cwd, stdin=subprocess.DEVNULL):
    """Roda o programa como os atalhos fazem: python src [opções]."""
    return subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", str(SRC), *map(str, args)], cwd=cwd, timeout=60,
        capture_output=True, encoding="utf-8", errors="replace", stdin=stdin)


class Relatorio(HTMLParser):
    """Lê o arquivo entregue sem executar o JavaScript dele."""

    def __init__(self, html):
        super().__init__()
        self.listas = {chave: [] for chave in LISTAS}
        self.perfis = {chave: [] for chave in LISTAS}
        self.texto, self.tags = [], set()
        self.secao = self.linha = self.lote = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        dados = dict(attrs)
        self.tags.add(tag)
        if tag == "section":
            self.secao = dados["id"]
        elif self.secao and tag == "template":
            self.lote = []
        elif self.secao and tag == "li":
            self.linha = (dados["data-u"], [])
            self.listas[self.secao].append(self.linha)
        elif self.linha and tag == "a":
            self.linha[1].append(dados)

    def handle_endtag(self, tag):
        if tag == "template" and self.lote is not None:
            self.perfis[self.secao].extend(json.loads("".join(self.lote)))
            self.lote = None
        elif tag == "li":
            self.linha = None
        elif tag == "section":
            self.secao = None

    def handle_data(self, texto):
        (self.texto if self.lote is None else self.lote).append(texto)


class CasoComPasta(unittest.TestCase):
    """Cada teste ganha uma pasta vazia, com acento e espaço no nome."""

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name).resolve() / "Conexões & perfis"
        self.pasta.mkdir()
        self.saida = self.pasta / "meu relatório.html"

    def zip(self, arquivos, nome="instagram-conta.teste-2025-02-03-ab123.zip"):
        caminho = self.pasta / nome
        with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as arquivo:
            for item, valor in arquivos.items():
                arquivo.writestr(PASTA_OFICIAL + item, self._bytes(valor))
        return caminho

    def extraida(self, arquivos):
        caminho = self.pasta / "Pasta extraída"
        listas = caminho / PASTA_OFICIAL
        listas.mkdir(parents=True)
        for item, valor in arquivos.items():
            (listas / item).write_bytes(self._bytes(valor))
        return caminho

    @staticmethod
    def _bytes(valor):
        return valor if isinstance(valor, bytes) else json.dumps(valor, ensure_ascii=False).encode("utf-8")

    def analisar(self, origem, *opcoes):
        return executar(origem, *opcoes, "-o", self.saida, cwd=self.pasta)

    def recusar(self, origem, trecho):
        """O programa explica o problema, sem dados pessoais, e não deixa arquivo."""
        resultado = self.analisar(origem)
        self.assertEqual(resultado.returncode, 1, resultado.stdout + resultado.stderr)
        self.assertIn(trecho, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertFalse(self.saida.exists())
        return resultado
