---
name: coding-experience
description: >-
  Design and verify UI tasks, screens, reusable components, design tokens, interface copy, accessibility and visual
  states. Use for small interaction changes and accessibility defects as well as new interfaces. Not for allocating code
  to modules (use `coding-foundation`) or for test measurement (use `coding-quality`).
---

# Task-centred experience

Produce consistent, usable behaviour, proven with real input and assistive-technology evidence.

## When to use

- A UI interaction, screen, reusable component, design token, interface copy or visual change.
- An accessibility defect.

## Inputs

- The users and tasks, current screens, brand and token authority, platform and the supported input and device matrix.
- Existing findings.
- The skill `ui-ux-pro-max`, loaded before any guidance work.
- The `open-pencil` MCP server with its `get_authoring_reference`, `list_documents`, `list_pages`, `get_page_tree`, authoring tools and `export_image`/`export_svg`; OpenPencil MCP is for UI/UX visuals only and drawio is reserved for diagrams through `coding-diagrams`. Missing MCP blocks visual work.
- The selected rows of the `coding-planning` selection table; the table decides which templates are required.

## Steps

Follow specification-first, test-first delivery: author the experience, accessibility and visual-state specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

### React frontend architecture

When React is the approved frontend framework, always use Model-View-ViewModel (MVVM). Model owns domain data and API contracts; View renders and forwards user events; ViewModel owns presentation state, commands, validation and one-way data flow. Dependencies point View -> ViewModel -> Model; View has no direct domain or API dependency and ViewModel has no DOM dependency.

### Design-artifact-first principle (visually rich work)

For mobile app, web app, desktop app and other visually rich screens, define all design artifacts in OpenPencil before UI code:

1. Define styles, tokens, atoms, molecules, organisms, templates, pages, mockups and prototypes.
2. Author every artifact with actual OpenPencil components, not flat drawings or substitutes.
3. Verify that tokens, styles, component hierarchy, states and prototypes are complete and mutually consistent.
4. Record the OpenPencil document, page, frame, component and prototype evidence in the selected UI templates.

Until this gate passes, do not implement UI code. After the gate passes, export tokens and implement UI code in order: atoms, fragments, primitives, components, containers, layouts and slots. Existing OpenPencil authoring, save, export and runtime proof rules still apply.

1. Inspect users, tasks, current screens, token authority, platform, device matrix and existing findings.
   - Load `ui-ux-pro-max` and check each search result against the actual interaction and platform.
   - On an empty or off-topic result retry once; then label the guidance as general and record the gap. Never persist unverified guidance.
2. Author every UI visual with OpenPencil through the `open-pencil` MCP server.
   - All UI/UX design reading, editing, saving and export use `open-pencil` MCP tools through `execute`; do not call `@open-pencil/cli` or another OpenPencil CLI from shell. When the MCP server is unreachable, record the failure and repair it or report `BLOCKED` instead of switching to the CLI.
   - Call `get_authoring_reference` before writing any design JSX; then inspect existing documents with `list_documents`, pages with `list_pages` and the page tree, masters and overrides with `get_page_tree`.
   - Change only the pages, frames, components or overrides the task authorizes; never overwrite an unrelated `.fig` document, page, master or override, and refuse unauthorized overrides.
   - Save each visual's source as a `.fig` file inside the project workspace and export review evidence (PNG or SVG) from OpenPencil. Record the document path, page ID, frame ID, exported evidence paths and authoring-reference evidence in the selected UI templates.
   - Drawio is reserved for diagrams through `coding-diagrams`; never use `.drawio` files, hand-written SVG or ad-hoc HTML/CSS mockups as substitutes for an OpenPencil visual. A missing OpenPencil MCP server, authoring reference or export blocks visual work and creates no fallback artifact.
   - OpenPencil exports are design and review evidence only; they never replace runtime visual-regression, interaction or assistive-technology proof.
3. Complete the templates the selection table requires for the evidence:
   - UI interaction: the [UI/UX design](assets/templates/designs/documents/experience/ui-ux-design.md), [design system](assets/templates/designs/documents/experience/design-system.md),
     [accessibility](assets/templates/designs/documents/experience/accessibility.md) and [UI delivery](assets/templates/plans/extensions/ui-ux-delivery.md) documents,
     plus the [screen spec](assets/templates/designs/documents/experience/ui-specification.md) or [component spec](assets/templates/designs/documents/experience/ui-specification.md).
   - Reusable component: the component spec. Design tokens: the design system.
   - Interface copy: the [content design](assets/templates/designs/documents/experience/content-design.md),
     when labels, error language or localization change.
   - Existing master and page overrides stay authoritative unless a change to them is authorized.
4. Bind the token, copy and state sources instead of copying their values.
5. Adopt the [interaction cases](assets/templates/designs/scenarios/experience/ui-interaction-cases.md)
   and the [accessibility cases](assets/templates/designs/scenarios/experience/accessibility-cases.md);
   for visual changes add the [visual regression cases](assets/templates/designs/scenarios/experience/visual-regression-cases.md).
   - Include loading, empty and error states, long text, keyboard escape and focus return, announcements, repeated activation and cancelled async work.
   - Automated scanning cannot prove manual assistive-technology outcomes.
6. Bind the UI delivery extension to the actual state and device checks and exposure criteria.
7. Get the flow, state and sequence diagrams from `coding-diagrams`; wireframes are supplemental and, when showing a UI screen, are authored in OpenPencil like every other UI visual.

## Gate

- Every UI visual records its OpenPencil `.fig` source path inside the project workspace, page ID, frame ID, exported evidence paths and authoring-reference evidence.
- Design-artifact-first gate: every required style, token, atom, molecule, organism, template, page, mockup and prototype exists in OpenPencil as actual components and is consistent; UI code starts only after this gate passes, beginning with exported tokens and then atoms, fragments, primitives, components, containers, layouts and slots.
- Before export, record the OpenPencil page and frame inventory: every page has a canonical page number and title, every screen appears exactly once, every modal is a state frame of its base screen with the same dimension and controls, no orphan or pass-through screen exists, and pagination, loading, empty and error states are listed.
- Component reuse and sync gate: Keep one component per screen or block with no duplicate component; reuse the shared component. Record the design digest and code commit before sync, and run visual regression against the updated design after sync.
- No drawio file, hand-written SVG or ad-hoc HTML/CSS mockup is accepted as a UI visual; drawio is reserved for diagrams through `coding-diagrams`, and OpenPencil exports never substitute for runtime proof.
- The plan binds the real visual, interaction and manual assistive-technology checks, each with its expected result.
- Every required state and device of the matrix has a recorded result.

## Stop and recovery

- Stop on a missing required guidance resource, an inaccessible recovery path or absent device evidence.
- Stop when the OpenPencil MCP server, `get_authoring_reference` or export is unavailable, report the missing capability and create no fallback visual.
- Stop when a required design artifact is missing, is not an actual OpenPencil component, or is inconsistent with the tokens, component hierarchy, states or prototypes; complete the design before UI code.
- Preserve entered data and existing journeys; main may hold exposure or restore a compatible prior experience.
- Return changed criteria to planning; visual similarity is never accessibility proof.
- No guidance call installs tools or grants permissions.

## Outputs

- The completed experience documents and adopted scenarios the selection requires, at the destinations recorded in the plan.
- The OpenPencil `.fig` document paths, page IDs, frame IDs and exported evidence paths for every UI visual.
- The bound visual, interaction and manual gates in the plan.
