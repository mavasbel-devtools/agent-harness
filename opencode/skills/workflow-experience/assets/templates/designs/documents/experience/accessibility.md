# Accessibility verification design

Make each affected task operable and understandable with the declared assistive and alternative inputs.

## Accessibility scope and target

Select for UI creation/change or an accessibility defect. Record affected tasks/screens/components, platform evidence, and the owner-confirmed WCAG version and target conformance level for web work; for native work identify applicable platform requirements and the verified mapping to WCAG outcomes. Name supported browser/device/assistive technology combinations, existing audit findings, and exclusions with reasons. Do not claim conformance from automated checks alone.

## Outcome-specific guidance

Explicitly load `ui-ux-pro-max`. Search one observable outcome at a time: for example error-summary focus, unobscured focus, drag alternatives, or accessible authentication. Verify returned domain/category, top-result identity, and fit to the specific interaction/criterion and platform; a generic accessibility result is insufficient. Retry once if empty/off-topic. Retain query/mode, skill/data version, verified guidance, acceptance/rejection rationale, and source paths. If still unmatched, label general guidance and do not persist unverified results. The skill does not install tooling.

## Task and criterion mapping

| Task/element | Criterion or platform requirement | Keyboard/input behavior | Name/role/state/announcement | Manual method | Expected result |
|---|---|---|---|---|---|
| <target> | <verified requirement> | <steps> | <semantics> | <AT/device steps> | <binary observation> |

Specify focus entry/order/return, error identification and summary, contrast measurements, zoom/reflow/text resizing, reduced motion, media alternatives, authentication, and pointer/gesture alternatives as applicable. Record actual tested values rather than copying mobile-only targets onto web controls.

## Remediation and exceptions

For each failed criterion, record affected task, user impact, reproducible evidence, remediation owner, due date, and retest method. Record any requested exception with its exact scope, approver, expiry, accessible alternative, and remaining user harm. An approved exception does not make a failed criterion conformant: retain the failure in the report and limit any conformance claim to the scope actually proven. Closure requires the bound retest to pass or the unresolved exception to remain explicitly open.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of keyboard/assistive task navigation, error recovery, and escape paths. Add a **state** diagram for focus and announcements across modal, validation, or asynchronous states. Apply AGENTS.md section 8.4 storage/export, embeds, inventory, and gates.

## Automated and manual gates

Bind the real accessibility test command and report validator from project definitions: absolute working directory, exact invocation, definition path:line, matrix, expected exit/output. Require exit 0 and zero unresolved target-level findings. For manual tasks, record literal steps, expected observation, observed result, tester, and evidence; bind their result-record check to a real command requiring every row pass. Missing checks or untested matrix entries block conformance claims. Record section 8.4 diagram gates.

## Negative requirements

Test no pointer, missing/failed media, long/localized text, blocked authentication, validation failure, obscured focus, rapid state changes, timeout, and cancellation. No focus traps, color-only meaning, silent errors, or inaccessible drag-only actions. Retain evidence, unknown verifiers, review verdict, and final Diagrams table.
