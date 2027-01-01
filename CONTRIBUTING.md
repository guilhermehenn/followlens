# Contributing · Como contribuir

[English](#english) · [Português](#português)

Everyone who takes part follows the [code of conduct](CODE_OF_CONDUCT.md). · Quem participa segue o
[código de conduta](CODE_OF_CONDUCT.md).

## English

Thanks for your interest. FollowLens reads personal data, so every change goes through review and the tests.

### Before you start

- **Found a problem?** Open an issue with the **Problem** form, using made-up data.
- **Have an idea?** Open an issue with the **Idea** form before writing code.
- **Found a security issue?** Don't open a public issue: see [SECURITY.md](SECURITY.md).

### Running it

You need Python 3.10 or newer, and nothing else. On Windows, use `py -3` instead of `python3`.

```sh
python3 src --demo --abrir
python3 -m unittest discover -s tests
python3 tools/build.py
```

The report tests in a real browser and the style check are optional on your computer and always run in CI:

```sh
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -p test_interface.py
ruff check
```

### Where things are

| Path | What it does |
| --- | --- |
| `src/followlens/cli.py` | Command-line options and exit codes. |
| `src/followlens/app.py` | The flow: menu, choosing the export, creating and opening the report. |
| `src/followlens/terminal.py`, `console.py` | What shows in the terminal; keyboard and colors on each system. |
| `src/followlens/picker.py`, `desktop.py` | File picker in a separate process; Downloads folder and browser. |
| `src/followlens/reader.py`, `profiles.py`, `model.py` | Reading the ZIP or folder, validating usernames, comparing the lists. |
| `src/followlens/report.py`, `web/` | The report: HTML, CSS, JavaScript and font. |
| `src/followlens/guide.py` | The Instagram export steps shown in the terminal and in the report. |
| `tools/build.py` | Builds `dist/followlens-X.Y.Z.zip`, the checksum and the release notes. |
| `docs/marca/`, `docs/img/` | Brand files and screenshots. |

### Code rules

- **Only the Python standard library**, 3.10 or newer, on Windows, macOS and Linux.
- **Code in English; interface, docs and tests in Brazilian Portuguese.** Short sentences. Every error says what to do.
- **A comment explains why**, never what the line already says.
- **No real data** in code, tests, screenshots or issues.
- If Instagram changes its screens, update `guide.py`, `docs/como-exportar.md` and `LEIA-ME.txt` together. A test checks
  that the three match.

### Pull requests

- One change per pull request, with the why in the description. Every fixed bug gets a test.
- Commit messages in the [Conventional Commits](https://www.conventionalcommits.org/) format, in Portuguese:
  `fix(leitura): aceita exportação sem Melhores Amigos`.
- Update `CHANGELOG.md` under "Não lançado". CI has to pass. Pull requests go in with a squash merge.

### Publishing a version

Update the version in `src/followlens/__init__.py` and in the first line of `LEIA-ME.txt`, and the section in
`CHANGELOG.md`. After the merge, rehearse with **Actions › Release › Run workflow**, which does everything except
publishing. Then the `vX.Y.Z` tag builds, tests and publishes the release.

## Português

Obrigado pelo interesse. O FollowLens lê dados pessoais, então toda mudança passa por revisão e pelos testes.

### Antes de começar

- **Achou um problema?** Abra uma issue com o formulário **Problema**, com dados fictícios.
- **Tem uma ideia?** Abra uma issue com o formulário **Ideia** antes de escrever código.
- **Achou uma falha de segurança?** Não abra uma issue pública: veja o [SECURITY.md](SECURITY.md).

### Como rodar

Precisa do Python 3.10 ou mais recente, e mais nada. No Windows, use `py -3` no lugar de `python3`.

```sh
python3 src --demo --abrir
python3 -m unittest discover -s tests
python3 tools/build.py
```

Os testes do relatório em um navegador e a conferência de estilo são opcionais no seu computador e sempre rodam no CI:

```sh
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -p test_interface.py
ruff check
```

### Onde fica cada coisa

| Caminho | O que faz |
| --- | --- |
| `src/followlens/cli.py` | Opções da linha de comando e códigos de saída. |
| `src/followlens/app.py` | O fluxo: menu, escolha da exportação, criação e abertura do relatório. |
| `src/followlens/terminal.py`, `console.py` | O que aparece no terminal; teclado e cores de cada sistema. |
| `src/followlens/picker.py`, `desktop.py` | Janela de escolha em outro processo; pasta Downloads e navegador. |
| `src/followlens/reader.py`, `profiles.py`, `model.py` | Leitura do ZIP ou da pasta, conferência dos nomes de usuário, comparação das listas. |
| `src/followlens/report.py`, `web/` | O relatório: HTML, CSS, JavaScript e fonte. |
| `src/followlens/guide.py` | O passo a passo da exportação, mostrado no terminal e no relatório. |
| `tools/build.py` | Monta o `dist/followlens-X.Y.Z.zip`, a soma de verificação e as notas da versão. |
| `docs/marca/`, `docs/img/` | Arquivos da marca e capturas de tela. |

### Regras do código

- **Só a biblioteca padrão do Python**, 3.10 ou mais recente, no Windows, no macOS e no Linux.
- **Código em inglês; interface, documentação e testes em português do Brasil.** Frases curtas. Todo erro diz o que fazer.
- **Comentário explica o porquê**, nunca o que a linha já diz.
- **Nada de dados reais** em código, testes, capturas ou issues.
- Se o Instagram mudar as telas, atualize juntos o `guide.py`, o `docs/como-exportar.md` e o `LEIA-ME.txt`. Um teste
  confere se os três combinam.

### Pull requests

- Uma mudança por pull request, com o porquê na descrição. Todo erro corrigido ganha um teste.
- Mensagens de commit no formato [Conventional Commits](https://www.conventionalcommits.org/), em português:
  `fix(leitura): aceita exportação sem Melhores Amigos`.
- Atualize o `CHANGELOG.md` na seção "Não lançado". O CI tem de passar. O pull request entra com squash.

### Publicar uma versão

Atualize a versão em `src/followlens/__init__.py` e na primeira linha do `LEIA-ME.txt`, e a seção no `CHANGELOG.md`.
Depois do merge, ensaie em **Actions › Release › Run workflow**, que faz tudo, menos publicar. Em seguida, a tag
`vX.Y.Z` monta, testa e publica a versão.
