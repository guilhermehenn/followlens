# Como exportar os dados do Instagram

O FollowLens lê o arquivo que o próprio Instagram envia quando você pede uma cópia dos seus dados. Aqui está o
caminho inteiro: pedir, receber por e-mail e abrir no FollowLens.

O pedido leva uns 2 minutos. O Instagram avisa por e-mail quando o arquivo fica pronto, em geral em minutos.

## O que não pode errar

O Instagram já vem com duas opções que não servem aqui. Troque as duas:

| Campo | Vem assim | Deixe assim | Por quê |
| --- | --- | --- | --- |
| Intervalo de datas | “Ano passado” | **“Desde o início”** | Sem os seguidores antigos, a comparação sai errada. |
| Formato | “HTML” | **“JSON”** | O FollowLens só lê JSON. |

## 1. Abra a página de exportação

**No computador (mais fácil):** entre em
<https://accountscenter.instagram.com/info_and_permissions/dyi/> com a sua conta.

**No celular:**

1. No Instagram, toque na sua foto de perfil e depois no menu de três linhas, no canto de cima.
2. Toque em “Central de Contas”. Em algumas contas, o nome é “Conta da Meta”.
3. Toque em “Suas informações e permissões” e depois em “Exportar suas informações”. Em versões mais antigas do
   aplicativo, o nome é “Baixar suas informações”.

## 2. Peça os dados

1. Clique em “Criar exportação”.
2. Escolha o seu perfil do Instagram. Se também aparecer o Facebook, deixe de fora.
3. Escolha “Exportar para dispositivo”.
4. Em “Personalizar informações”, desmarque tudo, marque só “Seguidores e seguindo” e salve. Essa opção já inclui os
   Melhores Amigos e os pedidos pendentes. Com mais coisas marcadas também funciona, só demora mais.
5. Em “Intervalo de datas”, escolha “Desde o início” e salve.
6. Em “Formato”, escolha “JSON” e salve.
7. Em “Notificar”, confira se o e-mail é o seu. É para ele que vai o aviso.
8. A qualidade da mídia não importa: as listas não têm fotos.
9. Clique em “Iniciar exportação”. O Instagram pode pedir a sua senha. Digite só na página do Instagram: o FollowLens
   nunca pede senha.

## 3. Baixe o ZIP

1. Espere o e-mail do Instagram. Se não aparecer, olhe o spam. Contas muito grandes podem levar até 30 dias.
2. Abra o link do e-mail ou volte à página do passo 1. O arquivo aparece em “Downloads disponíveis”.
3. Clique em “Baixar”. O link vale por **4 dias**. Depois disso, é preciso pedir de novo.
4. Guarde o ZIP como veio, sem extrair e sem mudar o nome. O FollowLens tira do nome o seu @ e a data.

> [!WARNING]
> Chegou um e-mail desses sem você ter pedido? Não clique em nada. Abra o aplicativo do Instagram, troque a senha e
> confira, em “Senha e segurança”, se há algum aparelho conectado que não é seu.

## 4. Abra no FollowLens

Ainda não tem o FollowLens? Baixe e instale como mostra [Como usar](como-usar.md#abrir).

1. Abra o atalho do seu sistema: `FollowLens.bat` no Windows, `FollowLens.command` no macOS ou `FollowLens.sh` no Linux.
2. Pressione **Enter** e escolha o ZIP. No Windows, também dá para arrastar o ZIP para cima do `FollowLens.bat`.
3. Pressione **Enter** de novo para ver o relatório no navegador. Ele fica salvo ao lado do ZIP.

Não precisa de internet nem de senha. O ZIP e o relatório têm os seus dados: não publique nem envie para ninguém.

## Se algo não der certo

| O que aconteceu | O que fazer |
| --- | --- |
| “Esta exportação veio em HTML” | Peça de novo, com “Formato” em “JSON”. |
| “Todas as datas cabem em um ano” | O período provavelmente ficou em “Ano passado”. Peça de novo com “Desde o início”. |
| Uma lista não veio | Ela pode estar vazia no Instagram, ou “Seguidores e seguindo” ficou desmarcado. |
| O Instagram mandou mais de um ZIP | Extraia todos para dentro da mesma pasta, sem criar uma pasta para cada ZIP, e escolha a opção **2** do FollowLens. |
| O Safari extraiu o ZIP sozinho | Escolha a opção **2** e aponte para a pasta. |
| Os números não batem com o aplicativo | O relatório é uma foto do dia da exportação. Contas desativadas também podem causar pequenas diferenças. |

Para atualizar o relatório, repita o pedido. Cada exportação gera um relatório novo, sem apagar o anterior.

O Instagram muda os nomes dessas telas de vez em quando. Se algo estiver diferente,
[abra uma issue](https://github.com/guilhermehenn/followlens/issues/new/choose).
