# Screen specification

Specify one route or view so its layout, data, and transitions can be implemented without guessing.

## Screen selection and identity

Select when a screen is added or its composition changes. Name route/view identifier, user permission, journey reference, supported platform/viewport evidence, data sources, and exclusions. Identify reusable components rather than redesigning their internals here.

## Layout and reading order

Describe regions in visual and semantic reading order, headings/landmarks, primary/secondary actions, data priority, sticky elements, scrolling, and focus entry/return. Provide annotated layouts at the evidenced breakpoints, zoom/text sizes, orientations, themes, and long/localized-content cases. State what wraps, collapses, moves, or remains fixed.

## State-to-layout mapping

| Screen state | Data condition | Visible regions/copy source | Enabled actions | Focus/announcement | Exit |
|---|---|---|---|---|---|
| <initial/loading/empty/ready/error/denied> | <condition> | <layout and content reference> | <actions> | <behavior> | <transition> |

## Guidance verification

Load `ui-ux-pro-max` explicitly. Search one focused outcome such as obscured focus or dense data navigation in the relevant domain, then the detected stack only for a separate implementation concern. Verify domain/category, top record, and platform fit; retry once if empty or off-topic. Retain query/mode, matched source/version, adopted guidance, rejected guidance, and rationale in design provenance. No verified match means label general guidance; do not persist unverified search output. This skill does not install dependencies.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **state** main diagram of screen states and route/action guards. Add a **flowchart** for entry, primary task, back navigation, and recovery. Include annotated wireframes as supplemental visual evidence. Apply AGENTS.md section 8.4 supported diagram kinds, storage, source/export, embeds, inventory, and gates.

## Screen acceptance gates

Bind actual route/E2E, screenshot comparison, and accessibility commands from project definitions, with absolute working directory, exact invocation, definition path:line, viewport/theme/locale matrix, and expected exit/output. Require exit 0, zero unexplained screenshot changes, clipped critical content, missing states, or unreachable actions. Missing tools are planned checks and block execution until present. Record section 8.4 diagram gates.

## Negative requirements

No hidden focused control behind sticky UI, blank failure screen, unauthorized data flash, or loss of entered data on recoverable errors. Cover direct-link denial, stale data, oversized text, missing image, timeout, and cancellation. Retain evidence, open verifiers, review result, and final Diagrams table.
