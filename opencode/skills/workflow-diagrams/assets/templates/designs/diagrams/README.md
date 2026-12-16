# Diagram templates

Each of the 14 diagram kinds has one template pair here: the source `{slug}.drawio` and its export `{slug}.drawio.svg`. The kinds, their notation and the procedure are in skill `workflow-diagrams` (sections Kinds and Steps); this folder holds only the starting points. A copied template is a starting notation, not evidence that a project's diagram is complete.

## Copy, rename and export

Follow the steps of skill `workflow-diagrams`: copy the source, rename source and export to the owning document's base name and scope, replace every sample label, keep one page and at most 15 boxes, export again. Never keep the template's SVG: only an export of the changed source shows the changed source.

## Check before embedding

Run the gate of skill `workflow-diagrams` section Gate for each pair: the export embeds the source, the svg is newer than the source, every linked svg exists and the box check prints `ok`. A missing export, an unresolved link, an unlabelled decision branch or a copied sample label is a failure.

## Missing tools

Missing tools: skill `workflow-diagrams` section Stop and recovery. Keep the source; never hand-write an export.
