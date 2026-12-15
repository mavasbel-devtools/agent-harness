# E2E gate

Use for every implemented user use case, after feature-level unit/component/live work. Require the real composition root and real dependencies; missing access blocks the relevant journey.

## Journey matrix
| Use case | Composition root | Real dependencies | Positive journey | Negative journey | Cleanup |
|---|---|---|---|---|---|
| {use case} | {entry point} | {dependencies} | {test} | {test} | {proof} |

## Coverage boundary
Define every source file assigned to E2E; the plan records the exact E2E-only line total and branch total with no rounding and no cross-tier merging (a never-loaded assigned file counts as 0%), plus the separate E2E-only mutation scope and its nonempty proof. The composition root under test and its covered journeys stay bound to this boundary.

## Failure and recovery journeys
For every row name fault stimulus (invalid input, access loss, malformed dependency response, boundary, timeout or cancellation), expected user-visible failure, unchanged/compensated state, and cleanup command. Record initial fixtures/configuration, authorized rollback owner, reversal command and restoration check. Never run destructive fixtures against unapproved production data. On failure stop promotion, restore owned fixtures and configuration, and return contract ambiguity to the planner.

## Required diagrams

In a plan, this control adds the stage **e2e** to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Each journey reuses the **sequence** diagram of its use case from the product tree design: actor, composition root, ports and adapters, real dependencies, success, failure and cleanup.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
Record exact commands and report paths: `{e2e-command}` → exit `0`, failures `0`, all positive/negative journeys present; `{e2e-coverage}` → exit `0`, exact E2E-only lines `100%` and branches `100%` including never-loaded assigned files measured from the E2E run alone with no rounding or tier merging; `{e2e-mutation}` → exit `0`, exact E2E-only score `100%`; `{restoration-check}` → exit `0`, fixture/configuration differences `0`. Replace placeholders and isolate caches in plan scratch. Report gates green/total; missing journeys or unrestored state fail.
