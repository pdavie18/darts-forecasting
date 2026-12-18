#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
exec "${OCHE_PYTHON:-.venv/bin/python}" -B runtime/Phase15/Stage2/service.py
