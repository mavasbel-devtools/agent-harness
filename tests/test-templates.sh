#!/bin/sh
# Validates every template has traceability and a binary completion gate.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
templates="$repo/opencode/templates"
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-templates.XXXXXX")
trap 'rm -rf "$work"' EXIT
find "$templates" -type f \( -name '*.md' -o -name '*.yaml' -o -name '*.graphql' \) | LC_ALL=C sort > "$work/files"
[ "$(wc -l < "$work/files" | tr -d ' ')" -ge 92 ]
sed "s|$templates/||" "$work/files" > "$work/relative"
grep -qx 'designs/documents/api/http-api.openapi.yaml' "$work/relative"
grep -qx 'designs/documents/api/event-api.asyncapi.yaml' "$work/relative"
while IFS= read -r file; do
  case "$file" in
    *.md) grep -q '^## Completion gate$' "$file" || exit 1; grep -q '^## Traceability$' "$file" || exit 1 ;;
  esac
done < "$work/files"
while IFS= read -r file; do shasum -a 256 "$file" | awk -v f="$file" '{print $1, f}'; done < "$work/files" | awk '{ if (++seen[$1] > 1) exit 1 }'
printf '%s\n' 'ok - template library has traceability, gates, API coverage, and no exact duplicates'
