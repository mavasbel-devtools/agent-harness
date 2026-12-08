#!/bin/sh
# Tests for install.sh and uninstall.sh against a throw-away config directory.
# Run: sh tests/test.sh   (prints one "ok" line per check, exits 1 on the first failure)
set -u

repo=$(cd "$(dirname "$0")/.." && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-test.XXXXXX")
trap 'rm -rf "$work"' EXIT
export XDG_CONFIG_HOME="$work/config"
cfg="$XDG_CONFIG_HOME/opencode"
files=$(cd "$repo/opencode" && find . -type f | LC_ALL=C sort | sed 's|^\./||')

check() { # description, then the command that must succeed
	d=$1
	shift
	if "$@"; then echo "ok - $d"; else echo "FAIL - $d" >&2; exit 1; fi
}
all_installed() {
	for f in $files; do cmp -s "$repo/opencode/$f" "$cfg/$f" || return 1; done
}
none_installed() {
	for f in $files; do [ ! -e "$cfg/$f" ] || return 1; done
}
fails() { ! "$@" >/dev/null 2>&1; }
quiet() { "$@" >/dev/null; }

# Negative: no config directory.
check "install exits 1 when the config directory is missing" fails sh "$repo/install.sh"
check "  and creates nothing" test ! -e "$cfg"

# Install into a config directory holding other files and old versions.
mkdir -p "$cfg/agents"
echo other > "$cfg/opencode.jsonc"
echo old > "$cfg/agents/plan.md"
sed -n '/^<!-- TOOL-MANAGED BLOCK -->$/,$p' "$repo/opencode/AGENTS.md" | sed '1i\
old rules' > "$cfg/AGENTS.md"
check "install succeeds" quiet sh "$repo/install.sh"
check "  every file equals the repository copy" all_installed
check "  other files are untouched" test "$(cat "$cfg/opencode.jsonc")" = other
check "  no temporary file is left" test -z "$(find "$cfg" -name '*.harness-tmp')"
check "install again succeeds (idempotent)" quiet sh "$repo/install.sh"
check "  every file still equals the repository copy" all_installed

# Negative: the tool-managed block changed outside the repository.
echo "changed by a tool" >> "$cfg/AGENTS.md"
before=$(cat "$cfg/AGENTS.md")
check "install exits 1 when the tool-managed block differs" fails sh "$repo/install.sh"
check "  and leaves AGENTS.md as it was" test "$(cat "$cfg/AGENTS.md")" = "$before"
sh "$repo/install.sh" >/dev/null 2>&1
cp "$repo/opencode/AGENTS.md" "$cfg/AGENTS.md"

# Negative: an installed file was edited; uninstall keeps it.
echo edited >> "$cfg/agents/build.md"
check "uninstall exits 1 when an installed file was edited" fails sh "$repo/uninstall.sh"
check "  and keeps the edited file" test -e "$cfg/agents/build.md"
check "  and removes the unedited ones" test ! -e "$cfg/agents/plan.md"
rm "$cfg/agents/build.md"

# Uninstall after a clean install.
sh "$repo/install.sh" >/dev/null
check "uninstall succeeds" quiet sh "$repo/uninstall.sh"
check "  every installed file is gone" none_installed
check "  the skills folder is gone" test ! -e "$cfg/skills"
check "  agents/ stays" test -d "$cfg/agents"
check "  other files are untouched" test "$(cat "$cfg/opencode.jsonc")" = other
check "uninstall again succeeds (nothing to do)" quiet sh "$repo/uninstall.sh"
