#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/../.." && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-e2e-mutation.XXXXXX")
trap 'rm -rf "$work"' EXIT
copy="$work/repo"
mkdir -p "$copy"
cp -R "$repo/install.sh" "$repo/uninstall.sh" "$repo/opencode" "$repo/tools" "$repo/tests" "$copy/"
source="$copy/tools/manage_workflow_agents.py"
python3 -c 'from pathlib import Path; path = Path(__import__("sys").argv[1]); text = path.read_text(); old = "MANAGED_DEFAULT = \"workflow-planner\""; assert text.count(old) == 1; path.write_text(text.replace(old, "MANAGED_DEFAULT = \"wrong-agent\""))' "$source"
if TMPDIR="$work" sh "$copy/tests/test.sh" >/dev/null 2>&1; then
  printf '%s\n' 'e2e mutation survived' >&2
  exit 1
fi
printf '%s\n' 'ok - e2e mutation score: 1/1 killed (100%)'
