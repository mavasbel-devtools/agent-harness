#!/bin/sh
# Copy every file under opencode/ into the OpenCode global config directory,
# replacing the installed copy, and delete files an earlier install copied that
# the repository no longer has. OpenCode reads its global config from
# ${XDG_CONFIG_HOME:-$HOME/.config}/opencode, so that is the target.
# The list of installed files is kept in {target}/.agent-harness-installed.
set -eu

src=$(cd "$(dirname "$0")" && pwd -P)/opencode
dst=${XDG_CONFIG_HOME:-$HOME/.config}/opencode
list=$dst/.agent-harness-installed
marker='<!-- TOOL-MANAGED BLOCK -->'

if [ ! -d "$dst" ]; then
	echo "install: $dst does not exist; install and start OpenCode first" >&2
	exit 1
fi

# The block below the marker in AGENTS.md belongs to other tools (for example
# Context7). If they changed it since the repository copy was taken, stop, so
# their change is carried into the repository instead of being overwritten.
if [ -f "$dst/AGENTS.md" ] && grep -qxF "$marker" "$dst/AGENTS.md"; then
	live=$(sed -n "/^$marker\$/,\$p" "$dst/AGENTS.md")
	repo=$(sed -n "/^$marker\$/,\$p" "$src/AGENTS.md")
	if [ "$live" != "$repo" ]; then
		echo "install: the tool-managed block of $dst/AGENTS.md differs from $src/AGENTS.md;" >&2
		echo "install: copy it into the repository first; nothing was changed" >&2
		exit 1
	fi
fi

cd "$src"
files=$(find . -type f | LC_ALL=C sort | sed 's|^\./||')

# Record the new files before copying, so an aborted install leaves every
# copied file listed for uninstall.sh; the exact list is written at the end.
{
	[ -f "$list" ] && cat "$list"
	printf '%s\n' $files
} | LC_ALL=C sort -u > "$list.harness-tmp"
mv -f "$list.harness-tmp" "$list"

for f in $files; do
	mkdir -p "$dst/$(dirname "$f")"
	cp "$f" "$dst/$f.harness-tmp"
	mv -f "$dst/$f.harness-tmp" "$dst/$f"
	cmp -s "$f" "$dst/$f" || {
		echo "install: $dst/$f differs from $src/$f after the copy" >&2
		exit 1
	}
	echo "installed $dst/$f"
done

# Files an earlier install copied that the repository no longer has.
if [ -f "$list" ]; then
	for f in $(cat "$list"); do
		case $f in /* | .. | ../* | */.. | */../*)
			echo "install: skipped unsafe entry $f in $list" >&2
			continue
			;;
		esac
		[ -f "$src/$f" ] && continue
		if [ -e "$dst/$f" ]; then
			rm "$dst/$f"
			echo "removed $dst/$f (no longer in the repository)"
		fi
		d=$(dirname "$f")
		while [ "$d" != . ] && [ "$d" != skills ] && [ "$d" != agents ] && rmdir "$dst/$d" 2>/dev/null; do
			echo "removed $dst/$d"
			d=$(dirname "$d")
		done
	done
fi

printf '%s\n' $files > "$list.harness-tmp"
mv -f "$list.harness-tmp" "$list"
