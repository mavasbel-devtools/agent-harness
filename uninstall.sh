#!/bin/sh
# Delete from the OpenCode global config directory every file listed in
# {target}/.agent-harness-installed ("{sha256}  {path}" per installed file).
# A file whose digest differs from the listed one was edited after the install:
# it is kept and named, and the script exits 1.
set -euf

dst=${XDG_CONFIG_HOME:-$HOME/.config}/opencode
list=$dst/.agent-harness-installed
root=$(cd "$(dirname "$0")" && pwd -P)
config=$dst/opencode.jsonc
config_state=$dst/.agent-harness-workflow-state.json
status=0

sha() {
	if command -v sha256sum >/dev/null 2>&1; then sha256sum < "$1"; else shasum -a 256 < "$1"; fi | cut -d ' ' -f 1
}

rm -f "$list.harness-tmp"
if [ ! -f "$list" ]; then
	printf '%s\n' "uninstall: $list is missing; nothing to remove"
	exit 0
fi

# Prove every owned file and the managed configuration can be restored before
# deleting anything. A blocked uninstall preserves one coherent installation.
while read -r sum f; do
	case $f in '' | /* | .. | ../* | */.. | */../*)
		printf '%s\n' "uninstall: skipped unsafe entry '$f' in $list" >&2
		status=1
		;;
	esac
	if [ -e "$dst/$f" ] && ! grep -qxF "$(sha "$dst/$f")  $f" "$list"; then
		printf '%s\n' "uninstall: kept $dst/$f: edited after the install" >&2
		status=1
	fi
done < "$list"
[ "$status" -eq 0 ] || exit "$status"
python3 "$root/tools/manage_workflow_agents.py" restore --config "$config" --state "$config_state"

while read -r sum f; do
	case $f in '' | /* | .. | ../* | */.. | */../*)
		printf '%s\n' "uninstall: skipped unsafe entry '$f' in $list" >&2
		status=1
		continue
		;;
	esac
	rm -f "$dst/$f.harness-tmp"
	# A path may be listed twice (old and new digest) after an aborted install;
	# the file is as installed when its digest matches any of its entries.
	if [ ! -e "$dst/$f" ]; then
		:
	elif ! grep -qxF "$(sha "$dst/$f")  $f" "$list"; then
		printf '%s\n' "uninstall: kept $dst/$f: edited after the install" >&2
		status=1
		continue
	else
		rm "$dst/$f"
		printf '%s\n' "removed $dst/$f"
	fi
	# Empty folders the install created below skills/; skills/, agents/ and
	# the config directory itself stay.
	d=$(dirname "$f")
	while [ "$d" != . ] && [ "$d" != skills ] && [ "$d" != agents ] && rmdir "$dst/$d" 2>/dev/null; do
		printf '%s\n' "removed $dst/$d"
		d=$(dirname "$d")
	done
done < "$list"

if [ "$status" -eq 0 ]; then
	rm "$list"
	printf '%s\n' "removed $list"
fi
exit "$status"
