#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OCHE_PYTHON="${OCHE_PYTHON:-$PWD/.venv/bin/python}"
if [ ! -x "$OCHE_PYTHON" ] || [ ! -f runtime/Phase15/Stage2/service.py ]; then
 echo 'Complete setup using INSTALLATION.md before launching Oche.'; exit 1
fi
echo 'Oche 16.3 · Use the new local address printed below. Stop with Control-C.'
exec scripts/launch.sh
