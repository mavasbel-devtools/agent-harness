#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
python3 -m unittest discover -s "$repo/tests/unit"
python3 -m unittest discover -s "$repo/tests/component"
sh "$repo/tests/live/test_workflow_lifecycle.sh"
sh "$repo/tests/e2e/test_workflow_lifecycle.sh"
sh "$repo/tests/mutation/test_manage_workflow_agents.sh"
sh "$repo/tests/mutation/test_e2e_workflow_lifecycle.sh"
