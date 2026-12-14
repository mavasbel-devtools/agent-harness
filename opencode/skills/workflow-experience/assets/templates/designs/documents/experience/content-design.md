# Interface content and recovery language

Give users accurate language for deciding, acting, and recovering without exposing private system detail.

## Content trigger and audience

Select when labels, instructions, errors, notifications, onboarding, or localization behavior changes. Name task/audience, reading context, product terminology authority, locales, delivery channels, current copy evidence, and excluded editorial work.

## Message inventory

| Message key/location | Trigger/state | User question answered | Exact proposed copy | Action/recovery | Accessible delivery |
|---|---|---|---|---|---|
| <key> | <condition> | <question> | <copy and variable rules> | <next step> | <visible/announcement timing> |

Define voice for normal versus high-stakes situations, consistent action verbs, dates/numbers/units, pluralization, safe interpolation, text expansion, fallback locale, and ownership of translations. Link authoritative error conditions and state specs rather than inventing system behavior in prose.

## Guidance provenance for UI copy

Load `ui-ux-pro-max` explicitly for interface content. Use a focused semantic-outcome domain search such as error clarity or label wrapping, then a separate detected-stack search only if implementation needs it. Verify category/domain, top result identity, and platform/task fit. Retry once on no/off-topic result. Retain query/mode, source/skill version, verified record, chosen/rejected guidance, and rationale; do not persist unverified matches. This skill offers design guidance, not package installation.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram mapping task decisions to messages, actions, and recovery. Add a **state** diagram when async notifications must be ordered or deduplicated. Apply AGENTS.md section 8.4 sources/exports, storage, embeds, inventory, and gates.

## Content acceptance gates

Bind actual message-key, localization/interpolation, and UI-state test commands to inspected project definitions. Record absolute working directory, exact command, definition path:line, locales/fixtures, expected exit/output. Require exit 0, zero missing keys/placeholders, zero incorrect recovery actions or private identifiers, and all declared expansion/announcement cases passing. Missing checks block execution until implemented. Record section 8.4 diagram commands/results.

## Negative requirements

No blame, false success, unexplained technical code as sole guidance, secret interpolation, or promise unsupported by the contract. Cover unavailable translation, ambiguous plural/zero, oversized value, denied action, repeated alerts, timeout, and cancellation. Retain comprehension findings, unresolved verifiers, review decision, and final Diagrams table.
