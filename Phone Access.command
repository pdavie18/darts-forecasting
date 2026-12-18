#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
p="${OCHE_PYTHON:-$PWD/.venv/bin/python}"
if [ ! -x "$p" ] || [ ! -f runtime/Phase15/Stage2/service.py ] || { ! command -v cloudflared >/dev/null && [ ! -x /opt/homebrew/bin/cloudflared ]; }; then
 echo 'Check Python, installation and cloudflared in INSTALLATION.md';exit 1
fi
echo 'Oche 16.3 · Use only the new phone link for this session.'
exec /usr/bin/caffeinate -i "$p" -B Phone/share.py "$@"
