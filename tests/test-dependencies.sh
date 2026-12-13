#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
export PYTHONDONTWRITEBYTECODE=1
python3 -B -m unittest discover -s "$repo/tests/unit" -p 'test_dependencies*' -v
python3 -B -m unittest discover -s "$repo/tests/component" -p 'test_dependencies*' -v
python3 -B -m unittest discover -s "$repo/tests/live" -p 'test_dependencies*' -v
python3 -B -m unittest discover -s "$repo/tests/e2e" -p 'test_*dependencies*.py' -v
