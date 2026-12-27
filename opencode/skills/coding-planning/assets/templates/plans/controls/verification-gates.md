# Verification gates

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

## Test and quality gates

Use for code scope. Link the architecture-assigned source inventory and scenario authority. For documentation-only scope state why code testing, coverage and mutation are meaningless; keep document/diagram gates.

### Tier ledger
| Tier | Scope | Positive cases | Negative cases | Coverage | Mutation | Command |
|---|---|---|---|---|---|---|
| unit | {scope} | {cases} | {cases} | reported | 100% with component | {command} |
| component | {scope} | {cases} | {cases} | {rule} | 100% with unit | {command} |
| live | {scope} | {cases} | {cases} | {rule} | {rule} | {command} |
| e2e | {scope} | {cases} | {cases} | 100% | none | {command} |

### Granularity report
Record the scenario-tag check output proving no suite, negative case, or gate is missing.

### Execution requirements
1. Specification-first, test-first delivery applies to every behavior: bind the specification, draft every applicable test with an independent oracle, create only design-approved abstraction skeletons, capture red evidence before implementation, implement the smallest behavior, refactor under green, and record final proof. Never delete, skip or weaken a test. E2E scenarios are drafted before implementation and run last through the real composition root.
2. The tiers, their directories and their negatives are `AGENTS.md` section 6.2 Four test tiers; the coverage and mutation thresholds are `AGENTS.md` section 6.3 100 % gates.
2. `coding-quality` owns how coverage and mutation are measured.
3. Record one README command per tier.
4. Point every cache below the plan scratch and restore the environment and configuration.

### Required-suite inventory and granularity bindings
| Product use case / behavior | Architecture-assigned source files | External dependency use case or none | Tier and required directory | Positive scenario/tag and test path | Negative scenario/tag and test path | Gate/report binding |
|---|---|---|---|---|---|---|
| {behavior} | {absolute source paths} | {boundary or none} | unit: `tests/unit` | {scenario per behavior} | {branch/failure cases} | {command/report} |
| {feature/use case} | {absolute source paths} | {port fakes} | component: `tests/component` | {at least one per use case} | {at least one per covered use case} | {command/report} |
| {dependency use case} | {adapter source paths} | {real dependency operation} | live: `tests/live` | {at least one per dependency use case} | {dependency negative} | {command/report} |
| {user use case} | {whole assigned scope} | {real boundaries} | e2e: `tests/e2e` | {real-root journey} | {negative journey} | {command/report} |

Generate the required inventory from product/architecture/scenario authorities, not only discovered test files. The scenario-tag granularity check must fail if a required directory/suite, inventory row, per-use-case component scenario, per-dependency-use-case live scenario, negative, source assignment or gate/report binding is absent. Record `{inventory-and-granularity-command}` → exit `0`, missing items `0`; deliberately remove a fixture mapping and verify the check returns nonzero before accepting the checker. No source file disappears from coverage merely because its test is missing.

### Required diagrams

In a plan, the test and quality gate steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **flowchart**: scenario selection → unit, component and live → e2e → coverage and mutation → granularity decision, with the missing and failed paths to stop.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
Add exact expected output and evidence path to each tier command: exit `0`, failed scenarios `0`. `{granularity-command}` → exit `0`, missing suites/scenarios/negatives/gates `0`; `{coverage-command}` → exit `0`, E2E lines and branches each `100%`; unit coverage is reported; mutation uses its control. Populate formatter/static and other Whole-gate commands in the delivery plan. Record green/total. A missing test, credential failure or a new regression blocks, not an exemption. Recovery corrects the test/implementation within approved scope and reruns affected gates; restore test data/configuration and roll back only the owned failing change when authorized, preserving the baseline evidence.

---

## E2E gate

Use for every implemented user use case, after feature-level unit/component/live work. Require the real composition root and real dependencies; missing access blocks the relevant journey.

### Journey matrix
| Use case | Composition root | Real dependencies | Positive journey | Negative journey | Cleanup |
|---|---|---|---|---|---|
| {use case} | {entry point} | {dependencies} | {test} | {test} | {proof} |

### Coverage boundary
Define every source file assigned to E2E; the plan records the exact E2E-only line total and branch total with no rounding and no cross-tier merging (a never-loaded assigned file counts as 0%). E2E has no mutation gate (`AGENTS.md` section 6 Code). The composition root under test and its covered journeys stay bound to this boundary.

### Failure and recovery journeys
For every row name fault stimulus (invalid input, access loss, malformed dependency response, boundary, timeout or cancellation), expected user-visible failure, unchanged/compensated state, and cleanup command. Record initial fixtures/configuration, authorized rollback owner, reversal command and restoration check. Never run destructive fixtures against unapproved production data. On failure stop promotion, restore owned fixtures and configuration, and return contract ambiguity to the planner.

### Required diagrams

In a plan, the e2e steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Each journey reuses the **sequence** diagram of its use case from the product tree design: actor, composition root, ports and adapters, real dependencies, success, failure and cleanup.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
Record exact commands and report paths: `{e2e-command}` → exit `0`, failures `0`, all positive/negative journeys present; `{e2e-coverage}` → exit `0`, exact E2E-only lines `100%` and branches `100%` including never-loaded assigned files measured from the E2E run alone with no rounding or tier merging; `{restoration-check}` → exit `0`, fixture/configuration differences `0`. Replace placeholders and isolate caches in plan scratch. Report gates green/total; missing journeys or unrestored state fail.

---

## Mutation gate

Use for code projects. The unit and component suites together are the killing tests: changed files during build, the whole assigned scope at the final gate. E2E has no mutation gate (`AGENTS.md` section 6 Code). Scope digests below identify source inventories, not the plan approval digest.

### Scope lock
| Tier | Source scope | Scope digest | Config | Report path |
|---|---|---|---|---|
| unit + component | {files} | {SHA-256} | {config} | {path} |

### Accounting
Report the killed, timeout, survived, no-coverage, compile-error, runtime-error and ignored counts. The score formula is `AGENTS.md` section 6.3 100 % gates.

Record executable commands, tool configuration, seeds if supported, cache paths under plan scratch, source inventory (including never-loaded files), report provenance and evidence of restored configuration. A zero denominator or tool error is not evidence of 100%; report it for resolution rather than silently passing.

### Survivor register
| Mutant | Why it survived | Killing test | Result |
|---|---|---|---|
| {id} | {cause} | {test} | {killed} |

### Required diagrams

In a plan, the mutation steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **flowchart** from the locked source scope through the unit-plus-component run to accounting, survivor handling and rerun or stop.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
`{mutation-command}` (unit and component suites together) → exit `0`, score `100%`, survived `0`, no-coverage `0` after justified equivalent markers. Every survivor receives a killing test or an inline `# pragma: no mutate` marker whose comment names the operator and proves equivalence. `{report-scope-check}` → exit `0`, missing assigned files `0`, unresolved tool errors `0`. Replace commands and record green/total. Negative cases include no-coverage, stale report, scope drift and interrupted runner. Fail on them; restore owned runner/configuration changes, invalidate stale reports, and rerun only while measured findings improve under the plan's bounded retry rule. Roll back the owned implementation change if authorized; never reduce scope or thresholds to pass.
