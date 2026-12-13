# UI interaction cases

Specify the visible state, focus and side effects of an interactive task, including interruption and recovery.

## Selection trigger

Select for control behavior, navigation, forms, dialogs or asynchronous feedback changes. Bind absolute screen/component, interaction-policy and use-case paths. Example task: edit a collection name in a dialog; approve or replace its behavior before adoption.

## State-transition script

| Start and event | Next visible state | Focus and announcement | Side-effect oracle |
|---|---|---|---|
| Collection page; activate Rename | Dialog with current name Fern | Name input focused; dialog name exposed | No write |
| Editing; replace name with Grove | Dirty dialog with enabled Save | Focus stays in input | No write before save |
| Dirty; activate Save once or twice quickly | Saving feedback; duplicate submission suppressed | Pending state exposed without losing focus | Exactly one rename request |
| Saving; success | Dialog closes; page says Grove | Focus returns to Rename; success announced once | Exactly one persisted name Grove |
| Dirty; submit blank name | Inline field error; dialog stays open | Error associated with name; correction reachable | Zero writes |
| Saving; dependency rejects | Error feedback; typed name retained; retry available | Error announced; retry reachable | No false success or name change |
| Dirty; activate Cancel | Dialog closes; page still Fern | Focus returns to Rename | Zero writes |
| Saving; navigate away or cancel if supported | Contract-defined cancelled/pending state | No update announced on a detached view | No late duplicate request or fabricated success |

## Required data, fixtures and oracles

Use one run-owned collection, original/edited/blank/maximum-length names, deterministic delayed response and controlled failure. Bind field limits, Escape/backdrop behavior, unsaved-change policy and cancellation semantics from approved sources; do not guess them. Observe persisted name and request count independently from displayed text. Map descriptive tags to entry-point tests and applicable test tiers.

## Responsive and inclusive checks

Run the rename, save, cancel and recovery script through each supported input modality: keyboard activation/traversal, pointer click and touch tap. Each modality must reach the same persisted name, single-request count and recoverable error state. Test dragging or releasing a pointer/touch outside an action target under the bound activation policy: it must not accidentally save or dismiss unsaved changes. Capture focus after keyboard actions and visible feedback after pointer/touch actions; touch-only success cannot substitute for keyboard evidence. Record unsupported modalities with product-scope evidence rather than leaving them untested.

At approved narrow/wide widths and zoom settings, verify the dialog's actions remain reachable, text does not cover controls and the keyboard order matches reading order. Bind motion, localization and assistive-technology expectations to their authoritative records; use a long translated name and reduced-motion setting where supported. Accessibility conformance belongs in its selected companion record rather than being inferred from a working mouse path.

## Isolation and cleanup

Start each case from original name Fern and a fresh session. Cancel delayed responses, close dialogs, clear owned browser state and delete the owned collection in teardown. Prove zero pending requests and owned records; restoring a shared real collection is not an acceptable fixture strategy.

## Required diagrams

Require `State: rename collection dialog` with closed, editing, dirty, saving and error states; label cancel, validation failure, retry, success and duplicate-submit guard. Require `Sequence: rename collection` showing user, UI entry point, application port and persistence boundary with the one-write assertion and failure return. Apply AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, one file per diagram, 15-box limit, unchanged tree names, zoom links and once-only embeds; finish with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The UI test owner binds exact interaction runner, browser/environment matrix, request observer, persistence verifier and cleanup commands with absolute working directories, case selectors and evidence paths. Commands are **unbound**. Pass requires every transition's text/focus/announcement and side-effect assertions, zero duplicate or late requests, all configured viewport cases passing, zero missing tagged cases and cleanup counts 0; verification commands exit 0. Unbound cancellation or dismissal behavior blocks those cases.

Bind concrete section 8.4 checks: fresh export/source count 1, target checks exit 0 and box check `ok`. Documentation-only authoring has no runtime coverage/mutation gate; adopted UI code keeps applicable tier gates.
