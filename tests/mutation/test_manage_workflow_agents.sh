#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/../.." && pwd -P)
source="$repo/tools/manage_workflow_agents.py"
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-mutation.XXXXXX")
trap 'rm -rf "$work"' EXIT
count=0
killed=0
mutate() {
  name=$1
  old=$2
  new=$3
  target="$work/$name.py"
  python3 -c 'from pathlib import Path; import sys; source, target, old, new = sys.argv[1:]; text = Path(source).read_text(); assert text.count(old) == 1, old; Path(target).write_text(text.replace(old, new))' "$source" "$target" "$old" "$new"
  count=$((count + 1))
  if ! WORKFLOW_MODULE="$target" python3 -m unittest discover -s "$repo/tests/unit" >/dev/null 2>&1; then killed=$((killed + 1)); fi
}
mutate default-agent 'MANAGED_DEFAULT = "workflow-planner"' 'MANAGED_DEFAULT = "wrong-agent"'
mutate root-object 'if root.kind != "object" or root.object_value is None:' 'if root.kind == "object" or root.object_value is None:'
test "$killed" -eq "$count"
printf '%s\n' "ok - unit mutation score: $killed/$count killed (100%)"
