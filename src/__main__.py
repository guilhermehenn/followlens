"""Ponto de partida dos iniciadores: python src [opções]."""

import sys

if sys.version_info < (3, 10):  # noqa: UP036 (é aqui que a versão antiga é recusada)
    raise SystemExit("O FollowLens precisa do Python 3.10 ou mais recente: https://www.python.org/downloads/")

from followlens.cli import main

raise SystemExit(main())
