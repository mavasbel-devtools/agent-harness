# draw.io procedure

Commands for the steps of skill `workflow-diagrams`, verified against draw.io Desktop CLI 32.8.0. `{file}` is the diagram's base name; `{scratch}` is the work's scratch directory; `{layout}` is the Layout column of the kinds table.

## File format

Uncompressed XML, one page: an `mxfile` element holds one `diagram` element (`id="page-1" name="Page-1"`), which holds `mxGraphModel`, which holds `root`. The first two children of `root` are the cells `id="0"` and `id="1" parent="0"` (the layer); every other cell follows them.

- Boxes are `vertex="1"` cells with an `mxGeometry`; lines are `edge="1"` cells with `source` and `target`.
- A box with a zoom link is a `UserObject` element with `id`, `label` and `link="{zoom file}.drawio.svg"`, holding its `mxCell`.
- A C4 element is an `object` element with `id`, `c4Type` and `label`, holding its `mxCell`.
- One page per file: `--layout` lays out page 1 only, and page links do not survive the SVG export.

## Page tools

- Read with the drawio MCP tools `list_pages` and `get_page`.
- Write with `set_page`: a plain `mxGraphModel`, without the `diagram` element. `set_page` works on existing files only, so copy the template first.
- `open_drawio_xml`, `open_drawio_csv` and `open_drawio_mermaid` only display a diagram; they save nothing.

## Layout

Only when the layout is not `fixed`. Lay the source out into scratch, then replace the source:

```sh
drawio -x -f xml -u --normalize --layout {layout} -o {scratch}/{file}.drawio {file}.drawio
mv {scratch}/{file}.drawio {file}.drawio
```

The layout goes into the source, never into the export: an SVG exported with `--layout` embeds a model whose geometry differs from the source, so the export is stale the moment it is written. The preset layouts also move the title and legend cells; check them in the visual check.

## Export

After every change, without `--layout`:

```sh
drawio -x -f svg -e --normalize -o {file}.drawio.svg {file}.drawio
```

## Visual check

```sh
drawio -x -f png --normalize -o {scratch}/{file}.png {file}.drawio
```

Read the PNG and apply the skill's "Rules for every diagram": every label fully visible, no line crosses a box outside the allowed exceptions. Then delete it: `rm {scratch}/{file}.png` and `test ! -e {scratch}/{file}.png` → exit `0`.
