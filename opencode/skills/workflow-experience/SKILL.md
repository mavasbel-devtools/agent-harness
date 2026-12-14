---
name: workflow-experience
description: Design and verify UI tasks, screens, reusable controls, tokens, interface copy, accessibility and visual states. Use for small interaction changes and accessibility defects as well as new interfaces.
---

# Task-centered experience

Produce consistent, usable behavior with actual input and assistive evidence. Implementation allocation belongs to foundation; measurement allocation belongs to quality.

1. Inspect users/tasks, current screens, brand/token authority, platform, supported input/device matrix and existing findings. Load `ui-ux-pro-max` before guidance work. Verify focused search results against the actual interaction/platform; retry once on no/off-topic output, then label general fallback guidance and retain the gap. Do not persist unverified guidance.
2. Use [UI/UX](assets/templates/designs/documents/experience/ui-ux-design.md) for journeys; [design system](assets/templates/designs/documents/experience/design-system.md) for shared token/variant changes; [screen](assets/templates/designs/documents/experience/screen-spec.md) and [component](assets/templates/designs/documents/experience/component-spec.md) for concrete surfaces. Existing master/page overrides remain authoritative unless a change is authorized.
3. Complete [accessibility](assets/templates/designs/documents/experience/accessibility.md) for target criteria and manual matrix. Use [content](assets/templates/designs/documents/experience/content-design.md) when labels, error language or localization change. Bind token, copy and state sources rather than duplicating values.
4. Adopt [interaction](assets/templates/designs/scenarios/experience/ui-interaction-cases.md), [accessibility cases](assets/templates/designs/scenarios/experience/accessibility-cases.md) and, for visual changes, [visual regression](assets/templates/designs/scenarios/experience/visual-regression-cases.md). Include loading/empty/error, long text, keyboard escape/focus return, announcements, repeated activation and cancelled async work. Automated scanning cannot prove manual assistive outcomes.
5. Bind [UI delivery](assets/templates/plans/extensions/ui-ux-delivery.md) to actual state/device checks and exposure criteria. Ask `workflow-diagrams` for flow/state/sequence models; wireframes are supplemental. Bind real visual, interaction and manual result gates.

Stop on missing required guidance resources, inaccessible recovery or absent device evidence. Preserve entered data and existing journeys; main may hold exposure or restore a compatible prior experience. Return changed criteria to planning rather than accepting visual similarity as accessibility proof. No guidance call installs tools or grants permissions.
