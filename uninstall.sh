#!/bin/sh
# Delete from the OpenCode global config directory every file an install
# listed and still as installed; tools/installer/uninstall.py holds the steps.
set -euf
unset CDPATH
root=$(cd "$(dirname "$0")" && pwd -P)
exec python3 -B "$root/tools/installer/cli.py" uninstall "$@"
