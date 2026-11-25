#!/usr/bin/env sh
# SGD Acervo - arranque en Linux / Raspberry Pi OS
cd "$(dirname "$0")" || exit 1
exec python3 servidor.py "$@"
