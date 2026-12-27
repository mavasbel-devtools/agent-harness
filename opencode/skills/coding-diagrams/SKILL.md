---
name: coding-diagrams
description: >-
  Load before drawing, changing or checking a draw.io diagram - the 14 diagram kinds with title, notation, layout and
  zoom rules, the template pair of each kind, the drawio MCP and CLI procedure, and the box check named by AGENTS.md
  Documents (section 8.4 Diagrams). Not for choosing which documents a request needs - use `coding-planning`.
---

# Diagrams with verified exports

Produce one editable source and its SVG export per diagram, each showing one level of the host's actual model in the
notation of its kind. The rule and its gate are `AGENTS.md` Documents (section 8.4 Diagrams); this skill holds the
kinds, the procedure, the templates and the box check.

## When to use

- A selected design document or plan needs a diagram.
- An existing diagram changes.
- A diagram gate is run.

## Inputs

- The host template's "Required diagrams" section: the main kind and every other required kind.
- The host's tree node names, used unchanged as box labels.
- The host's Diagrams table.
- The drawio MCP server (installed by the harness dependency installer) and the draw.io Desktop CLI 32.8.0 (installed by the user; README "Prerequisites").

## Steps

Follow specification-first, test-first delivery: author the diagram notation, file and export specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

1. **Choose the kind.** Take the main kind and every other required kind from the host template; "Kinds" gives title, notation, layout, zoom and file name.
2. **Create.** Copy `assets/templates/designs/diagrams/{slug}.drawio` to `{file}.drawio`. Never copy the template's SVG.
   All 14 kinds have a template, so raw XML (`references/drawio-procedure.md` "File format") is never the first step.
3. **Edit.** Read and write with the drawio MCP page tools (`references/drawio-procedure.md` "Page tools"). Replace every `{placeholder}`; keep the notation styles unchanged.
4. **Lay out.** Only when the kind's layout is not `fixed`: lay the source out once and write it back (`references/drawio-procedure.md` "Layout").
5. **Export** the SVG with the source embedded, without a layout (`references/drawio-procedure.md` "Export").
6. **Look.** Export a PNG to scratch and read it: every label visible, no line crosses a box (`references/drawio-procedure.md` "Visual check"). Delete the PNG.
7. **Gate.** Run the gate of "Gate".
8. **Record.** Add one row to the host's Diagrams table and one embed.

## Kinds

Placeholders use `{x}`. "Main of" lists the default for the foundation documents and plans; any other host template
states its main kind itself. A supplemental diagram never fulfils a canonical requirement.

### Canonical kinds

| Kind (slug) | Title | Required when | Host document | Shows | Main of | Layout | Zooms into |
|---|---|---|---|---|---|---|---|
| Context (`context`) | `Context: {system}` | code projects; any host naming it | product tree design | the system as one box, the people and external systems it talks to | quality scenarios design; hosts naming it main | fixed | `Architecture: {system}`, from the system box |
| Product tree (`product-tree`) | `Product tree: {system}`; `Product tree: {feature}` | code projects; one `{feature}` diagram per feature | product tree design | purpose and features; the use cases of one feature with their scenario ids | product tree design (`{system}` level) | `verticalTree` | `Product tree: {feature}` from each feature box; `Sequence: {use case}` from each use-case box |
| Architecture (`architecture`) | `Architecture: {system}`; `Architecture: {repository}`; `Architecture: {package}` | code projects; `{repository}` only with several repositories; one `{package}` diagram per package | architecture tree design | one repository: its packages; several: the repositories; one package: its modules. Dependencies point inward only | architecture tree design, code change design, component design | fixed | `{repository}` or `{package}` from each box; `Data model: {group}` from a module that implements a storage port |
| Sequence (`sequence`) | `Sequence: {use case}` | one per use case | product tree design | who calls whom, in order; the failure path in an `alt` frame | hosts naming it main | fixed | none. Over 15 boxes: `Sequence: {use case}, success` (linked from the use-case box) and `…, failure` (linked from the lifeline where the failure starts) |
| State (`state`) | `State: {thing}` | data with states in the product tree; any host naming it | product tree design | the states of one thing and the events that change them | hosts naming it main | fixed | none. Over 15 boxes: a composite state as one box linking to `State: {composite state}` |
| Data model (`data-model`) | `Data model: {group}` | the project stores data | architecture tree design | the entities of one group, their fields and relations | data model design | fixed | none |
| Flowchart (`flowchart`) | `Flowchart: {procedure}` | main of a non-code design; any procedure | that document | the steps of one procedure, its decisions and outcomes | non-code design | `verticalFlow` | `Flowchart: {sub-procedure}`, from a step box that stands for it |
| Plan (`plan`, template only) | `Plan: {plan name}` | every plan | the plan | stages in order; each stage box lists its steps, each ending with who runs it | every plan | `verticalFlow` | none; see "Plan diagram exception" |

### Supplemental kinds

| Kind (slug) | Title | Required when | Host document | Shows | Layout | Zooms into |
|---|---|---|---|---|---|---|
| Deployment (`deployment`) | `Deployment: {environment}` | runtime placement changes | operations design; release-deployment plan extension | nodes, the containers placed on them, data stores and their connections | fixed | none |
| Class (`class`) | `Class: {module}` | a contract's types and relations need showing | component design; interface contract | types, their operations and relations | fixed | none |
| Threat model (`threat-model`) | `Threat model: {system}` | security design or remediation, next to its required context diagram | security design; security-remediation plan extension | actors, processes, assets, data flows, trust boundaries, mitigations | fixed | none |
| User flow (`user-flow`) | `User flow: {user goal}` | UI work with navigation choices, next to its required flowchart | UI/UX design; screen spec; ui-ux-delivery plan extension | entry, screens and actions, user choices, success, abandon and recovery | `verticalFlow` | `Wireframe: {screen}`, from a screen box |
| Wireframe (`wireframe`) | `Wireframe: {screen}` | screen layout matters | screen spec; UI/UX design | one screen: regions, primary action, state annotations | fixed | none |
| Component library (`component-library`) | `Component library: {library}` | design-system or component work | design system; component spec | components, their variants and states, the tokens they use | fixed | none |

### File names and slugs

- Main diagram: `{name}.drawio`, no slug (`AGENTS.md` Documents, section 8.4 Diagrams, item Files). Every other diagram: `{name}-{slug}-{scope}.drawio`.
- Architecture has one slug, `architecture`, for every level. The level is in the title and in the Diagrams table's
  parent column; the scope is the repository or package name, for example `{name}-architecture-validation.drawio`.
- A plan diagram is always the plan's main diagram, so its file is `{name}.drawio`; `plan` is only the template stem.
- A split sequence adds `-success` or `-failure` to its scope.
- Template stems are the 14 slugs.

### Notation per kind

Every style below is present in draw.io Desktop 32.8.0. Copy the full style from the template of the kind; the table
names the key tokens. A C4 element is an `object` element identified by its `c4Type` attribute, not by a shape name:
`shape=mxgraph.c4.container` and `shape=mxgraph.c4.component` do not exist.

| Kind | Element | draw.io style or attribute (key tokens) |
|---|---|---|
| C4 (context, architecture, deployment) | person | `object` element with `c4Type="Person"`, style `shape=mxgraph.c4.person2;fillColor=#083F75` |
| | software system (the system) | `object` element with `c4Type="Software System"`, style `rounded=1;…fillColor=#1061B0;strokeColor=#0D5091` |
| | external software system | `object` element with `c4Type="Software System"`, style `rounded=1;…fillColor=#8C8496;strokeColor=#736782` |
| | container | `object` element with `c4Type="Container"`, style `rounded=1;…fillColor=#23A2D9;strokeColor=#0E7DAD` |
| | component | `object` element with `c4Type="Component"`, style `rounded=1;…fillColor=#63BEF2;strokeColor=#2086C9` |
| | boundary | `object` element with `c4Type="SystemScopeBoundary"` or `"ContainerScopeBoundary"`, style `rounded=1;dashed=1;dashPattern=8 4;fillColor=none;connectable=0;…` |
| | relationship | `object` element with `c4Type="Relationship"`, style `endArrow=blockThin;…edgeStyle=orthogonalEdgeStyle;` |
| Sequence | lifeline | `shape=umlLifeline;perimeter=lifelinePerimeter;container=1;…` (actor: add `participant=umlActor;`) |
| | activation bar | child of a lifeline, `perimeter=orthogonalPerimeter;targetShapes=umlLifeline;portConstraint=eastwest;…` |
| | message | `html=1;verticalAlign=bottom;endArrow=block;edgeStyle=sequenceEdgeStyle;…` |
| | return | `html=1;verticalAlign=bottom;endArrow=open;dashed=1;endSize=8;edgeStyle=sequenceEdgeStyle;…` |
| | `alt` frame | `shape=umlFrame;whiteSpace=wrap;html=1;pointerEvents=0;`, label `alt [{condition}]`; operand divider `line;dashed=1;html=1;` with text cell `[else]` |
| State | initial state | `ellipse;html=1;shape=startState;…` |
| | state | `rounded=1;whiteSpace=wrap;html=1;arcSize=40;` |
| | choice | `rhombus;whiteSpace=wrap;html=1;` |
| | final state | `ellipse;html=1;shape=endState;…` |
| | transition | `edgeStyle=orthogonalEdgeStyle;html=1;endArrow=open;endSize=8;`, label `{event} [{guard}]` |
| Data model | entity | `swimlane;…childLayout=stackLayout;horizontal=1;startSize=26;horizontalStack=0;…`, one child `text;…` cell per field |
| | relation | `edgeStyle=entityRelationEdgeStyle;html=1;startArrow={ER end};endArrow={ER end};`, ER ends `ERone`, `ERmandOne`, `ERmany`, `ERoneToMany`, `ERzeroToOne`, `ERzeroToMany` |
| Flowchart, user flow | terminator | `shape=mxgraph.flowchart.terminator;whiteSpace=wrap;html=1;` |
| | process | `rounded=0;whiteSpace=wrap;html=1;` (user flow screen or action: `rounded=1;…`) |
| | decision | `shape=mxgraph.flowchart.decision;whiteSpace=wrap;html=1;`; branch labels `yes`, `no` (user flow: the user's choices) |
| Product tree, plan | box | `rounded=0;whiteSpace=wrap;html=1;`; lines `edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;`, unlabelled |
| Deployment | node | `shape=cube;size=10;direction=south;…` (UML node) |
| | data store | `shape=cylinder3;size=15;…` |
| Class | class | `swimlane;…childLayout=stackLayout;…`, children: fields, `line` divider, operations |
| | relations | association `endArrow=open;`; generalization `endArrow=block;endFill=0;`; realization `endArrow=block;endFill=0;dashed=1;`; composition `startArrow=diamondThin;startFill=1;` |
| Threat model | trust boundary | `fillColor=none;dashed=1;strokeWidth=2;strokeColor=#FF3333;…` |
| | actor, process, asset, mitigation | `shape=umlActor;…`; `ellipse;…`; `shape=cylinder3;…`; `shape=note;…` |
| Wireframe | screen | `shape=mxgraph.mockup.containers.window;…` |
| | region; primary action; annotation | `rounded=0;dashed=1;…`; `shape=mxgraph.mockup.buttons.button;…`; `shape=note;…` |
| Component library | token; component | `shape=hexagon;perimeter=hexagonPerimeter2;…`; `rounded=1;…` |

## Rules for every diagram

- **Title:** one text cell with id `title` (style starting `text;`) at the top; its text equals the Title column of the host's Diagrams table.
- **Labels:** every line has a label (verb phrase, or what its notation defines: message, return value, `{event}
  [{guard}]`, relationship name, data flow). Unlabelled: flowchart and user-flow next-step lines, tree lines, plan stage
  lines. Flowchart decision branches read `yes` and `no`.
- **Legend:** one text cell with id `legend` when the diagram uses more than one kind of box or line.
- **Crossing:** no line crosses a box, except that a sequence message may cross lifelines it does not connect, and a
  line may cross the border of a C4 boundary, a trust boundary, an `alt` frame or a wireframe screen.
- **Nesting:** no box has another box as its parent, except activation bars on a lifeline and rows of a stacked list (entity or class).
- **Links:** a box whose inside is drawn in another diagram links to that SVG
  (`AGENTS.md` Documents, section 8.4 Diagrams, item Links). A template has no `link`: its target would not exist in the template folder.

### Plan diagram exception

1. A plan has exactly one plan diagram, its main diagram. It is never split and never zoomed: a stage box never has a `link`.
2. A plan has at most seven ordered stages, each a complete working increment containing one or more steps; each stage
   box lists its steps with their runner. The group-box rule of `AGENTS.md` Documents (section 8.4 Diagrams, item
   Links) does not apply to a plan diagram.
3. A plan control contributes steps inside those stages to that one plan diagram, adds no stage of its own and creates
   no diagram of its own. Its own state, flowchart or sequence diagram is required only when the control is used inside
   a standalone design document.

## Gate

The authority is `AGENTS.md` Documents (section 8.4 Diagrams, item Gate): fresh export with the source embedded, every
embed and `link=` target present, and the box check below printing `ok`. This section adds the box-check command and the
visual check; it does not restate the other commands.

```sh
python3 "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/coding-diagrams/scripts/box_check.py" {file}.drawio
```

| Exit | Output |
|---|---|
| `0` | exactly `ok`: one page, 1 to 15 boxes, no box inside another box |
| `1` | one line per failed rule, for example `{file}: boxes=16 (require 1..15)` or `{file}: nested=[{ids}]` |
| `2` | one standard-error line `{file}: cannot read: {reason}` (unreadable file, invalid XML or an entity declaration), or the usage line |

The visual check of `references/drawio-procedure.md` "Visual check" passes: every label fully visible, the crossing rule holds, the PNG deleted.

## Stop and recovery

- Missing drawio MCP server or draw.io CLI: stop, keep the source, report the missing executable. Never hand-write an SVG.
- Clipped label, crossing line, broken link or failed box check: correct the source and export again.
- Over 15 boxes: a group box (`AGENTS.md` Documents, section 8.4 Diagrams, item Links); for a plan, merge stages.
- When acceptance is blocked, keep the failed source and export for diagnosis. A valid export does not approve the design; the planner and main own review and authorization.

## Outputs

- Per diagram: `{file}.drawio` and `{file}.drawio.svg`, one embed and one row in the host's Diagrams table.
- The gate outputs: export freshness, link targets, box check `ok`, visual check done.
