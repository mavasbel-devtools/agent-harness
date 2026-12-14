#!/bin/sh
# Copy every file under opencode/ into the OpenCode global config directory,
# replacing the installed copy, and delete files an earlier install copied that
# the repository no longer has. OpenCode reads its global config from
# ${XDG_CONFIG_HOME:-$HOME/.config}/opencode, so that is the target.
# {target}/.agent-harness-installed lists every installed file as
# "{sha256}  {path}", the digest of the copy that was installed.
set -euf
unset CDPATH

root=$(cd "$(dirname "$0")" && pwd -P)
src=$root/opencode
dst=${XDG_CONFIG_HOME:-$HOME/.config}/opencode
list=$dst/.agent-harness-installed
marker='<!-- TOOL-MANAGED BLOCK -->'
status=0
assets_only=false
case ${1:-} in
--assets-only) assets_only=true; shift ;;
'') ;;
*) printf '%s\n' 'usage: install.sh [--assets-only]' >&2; exit 2 ;;
esac
[ "$#" -eq 0 ] || { printf '%s\n' 'usage: install.sh [--assets-only]' >&2; exit 2; }

sha() {
	if command -v sha256sum >/dev/null 2>&1; then sha256sum < "$1"; else shasum -a 256 < "$1"; fi | cut -d ' ' -f 1
}
safe() { # a relative path that stays inside the config directory
	case $1 in '' | /* | .. | ../* | */.. | */../*) return 1 ;; esac
}

# The workflow-* skill folders have stricter ownership than other assets.
framework_guard() {
	python3 -B "$root/tools/manage_framework_assets.py" "$src" "$dst" "$1" "${2:-}"
}

if [ ! -d "$dst" ]; then
	printf '%s\n' "install: $dst does not exist; install and start OpenCode first" >&2
	exit 1
fi
# Physical, absolute path: the script changes directory below.
dst=$(cd "$dst" && pwd -P)
list=$dst/.agent-harness-installed
config=$dst/opencode.jsonc
config_state=$dst/.agent-harness-workflow-state.json
skill=${AGENT_HARNESS_UI_SKILL_DIR:-$HOME/.opencode/skills/ui-ux-pro-max}

# Read-only guard runs before dependency, configuration or asset mutation.
framework_guard check

# The block below the marker in AGENTS.md belongs to other tools (for example
# Context7). If they changed it since the repository copy was taken, stop, so
# their change is carried into the repository instead of being overwritten.
if [ -f "$dst/AGENTS.md" ] && grep -qxF "$marker" "$dst/AGENTS.md"; then
	live=$(sed -n "/^$marker\$/,\$p" "$dst/AGENTS.md")
	repo=$(sed -n "/^$marker\$/,\$p" "$src/AGENTS.md")
	if [ "$live" != "$repo" ]; then
		printf '%s\n' "install: the tool-managed block of $dst/AGENTS.md differs from $src/AGENTS.md;" >&2
		echo "install: copy it into the repository first; nothing was changed" >&2
		exit 1
	fi
fi

python3 "$root/tools/manage_workflow_agents.py" check --config "$config" --state "$config_state"
if [ "$assets_only" = false ]; then
	python3 "$root/tools/manage_dependencies.py" doctor --config-dir "$dst"
	python3 "$root/tools/manage_dependencies.py" provision --config-dir "$dst" --skill-dir "$skill"
fi

cd "$src"
framework_guard reserve
rm -f "$list.harness-tmp"
# .DS_Store (Finder metadata, ignored by git) is never installed.
new=$(find . -type f ! -name .DS_Store | LC_ALL=C sort | sed 's|^\./||' | while IFS= read -r f; do
	printf '%s  %s\n' "$(sha "$f")" "$f"
done)
# Entries of the earlier list whose file the repository no longer has.
stale=''
if [ -f "$list" ]; then
	stale=$(while read -r sum f; do
		if ! safe "$f"; then
			printf '%s\n' "install: skipped unsafe entry '$f' in $list" >&2
		elif [ ! -f "$src/$f" ]; then
			printf '%s  %s\n' "$sum" "$f"
		fi
	done < "$list")
fi

# Record the new files before copying, so an aborted install leaves every
# copied file listed for uninstall.sh. The earlier entries stay too: a file the
# aborted run had not copied yet still holds the earlier installed copy.
{
	printf '%s\n' "$new"
	[ -f "$list" ] && cat "$list"
} | grep -v '^$' | LC_ALL=C sort -u > "$list.harness-tmp" || :
mv -f "$list.harness-tmp" "$list"

printf '%s\n' "$new" | while read -r sum f; do
	case $f in
	skills/workflow-*/*) framework_guard copy "$f" ;;
	*) mkdir -p "$dst/$(dirname "$f")"; cp "$f" "$dst/$f.harness-tmp"; mv -f "$dst/$f.harness-tmp" "$dst/$f" ;;
	esac
	cmp -s "$f" "$dst/$f" || {
		printf '%s\n' "install: $dst/$f differs from $src/$f after the copy" >&2
		exit 1
	}
	printf '%s\n' "installed $dst/$f"
done

# Delete the stale files that are still as installed; keep edited ones listed.
kept=''
if [ -n "$stale" ]; then
	kept=$(printf '%s\n' "$stale" | while read -r sum f; do
		rm -f "$dst/$f.harness-tmp"
		if [ ! -e "$dst/$f" ]; then
			:
		elif ! printf '%s\n' "$stale" | grep -qxF "$(sha "$dst/$f")  $f"; then
			printf '%s\n' "install: kept $dst/$f: no longer in the repository, but edited after the install" >&2
			printf '%s  %s\n' "$sum" "$f"
			continue
		else
			rm "$dst/$f"
			printf '%s\n' "removed $dst/$f (no longer in the repository)" >&2
		fi
		d=$(dirname "$f")
		while [ "$d" != . ] && [ "$d" != skills ] && [ "$d" != agents ] && rmdir "$dst/$d" 2>/dev/null; do
			printf '%s\n' "removed $dst/$d" >&2
			d=$(dirname "$d")
		done
	done)
fi
[ -z "$kept" ] || status=1

printf '%s\n' "$new" "$kept" | grep -v '^$' > "$list.harness-tmp" || :
mv -f "$list.harness-tmp" "$list"
[ "$status" -eq 0 ] || exit "$status"
if [ "$assets_only" = false ]; then
	drawio_command=$(python3 "$root/tools/manage_dependencies.py" command --config-dir "$dst")
	python3 "$root/tools/manage_workflow_agents.py" apply --config "$config" --state "$config_state" --drawio-command "$drawio_command"
else
	python3 "$root/tools/manage_workflow_agents.py" apply --config "$config" --state "$config_state"
fi
exit "$status"
