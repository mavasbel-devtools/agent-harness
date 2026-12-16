# Test strategy and tier boundaries

Choose the smallest complete set of tests that proves every use case and failure obligation.

## Strategy trigger and risk

Select for new code, changed test architecture, or a changed validation boundary. Record architecture/product/scenario authorities, critical risks, supported environments, baseline evidence, and scope exclusions. A lack of tooling is blocked work, not a coverage exemption.

## Four-tier allocation

| Tier and directory | Unit of proof | Dependency rule | Required negative coverage | Execution order |
|---|---|---|---|---|
| unit: tests/unit | behavior, every branch | in process, no I/O | every covered use case | with feature |
| component: tests/component | feature/use case | fakes at ports | every covered use case | with feature |
| live: tests/live | dependency use case | real external dependency | every covered use case | with feature |
| E2E: tests/e2e | product use case | real composition root | every covered use case | written/run last |

## Fixtures and isolation

Specify deterministic seeds/clocks, synthetic data, port fake fidelity, real dependency provisioning, credentials source without values, parallel isolation, cleanup, and stop conditions. Define how unavailable dependencies are reported rather than silently skipped.

## Test oracles and assertions

A test oracle is the authority that determines the expected result. For each scenario, bind its oracle to an approved contract, invariant, independently computed result, or fixed fixture with provenance. State exact output, state, event ordering, timing bound, and prohibited side effects to assert; identify which tier observes each one. Avoid deriving expected values with the production algorithm under test. Include a deliberately wrong result or forbidden effect as a negative control and require the assertion to fail, proving that the oracle detects the defect rather than merely observing execution.

## Coverage and mutation authority

Assign every source file to the E2E coverage scope and the mutation scope using architecture nodes; files never loaded count as 0%. Require 100% E2E line and branch coverage; report unit coverage without a gate. Require a 100% mutation score with the unit and component suites together, using the `AGENTS.md` section 6 Code formula; E2E has no mutation gate. Mutate changed files during build and the whole scope at final gate. Every survivor needs a killing test or a proven-equivalent inline `# pragma: no mutate` marker. Generate granularity checks from scenario tags.

## Required diagrams

Create an **architecture** main diagram showing each tier's real composition, port fakes, and external boundaries. Add a **flowchart** of build-time versus final gate order and failure stops.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Bound test commands

Before approval, bind one README command per tier plus granularity, coverage, mutation, formatter/static checks to real definitions. Record absolute working directory, exact command, definition path:line, scope, expected exit/output, baseline/result. Require exit 0, zero skipped required scenarios, all coverage/mutation targets met, and zero granularity gaps. Missing commands remain blocked until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Exercise invalid input, missing access, malformed response, dependency failure, boundary, timeout, and cancellation in every covering tier. No fake substituted in live/E2E, mutation score without per-mutant outcomes, or green result from an empty suite. Retain evidence, unresolved verifiers, review verdict, and final Diagrams table.
