# Test and quality gates

Use for code scope. Link the architecture-assigned source inventory and scenario authority. For documentation-only scope state why code testing, coverage and mutation are meaningless; keep document/diagram gates.

## Tier ledger
| Tier | Scope | Positive cases | Negative cases | Coverage | Mutation | Command |
|---|---|---|---|---|---|---|
| unit | {scope} | {cases} | {cases} | reported | 100% with component | {command} |
| component | {scope} | {cases} | {cases} | {rule} | 100% with unit | {command} |
| live | {scope} | {cases} | {cases} | {rule} | {rule} | {command} |
| e2e | {scope} | {cases} | {cases} | 100% | none | {command} |

## Granularity report
Record the scenario-tag check output proving no suite, negative case, or gate is missing.

## Execution requirements
1. The tiers, their directories and their negatives are `AGENTS.md` section 6.2 Four test tiers; the coverage and mutation thresholds are `AGENTS.md` section 6.3 100 % gates.
2. `workflow-quality` owns how coverage and mutation are measured.
3. Record one README command per tier.
4. Point every cache below the plan scratch and restore the environment and configuration.

## Required-suite inventory and granularity bindings
| Product use case / behavior | Architecture-assigned source files | External dependency use case or none | Tier and required directory | Positive scenario/tag and test path | Negative scenario/tag and test path | Gate/report binding |
|---|---|---|---|---|---|---|
| {behavior} | {absolute source paths} | {boundary or none} | unit: `tests/unit` | {scenario per behavior} | {branch/failure cases} | {command/report} |
| {feature/use case} | {absolute source paths} | {port fakes} | component: `tests/component` | {at least one per use case} | {at least one per covered use case} | {command/report} |
| {dependency use case} | {adapter source paths} | {real dependency operation} | live: `tests/live` | {at least one per dependency use case} | {dependency negative} | {command/report} |
| {user use case} | {whole assigned scope} | {real boundaries} | e2e: `tests/e2e` | {real-root journey} | {negative journey} | {command/report} |

Generate the required inventory from product/architecture/scenario authorities, not only discovered test files. The scenario-tag granularity check must fail if a required directory/suite, inventory row, per-use-case component scenario, per-dependency-use-case live scenario, negative, source assignment or gate/report binding is absent. Record `{inventory-and-granularity-command}` → exit `0`, missing items `0`; deliberately remove a fixture mapping and verify the check returns nonzero before accepting the checker. No source file disappears from coverage merely because its test is missing.

## Required diagrams

In a plan, this control adds the stage **test and quality gates** to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **flowchart**: scenario selection → unit, component and live → e2e → coverage and mutation → granularity decision, with the missing and failed paths to stop.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
Add exact expected output and evidence path to each tier command: exit `0`, failed scenarios `0`. `{granularity-command}` → exit `0`, missing suites/scenarios/negatives/gates `0`; `{coverage-command}` → exit `0`, E2E lines and branches each `100%`; unit coverage is reported; mutation uses its control. Populate formatter/static and other Whole-gate commands in the delivery plan. Record green/total. A missing test, credential failure or a new regression blocks, not an exemption. Recovery corrects the test/implementation within approved scope and reruns affected gates; restore test data/configuration and roll back only the owned failing change when authorized, preserving the baseline evidence.
