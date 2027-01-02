# User experience and interaction design

Make a user's task understandable, achievable, and recoverable on the actual target platform.

## Experience trigger and task evidence

Select for a new or changed user journey, navigation model, or interaction. Record users, observed task/problem, platform and stack evidence, entry/exit points, success measure, constraints, and non-goals. Select companion screen, component, design-system, content, accessibility, and interaction scenarios only where their triggers apply.

## Design guidance provenance

Explicitly load `ui-ux-pro-max` before choosing guidance. Use a design-system search for a new product/page direction; use one focused domain search for each distinct interaction concern and a separate verified-stack search when needed. Queries have one intent and 2–5 meaningful terms. Verify returned domain/category, top-result identity, and product/platform fit. Retry an empty/off-topic search once; then label general guidance unverified rather than persisting a false match. Retain query, mode, skill/source version, matched record, accepted/rejected guidance and rationale, and evidence path. The skill provides guidance; it does not install packages or authorize system changes.

## Journey decisions

| Task step | User intent/input | System feedback | Success transition | Recovery/escape | Measurement |
|---|---|---|---|---|---|
| {step} | {intent} | {perceivable response} | {next state} | {error/back/cancel} | {criterion} |

Explain navigation hierarchy, information priority, progressive disclosure, focus movement, data preservation, and confirmation for irreversible actions. Link screen/component authorities for layout and state details.

## Component-state matrix

Complete this matrix before the first UI build step. Map each screen or block to one component; a new visual state adds a row for that component, never a second component. Record the owning path and the approved framework, styling and state-management choices.

| Screen or block | One component | States (row each) | Owning path | Framework, styling and state decision |
|---|---|---|---|---|
| {screen or block} | {component name} | {default, loading, empty, error, disabled, etc.} | {absolute source path} | {approved decision and evidence} |

A duplicate component for an existing screen or block fails design review. A new state without a row fails the pre-UI-build gate.

## OpenPencil journey visuals

Author every journey wireframe, state visual and annotated flow visual with the `open-pencil` MCP server. Call `get_authoring_reference` before writing any design JSX; inspect existing documents with `list_documents`, pages with `list_pages` and the page tree, masters and overrides with `get_page_tree` before editing. Change only the pages or overrides this task authorizes, and refuse unauthorized overrides.

Save each visual's source as a `.fig` file inside the project workspace and export review evidence (PNG or SVG) from OpenPencil. Drawio is reserved for diagrams through `coding-diagrams`; never use drawio files, hand-written SVG or ad-hoc HTML/CSS mockups as UI substitutes. A missing OpenPencil MCP server, authoring reference or export blocks the visual work and leaves no fallback artifact. OpenPencil exports are design evidence only; they never replace runtime interaction or assistive-technology proof in the project tests.

| Journey visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence |
|---|---|---|---|---|---|
| {journey visual} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} |
## OpenPencil page and frame inventory

Record every page with a canonical page number and title, every screen exactly once, and every modal as a state frame of its base screen with the same dimension and controls. List pagination, loading, empty and error states. Refuse export when a page is orphan, a screen is a pass-through, or a modal dimension differs.


## Required diagrams

Create a **flowchart** main diagram of the user journey with decision points, success, back/cancel, and recovery. Add a **state** diagram for asynchronous interaction states and a **sequence** per use case for user/system feedback. Wireframes may supplement these but do not replace required diagrams.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Usability gates

Bind real interaction/E2E and accessibility commands to inspected project definitions: absolute working directory, exact command, definition path:line, devices/input modes, expected exit/output. Require exit 0, all task scenarios passing, no trapped or lost focus, and measured success/time/error limits met. Define the evaluation sample and numeric limits with user evidence before approval. Missing tests block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Cover empty/loading/failed/offline/denied states, repeated activation, slow response, interrupted navigation, and cancellation without data loss. No color-only feedback, unexplained disabled action, or platform-inappropriate guidance. Retain findings, unresolved verifiers, review verdict, and final Diagrams table.
