# User experience and interaction design

Make a user's task understandable, achievable, and recoverable on the actual target platform.

## Experience trigger and task evidence

Select for a new or changed user journey, navigation model, or interaction. Record users, observed task/problem, platform and stack evidence, entry/exit points, success measure, constraints, and non-goals. Select companion screen, component, design-system, content, accessibility, and interaction scenarios only where their triggers apply.

## Design guidance provenance

Explicitly load `ui-ux-pro-max` before choosing guidance. Use a design-system search for a new product/page direction; use one focused domain search for each distinct interaction concern and a separate verified-stack search when needed. Queries have one intent and 2–5 meaningful terms. Verify returned domain/category, top-result identity, and product/platform fit. Retry an empty/off-topic search once; then label general guidance unverified rather than persisting a false match. Retain query, mode, skill/source version, matched record, accepted/rejected guidance and rationale, and evidence path. The skill provides guidance; it does not install packages or authorize system changes.

## Journey decisions

| Task step | User intent/input | System feedback | Success transition | Recovery/escape | Measurement |
|---|---|---|---|---|---|
| <step> | <intent> | <perceivable response> | <next state> | <error/back/cancel> | <criterion> |

Explain navigation hierarchy, information priority, progressive disclosure, focus movement, data preservation, and confirmation for irreversible actions. Link screen/component authorities for layout and state details.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of the user journey with decision points, success, back/cancel, and recovery. Add a **state** diagram for asynchronous interaction states and a **sequence** per use case for user/system feedback. Wireframes may supplement these but do not replace required diagrams. Use AGENTS.md section 8.4 storage, exports, embeds, inventory, and gates.

## Usability gates

Bind real interaction/E2E and accessibility commands to inspected project definitions: absolute working directory, exact command, definition path:line, devices/input modes, expected exit/output. Require exit 0, all task scenarios passing, no trapped or lost focus, and measured success/time/error limits met. Define the evaluation sample and numeric limits with user evidence before approval. Missing tests block execution until implemented. Record section 8.4 diagram gates.

## Negative requirements

Cover empty/loading/failed/offline/denied states, repeated activation, slow response, interrupted navigation, and cancellation without data loss. No color-only feedback, unexplained disabled action, or platform-inappropriate guidance. Retain findings, unresolved verifiers, review verdict, and final Diagrams table.
