# UI specification

## OpenPencil screen and component visuals

Author all annotated layouts, wireframes and anatomy drawings for screens and components with the `open-pencil` MCP server. Call `get_authoring_reference` before writing any design JSX; inspect existing documents with `list_documents`, pages with `list_pages` and the page tree and masters with `get_page_tree` before editing. Modify only the frames or overrides the task authorizes and preserve unrelated pages, masters and components.

Save each visual source as `.fig` inside the project workspace and export review evidence from OpenPencil. Drawio is reserved for diagrams through `coding-diagrams`; drawio files, hand-written SVG and ad-hoc HTML/CSS mockups are forbidden as UI substitutes. A missing OpenPencil MCP server, authoring reference or export blocks the visual work and creates no fallback. Record every visual below; exports are design evidence and never replace route, component, interaction or assistive-technology tests.

| Screen or component visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence |
|---|---|---|---|---|---|
| {screen layout or anatomy} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} |
## OpenPencil page and frame inventory

Record the canonical page number and title, the screen identity, its base screen and any modal state frame with dimension and controls. Pagination, loading, empty and error states are required rows; an orphan page, pass-through screen or mismatched modal dimension refuses export.

## Component reuse and sync

Keep one component per screen or block with no duplicate component; reuse the shared component. Record the design digest and code commit before sync, and run visual regression against the updated design after sync.


## Screen specification

Specify one route or view so its layout, data, and transitions can be implemented without guessing.

### Screen selection and identity

Select when a screen is added or its composition changes. Name route/view identifier, user permission, journey reference, supported platform/viewport evidence, data sources, and exclusions. Identify reusable components rather than redesigning their internals here.

### Layout and reading order

Describe regions in visual and semantic reading order, headings/landmarks, primary/secondary actions, data priority, sticky elements, scrolling, and focus entry/return. Provide annotated layouts at the evidenced breakpoints, zoom/text sizes, orientations, themes, and long/localized-content cases. State what wraps, collapses, moves, or remains fixed.

### State-to-layout mapping

| Screen state | Data condition | Visible regions/copy source | Enabled actions | Focus/announcement | Exit |
|---|---|---|---|---|---|
| {initial/loading/empty/ready/error/denied} | {condition} | {layout and content reference} | {actions} | {behavior} | {transition} |

### Guidance verification

Load `ui-ux-pro-max` explicitly. Search one focused outcome such as obscured focus or dense data navigation in the relevant domain, then the detected stack only for a separate implementation concern. Verify domain/category, top record, and platform fit; retry once if empty or off-topic. Retain query/mode, matched source/version, adopted guidance, rejected guidance, and rationale in design provenance. No verified match means label general guidance; do not persist unverified search output. This skill does not install dependencies.

### Required diagrams

Create a **state** main diagram of screen states and route/action guards. Add a **flowchart** for entry, primary task, back navigation, and recovery. Include annotated wireframes as supplemental visual evidence.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Screen acceptance gates

Bind actual route/E2E, screenshot comparison, and accessibility commands from project definitions, with absolute working directory, exact invocation, definition path:line, viewport/theme/locale matrix, and expected exit/output. Require exit 0, zero unexplained screenshot changes, clipped critical content, missing states, or unreachable actions. Missing tools are planned checks and block execution until present. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No hidden focused control behind sticky UI, blank failure screen, unauthorized data flash, or loss of entered data on recoverable errors. Cover direct-link denial, stale data, oversized text, missing image, timeout, and cancellation. Retain evidence, open verifiers, review result, and final Diagrams table.

---

## Interactive component specification

Define a reusable visual control's public behavior and every reachable state.

### Control trigger and reuse boundary

Select for a new or changed visual component, variant, or interaction. Name semantic purpose, existing primitive inspected, consumers, actual platform, supported variants, and excluded uses. Prefer an existing component; justify a new one by an unmet task.

### Public interface and anatomy

Specify inputs, slots, defaults, controlled/uncontrolled ownership if applicable, emitted events, validation, and prohibited combinations. Name visual parts, semantic role/name, focusable element, token references, hit area, and content constraints. Distinguish decorative icons, meaningful icons, and icon controls.

### Interaction transition contract

| Current state | Pointer/key/assistive event | Guard | Next state | Emitted event | Focus and announcement |
|---|---|---|---|---|---|
| {state} | {event} | {condition} | {state} | {payload/order} | {behavior} |

Include disabled, hovered, focused, pressed, selected/expanded, pending, invalid, and failed states where meaningful. Define repeated activation, animation interruption, cleanup/unmount, and reduced-motion behavior.

Define the keyboard contract explicitly: tab entry/exit, activation keys, arrow-key navigation where appropriate, Escape behavior, focus return, and behavior when a focused item becomes disabled or disappears. Record each supported key's state transition and emitted event in the interaction contract; verify that pointer and keyboard paths achieve the same task without duplicate activation.

### Focused design evidence

Explicitly load `ui-ux-pro-max`; choose one outcome-specific domain query for the control and a verified-stack query only when needed. Check returned domain/category, top-result identity, and platform fit; retry once on no/off-topic result. Retain query, mode, skill/data version, verified record, chosen/rejected guidance, and rationale. Label general fallback guidance when no match is verified; never persist unverified output. The skill is guidance, not a package installer.

### Required diagrams

Create a **state** main diagram of control states, events, guards, and disabled/error transitions. Add a **sequence** per component use case showing consumer events, focus, and asynchronous resolution.

Add anatomy drawings where the states alone do not show the layout.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Component acceptance gates

Bind real interaction, visual, and accessibility test commands from source definitions. Record absolute working directory, exact command, definition path:line, variant/input/theme matrix, expected exit/output. Require exit 0, every transition exercised, correct event count/order, zero focus/semantic defects, and zero unexplained visual differences. Missing tests block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No action from a disabled control, duplicate submit, unlabeled icon control, layout-shifting feedback, or mouse-only escape. Test invalid property combinations, rapid interruption, timeout, cancellation, long labels, and removed focused elements. Retain findings, verifier-owned unknowns, review verdict, and final Diagrams table.
