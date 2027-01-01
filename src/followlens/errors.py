"""Traduz as falhas do sistema para a causa e o próximo passo."""

import errno
import sys

from .model import ReportError

EXPECTED = (ReportError, OSError, ValueError, RuntimeError, MemoryError)


def explain(exc: BaseException) -> tuple[str, str]:
    if isinstance(exc, ReportError):
        return exc.cause, exc.action
    if isinstance(exc, MemoryError):
        return "Faltou memória.", "Peça uma exportação só com “Seguidores e seguindo”."
    if isinstance(exc, PermissionError):
        if sys.platform == "darwin":
            return ("O macOS não deixou ler ou gravar nessa pasta.",
                    "Libere o Terminal em Ajustes do Sistema › Privacidade e Segurança › Arquivos e Pastas.")
        return "Sem permissão para ler ou gravar nessa pasta.", "Mova o ZIP para Downloads ou use outro destino com -o."
    if isinstance(exc, FileNotFoundError):
        return "O arquivo ou a pasta não existe.", "Confira o caminho e tente de novo."
    if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
        return "O disco está cheio.", "Libere espaço ou use -o para gravar em outro disco."
    if isinstance(exc, OSError) and exc.errno == errno.EROFS:
        return "O disco de destino é somente leitura.", "Use -o para gravar em outra pasta."
    if isinstance(exc, OSError):
        return "Não foi possível ler ou gravar o arquivo.", "Confira se o disco está conectado e tente de novo."
    return "Não foi possível usar esse caminho.", "Confira o caminho e tente de novo."
