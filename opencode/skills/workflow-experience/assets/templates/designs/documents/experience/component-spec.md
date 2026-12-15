# Interactive component specification

Define a reusable visual control's public behavior and every reachable state.

## Control trigger and reuse boundary

Select for a new or changed visual component, variant, or interaction. Name semantic purpose, existing primitive inspected, consumers, actual platform, supported variants, and excluded uses. Prefer an existing component; justify a new one by an unmet task.

## Public interface and anatomy

Specify inputs, slots, defaults, controlled/uncontrolled ownership if applicable, emitted events, validation, and prohibited combinations. Name visual parts, semantic role/name, focusable element, token references, hit area, and content constraints. Distinguish decorative icons, meaningful icons, and icon controls.

## Interaction transition contract

| Current state | Pointer/key/assistive event | Guard | Next state | Emitted event | Focus and announcement |
|---|---|---|---|---|---|
| {state} | {event} | {condition} | {state} | {payload/order} | {behavior} |

Include disabled, hovered, focused, pressed, selected/expanded, pending, invalid, and failed states where meaningful. Define repeated activation, animation interruption, cleanup/unmount, and reduced-motion behavior.

Define the keyboard contract explicitly: tab entry/exit, activation keys, arrow-key navigation where appropriate, Escape behavior, focus return, and behavior when a focused item becomes disabled or disappears. Record each supported key's state transition and emitted event in the interaction contract; verify that pointer and keyboard paths achieve the same task without duplicate activation.

## Focused design evidence

Explicitly load `ui-ux-pro-max`; choose one outcome-specific domain query for the control and a verified-stack query only when needed. Check returned domain/category, top-result identity, and platform fit; retry once on no/off-topic result. Retain query, mode, skill/data version, verified record, chosen/rejected guidance, and rationale. Label general fallback guidance when no match is verified; never persist unverified output. The skill is guidance, not a package installer.

## Required diagrams

Create a **state** main diagram of control states, events, guards, and disabled/error transitions. Add a **sequence** per component use case showing consumer events, focus, and asynchronous resolution.

Add anatomy drawings where the states alone do not show the layout.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Component acceptance gates

Bind real interaction, visual, and accessibility test commands from source definitions. Record absolute working directory, exact command, definition path:line, variant/input/theme matrix, expected exit/output. Require exit 0, every transition exercised, correct event count/order, zero focus/semantic defects, and zero unexplained visual differences. Missing tests block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

No action from a disabled control, duplicate submit, unlabeled icon control, layout-shifting feedback, or mouse-only escape. Test invalid property combinations, rapid interruption, timeout, cancellation, long labels, and removed focused elements. Retain findings, verifier-owned unknowns, review verdict, and final Diagrams table.
