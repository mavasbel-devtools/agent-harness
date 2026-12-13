# E2E gate

Use for every implemented user use case, after feature-level unit/component/live work. Require the real composition root and real dependencies; missing access blocks the relevant journey.

## Journey matrix
| Use case | Composition root | Real dependencies | Positive journey | Negative journey | Cleanup |
|---|---|---|---|---|---|
| <use case> | <entry point> | <dependencies> | <test> | <test> | <proof> |

## Coverage boundary
Define every source file assigned to E2E, expected 100% line/branch coverage, and the E2E mutation scope.

## Failure and recovery journeys
For every row name fault stimulus (invalid input, access loss, malformed dependency response, boundary, timeout or cancellation), expected user-visible failure, unchanged/compensated state, and cleanup command. Record initial fixtures/configuration, authorized rollback owner, reversal command and restoration check. Never run destructive fixtures against unapproved production data. On failure stop promotion, restore owned fixtures and configuration, and return contract ambiguity to the planner.

## Required diagram
Create a **sequence** diagram per use case showing actor, composition root, ports/adapters, real dependencies, success, failure and cleanup. Source/SVG live in `docs/design/`; apply AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
Record exact commands and report paths: `<e2e-command>` → exit `0`, failures `0`, all positive/negative journeys present; `<e2e-coverage>` → exit `0`, lines and branches `100%` including never-loaded assigned files; `<e2e-mutation>` → exit `0`, score `100%`; `<restoration-check>` → exit `0`, fixture/configuration differences `0`. Replace placeholders and isolate caches in plan scratch. Report gates green/total; missing journeys or unrestored state fail.
