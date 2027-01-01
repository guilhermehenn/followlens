# Security policy · Política de segurança

[English](#english) · [Português](#português)

## English

### Supported versions

| Version | Gets security fixes |
| --- | --- |
| 1.2.x | Yes |
| Earlier | No |

### Reporting a vulnerability

Please don't open a public issue. Use **Security › Report a vulnerability** in this repository
([direct link](https://github.com/guilhermehenn/followlens/security/advisories/new)). Tell us what happens, how to
reproduce it with made-up data, and the FollowLens, Python and system versions.

You'll get a first answer within 7 days. A confirmed vulnerability gets a fix and a new version, and whoever reported
it is credited in the release notes, if they want.

### What counts as a vulnerability

- FollowLens or the report sending data, or accessing the network without a click.
- A crafted ZIP, folder or username running code in the report, controlling the terminal, writing outside the chosen
  folder, overwriting a file, or freezing the computer.
- Another person on the same computer being able to read a report that was just created.
- Personal data showing up in an error message.

### Your data

- The ZIP from Instagram and the report are readable files with your full lists, even with a search active. Keep them
  private. Printing or saving as PDF also takes everything.
- FollowLens reads only the connection lists inside the ZIP and never extracts it.
- The report has a policy that blocks network access and any script other than its own. Profile links are built only
  from validated usernames.

### Checking a download

Each release has `SHA256SUMS.txt` and a build attestation:

```sh
gh attestation verify followlens-X.Y.Z.zip -R guilhermehenn/followlens
```

## Português

### Versões que recebem correções

| Versão | Recebe correções de segurança |
| --- | --- |
| 1.2.x | Sim |
| Anteriores | Não |

### Como avisar sobre uma falha

Não abra uma issue pública. Use **Security › Report a vulnerability** neste repositório
([link direto](https://github.com/guilhermehenn/followlens/security/advisories/new)). Conte o que acontece, como
reproduzir com dados fictícios e as versões do FollowLens, do Python e do sistema.

Você recebe uma primeira resposta em até 7 dias. Uma falha confirmada ganha correção e versão nova, e quem avisou
recebe o crédito nas notas da versão, se quiser.

### O que conta como falha

- O FollowLens ou o relatório enviar dados, ou acessar a internet sem um clique.
- Um ZIP, uma pasta ou um nome de usuário preparado executar código no relatório, controlar o terminal, gravar fora da
  pasta escolhida, substituir um arquivo ou travar o computador.
- Outra pessoa do mesmo computador conseguir ler um relatório recém-criado.
- Dados pessoais aparecerem em uma mensagem de erro.

### Os seus dados

- O ZIP do Instagram e o relatório são arquivos legíveis, com as suas listas completas, mesmo com uma busca ativa.
  Guarde em lugar privado. Imprimir ou salvar em PDF também leva tudo.
- O FollowLens lê só as listas de conexões dentro do ZIP e nunca extrai o arquivo.
- O relatório tem uma política que bloqueia o acesso à internet e qualquer script que não seja o dele. Os links de
  perfil são montados só com nomes de usuário conferidos.

### Como conferir um download

Cada versão tem o `SHA256SUMS.txt` e um atestado de origem:

```sh
gh attestation verify followlens-X.Y.Z.zip -R guilhermehenn/followlens
```
