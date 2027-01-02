# Design system and token contract

Establish a coherent visual language with traceable tokens and controlled exceptions.

## System-wide trigger

Select for a new visual direction or shared token, theme, typography, spacing, motion, or component-policy change. Name product/audience/platform, existing brand constraints, actual implementation stack, consuming surfaces, and excluded brands/platforms.

## Verified direction and provenance

Load `ui-ux-pro-max` explicitly. For a new system, use its design-system search with one dominant product/style intent; for a targeted change, use the relevant focused domain. Verify returned category/domain, top result identity, and product/platform fit; retry once if empty/off-topic. If no match is verified, label general fallback guidance and do not persist unverified output. Retain query/mode, dataset/skill version, verified results, rejected alternatives, adopted rules, and rationale. Read any existing master and page overrides before proposing changes; keep their authority and do not overwrite them without authorization. Persist only verified output to an explicitly approved destination. The skill neither installs packages nor modifies the OS.

## Token architecture

| Primitive | Semantic token/meaning | Component binding | Theme values | Unit/constraint | Source |
|---|---|---|---|---|---|
| {value} | {role} | {component part/state} | {light/dark/other} | {rule} | {provenance} |

Define typography scales/fallbacks, spacing/layout scales, radius/elevation, icon family/semantics, contrast pairs, motion purpose/duration/easing, and reduced-motion alternatives. Explain primitive → semantic → component references, override precedence, and allowed exceptions with owners. Link component specifications for behavior.

Specify supported component variants by purpose, size, emphasis, and interaction state. For each variant bind semantic tokens per theme, permitted combinations, consuming component specification, and visual fixture. Explain variant precedence and reject unsupported combinations rather than silently falling back. Include every supported variant in cross-theme contrast and visual acceptance; do not create a variant without a consuming task.

## Adoption and evolution

Inventory consuming components, deprecated tokens, replacements, migration order, versioning, and visual baseline approval. Explain how theme switching and page overrides remain deterministic.

## OpenPencil design-system visuals

Author token swatches, theme boards and component variant fixtures with the `open-pencil` MCP server. Call `get_authoring_reference` before writing any design JSX, then inspect existing documents with `list_documents`, pages with `list_pages` and the page tree with masters using `get_page_tree`. Read existing master components, variables and page overrides before proposing edits; change only authorized overrides, refuse unauthorized overrides and leave unrelated pages and components unchanged.

Save each visual source as `.fig` inside the project workspace and export theme and variant evidence from OpenPencil. Drawio is reserved for diagrams through `coding-diagrams`; drawio files, hand-written SVG and ad-hoc HTML/CSS mockups are forbidden as UI substitutes. Missing OpenPencil MCP, authoring reference or export blocks the visual work without changing existing visuals; exports never replace runtime contrast or visual-regression tests.

| System visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence |
|---|---|---|---|---|---|
| {token or variant visual} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} |
## Component reuse and sync

Keep one component per screen or block with no duplicate component; reuse the shared component. Record the design digest and code commit before sync, and run visual regression against the updated design after sync.


## Required diagrams

Create an **architecture** main diagram of primitive, semantic, and component token layers, theme bindings, and override direction. Add a **flowchart** of master/page resolution and invalid-token rejection. Visual swatches are supplemental.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## System consistency gates

Bind real token-reference validation, contrast, and cross-theme visual commands with absolute working directory, exact invocation, definition path:line, fixture scope, expected exit/output. Require exit 0, zero unresolved/cyclic tokens, all declared contrast targets met, zero unauthorized hardcoded exceptions, and approved visual baselines across themes. Missing checks block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Reject cyclic/unknown references, accidental cross-brand overrides, unreadable composed overlays, and motion without an equivalent reduced-motion path. Test missing font/token/theme and oversized text. Retain provenance, unresolved verifiers, review verdict, and final Diagrams table.
