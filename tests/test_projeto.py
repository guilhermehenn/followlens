"""O pacote que a pessoa baixa, os atalhos e a coerência entre código e documentação."""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

from apoio import RAIZ, CasoComPasta

from followlens import __version__
from followlens.guide import EXPORT_URL, STEPS

ATALHO = {"nt": "FollowLens.bat"}.get(os.name, "FollowLens.command" if sys.platform == "darwin" else "FollowLens.sh")


def montar(*opcoes):
    return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(RAIZ / "tools/build.py"), *opcoes],
                          capture_output=True, encoding="utf-8", timeout=60, check=True).stdout


def abrir(atalho, *args, **env):
    # No cmd, um comando que começa com aspas perde a primeira e a última. Por isso, só o nome do .bat.
    comando = [os.environ["COMSPEC"], "/d", "/c", atalho.name] if os.name == "nt" else [str(atalho)]
    return subprocess.run([*comando, *map(str, args)], cwd=atalho.parent, timeout=60, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace",
                          env={**os.environ, "CI": "1", **env})


class Pacote(CasoComPasta):
    @classmethod
    def setUpClass(cls):
        montar()
        cls.zip_final = RAIZ / f"dist/followlens-{__version__}.zip"

    def extrair(self):
        """Como o sistema faz: no macOS e no Linux, com a permissão de execução."""
        with ZipFile(self.zip_final) as pacote:
            for item in pacote.infolist():
                caminho = Path(pacote.extract(item, self.pasta))
                if os.name == "posix":
                    caminho.chmod(item.external_attr >> 16 & 0o777)
        return self.pasta / "followlens"

    def test_conteudo_do_zip(self):
        with ZipFile(self.zip_final) as pacote:
            nomes = {nome.removeprefix("followlens/") for nome in pacote.namelist()}
            arquivos = {nome: pacote.read("followlens/" + nome) for nome in nomes}
        raiz = {nome for nome in nomes if "/" not in nome}
        self.assertEqual(raiz, {"FollowLens.bat", "FollowLens.command", "FollowLens.sh", "LEIA-ME.txt", "LICENSE"})
        codigo = {caminho.relative_to(RAIZ).as_posix() for caminho in (RAIZ / "src").rglob("*")
                  if caminho.is_file() and "__pycache__" not in caminho.parts and ".egg-info" not in str(caminho)
                  and not caminho.name.startswith(".")}
        self.assertEqual(nomes - raiz, codigo)
        for nome, dados in arquivos.items():
            if nome.endswith((".bat", ".txt")) and "/" not in nome:
                self.assertEqual(dados.count(b"\n"), dados.count(b"\r\n"), nome)
            elif not nome.endswith(".woff2"):
                self.assertNotIn(b"\r", dados, nome)
        self.assertTrue(arquivos["FollowLens.bat"].isascii())

    def test_somas_e_copia_com_nome_fixo(self):
        copia = RAIZ / "dist/followlens.zip"
        self.assertEqual(copia.read_bytes(), self.zip_final.read_bytes())
        soma = hashlib.sha256(copia.read_bytes()).hexdigest()
        self.assertEqual((RAIZ / "dist/SHA256SUMS.txt").read_text(encoding="ascii").splitlines(),
                         [f"{soma}  {self.zip_final.name}", f"{soma}  followlens.zip"])

    def test_mesma_entrada_mesmo_zip(self):
        antes = self.zip_final.read_bytes()
        montar()
        self.assertEqual(self.zip_final.read_bytes(), antes)

    def test_atalho_do_pacote_extraido(self):
        atalho = self.extrair() / ATALHO
        resultado = abrir(atalho, "--versao")
        self.assertEqual(resultado.stdout.strip(), f"FollowLens {__version__}", resultado.stderr)
        resultado = abrir(atalho, "--demo", "-o", "Conexões de exemplo.html" if os.name == "posix" else "exemplo.html")
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertEqual(len(list(atalho.parent.glob("*.html"))), 1)
        self.assertEqual(abrir(atalho, "--nao-existe").returncode, 2)
        self.assertEqual(list(atalho.parent.rglob("__pycache__")), [])

    def test_atalho_aberto_de_dentro_do_zip_explica(self):
        for nome in {ATALHO, "FollowLens.bat" if os.name == "nt" else "FollowLens.sh"}:
            shutil.copy(RAIZ / nome, self.pasta)
        resultado = abrir(self.pasta / ATALHO)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("Extraia o ZIP inteiro", resultado.stdout + resultado.stderr)

    @unittest.skipUnless(os.name == "nt", "requer o cmd.exe")
    def test_bat_separa_zip_arrastado_de_opcoes(self):
        pasta = self.pasta / "Teste (1) & outros"
        (pasta / "src").mkdir(parents=True)
        shutil.copy(RAIZ / "FollowLens.bat", pasta)
        (pasta / "src/__main__.py").write_text(
            "import os, sys\nprint(os.getenv('FOLLOWLENS_WAIT', '-'), *sys.argv[1:], sep='|')\n", encoding="ascii")
        zip_solto = pasta / "instagram teste.zip"
        zip_solto.touch()
        for args, esperado in (([zip_solto], f"1|--abrir|--|{zip_solto}"), (["--versao"], "-|--versao"),
                               ([zip_solto, "--sem-cor"], f"-|{zip_solto}|--sem-cor"), ([], "-")):
            with self.subTest(args=args):
                resultado = abrir(pasta / "FollowLens.bat", *args)
                self.assertEqual((resultado.returncode, resultado.stdout.strip()), (0, esperado), resultado.stderr)
        resultado = abrir(pasta / "FollowLens.bat", zip_solto, zip_solto)
        self.assertEqual(resultado.returncode, 2)
        self.assertIn("um arquivo de cada vez", resultado.stdout)

    @unittest.skipUnless(os.name == "posix", "atalhos do macOS e do Linux")
    def test_atalho_sem_python_diz_onde_baixar(self):
        pasta = self.extrair()
        vazia = self.pasta / "sem python"
        vazia.mkdir()
        for comando in ("sh", "dirname"):
            (vazia / comando).symlink_to(shutil.which(comando))
        resultado = abrir(pasta / ATALHO, PATH=str(vazia))
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("python.org/downloads", resultado.stderr)


class Documentacao(unittest.TestCase):
    def ler(self, nome):
        return (RAIZ / nome).read_text(encoding="utf-8")

    def test_versao_igual_em_todo_lugar(self):
        self.assertEqual(montar("--versao").strip(), __version__)
        self.assertTrue(self.ler("LEIA-ME.txt").startswith(f"FollowLens {__version__} "))
        self.assertRegex(self.ler("CHANGELOG.md"), rf"(?m)^## \[{re.escape(__version__)}\] - \d{{4}}-\d\d-\d\d$")
        serie = __version__.rsplit(".", 1)[0]
        self.assertEqual(self.ler("SECURITY.md").count(f"| {serie}.x |"), 2)

    def test_notas_da_versao(self):
        notas = montar("--notas")
        self.assertIn("### Adicionado", notas)
        self.assertNotIn(f"## [{__version__}]", notas)
        self.assertNotIn("[1.1.", notas)
        self.assertIn(f"`followlens-{__version__}.zip`", notas)

    def test_guia_igual_no_programa_e_nos_documentos(self):
        nomes = set(re.findall("“([^”]+)”", " ".join(passo.text for passo in STEPS)))
        self.assertGreater(len(nomes), 10)
        for documento in ("docs/como-exportar.md", "LEIA-ME.txt"):
            texto = " ".join(self.ler(documento).split())
            self.assertIn(EXPORT_URL, texto)
            self.assertEqual({nome for nome in nomes if f"“{nome}”" not in texto}, set(), documento)
        for documento in ("README.md", "README.pt-BR.md"):
            self.assertIn(EXPORT_URL, self.ler(documento))

    def test_links_dos_documentos_levam_a_algum_lugar(self):
        documentos = [*RAIZ.glob("*.md"), *(RAIZ / "docs").glob("*.md")]
        self.assertGreater(len(documentos), 6)
        for documento in documentos:
            texto = documento.read_text(encoding="utf-8")
            self.assertNotIn("guilhermehenn/FollowLens", texto, documento.name)
            for alvo in re.findall(r'(?:\]\(|src="|srcset=")([^)"\s]+)', texto):
                if not alvo.startswith(("http", "#")):
                    with self.subTest(documento=documento.name, alvo=alvo):
                        self.assertTrue((documento.parent / alvo.split("#")[0]).exists())


if __name__ == "__main__":
    unittest.main()
