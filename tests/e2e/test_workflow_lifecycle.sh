#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/../.." && pwd -P)
exec sh "$repo/tests/test.sh"
