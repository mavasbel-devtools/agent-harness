#!/bin/sh
# Tests for install.sh and uninstall.sh against a throw-away config directory.
# Run: sh tests/test.sh   (prints one "ok" line per check, exits 1 on the first failure)
set -u

repo=$(cd "$(dirname "$0")/.." && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-test.XXXXXX")
trap 'rm -rf "$work"' EXIT
export XDG_CONFIG_HOME="$work/config"
cfg="$XDG_CONFIG_HOME/opencode"
list="$cfg/.agent-harness-installed"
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
list_matches() { test "$(cat "$list")" = "$files"; }
fails() { ! "$@" >/dev/null 2>&1; }
quiet() { "$@" >/dev/null 2>&1; }

# Negative: no config directory.
check "install exits 1 when the config directory is missing" fails sh "$repo/install.sh"
check "  and creates nothing" test ! -e "$cfg"

# Install into a config directory holding other files, old versions and an
# empty skills/ folder that predates the install.
mkdir -p "$cfg/agents" "$cfg/skills"
echo other > "$cfg/opencode.jsonc"
echo old > "$cfg/agents/plan.md"
sed -n '/^<!-- TOOL-MANAGED BLOCK -->$/,$p' "$repo/opencode/AGENTS.md" | sed '1i\
old rules' > "$cfg/AGENTS.md"
check "install succeeds" quiet sh "$repo/install.sh"
check "  every file equals the repository copy" all_installed
check "  the installed list names exactly the repository files" list_matches
check "  other files are untouched" test "$(cat "$cfg/opencode.jsonc")" = other
check "  no temporary file is left" test -z "$(find "$cfg" -name '*.harness-tmp')"
check "install again succeeds (idempotent)" quiet sh "$repo/install.sh"
check "  every file still equals the repository copy" all_installed

# A file an earlier install copied that the repository no longer has.
mkdir -p "$cfg/skills/dropped"
echo stale > "$cfg/skills/dropped/SKILL.md"
echo skills/dropped/SKILL.md >> "$list"
check "install removes a file dropped from the repository" quiet sh "$repo/install.sh"
check "  the file is gone" test ! -e "$cfg/skills/dropped/SKILL.md"
check "  its empty folder is gone" test ! -e "$cfg/skills/dropped"
check "  the installed list names exactly the repository files" list_matches

# Negative: an unsafe entry in the installed list never deletes outside the config directory.
echo keep > "$XDG_CONFIG_HOME/outside"
echo ../outside >> "$list"
check "install skips a list entry that leaves the config directory" quiet sh "$repo/install.sh"
check "  the outside file survives" test -e "$XDG_CONFIG_HOME/outside"
echo ../outside >> "$list"
check "uninstall exits 1 on a list entry that leaves the config directory" fails sh "$repo/uninstall.sh"
check "  the outside file survives" test -e "$XDG_CONFIG_HOME/outside"
quiet sh "$repo/install.sh"
check "  a new install restores the exact list" list_matches

# Negative: an aborted install still lists every file it copied.
printf 'AGENTS.md\n' > "$list"
chmod 000 "$cfg/skills/obsidian-docs"
check "install exits 1 when a copy fails" fails sh "$repo/install.sh"
chmod 755 "$cfg/skills/obsidian-docs"
check "  every repository file is already listed" test "$(printf '%s\n' $files | grep -cvxF -f "$list")" = 0
quiet sh "$repo/install.sh"

# Negative: the tool-managed block changed outside the repository.
echo "changed by a tool" >> "$cfg/AGENTS.md"
before=$(cat "$cfg/AGENTS.md")
check "install exits 1 when the tool-managed block differs" fails sh "$repo/install.sh"
check "  and leaves AGENTS.md as it was" test "$(cat "$cfg/AGENTS.md")" = "$before"
cp "$repo/opencode/AGENTS.md" "$cfg/AGENTS.md"

# Negative: an installed file was edited; uninstall keeps it.
echo edited >> "$cfg/agents/build.md"
check "uninstall exits 1 when an installed file was edited" fails sh "$repo/uninstall.sh"
check "  and keeps the edited file" test -e "$cfg/agents/build.md"
check "  and removes the unedited ones" test ! -e "$cfg/agents/plan.md"
check "  and keeps the installed list" test -e "$list"
rm "$cfg/agents/build.md"

# Uninstall after a clean install, with a temporary file left by an interrupted install.
quiet sh "$repo/install.sh"
echo partial > "$cfg/agents/plan.md.harness-tmp"
check "uninstall succeeds" quiet sh "$repo/uninstall.sh"
check "  every installed file is gone" none_installed
check "  the leftover temporary file is gone" test ! -e "$cfg/agents/plan.md.harness-tmp"
check "  the skill folders are gone" test -z "$(ls -A "$cfg/skills")"
check "  skills/, which predates the install, stays" test -d "$cfg/skills"
check "  agents/ stays" test -d "$cfg/agents"
check "  the installed list is gone" test ! -e "$list"
check "  other files are untouched" test "$(cat "$cfg/opencode.jsonc")" = other
check "uninstall again succeeds (nothing to do)" quiet sh "$repo/uninstall.sh"
