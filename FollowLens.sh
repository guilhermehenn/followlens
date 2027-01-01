#!/bin/sh
# Abre o FollowLens de qualquer pasta. Aceita as mesmas opções do programa (--ajuda).
set -eu
app=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)/src

stop() {
    printf '\n  %s\n  %s\n' "$1" "$2" >&2
    if [ -t 0 ] && [ -z "${CI:-}" ]; then printf '\n  Enter fecha esta janela '; read -r _ || :; fi
    exit 1
}

[ -f "$app/__main__.py" ] ||
    stop 'Os arquivos do FollowLens não estão ao lado deste atalho.' 'Extraia o ZIP inteiro e abra o atalho da pasta extraída.'
python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null ||
    stop 'O FollowLens precisa do Python 3.10 ou mais recente.' 'Baixe em https://www.python.org/downloads/ e abra este atalho de novo.'
exec python3 -I -B -X utf8 "$app" "$@"
