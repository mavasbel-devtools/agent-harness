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
- The selected rows of the `coding-planning` selection table; the table decides which templates are required.

## Steps

Follow specification-first, test-first delivery: author the experience, accessibility and visual-state specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

1. Inspect users, tasks, current screens, token authority, platform, device matrix and existing findings.
   - Load `ui-ux-pro-max` and check each search result against the actual interaction and platform.
   - On an empty or off-topic result retry once; then label the guidance as general and record the gap. Never persist unverified guidance.
2. Complete the templates the selection table requires for the evidence:
   - UI interaction: the [UI/UX design](assets/templates/designs/documents/experience/ui-ux-design.md), [design system](assets/templates/designs/documents/experience/design-system.md),
     [accessibility](assets/templates/designs/documents/experience/accessibility.md) and [UI delivery](assets/templates/plans/extensions/ui-ux-delivery.md) documents,
     plus the [screen spec](assets/templates/designs/documents/experience/ui-specification.md) or [component spec](assets/templates/designs/documents/experience/ui-specification.md).
   - Reusable component: the component spec. Design tokens: the design system.
   - Interface copy: the [content design](assets/templates/designs/documents/experience/content-design.md),
     when labels, error language or localization change.
   - Existing master and page overrides stay authoritative unless a change to them is authorized.
3. Bind the token, copy and state sources instead of copying their values.
4. Adopt the [interaction cases](assets/templates/designs/scenarios/experience/ui-interaction-cases.md)
   and the [accessibility cases](assets/templates/designs/scenarios/experience/accessibility-cases.md);
   for visual changes add the [visual regression cases](assets/templates/designs/scenarios/experience/visual-regression-cases.md).
   - Include loading, empty and error states, long text, keyboard escape and focus return, announcements, repeated activation and cancelled async work.
   - Automated scanning cannot prove manual assistive-technology outcomes.
5. Bind the UI delivery extension to the actual state and device checks and exposure criteria.
6. Get the flow, state and sequence diagrams from `coding-diagrams`; wireframes are supplemental.

## Gate

- The plan binds the real visual, interaction and manual assistive-technology checks, each with its expected result.
- Every required state and device of the matrix has a recorded result.

## Stop and recovery

- Stop on a missing required guidance resource, an inaccessible recovery path or absent device evidence.
- Preserve entered data and existing journeys; main may hold exposure or restore a compatible prior experience.
- Return changed criteria to planning; visual similarity is never accessibility proof.
- No guidance call installs tools or grants permissions.

## Outputs

- The completed experience documents and adopted scenarios the selection requires, at the destinations recorded in the plan.
- The bound visual, interaction and manual gates in the plan.
