#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
p=${OCHE_PYTHON:-.venv/bin/python}
"$p" -B scripts/inline.py
"$p" -B scripts/install.py "$1"
