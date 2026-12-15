#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
export PYTHONDONTWRITEBYTECODE=1
cd "$repo"
for tier in unit component live e2e; do
  python3 -B -m unittest discover -s "$repo/tests/$tier" -p 'test_*dependenc*.py' -v
done
