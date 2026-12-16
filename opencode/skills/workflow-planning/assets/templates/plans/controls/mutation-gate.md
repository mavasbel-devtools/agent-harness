# Mutation gate

Use for code projects. The unit and component suites together are the killing tests: changed files during build, the whole assigned scope at the final gate. E2E has no mutation gate (`AGENTS.md` section 6 Code). Scope digests below identify source inventories, not the plan approval digest.

## Scope lock
| Tier | Source scope | Scope digest | Config | Report path |
|---|---|---|---|---|
| unit + component | {files} | {SHA-256} | {config} | {path} |

## Accounting
Report the killed, timeout, survived, no-coverage, compile-error, runtime-error and ignored counts. The score formula is `AGENTS.md` section 6.3 100 % gates.

Record executable commands, tool configuration, seeds if supported, cache paths under plan scratch, source inventory (including never-loaded files), report provenance and evidence of restored configuration. A zero denominator or tool error is not evidence of 100%; report it for resolution rather than silently passing.

## Survivor register
| Mutant | Why it survived | Killing test | Result |
|---|---|---|---|
| {id} | {cause} | {test} | {killed} |

## Required diagrams

In a plan, this control adds the stage **mutation** to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **flowchart** from the locked source scope through the unit-plus-component run to accounting, survivor handling and rerun or stop.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
`{mutation-command}` (unit and component suites together) → exit `0`, score `100%`, survived `0`, no-coverage `0` after justified equivalent markers. Every survivor receives a killing test or an inline `# pragma: no mutate` marker whose comment names the operator and proves equivalence. `{report-scope-check}` → exit `0`, missing assigned files `0`, unresolved tool errors `0`. Replace commands and record green/total. Negative cases include no-coverage, stale report, scope drift and interrupted runner. Fail on them; restore owned runner/configuration changes, invalidate stale reports, and rerun only while measured findings improve under the plan's bounded retry rule. Roll back the owned implementation change if authorized; never reduce scope or thresholds to pass.
