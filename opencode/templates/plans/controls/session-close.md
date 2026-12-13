# Session-close control

Use at completion or a blocked handover. Close only from the final verified state; unresolved gates remain explicitly blocked, not done.

## Final status
| Field | Value |
|---|---|
| Objective | <result> |
| Steps done / total | <n>/<n> |
| Final gate | <command and result> |
| Integration | <commit or none> |
| Open work | <explicit list> |

## Path inventory
List every created, changed, deleted, retained, and scratch path by absolute path.

## Handover
State the exact next action, blocking evidence, and responsible role.

## Closure requirements
Update the existing session record Status with phase, progress, current step, last gate, every changed path, open review rounds/whose turn, open questions and plan path. Include final gate result, Retained items and all open work. Link baseline, affected-step and final evidence rather than repeating their facts. Record integration as none when not authorized. Main session owns this record and the final gate.

## Required diagram
Reference the delivery plan's **plan** diagram and its completed/blocked step state; no duplicate diagram is required for this control section. If a standalone design document is needed for ambiguous handover, create a **state** diagram of completed/blocked → next owner → resumed/closed. Its source/SVG live in `docs/design/` with AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
`<record-status-validator>` → exit `0`, missing/duplicate status fields `0`, inconsistent steps/paths `0`; `<git-and-residue-comparison>` → exit `0`, unclassified changes `0`; each final gate matches the delivery plan's binary expectation. Replace commands and record green/total. Negative cases are a stale final gate, missing retained item, open review hidden as approved or integration mismatch. On failure keep the record open/blocked and restore its last evidence-backed status; re-run affected checks before closure. This administrative rollback must not undo delivered code or user work.
