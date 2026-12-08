---
name: drawio-design
description: Load before drawing or changing the draw.io diagram of a design document or plan in docs/design/ (AGENTS.md 8.4) - file format, drawio MCP page tools, layout, SVG export and the check that no line crosses a box.
---

# draw.io diagrams

The rule and its gate are AGENTS.md 8.4. This is the procedure; run it in `docs/design/`.

1. **New file.** Write `{name}.drawio` as uncompressed XML:
   `<mxfile><diagram id="page-1" name="Page-1"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>…</root></mxGraphModel></diagram></mxfile>`.
   - Boxes are `vertex="1"` cells with an `mxGeometry`.
   - Lines are `edge="1"` cells with `source` and `target` and the style `edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;`.
2. **Existing file.**
   - Read it with the drawio MCP tools `list_pages` and `get_page`.
   - Write it with `set_page`: plain `mxGraphModel`, no `<diagram>` element. `set_page` works on existing files only.
   - Find shapes with `search_shapes`.
   - `open_drawio_xml`, `open_drawio_csv` and `open_drawio_mermaid` only display a diagram; they save nothing.
3. **Export with a layout,** so that lines route around boxes (draw.io CLI 32.8.0; `--layout` lays out page 1 only, so keep one page per diagram):
   `drawio -x -f svg -e --normalize --layout verticalFlow -o {name}.drawio.svg {name}.drawio`
   Use `horizontalFlow` for wide diagrams. Run this after every change.
4. **Look at it.** Run `drawio -x -f png --normalize --layout verticalFlow -o {scratch}/{name}.png {name}.drawio` and read the PNG.
   - Every label must be fully visible, and no line may cross a box.
   - Otherwise simplify or split the diagram and redo from step 1 or 2.
5. **Gate.** Run the AGENTS.md 8.4 gate. Then delete the PNG and prove it with `test ! -e`.
