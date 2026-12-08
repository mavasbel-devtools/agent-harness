#!/bin/sh
# Delete from the OpenCode global config directory every file the last
# install.sh copied there (listed in {target}/.agent-harness-installed).
# A file that differs from its repository copy was edited after the install:
# it is kept and named, and the script exits 1.
set -eu

src=$(cd "$(dirname "$0")" && pwd -P)/opencode
dst=${XDG_CONFIG_HOME:-$HOME/.config}/opencode
list=$dst/.agent-harness-installed
status=0

if [ ! -f "$list" ]; then
	echo "uninstall: $list is missing; nothing to remove"
	exit 0
fi

for f in $(cat "$list"); do
	case $f in /* | .. | ../* | */.. | */../*)
		echo "uninstall: skipped unsafe entry $f in $list" >&2
		status=1
		continue
		;;
	esac
	if [ ! -e "$dst/$f" ]; then
		:
	elif [ -f "$src/$f" ] && ! cmp -s "$src/$f" "$dst/$f"; then
		echo "uninstall: kept $dst/$f: it differs from $src/$f" >&2
		status=1
		continue
	else
		rm "$dst/$f"
		echo "removed $dst/$f"
	fi
	rm -f "$dst/$f.harness-tmp"
	# Empty folders the install created below skills/; skills/, agents/ and
	# the config directory itself stay.
	d=$(dirname "$f")
	while [ "$d" != . ] && [ "$d" != skills ] && [ "$d" != agents ] && rmdir "$dst/$d" 2>/dev/null; do
		echo "removed $dst/$d"
		d=$(dirname "$d")
	done
done

if [ "$status" -eq 0 ]; then
	rm "$list"
	echo "removed $list"
fi
exit "$status"
