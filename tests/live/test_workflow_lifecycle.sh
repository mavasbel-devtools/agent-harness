#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/../.." && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-live.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/config"
config="$work/config/opencode.jsonc"
state="$work/config/.agent-harness-workflow-state.json"
printf '%s\n' '{ "theme": "dark" }' > "$config"
python3 "$repo/tools/manage_workflow_agents.py" apply --config "$config" --state "$state" >/dev/null
test "$(python3 "$repo/tools/manage_workflow_agents.py" apply --config "$config" --state "$state")" = 'workflow-config: already applied'
python3 "$repo/tools/manage_workflow_agents.py" restore --config "$config" --state "$state" >/dev/null
test "$(cat "$config")" = '{ "theme": "dark" }'
printf '%s\n' 'ok - live configuration lifecycle preserves the real filesystem configuration'
