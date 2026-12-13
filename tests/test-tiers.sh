#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
case ${1:-all} in
  unit) python3 -B -m unittest discover -s "$repo/tests/unit" ;;
  component) python3 -B -m unittest discover -s "$repo/tests/component" ;;
  live)
    sh "$repo/tests/live/test_workflow_lifecycle.sh"
    DEPENDENCIES_LIVE=1 python3 -B -m unittest discover -s "$repo/tests/live"
    ;;
  e2e)
    sh "$repo/tests/e2e/test_workflow_lifecycle.sh"
    DEPENDENCIES_LIVE=1 python3 -B -m unittest discover -s "$repo/tests/e2e"
    ;;
  mutation)
    sh "$repo/tests/mutation/test_manage_workflow_agents.sh"
    sh "$repo/tests/mutation/test_e2e_workflow_lifecycle.sh"
    ;;
  all)
    for tier in unit component live e2e mutation; do
      sh "$repo/tests/test-tiers.sh" "$tier"
    done
    ;;
  *) printf '%s\n' 'usage: sh tests/test-tiers.sh [unit|component|live|e2e|mutation|all]' >&2; exit 2 ;;
esac
