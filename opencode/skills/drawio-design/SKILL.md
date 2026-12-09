---
name: drawio-design
description: Load before drawing or changing a draw.io diagram of a design document or plan in docs/design/ (AGENTS.md 8.4) - diagram kinds and their level of detail, file format, drawio MCP page tools, layout, SVG export, the box check and the check that no line crosses a box.
---

# draw.io diagrams

The rule and its gate are AGENTS.md 8.4. This is the procedure; run it in `docs/design/`.

## Diagram kinds

Each kind shows one level of detail. "Zooms into" says which box links to which diagram, and how to split a diagram over 15 boxes (otherwise: group boxes, AGENTS.md 8.4).

| Title | Required | Host document | Shows | Notation | Layout | Zooms into |
|---|---|---|---|---|---|---|
| Context: {system} | code projects | product tree | the system as one box, the people and the external systems it talks to | C4 person and software system | fixed | Architecture: {system}, from the system box |
| Product tree: {system} | code projects; main diagram | product tree | purpose and features | boxes in a tree | `verticalTree` | Product tree: {feature}, from each feature box |
| Product tree: {feature} | one per feature | product tree | the use cases of one feature, with their scenario ids | boxes in a tree | `verticalTree` | Sequence: {use case}, from each use-case box |
| Architecture: {system} | code projects; main diagram | architecture tree | one repository: its packages; several: the repositories; dependencies point inward only | draw.io C4 container shape inside a C4 boundary; each label gives the role: core, port, adapter, composition root. A package is not a C4 container, only drawn with its shape | fixed | Architecture: {repository} or Architecture: {package}, from each box |
| Architecture: {repository} | only with several repositories | architecture tree | the packages of one repository | as above | fixed | Architecture: {package}, from each package box |
| Architecture: {package} | one per package | architecture tree | the modules of one package | draw.io C4 component shape | fixed | Data model: {group}, from a module that implements a storage port |
| Sequence: {use case} | one per use case | product tree | who calls whom, in order; the failure path in an `alt` frame (UML combined fragment) | UML lifeline, activation bar, message, dashed return | fixed | none. Over 15 boxes: "Sequence: {use case}, success" (linked from the use-case box) and "…, failure" (linked from the lifeline where the failure starts) |
| State: {thing} | data with states in the product tree | product tree | the states of one thing and the events that change them | UML initial state, state, choice, final state | fixed | none. Over 15 boxes: a composite state as one box linking to "State: {composite state}" |
| Data model: {group} | when the project stores data | architecture tree | the entities of one group, their fields and relations | entity-relationship, crow's-foot ends | fixed | none |
| Flowchart: {procedure} | main diagram of a non-code design document; any procedure | that document | the steps of one procedure, its decisions and outcomes | terminator, process, decision | `verticalFlow` | Flowchart: {sub-procedure}, from a step box that stands for it |
| Plan: {plan name} | every plan; main diagram | the plan | stages in order; each stage box lists its steps, each ending with who runs it, such as "[main]" | process boxes and arrows | `verticalFlow` | none. Over 15 stages: merge stages, never split the plan |

File kind slugs: `context`, `product-tree`, `architecture-repository`, `architecture-package`, `sequence`, `state`, `data-model`, `flowchart`; a split sequence adds `-success` or `-failure` to its scope.

## Rules for every diagram

- **Title:** one text cell (style starting `text;`) at the top, the same text as the Title column of the document's Diagrams table.
- **Labels:** every line has a label, either a verb phrase or the label its notation defines (message, return value, event with `[guard]`, relationship name). Exceptions: flowchart next-step lines, tree parent–child lines and plan stage arrows. Flowchart decision branches read "yes" and "no".
- **Legend:** one text cell, when the diagram uses more than one kind of box or line.
- **Crossing:** no line crosses a box, except that a sequence message may cross lifelines it does not connect, and a line may run inside or across the border of a C4 boundary or an `alt` frame.
- **Nesting:** no cell has another shape as its parent, except activation bars on a lifeline and rows in an entity.

## Procedure

1. **New file.** Write `{file}.drawio` as uncompressed XML:
   `<mxfile><diagram id="page-1" name="Page-1"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>…</root></mxGraphModel></diagram></mxfile>`.
   - Boxes are `vertex="1"` cells with an `mxGeometry`. A box with a link is `<UserObject id="…" label="…" link="{zoom file}.drawio.svg"><mxCell … /></UserObject>`.
   - Lines are `edge="1"` cells with `source` and `target`. Style `edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;`; sequence messages use `edgeStyle=sequenceEdgeStyle;`.
   - Find a shape's style with `search_shapes` (drawio MCP) and use it unchanged.
2. **Existing file.**
   - Read it with the drawio MCP tools `list_pages` and `get_page`.
   - Write it with `set_page`: plain `mxGraphModel`, no `<diagram>` element. `set_page` works on existing files only.
   - `open_drawio_xml`, `open_drawio_csv` and `open_drawio_mermaid` only display a diagram; they save nothing.
3. **Export with a layout,** so that lines route around boxes (draw.io CLI 32.8.0; `--layout` lays out page 1 only, so keep one page per file). `{layout}` is the Layout column: for `fixed`, leave out `--layout {layout}`.
   `drawio -x -f svg -e --normalize --layout {layout} -o {file}.drawio.svg {file}.drawio`
   Run this after every change.
4. **Look at it.** Run `drawio -x -f png --normalize --layout {layout} -o {scratch}/{file}.png {file}.drawio` (same layout rule) and read the PNG.
   - Every label must be fully visible, and the crossing rule must hold.
   - Otherwise simplify or split the diagram and redo from step 1 or 2.
5. **Gate.** Run the AGENTS.md 8.4 gate. Its box check prints `ok`, or the reason it fails:

   ```sh
   python3 - {file}.drawio <<'EOF'
   import sys, xml.etree.ElementTree as ET
   root = ET.parse(sys.argv[1]).getroot().find('.//root')
   cells = {}
   for el in root:
       c = el if el.tag == 'mxCell' else el.find('mxCell')
       cells[el.get('id')] = (c.get('parent'), c.get('style') or '', c.get('vertex') == '1')
   layers = {i for i, (p, s, v) in cells.items() if p == '0'}
   boxes = [i for i, (p, s, v) in cells.items() if v and p in layers and not s.startswith('text;')]
   nested = [i for i, (p, s, v) in cells.items() if v and p not in layers and p in cells and cells[p][2]
             and 'shape=umlLifeline' not in cells[p][1]
             and not (cells[p][1].startswith('swimlane;') and 'childLayout=stackLayout' in cells[p][1])]
   print('ok' if len(boxes) <= 15 and not nested else f'boxes={len(boxes)} nested={nested}')
   EOF
   ```

   Then delete the PNG and prove it with `test ! -e`.
