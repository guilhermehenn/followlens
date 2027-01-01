#!/bin/sh
# Atalho do macOS: o Finder só abre no Terminal os arquivos .command.
exec /bin/sh "$(dirname "$0")/FollowLens.sh" "$@"
