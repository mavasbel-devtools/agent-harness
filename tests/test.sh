#!/bin/sh
# Tests for install.sh and uninstall.sh against a throw-away config directory.
# Run: sh tests/test.sh   (prints one "ok" line per check, exits 1 on the first failure)
# TEST_SHELL=dash sh tests/test.sh runs both scripts under dash instead of sh;
# PATH=/usr/bin:/bin sh tests/test.sh uses shasum instead of sha256sum on macOS.
set -u
unset CDPATH

repo=$(cd "$(dirname "$0")/.." && pwd -P)
run=${TEST_SHELL:-sh}
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-test.XXXXXX")
trap 'chmod -R u+rwx "$work"; rm -rf "$work"' EXIT
copy="$work/repo"
mkdir -p "$copy"
cp -R "$repo/install.sh" "$repo/uninstall.sh" "$repo/opencode" "$repo/tools" "$repo/dependencies" "$copy/"
echo finder > "$copy/opencode/.DS_Store"
export XDG_CONFIG_HOME="$work/config"
cfg="$XDG_CONFIG_HOME/opencode"
list="$cfg/.agent-harness-installed"
files=$(cd "$copy/opencode" && find . -type f ! -name .DS_Store | LC_ALL=C sort | sed 's|^\./||')

check() { # description, then the command that must succeed
	d=$1
	shift
	if "$@"; then echo "ok - $d"; else echo "FAIL - $d" >&2; exit 1; fi
}
sha() {
	if command -v sha256sum >/dev/null 2>&1; then sha256sum < "$1"; else shasum -a 256 < "$1"; fi | cut -d ' ' -f 1
}
install() { "$run" "$copy/install.sh" --assets-only; }
uninstall() { "$run" "$copy/uninstall.sh"; }
all_installed() {
	for f in $files; do cmp -s "$copy/opencode/$f" "$cfg/$f" || return 1; done
}
none_installed() {
	for f in $files; do [ ! -e "$cfg/$f" ] || return 1; done
}
list_matches() { # the list names exactly the repository files, each with its digest
	for f in $files; do printf '%s  %s\n' "$(sha "$copy/opencode/$f")" "$f"; done > "$work/expected"
	cmp -s "$work/expected" "$list"
}
fails() { ! "$@" >/dev/null 2>&1; }
quiet() { "$@" >/dev/null 2>&1; }

# Negative: no config directory.
# Scenario: installation/install-everything/e2e/negative
check "install exits 1 when the config directory is missing" fails install
check "  and creates nothing" test ! -e "$cfg"

# Install into a config directory holding other files, old versions and an
# empty skills/ folder that predates the install.
mkdir -p "$cfg/agents" "$cfg/skills"
cat > "$cfg/opencode.jsonc" <<'EOF'
{
  // User configuration stays intact.
  "theme": "other",
}
EOF
original_config=$(cat "$cfg/opencode.jsonc")
echo old > "$cfg/agents/workflow-planner.md"
sed -n '/^<!-- TOOL-MANAGED BLOCK -->$/,$p' "$copy/opencode/AGENTS.md" | sed '1i\
old rules' > "$cfg/AGENTS.md"
# Scenario: installation/install-assets-only/e2e/positive
# Scenario: installation/protect-managed-block/e2e/positive
check "install succeeds" quiet install
check "  every file equals the repository copy" all_installed
# Scenario: installation/digest-list/e2e/positive
check "  the list names every file with its digest" list_matches
check "  unrelated configuration survives" grep -q '"theme": "other"' "$cfg/opencode.jsonc"
check "  workflow planner is the default" grep -q '"default_agent": "workflow-planner"' "$cfg/opencode.jsonc"
check "  built-in plan and build are disabled" test "$(grep -c '"disabled": true' "$cfg/opencode.jsonc")" = 2
check "  .DS_Store is not installed" test ! -e "$cfg/.DS_Store"
check "  no temporary file is left" test -z "$(find "$cfg" -name '*.harness-tmp')"
check "install again succeeds (idempotent)" quiet install
check "  every file still equals the repository copy" all_installed

# A file an earlier install copied that the repository no longer has.
mkdir -p "$cfg/skills/dropped" "$cfg/skills/edited"
echo stale > "$cfg/skills/dropped/SKILL.md"
echo stale > "$cfg/skills/edited/SKILL.md"
printf '%s  %s\n' "$(sha "$cfg/skills/dropped/SKILL.md")" skills/dropped/SKILL.md >> "$list"
printf '%s  %s\n' "$(sha "$cfg/skills/edited/SKILL.md")" skills/edited/SKILL.md >> "$list"
echo "edited" >> "$cfg/skills/edited/SKILL.md"
# Scenario: installation/retire-dropped-files/e2e/negative
check "install exits 1 when a dropped file was edited" fails install
check "  the unedited dropped file is gone" test ! -e "$cfg/skills/dropped/SKILL.md"
check "  its empty folder is gone" test ! -e "$cfg/skills/dropped"
check "  the edited dropped file stays" test -e "$cfg/skills/edited/SKILL.md"
check "  and stays listed" test "$(grep -c ' skills/edited/SKILL.md$' "$list")" = 1
rm -r "$cfg/skills/edited"
check "install succeeds once it is gone" quiet install
check "  the list names exactly the repository files" list_matches

# A leftover temporary file of a file dropped from the repository.
mkdir -p "$cfg/skills/gone"
echo stale > "$cfg/skills/gone/SKILL.md"
echo partial > "$cfg/skills/gone/SKILL.md.harness-tmp"
printf '%s  %s\n' "$(sha "$cfg/skills/gone/SKILL.md")" skills/gone/SKILL.md >> "$list"
# Scenario: installation/retire-dropped-files/e2e/positive
check "install removes a dropped file with a leftover temporary file" quiet install
check "  its folder is gone" test ! -e "$cfg/skills/gone"

# A dropped entry whose name holds a backslash escape.
mkdir -p "$cfg/skills/a\\cb" "$cfg/skills/z"
echo stale > "$cfg/skills/a\\cb/SKILL.md"
echo stale > "$cfg/skills/z/SKILL.md"
printf '%s  %s\n' "$(sha "$cfg/skills/z/SKILL.md")" 'skills/a\cb/SKILL.md' "$(sha "$cfg/skills/z/SKILL.md")" skills/z/SKILL.md >> "$list"
check "install removes dropped entries whose names hold a backslash" quiet install
check "  both folders are gone" test ! -e "$cfg/skills/a\\cb" -a ! -e "$cfg/skills/z"

# Negative: unsafe or glob entries in the list never delete anything else.
echo keep > "$XDG_CONFIG_HOME/outside"
echo "0  ../outside" >> "$list"
# Scenario: installation/retire-dropped-files/e2e/negative
check "install skips a list entry that leaves the config directory" quiet install
check "  the outside file survives" test -e "$XDG_CONFIG_HOME/outside"
echo "0  ../outside" >> "$list"
# Scenario: uninstallation/uninstall/e2e/negative
check "uninstall exits 1 on a list entry that leaves the config directory" fails uninstall
check "  the outside file survives" test -e "$XDG_CONFIG_HOME/outside"
quiet install
printf '%s  %s\n' "$(sha "$cfg/opencode.jsonc")" '*.jsonc' >> "$list"
check "uninstall run from the config directory treats '*.jsonc' literally" quiet sh -c "cd '$cfg' && $run '$copy/uninstall.sh'"
check "  opencode.jsonc survives" test -e "$cfg/opencode.jsonc"
quiet install
check "  a new install restores the exact list" list_matches

# Negative: an aborted install still lists every file it copied.
grep -E '  skills/workflow-' "$list" > "$work/reserved-entries" || :
{ echo "0  AGENTS.md"; cat "$work/reserved-entries"; } > "$list"
chmod 000 "$cfg/skills/drawio-design"
# Scenario: installation/install-everything/e2e/negative
check "install exits 1 when a copy fails" fails install
chmod 755 "$cfg/skills/drawio-design"
# Scenario: installation/digest-list/e2e/negative
check "  every repository file is already listed" test "$(printf '%s\n' $files | grep -cvxF -f "$(cut -c67- "$list" > "$work/paths" && echo "$work/paths")")" = 0
quiet install

# An interrupted reinstall after a repository change: files not yet copied
# still hold the earlier copy, and uninstall still treats them as installed.
quiet install
echo "newer line" >> "$copy/opencode/agents/workflow-builder.md"
chmod 500 "$cfg/agents"
check "reinstall exits 1 when it cannot copy into agents/" fails install
chmod 755 "$cfg/agents"
echo partial > "$cfg/agents/workflow-builder.md.harness-tmp"
check "uninstall after the interrupted reinstall succeeds" quiet uninstall
check "  every installed file is gone" none_installed
check "  the leftover temporary file is gone" test ! -e "$cfg/agents/workflow-builder.md.harness-tmp"
check "  the list is gone" test ! -e "$list"
quiet install

# Negative: the tool-managed block changed outside the repository.
echo "changed by a tool" >> "$cfg/AGENTS.md"
before=$(cat "$cfg/AGENTS.md")
# Scenario: installation/protect-managed-block/e2e/negative
check "install exits 1 when the tool-managed block differs" fails install
check "  and leaves AGENTS.md as it was" test "$(cat "$cfg/AGENTS.md")" = "$before"
cp "$copy/opencode/AGENTS.md" "$cfg/AGENTS.md"

# The repository changed after the install (git pull without reinstall):
# uninstall compares with the installed digest, not with the repository.
echo "newer line" >> "$copy/opencode/agents/workflow-planner.md"
# Scenario: uninstallation/uninstall/e2e/positive
check "uninstall succeeds when the repository changed after the install" quiet uninstall
check "  every installed file is gone" none_installed
quiet install

# Negative: an installed file was edited; uninstall keeps it.
echo edited >> "$cfg/agents/workflow-builder.md"
# Scenario: uninstallation/uninstall/e2e/negative
check "uninstall exits 1 when an installed file was edited" fails uninstall
check "  and keeps the edited file" test -e "$cfg/agents/workflow-builder.md"
check "  and preserves unedited files too" test -e "$cfg/agents/workflow-planner.md"
check "  and keeps the list" test -e "$list"
rm "$cfg/agents/workflow-builder.md"

# A first install interrupted before its list was renamed.
mkdir -p "$work/fresh/opencode"
echo partial > "$work/fresh/opencode/.agent-harness-installed.harness-tmp"
# Scenario: uninstallation/nothing-to-remove/e2e/positive
check "uninstall without a list removes a leftover temporary list" quiet env XDG_CONFIG_HOME="$work/fresh" "$run" "$copy/uninstall.sh"
check "  the temporary list is gone" test ! -e "$work/fresh/opencode/.agent-harness-installed.harness-tmp"

# A relative XDG_CONFIG_HOME (OpenCode accepts one).
mkdir -p "$work/rel/cfg/opencode"
check "install succeeds with a relative XDG_CONFIG_HOME" quiet sh -c "cd '$work/rel' && XDG_CONFIG_HOME=cfg $run '$copy/install.sh' --assets-only"
check "  the files land in that directory" test -f "$work/rel/cfg/opencode/AGENTS.md"
check "uninstall succeeds with a relative XDG_CONFIG_HOME" quiet sh -c "cd '$work/rel' && XDG_CONFIG_HOME=cfg $run '$copy/uninstall.sh'"
check "  the files are gone" test ! -e "$work/rel/cfg/opencode/AGENTS.md"

# An exported CDPATH must not redirect the script's relative cd.
mkdir -p "$work/cd/cfg/opencode" "$work/cdother/cfg/opencode"
check "install ignores an exported CDPATH" quiet sh -c "cd '$work/cd' && CDPATH='$work/cdother' XDG_CONFIG_HOME=cfg $run '$copy/install.sh' --assets-only"
check "  the files land in the intended directory" test -f "$work/cd/cfg/opencode/AGENTS.md" -a ! -e "$work/cdother/cfg/opencode/AGENTS.md"

# Uninstall after a clean install, with temporary files left by an interrupted install.
quiet install
echo partial > "$cfg/agents/workflow-planner.md.harness-tmp"
echo partial > "$list.harness-tmp"
# Scenario: uninstallation/uninstall/e2e/positive
check "uninstall succeeds" quiet uninstall
check "  every installed file is gone" none_installed
check "  the leftover temporary files are gone" test -z "$(find "$cfg" -name '*.harness-tmp')"
check "  the skill folders are gone" test -z "$(ls -A "$cfg/skills")"
check "  skills/, which predates the install, stays" test -d "$cfg/skills"
check "  agents/ stays" test -d "$cfg/agents"
check "  the list is gone" test ! -e "$list"
check "  configuration is restored exactly" test "$(cat "$cfg/opencode.jsonc")" = "$original_config"
# Scenario: uninstallation/nothing-to-remove/e2e/positive
check "uninstall again succeeds (nothing to do)" quiet uninstall
sh "$repo/tests/test-templates.sh"
