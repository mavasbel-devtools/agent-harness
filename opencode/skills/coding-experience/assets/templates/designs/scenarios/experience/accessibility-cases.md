# Accessibility cases

Prove users can perceive, operate and recover from a task using the project's supported input and assistive modes.

## Selection trigger and evaluation contract

Select for user-facing controls, content structure, focus, errors or layout changes. Bind absolute accessibility requirements, target standard/version/level, design tokens, supported browser/assistive-technology matrix and manual test method. Example task is subscribing to a newsletter using a synthetic address; this is an evaluation script, not a conformance claim or invented standard threshold.

## Task transcript and observations

| Task step | Keyboard-only observation required | Assistive observation required | Failure condition |
|---|---|---|---|
| Reach signup section | Logical traversal reaches email and Subscribe; focus visible | Section and field have meaningful names | Hidden or unreachable control |
| Enter valid synthetic address and submit | No pointer required; focus remains meaningful | Pending feedback exposed; success announced once | Silent completion or duplicate announcement |
| Submit empty/invalid address | Correction reachable without restarting | Field identified as invalid; error linked to the field | Color-only error or unassociated message |
| Correct and resubmit | Previous input retained and editable | Error clears and success is understandable | Stale error or trapped focus |
| Trigger dependency failure | Retry reachable; no keyboard trap | Failure explained without internal details | False success or inaccessible recovery |

## Criterion-to-interaction evidence

For each applicable criterion in the selected standard, bind its exact identifier, authoritative URL, tested interaction, supported environment and pass/fail evidence. Name/role/value criteria map to locating and operating the email field and Subscribe control; keyboard/focus criteria map to the full task and retry traversal; error-identification criteria map to invalid submission and correction. Record the actual association and focus observations, not merely that an automated scan passed. A deliberately removed accessible label in an isolated negative fixture must fail the name/role/value evaluation while the approved component passes. Any failed criterion gets a remediation owner and a retest interaction; it remains open until that same evidence passes.

## Required data, fixtures and oracles

Use synthetic valid/invalid addresses, delayed success and failure responses, accessible-name/relationship snapshots and an independently verified subscription inventory. Record actual keyboard sequence, focus order, spoken output and task result for each supported environment. Bind exact expected labels and feedback from approved copy; allow platform-specific speech only under a documented equivalence rule. Automated checks complement, not replace, manual keyboard and assistive evaluation.

## Responsive and inclusive evaluation

Bind numeric zoom/reflow, contrast, target-size and motion thresholds to the chosen requirement source; they are unknown until supplied. Test the approved narrow width and zoom settings, long localized labels, contrast modes and reduced motion. Record measured contrast values, clipping/overlap, order changes and whether essential status remains available without animation. Positive: complete and confirm one subscription. Negative: invalid input and dependency failure remain operable with no unintended subscription.

## Isolation and cleanup

Use a fresh browser profile and run-owned address namespace; avoid real email delivery. Restore zoom, motion and contrast settings, cancel pending requests and delete owned subscriptions. Cleanup proves zero pending requests and owned subscriptions and restored profile settings. Keep sanitized observations, never participant personal details.

## Required diagrams

Require `Flowchart: accessible signup recovery` with entry, named email field, validation, submitting, success and correctable error; annotate focus destination and announcement at each outcome. A screenshot is supporting evidence, not a substitute diagram kind.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## OpenPencil accessibility visuals

Author every annotated focus, keyboard-order or assistive-state visual used by these cases with the `open-pencil` MCP server. Call `get_authoring_reference` before writing any design JSX, then inspect existing documents with `list_documents`, pages with `list_pages` and the page tree and masters with `get_page_tree`; change only authorized pages, frames or overrides.

Save each visual's source as a `.fig` file inside the project workspace and export review evidence from OpenPencil. Drawio is reserved for diagrams through `coding-diagrams`; never use drawio files, hand-written SVG or ad-hoc HTML/CSS mockups as UI substitutes. Record each visual below with its document path, page ID, frame ID, exported evidence paths and authoring-reference evidence. Missing OpenPencil MCP, authoring reference or export blocks the visual work and leaves no fallback artifact.

OpenPencil exports are design and review evidence only. They never replace runtime accessibility tests or recorded manual keyboard and assistive-technology observations, and a passing design export does not close any criterion row above.

| Accessibility visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence |
|---|---|---|---|---|---|
| {focus or state visual} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} |

## Project-command bindings and binary gates

The accessibility owner binds exact automated evaluation, task-runner, inventory and cleanup commands with absolute working directories, environment selectors and report paths. Manual rows bind a named reviewer, scripted procedure, evidence path and an exact report-verifier command; manual review is not an executable placeholder. Commands and numeric targets are **unbound**. Pass requires all task observations in every supported environment, zero violated selected requirements, measured values within bound limits, complete signed manual evidence, exactly one subscription on positive flow, zero on rejected flows and cleanup counts 0; report verifiers exit 0. An automated-only run cannot close unperformed manual rows.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Template documentation has no runtime coverage/mutation run; changed UI retains its code gates.
