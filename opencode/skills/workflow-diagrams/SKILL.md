---
name: workflow-diagrams
description: Select, construct and verify editable workflow diagrams for governed artifacts. Use whenever a selected design or plan needs canonical diagrams or supplemental deployment, class, threat, flow, wireframe or component-library models.
---

# Models with verified exports

Produce editable source/export pairs that show one level of the owning artifact's actual model. Load `drawio-design` before editing; use its configured tool and Desktop export procedure. This skill owns the template library, not another rendering implementation.

1. Inspect the host's authoritative sections, diagram inventory and parent/zoom links. Read [library selection and verification](assets/templates/designs/diagrams/README.md). Missing diagram tools or host facts block acceptance; preserve source rather than manufacture a verified SVG.
2. Take the matching source/export pair under `assets/templates/designs/diagrams/` (named `{kind}.drawio` and `{kind}.drawio.svg`). Canonical kinds are context, product-tree, architecture, sequence, state, data-model, flowchart and plan. The other six kinds are supplemental and cannot fulfill a canonical obligation.
3. Copy the selected notation into the authorized project's diagram location; replace sample actors, nodes and transitions with the host's exact names. Use one page and at most 15 boxes, with valid zoom links where required. Each sequence covers a real use case and failure path; decisions have labeled outcomes.
4. Export again from the changed source. Check embedded source, freshness, every embed/link target, box containment and line crossings using `drawio-design`, then inspect the rendered image for clipping and legibility. A copied original export cannot prove a changed source.
5. Record kind/class, source/export identities, host, parent and a single host embed in the owning artifact's Diagrams table. Bind the actual diagram gate commands and review evidence.

Stop on broken links, unsupported classification, clipped labels or crossings. Correct owned source and re-export; preserve a failed source/export for diagnosis when acceptance is blocked. Do not edit an unrelated diagram or installed integration. Main/planner own user review and authorization; a valid export does not approve the design.
