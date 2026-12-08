#!/bin/sh
# Copy every file under opencode/ into the OpenCode global config directory,
# replacing the installed copy. OpenCode reads its global config from
# ${XDG_CONFIG_HOME:-$HOME/.config}/opencode, so that is the target.
set -eu

src=$(cd "$(dirname "$0")" && pwd -P)/opencode
dst=${XDG_CONFIG_HOME:-$HOME/.config}/opencode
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
find . -type f | LC_ALL=C sort | while IFS= read -r f; do
	f=${f#./}
	mkdir -p "$dst/$(dirname "$f")"
	cp "$f" "$dst/$f.harness-tmp"
	mv -f "$dst/$f.harness-tmp" "$dst/$f"
	cmp -s "$f" "$dst/$f"
	echo "installed $dst/$f"
done
