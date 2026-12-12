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
! grep -R -E -q -- '^- \*\*(Decision|Required evidence|Failure handling):\*\*' "$templates"
tail -n +2 "$content" | while IFS="$tab" read -r rel marker; do grep -qi -- "$marker" "$templates/$rel" || exit 1; done
test -f "$templates/designs/documents/api/http-api.openapi.yaml"
test -f "$templates/designs/documents/api/event-api.asyncapi.yaml"
python3 - "$templates/designs/diagrams" <<'PY'
import os
import sys
import xml.etree.ElementTree as ET

directory = sys.argv[1]
required = {
    'context': 'Context',
    'product-tree': 'Product tree',
    'architecture': 'Architecture',
    'sequence': 'Sequence',
    'state': 'State',
    'data-model': 'Data model',
    'flowchart': 'Flowchart',
    'deployment': 'Deployment',
    'class': 'Class',
    'threat-model': 'Threat model',
    'user-flow': 'User flow',
    'wireframe': 'Wireframe',
    'component-library': 'Component library',
}
sources = sorted(
    name[:-7] for name in os.listdir(directory) if name.endswith('.drawio')
)
if sources != sorted(required):
    raise SystemExit(f'unexpected diagram sources: {sources}')

for slug, kind in required.items():
    source = os.path.join(directory, f'{slug}.drawio')
    export = f'{source}.svg'
    if not os.path.isfile(export) or os.stat(export).st_mtime <= os.stat(source).st_mtime:
        raise SystemExit(f'missing or stale SVG export: {slug}')
    try:
        svg = ET.parse(export).getroot()
    except ET.ParseError as error:
        raise SystemExit(f'invalid SVG export {slug}: {error}')
    if not svg.tag.endswith('svg') or 'content' not in svg.attrib:
        raise SystemExit(f'SVG export lacks embedded draw.io content: {slug}')

    diagram = ET.parse(source).getroot().findall('./diagram')
    if len(diagram) != 1:
        raise SystemExit(f'diagram must have one page: {slug}')
    root = diagram[0].find('./mxGraphModel/root')
    cells = {}
    for element in root:
        cell = element if element.tag == 'mxCell' else element.find('mxCell')
        cells[cell.get('id')] = (
            cell.get('parent'), cell.get('style') or '', cell.get('vertex') == '1',
            element.get('value', cell.get('value', '')),
        )
    title = cells.get('title')
    if title is None or not title[1].startswith('text;') or title[3] != f'{kind}: &lt;scope&gt;':
        raise SystemExit(f'missing required title: {slug}')
    layers = {cell_id for cell_id, (parent, _, _, _) in cells.items() if parent == '0'}
    boxes = [
        cell_id for cell_id, (parent, style, vertex, _) in cells.items()
        if vertex and parent in layers and not style.startswith('text;')
    ]
    nested = [
        cell_id for cell_id, (parent, _, vertex, _) in cells.items()
        if vertex and parent not in layers and parent in cells and cells[parent][2]
        and 'shape=umlLifeline' not in cells[parent][1]
        and not (cells[parent][1].startswith('swimlane;') and 'childLayout=stackLayout' in cells[parent][1])
    ]
    if len(boxes) > 15 or nested:
        raise SystemExit(f'box gate failed for {slug}: boxes={len(boxes)} nested={nested}')
print('ok - 13 diagram template pairs have one-page sources and valid SVG exports')
PY
printf '%s\n' 'ok - 89 Markdown schemas have unique schemas, diagram contracts, and case-specific content markers'
