#!/bin/sh
# Copy every file under opencode/ into the OpenCode global config directory,
# ${XDG_CONFIG_HOME:-$HOME/.config}/opencode; tools/installer/install.py holds
# the steps. Usage: sh install.sh [--assets-only]
set -euf
unset CDPATH
root=$(cd "$(dirname "$0")" && pwd -P)
exec python3 -B "$root/tools/installer/cli.py" install "$@"
