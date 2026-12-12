#!/bin/sh
# Checks that installed templates have an explicit unique authority and no exact duplicate body.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
templates="$repo/opencode/templates"
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-templates.XXXXXX")
trap 'rm -rf "$work"' EXIT
find "$templates" -type f \( -name '*.md' -o -name '*.graphql' \) | LC_ALL=C sort > "$work/files"
[ "$(wc -l < "$work/files" | tr -d ' ')" -ge 90 ]
while IFS= read -r file; do
  grep -q '^## Exclusive \(authority\|scenario purpose\):' "$file" || [ "${file##*/}" = 'delivery-plan.md' ] || [ "${file##*/}" = 'selection-matrix.md' ] || [ "${file##*/}" = 'graphql-schema.graphql' ] || exit 1
done < "$work/files"
while IFS= read -r file; do shasum -a 256 "$file" | awk -v f="$file" '{print $1, f}'; done < "$work/files" | awk '{ if (++seen[$1] > 1) exit 1 }'
printf '%s\n' 'ok - template inventory has unique authoritative content'
