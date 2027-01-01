<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/marca/faixa-clara.png">
    <img src="docs/marca/faixa-escura.png" alt="FollowLens: dois círculos finos que se cruzam em uma lente verde, ao lado do nome" width="100%">
  </picture>
</p>

[![CI](https://github.com/guilhermehenn/followlens/actions/workflows/ci.yml/badge.svg)](https://github.com/guilhermehenn/followlens/actions/workflows/ci.yml)
[![Última versão](https://img.shields.io/github/v/release/guilhermehenn/followlens?label=vers%C3%A3o&color=1E6E4A)](https://github.com/guilhermehenn/followlens/releases/latest)
[![Windows, macOS e Linux](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-14161A)](#comece-por-aqui)
[![Python 3.10 ou mais recente](https://img.shields.io/badge/Python-3.10%2B-14161A)](#comece-por-aqui)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-14161A)](LICENSE)

# FollowLens: quem segue você e quem você segue no Instagram

[English](README.md) · **Português**

O **FollowLens** lê o arquivo que o Instagram envia com os seus próprios dados e monta uma página com quatro listas:
quem segue você e você não segue, quem você segue e não segue você, Melhores Amigos e pedidos pendentes.

Ele não pede senha, não se conecta ao Instagram e não instala nada além do Python. Tudo acontece no seu computador.

[**Baixar o FollowLens**](https://github.com/guilhermehenn/followlens/releases/latest/download/followlens.zip) · [Todas as versões](https://github.com/guilhermehenn/followlens/releases) · [O que mudou](CHANGELOG.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/img/relatorio-claro.png">
    <img src="docs/img/relatorio-escuro.png" alt="Relatório do FollowLens: totais, as quatro listas em abas, busca, ordem e os perfis com as datas" width="820">
  </picture>
  <br><sub>Exemplo com perfis fictícios.</sub>
</p>

## Comece por aqui

### 1. Peça os seus dados ao Instagram

Entre na [página de exportação do Instagram](https://accountscenter.instagram.com/info_and_permissions/dyi/) e crie uma
exportação para o dispositivo. Troque estas três opções:

| Campo | Vem assim | Deixe assim |
| --- | --- | --- |
| Personalizar informações | Tudo | Só **“Seguidores e seguindo”** |
| Intervalo de datas | “Ano passado” | **“Desde o início”** |
| Formato | “HTML” | **“JSON”** |

O Instagram avisa por e-mail quando o arquivo fica pronto, em geral em minutos. Baixe o ZIP em até 4 dias e guarde como
veio. Tela por tela, com o caminho no celular: [Como exportar os dados do Instagram](docs/como-exportar.md).

### 2. Abra no FollowLens

1. Instale o [Python 3.10 ou mais recente](https://www.python.org/downloads/).
2. Baixe o **[`followlens.zip`](https://github.com/guilhermehenn/followlens/releases/latest/download/followlens.zip)** e
   extraia a pasta inteira.
3. Abra o atalho do seu sistema e aperte **Enter** para escolher o ZIP do Instagram:

   | Sistema | Atalho |
   | --- | --- |
   | Windows 10 e 11 | Dois cliques em `FollowLens.bat`, ou arraste o ZIP para cima dele. Se o Windows avisar: Mais informações › **Executar assim mesmo**. |
   | macOS | Dois cliques em `FollowLens.command`. Se for bloqueado: Ajustes do Sistema › Privacidade e Segurança › **Abrir Mesmo Assim**. |
   | Linux | `sh FollowLens.sh` |

4. Aperte **Enter** de novo para abrir o relatório. Ele fica salvo ao lado do ZIP.

Só quer dar uma olhada? Escolha **4** no menu e aperte **Enter** para ver um exemplo.

<p align="center">
  <img src="docs/img/terminal.png" alt="Menu do FollowLens no terminal: escolher o ZIP, escolher a pasta, como exportar, ver um exemplo e sair" width="640">
</p>

## O que você recebe

- **Quatro listas** com busca, ordem e datas, em uma página que funciona sem internet, no celular e no papel.
- **Números honestos:** lista que não veio aparece com um traço, e resultado parcial vem marcado e explicado.
- **Um arquivo só:** o relatório leva os próprios estilos, fontes e código, e é impedido de carregar qualquer outra coisa.
- **Contas grandes:** 50 mil perfis em menos de um segundo.

Todas as opções, os atalhos de teclado e a solução de problemas: [Como usar](docs/como-usar.md).

## Privacidade

O ZIP e o relatório têm as suas listas completas. Não publique e não anexe em uma issue. O FollowLens não faz nenhum
acesso à internet. O navegador só abre o Instagram quando você clica em um perfil ou na página de exportação.
Mais na [política de segurança](SECURITY.md).

## Desenvolvimento

```sh
python3 src --demo --abrir
python3 -m unittest discover -s tests
python3 tools/build.py
```

Só usa a biblioteca padrão do Python. Como o código está organizado e como uma versão é publicada:
[CONTRIBUTING](CONTRIBUTING.md).

## Licença

[MIT](LICENSE). A fonte Inter usa a [SIL Open Font License 1.1](src/followlens/web/OFL.txt).

Projeto independente, sem vínculo com a Meta ou com o Instagram.
