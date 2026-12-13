# Mutation gate

Use for code projects: changed-file unit mutation during build, then whole assigned scope separately under unit and E2E at the final gate. Scope digests below identify source inventories, not the plan approval digest.

## Scope lock
| Tier | Source scope | Scope digest | Config | Report path |
|---|---|---|---|---|
| unit | <files> | <SHA-256> | <config> | <path> |
| e2e | <files> | <SHA-256> | <config> | <path> |

## Accounting
Report killed, timeout, survived, no-coverage, compile-error, runtime-error, and ignored counts. Calculate `(killed + timeout) / (killed + timeout + survived + no-coverage) × 100`.

Record executable commands, tool configuration, seeds if supported, cache paths under plan scratch, source inventory (including never-loaded files), report provenance and evidence of restored configuration. A zero denominator or tool error is not evidence of 100%; report it for resolution rather than silently passing.

## Survivor register
| Mutant | Why it survived | Killing test | Result |
|---|---|---|---|
| <id> | <cause> | <test> | <killed> |

## Required diagram
Create a **flowchart** from locked source scope through each independent tier run to accounting, survivor disposition and rerun/stop. Source/SVG live in `docs/design/`; use AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
`<unit-mutation-command>` and `<e2e-mutation-command>` → each exit `0`, score `100%`, survived `0`, no-coverage `0` after justified equivalent ignores. Every survivor receives a killing test or inline ignore with a proof of equivalence. `<report-scope-check>` → exit `0`, missing assigned files `0`, unresolved tool errors `0`. Replace commands and record green/total. Negative cases include no-coverage, stale report, scope drift and interrupted runner. Fail on them; restore owned runner/configuration changes, invalidate stale reports, and rerun only while measured findings improve under the plan's bounded retry rule. Roll back the owned implementation change if authorized; never reduce scope or thresholds to pass.
