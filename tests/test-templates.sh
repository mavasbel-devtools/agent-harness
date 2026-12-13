#!/bin/sh
# Semantic contracts are authored independently of the template headings.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
exec python3 "$repo/tests/test_template_contracts.py" "$@"
