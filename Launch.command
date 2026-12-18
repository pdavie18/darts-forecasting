#!/bin/sh
cd "$(dirname "$0")" || exit 1
if [ ! -f runtime/Phase15/Stage2/service.py ]; then echo 'See INSTALLATION.md first'; exit 1; fi
exec scripts/launch.sh
