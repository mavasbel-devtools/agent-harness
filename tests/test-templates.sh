#!/bin/sh
# Validates every Markdown template against its unique schema and diagram contract.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
templates="$repo/opencode/templates"
schemas="$repo/tests/template-schemas.tsv"
content="$repo/tests/template-content.tsv"
work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-templates.XXXXXX")
trap 'rm -rf "$work"' EXIT
[ "$(wc -l < "$schemas" | tr -d ' ')" -eq 90 ]
tab=$(printf '\t')
tail -n +2 "$schemas" | while IFS="$tab" read -r rel headings; do
  file="$templates/$rel"
  [ -f "$file" ] || exit 1
  oldifs=$IFS; IFS=';'; set -- $headings; IFS=$oldifs
  for heading; do grep -qx "## $heading" "$file" || exit 1; done
  grep -qx '## Required diagrams' "$file"
  grep -q 'Store each source and SVG export' "$file"
done
duplicates=$(cut -f2 "$schemas" | tail -n +2 | sort | uniq -d || true)
[ -z "$duplicates" ]
! grep -R -q -- '- **Decision:**\|- **Required evidence:**\|- **Failure handling:**' "$templates"
tail -n +2 "$content" | while IFS="$tab" read -r rel marker; do grep -qi -- "$marker" "$templates/$rel" || exit 1; done
test -f "$templates/designs/documents/api/http-api.openapi.yaml"
test -f "$templates/designs/documents/api/event-api.asyncapi.yaml"
printf '%s\n' 'ok - 89 Markdown schemas have unique schemas, diagram contracts, and case-specific content markers'
