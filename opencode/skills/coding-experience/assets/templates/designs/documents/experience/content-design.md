# Interface content and recovery language

Give users accurate language for deciding, acting, and recovering without exposing private system detail.

## Content trigger and audience

Select when labels, instructions, errors, notifications, onboarding, or localization behavior changes. Name task/audience, reading context, product terminology authority, locales, delivery channels, current copy evidence, and excluded editorial work.

## Message inventory

| Message key/location | Trigger/state | User question answered | Exact proposed copy | Action/recovery | Accessible delivery |
|---|---|---|---|---|---|
| {key} | {condition} | {question} | {copy and variable rules} | {next step} | {visible/announcement timing} |

Define voice for normal versus high-stakes situations, consistent action verbs, dates/numbers/units, pluralization, safe interpolation, text expansion, fallback locale, and ownership of translations. Link authoritative error conditions and state specs rather than inventing system behavior in prose.

## Guidance provenance for UI copy

Load `ui-ux-pro-max` explicitly for interface content. Use a focused semantic-outcome domain search such as error clarity or label wrapping, then a separate detected-stack search only if implementation needs it. Verify category/domain, top result identity, and platform/task fit. Retry once on no/off-topic result. Retain query/mode, source/skill version, verified record, chosen/rejected guidance, and rationale; do not persist unverified matches. This skill offers design guidance, not package installation.

## OpenPencil content visuals

When copy is shown in a UI mockup, error-state visual or notification layout, author that visual with the `open-pencil` MCP server. Call `get_authoring_reference` before writing any design JSX; inspect existing documents with `list_documents`, pages with `list_pages` and the page tree and masters with `get_page_tree` before editing, and change only authorized frames or overrides.

Save the `.fig` source inside the project workspace and export review evidence from OpenPencil. Drawio is reserved for diagrams through `coding-diagrams`; never use drawio files, hand-written SVG or ad-hoc HTML/CSS mockups as copy visuals. Missing OpenPencil tooling or authoring reference blocks the visual work. Record the document path, page ID, frame ID, exported evidence paths and authoring-reference evidence below; a design export never replaces runtime message-key, localization or announcement tests.

| Copy visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence |
|---|---|---|---|---|---|
| {copy or error visual} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} |

## Required diagrams

Create a **flowchart** main diagram mapping task decisions to messages, actions, and recovery. Add a **state** diagram when async notifications must be ordered or deduplicated.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Content acceptance gates

Bind actual message-key, localization/interpolation, and UI-state test commands to inspected project definitions. Record absolute working directory, exact command, definition path:line, locales/fixtures, expected exit/output. Require exit 0, zero missing keys/placeholders, zero incorrect recovery actions or private identifiers, and all declared expansion/announcement cases passing. Missing checks block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

No blame, false success, unexplained technical code as sole guidance, secret interpolation, or promise unsupported by the contract. Cover unavailable translation, ambiguous plural/zero, oversized value, denied action, repeated alerts, timeout, and cancellation. Retain comprehension findings, unresolved verifiers, review decision, and final Diagrams table.
