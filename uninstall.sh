#!/bin/sh
# Delete from the OpenCode global config directory every file that install.sh
# copies there. A file that differs from the repository copy was edited after
# the install: it is kept and named, and the script exits 1.
set -eu

src=$(cd "$(dirname "$0")" && pwd -P)/opencode
dst=${XDG_CONFIG_HOME:-$HOME/.config}/opencode
status=0

cd "$src"
for f in $(find . -type f | LC_ALL=C sort); do
	f=${f#./}
	if [ ! -e "$dst/$f" ]; then
		continue
	elif cmp -s "$f" "$dst/$f"; then
		rm "$dst/$f"
		echo "removed $dst/$f"
	else
		echo "uninstall: kept $dst/$f: it differs from $src/$f" >&2
		status=1
	fi
done

# Remove the skill folders when empty, deepest first; agents/ and the config
# directory itself stay.
for d in $(find skills -type d | LC_ALL=C sort -r); do
	if [ -d "$dst/$d" ] && rmdir "$dst/$d" 2>/dev/null; then
		echo "removed $dst/$d"
	fi
done

exit "$status"
