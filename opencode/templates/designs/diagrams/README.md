# Diagram templates

This directory provides one reusable draw.io source and SVG export for each supported diagram kind.

## Copy a template pair

1. Copy `<kind>.drawio` and `<kind>.drawio.svg` into the design document directory.
2. Rename both files together so the SVG base name exactly matches the source base name.
3. Replace `<scope>` in the source title with the diagram scope.
4. Edit the source in draw.io and export its SVG again before embedding it in the document.

Keep each template-derived source to one page. The source title has the form `{Kind}: <scope>` and contains no more than 15 top-level boxes.

## Template pairs

| Kind | Source and export |
| --- | --- |
| Context | `context.drawio`, `context.drawio.svg` |
| Product tree | `product-tree.drawio`, `product-tree.drawio.svg` |
| Architecture | `architecture.drawio`, `architecture.drawio.svg` |
| Sequence | `sequence.drawio`, `sequence.drawio.svg` |
| State | `state.drawio`, `state.drawio.svg` |
| Data model | `data-model.drawio`, `data-model.drawio.svg` |
| Flowchart | `flowchart.drawio`, `flowchart.drawio.svg` |
| Deployment | `deployment.drawio`, `deployment.drawio.svg` |
| Class | `class.drawio`, `class.drawio.svg` |
| Threat model | `threat-model.drawio`, `threat-model.drawio.svg` |
| User flow | `user-flow.drawio`, `user-flow.drawio.svg` |
| Wireframe | `wireframe.drawio`, `wireframe.drawio.svg` |
| Component library | `component-library.drawio`, `component-library.drawio.svg` |
