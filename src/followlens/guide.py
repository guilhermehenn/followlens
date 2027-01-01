"""Passo a passo da exportação no Instagram, usado pelo terminal e pelo relatório.

Os nomes entre aspas são os que aparecem no Instagram em português. Se o Instagram mudar algum,
atualize também docs/como-exportar.md e LEIA-ME.txt: os testes conferem os três.
"""

from typing import NamedTuple

EXPORT_URL = "https://accountscenter.instagram.com/info_and_permissions/dyi/"


class Step(NamedTuple):
    title: str
    text: str


STEPS = (
    Step("Abra a página de exportação",
         "No computador, entre pelo endereço acima. No celular: sua foto de perfil › menu de três linhas › "
         "“Central de Contas” (ou “Conta da Meta”) › “Suas informações e permissões” › “Exportar suas informações”."),
    Step("Crie a exportação",
         "Clique em “Criar exportação”, escolha o seu perfil do Instagram e depois “Exportar para dispositivo”."),
    Step("Escolha só as conexões",
         "Em “Personalizar informações”, desmarque tudo, marque “Seguidores e seguindo” e salve."),
    Step("Troque o período",
         "Em “Intervalo de datas”, escolha “Desde o início”. O padrão é só o último ano, e a comparação sai errada."),
    Step("Troque o formato",
         "Em “Formato”, escolha “JSON”. O padrão é HTML, que o FollowLens não lê."),
    Step("Confira o e-mail e inicie",
         "Em “Notificar”, confira o e-mail e clique em “Iniciar exportação”. O Instagram pode pedir a senha."),
    Step("Espere o aviso",
         "O e-mail costuma chegar em minutos, mas pode levar até 30 dias. Quando chegar, você tem 4 dias para baixar."),
    Step("Baixe o ZIP",
         "Use o link do e-mail ou volte à página de exportação e clique em “Baixar”, em “Downloads disponíveis”. "
         "Não precisa extrair o ZIP."),
    Step("Abra no FollowLens",
         "Abra o FollowLens, pressione Enter e escolha o ZIP. O relatório fica ao lado dele. "
         "Pressione Enter de novo para abrir."),
)
