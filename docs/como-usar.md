# Como usar o FollowLens

Ainda não tem o ZIP do Instagram? Comece por [Como exportar os dados do Instagram](como-exportar.md).

## Abrir

Instale o [Python 3.10 ou mais recente](https://www.python.org/downloads/), extraia o `followlens.zip` inteiro e abra
o atalho do seu sistema:

| Sistema | Como abrir |
| --- | --- |
| Windows 10 e 11 | Dois cliques em `FollowLens.bat`. Para ir direto ao relatório, arraste o ZIP do Instagram para cima dele. Se o Windows avisar que o arquivo veio da internet, clique em **Mais informações › Executar assim mesmo**. |
| macOS | Dois cliques em `FollowLens.command`. Se o macOS bloquear, vá em **Ajustes do Sistema › Privacidade e Segurança › Abrir Mesmo Assim**. Se ainda não abrir, rode `sh FollowLens.command` no Terminal, dentro da pasta. |
| Linux | No terminal, dentro da pasta: `sh FollowLens.sh` |

O menu:

| Opção | O que faz |
| --- | --- |
| **1** (ou só Enter) | Escolhe o ZIP em uma janela, que começa em Downloads. |
| **2** | Escolhe a pasta, se o ZIP já foi extraído. |
| **3** | Mostra como exportar do Instagram e abre a página certa. |
| **4** | Gera um exemplo com perfis fictícios. |
| **0** | Sai. |

Também dá para arrastar o ZIP ou a pasta para dentro do terminal. Se a janela de escolha não aparecer, procure na
barra de tarefas ou no Dock. **Enter** no terminal fecha a janela e deixa você colar o caminho.

O relatório fica ao lado do ZIP, com o nome `FollowLens-usuario-AAAA-MM-DD.html`. Um relatório novo nunca apaga o
anterior. Se a pasta não aceita gravação, ele vai para Downloads, e o terminal avisa.

## Ler o relatório

| Aba | Quem está nela |
| --- | --- |
| Me seguem, mas não sigo | Quem segue você e você não segue de volta. |
| Sigo, mas não me seguem | Quem você segue e não segue você de volta. |
| Melhores Amigos | A sua lista de Melhores Amigos. |
| Pedidos pendentes | Pedidos para seguir que você enviou e ainda não tinham resposta. |

- **Zero** quer dizer lista vazia. **Um traço (—)** quer dizer que a lista não veio na exportação. **Um asterisco (\*)**
  quer dizer resultado parcial, e o relatório explica o motivo.
- Clique em uma linha para abrir o perfil em outra aba. Perfis já abertos ficam mais apagados.
- Cada aba guarda a própria busca, ordem e página enquanto o relatório está aberto.
- **Imprimir** (ou salvar em PDF) leva todas as listas, mesmo com uma busca ativa.

| Tecla | O que faz |
| --- | --- |
| `/` | Vai para a busca. Comece com `@` para procurar só no nome de usuário. |
| `Esc` | Limpa a busca ou fecha o que está aberto. |
| `←` `→` | Troca de aba, com o foco em uma delas. |

## Pela linha de comando

Dentro da pasta do FollowLens. No Windows, troque `sh FollowLens.sh` por `.\FollowLens.bat`.

```sh
sh FollowLens.sh "$HOME/Downloads/instagram.zip" --abrir
sh FollowLens.sh "pasta extraída" -o "minhas conexões.html"
sh FollowLens.sh --demo --abrir
```

| Opção | O que faz |
| --- | --- |
| `--pasta` | Abre a janela para escolher uma pasta. |
| `--demo` | Gera um exemplo com perfis fictícios. |
| `--abrir` | Abre o relatório no navegador. |
| `-o`, `--saida ARQUIVO` | Grava neste arquivo `.html`. Não substitui um arquivo que já existe. |
| `--usuario @`, `--data AAAA-MM-DD` | Conta e dia da exportação, se o ZIP foi renomeado. |
| `--fuso FUSO` | `local`, `UTC` ou um deslocamento como `+01:00`. O padrão é `-03:00`. |
| `--como-exportar` | Mostra como pedir os dados ao Instagram. |
| `--sem-cor` | Sem cores. A variável `NO_COLOR` também vale. |
| `--simples` | Texto simples, para leitores de tela. `UI_ASCII=1` troca só os símbolos. |
| `--versao`, `--ajuda` | Versão e ajuda. |

Códigos de saída: `0` deu certo, `1` não deu certo, `2` opção inválida, `130` interrompido com Ctrl+C.

Para usar em um script, passe o caminho do ZIP. Sem caminho e sem alguém no terminal, o programa para e explica o que
falta.

## Se algo não der certo

| O que aconteceu | O que fazer |
| --- | --- |
| A janela de escolha não aparece | Procure atrás do terminal, na barra de tarefas ou no Dock. Ou aperte **Enter** no terminal e arraste o ZIP. |
| “Os arquivos do FollowLens não estão ao lado deste atalho” | O atalho foi aberto de dentro do ZIP. Extraia o ZIP inteiro antes. |
| “O FollowLens precisa do Python 3.10” | Instale pelo [site do Python](https://www.python.org/downloads/) e abra o atalho de novo. |
| O navegador não abriu | O relatório está salvo no caminho que aparece no terminal. Abra com dois cliques. |
| “Há listas em mais de uma pasta” | Há duas exportações juntas. Escolha a pasta de uma conta só. |
| Sem permissão para ler ou gravar | Mova o ZIP para Downloads. No macOS, libere o Terminal em **Privacidade e Segurança › Arquivos e Pastas**. |

Limites de leitura: 64 MiB por lista, 128 MiB no total e 200 mil perfis. ZIP com senha não é aceito.
