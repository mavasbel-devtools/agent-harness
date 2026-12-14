# Test and quality gates

Use for code scope. Link the architecture-assigned source inventory and scenario authority. For documentation-only scope state why code testing, coverage and mutation are meaningless; keep document/diagram gates.

## Tier ledger
| Tier | Scope | Positive cases | Negative cases | Coverage | Mutation | Command |
|---|---|---|---|---|---|---|
| unit | <scope> | <cases> | <cases> | 100% | 100% | <command> |
| component | <scope> | <cases> | <cases> | <rule> | <rule> | <command> |
| live | <scope> | <cases> | <cases> | <rule> | <rule> | <command> |
| e2e | <scope> | <cases> | <cases> | 100% | 100% | <command> |

## Granularity report
Record the scenario-tag check output proving no suite, negative case, or gate is missing.

## Execution requirements
Use `tests/{unit,component,live,e2e}`: unit under `tests/unit` per behavior/branch without I/O; component under `tests/component` per feature with port fakes and at least one scenario per use case; live under `tests/live` with the real external dependency and at least one scenario per dependency use case; E2E under `tests/e2e` with the real composition root per use case. Every use case has a negative in every covering tier: select invalid input, missing access, malformed response, dependency failure, boundary, timeout and cancellation as relevant. Build unit/component/live tests per feature; write and run E2E last. Count never-loaded assigned files at 0% coverage. Unit and E2E each require 100% line/branch coverage and separate 100% mutation runs under AGENTS section 6. Record one README command per tier. Isolate all caches under plan scratch and restore environment/configuration.

## Required-suite inventory and granularity bindings
| Product use case / behavior | Architecture-assigned source files | External dependency use case or none | Tier and required directory | Positive scenario/tag and test path | Negative scenario/tag and test path | Gate/report binding |
|---|---|---|---|---|---|---|
| <behavior> | <absolute source paths> | <boundary or none> | unit: `tests/unit` | <scenario per behavior> | <branch/failure cases> | <command/report> |
| <feature/use case> | <absolute source paths> | <port fakes> | component: `tests/component` | <at least one per use case> | <at least one per covered use case> | <command/report> |
| <dependency use case> | <adapter source paths> | <real dependency operation> | live: `tests/live` | <at least one per dependency use case> | <dependency negative> | <command/report> |
| <user use case> | <whole assigned scope> | <real boundaries> | e2e: `tests/e2e` | <real-root journey> | <negative journey> | <command/report> |

Generate the required inventory from product/architecture/scenario authorities, not only discovered test files. The scenario-tag granularity check must fail if a required directory/suite, inventory row, per-use-case component scenario, per-dependency-use-case live scenario, negative, source assignment or gate/report binding is absent. Record `<inventory-and-granularity-command>` → exit `0`, missing items `0`; deliberately remove a fixture mapping and verify the check returns nonzero before accepting the checker. No source file disappears from coverage merely because its test is missing.

## Required diagram
Use a **flowchart** showing scenario selection → unit/component/live → E2E → coverage/mutation → granularity decision, with missing/failed paths to stop. Source/SVG live in `docs/design/`; follow AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
Add exact expected output and evidence path to each tier command: exit `0`, failed scenarios `0`. `<granularity-command>` → exit `0`, missing suites/scenarios/negatives/gates `0`; `<coverage-commands>` → exit `0`, unit and E2E lines/branches each `100%`; mutation uses its control. Populate formatter/static and other Whole-gate commands in the delivery plan. Record green/total. A missing test, credential failure or a new regression blocks, not an exemption. Recovery corrects the test/implementation within approved scope and reruns affected gates; restore test data/configuration and roll back only the owned failing change when authorized, preserving the baseline evidence.
