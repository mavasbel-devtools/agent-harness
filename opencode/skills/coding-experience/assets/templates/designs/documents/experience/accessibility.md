# Accessibility verification design

Make each affected task operable and understandable with the declared assistive and alternative inputs.

## Accessibility scope and target

Select for UI creation/change or an accessibility defect. Record affected tasks/screens/components, platform evidence, and the owner-confirmed WCAG version and target conformance level for web work; for native work identify applicable platform requirements and the verified mapping to WCAG outcomes. Name supported browser/device/assistive technology combinations, existing audit findings, and exclusions with reasons. Do not claim conformance from automated checks alone.

## Outcome-specific guidance

Explicitly load `ui-ux-pro-max`. Search one observable outcome at a time: for example error-summary focus, unobscured focus, drag alternatives, or accessible authentication. Verify returned domain/category, top-result identity, and fit to the specific interaction/criterion and platform; a generic accessibility result is insufficient. Retry once if empty/off-topic. Retain query/mode, skill/data version, verified guidance, acceptance/rejection rationale, and source paths. If still unmatched, label general guidance and do not persist unverified results. The skill does not install tooling.

## Task and criterion mapping

| Task/element | Criterion or platform requirement | Keyboard/input behavior | Name/role/state/announcement | Manual method | Expected result |
|---|---|---|---|---|---|
| {target} | {verified requirement} | {steps} | {semantics} | {AT/device steps} | {binary observation} |

Specify focus entry/order/return, error identification and summary, contrast measurements, zoom/reflow/text resizing, reduced motion, media alternatives, authentication, and pointer/gesture alternatives as applicable. Record actual tested values rather than copying mobile-only targets onto web controls.

## Remediation and exceptions

For each failed criterion, record affected task, user impact, reproducible evidence, remediation owner, due date, and retest method. Record any requested exception with its exact scope, approver, expiry, accessible alternative, and remaining user harm. An approved exception does not make a failed criterion conformant: retain the failure in the report and limit any conformance claim to the scope actually proven. Closure requires the bound retest to pass or the unresolved exception to remain explicitly open.

## OpenPencil accessibility visuals

Author annotated focus, keyboard-order and assistive-state visuals with the `open-pencil` MCP server. Call `get_authoring_reference` before writing any design JSX; inspect existing documents with `list_documents`, pages with `list_pages` and the page tree and existing masters with `get_page_tree` before editing, and touch only authorized pages, frames or overrides.

Save each visual as a `.fig` source in the project workspace and export evidence from OpenPencil. Drawio is reserved for diagrams through `coding-diagrams`; never substitute drawio files, hand-written SVG or ad-hoc HTML/CSS mockups for UI visuals. A missing OpenPencil tool or authoring reference blocks visual work. Record the document path, page ID, frame ID, exported evidence paths and authoring-reference evidence below; design visuals never replace manual keyboard and assistive-technology observations or runtime accessibility tests.

| Accessibility visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence |
|---|---|---|---|---|---|
| {focus or state visual} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} |

## Required diagrams

Create a **flowchart** main diagram of keyboard/assistive task navigation, error recovery, and escape paths. Add a **state** diagram for focus and announcements across modal, validation, or asynchronous states.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Automated and manual gates

Bind the real accessibility test command and report validator from project definitions: absolute working directory, exact invocation, definition path:line, matrix, expected exit/output. Require exit 0 and zero unresolved target-level findings. For manual tasks, record literal steps, expected observation, observed result, tester, and evidence; bind their result-record check to a real command requiring every row pass. Missing checks or untested matrix entries block conformance claims. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Test no pointer, missing/failed media, long/localized text, blocked authentication, validation failure, obscured focus, rapid state changes, timeout, and cancellation. No focus traps, color-only meaning, silent errors, or inaccessible drag-only actions. Retain evidence, unknown verifiers, review verdict, and final Diagrams table.
