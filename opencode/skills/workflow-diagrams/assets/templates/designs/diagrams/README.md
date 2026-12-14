# Diagram template selection and verification

Use these source/export pairs when a selected document names a diagram. A copied template is a starting notation, not evidence that a project's diagram is complete.

## Choose the model, not a generic picture

| Source stem | Required content after copying |
|---|---|
| `context` | People, system boundary, external systems, labelled relationships |
| `product-tree` | Capability hierarchy and use-case leaves; unchanged product names |
| `architecture` | Core, ports, adapters, composition root and inward dependencies |
| `sequence` | Use-case participants, calls, returns and failure alternative |
| `state` | Initial/final states, guarded events and recovery transitions |
| `data-model` | Entities, identity, cardinality and referential rules |
| `flowchart` | Procedure, decisions, yes/no branches and stop/recovery outcomes |
| `plan` | Ordered stages, step runners, gates and integration boundary |
| `deployment` | Runtime placements, connections and failure domains |
| `class` | Types, operations and relations relevant to the contract |
| `threat-model` | Assets, flows, trust crossings and mitigations |
| `user-flow` | User goal, action choices and recoverable outcomes |
| `wireframe` | Screen regions, hierarchy and state annotations |
| `component-library` | Component variants, interaction states and token links |

The last six are supplemental visual models. They do not replace the main diagram kinds required by `AGENTS.md` section **Documents: diagrams**.

## Copy, edit and export

Copy the `.drawio` source to the destination project's `docs/design/`, using the owning document's timestamp and diagram scope. Rename the paired SVG consistently. Load `drawio-design` before editing. Replace every sample label; use one page, at most 15 boxes and links to zoom diagrams where required. Export again from the edited source rather than retaining the example SVG.

## Diagram-specific gate

Run the diagram gate in `AGENTS.md` section **Documents: diagrams** for each source/export pair: embedded source present, export newer than source, linked SVGs exist, box check prints `ok`. Inspect the PNG for clipped labels and box crossings. A missing export, unresolved link, unlabelled decision branch or copied sample label fails publication.

## Dependencies and failure recovery

The harness dependency installer provides the draw.io MCP tool server; `drawio-design` also needs the separately installed draw.io Desktop export CLI. If either is absent, stop diagram validation and report the missing executable or server. Keep the source intact; never substitute a hand-written SVG and report it as a verified export.
