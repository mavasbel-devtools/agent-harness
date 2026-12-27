# Quality design

## Quality-attribute scenarios

Turn a quality concern into a measurable response under a specified condition.

### Concern selection

Select for a reliability, performance, security, usability, operability, or maintainability constraint that affects design. Name the stakeholder, business consequence, measured baseline, risk priority, and excluded quality concerns. Link specialist designs rather than duplicating their thresholds.

### Six-part scenario

| Source of stimulus | Stimulus | Environment | Affected artifact | Required response | Response measure |
|---|---|---|---|---|---|
| {actor/system} | {event/fault} | {normal/peak/degraded} | {exact node} | {observable behavior} | {metric/unit/window/limit} |

Record workload, dataset, measurement point, clock, sample count, and uncertainty for each scenario. Rank conflicting quality goals and state which constraint wins with owner-approved evidence.

### Design consequence

Map each scenario to an architecture decision, measurement instrument, scenario source, owner, and recovery. Explain why a simpler mechanism cannot meet the measured limit; remove mechanisms not justified by a scenario.

### Required diagrams

Create a **context** diagram showing stimulus source, affected boundary, and measurement points. Add a **sequence** per exercised use case showing fault injection and required response; use a **state** diagram for degraded/recovered modes.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Measurement gates

Bind actual project measurement commands with absolute working directory, exact invocation, definition path:line, fixture/profile, and expected exit/output. Require exit 0 and every response measure within its numeric limit, with zero unmapped scenarios. A missing instrument is blocked until the named check exists; no guessed threshold or command is acceptable. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Measure denied access, overload, dependency failure, malformed response, boundary conditions, timeout, and cancellation where relevant. A favorable average cannot hide a failed tail/window constraint. Record raw measurement evidence, unverified claims and verifiers, review verdict, and final Diagrams table.

---

## Test strategy and tier boundaries

Choose the smallest complete set of tests that proves every use case and failure obligation.

### Strategy trigger and risk

Select for new code, changed test architecture, or a changed validation boundary. Record architecture/product/scenario authorities, critical risks, supported environments, baseline evidence, and scope exclusions. A lack of tooling is blocked work, not a coverage exemption.

### Four-tier allocation

| Tier and directory | Unit of proof | Dependency rule | Required negative coverage | Execution order |
|---|---|---|---|---|
| unit: tests/unit | behavior, every branch | in process, no I/O | every covered use case | with feature |
| component: tests/component | feature/use case | fakes at ports | every covered use case | with feature |
| live: tests/live | dependency use case | real external dependency | every covered use case | with feature |
| E2E: tests/e2e | product use case | real composition root | every covered use case | drafted before implementation; run last |

### Fixtures and isolation

Specify deterministic seeds/clocks, synthetic data, port fake fidelity, real dependency provisioning, credentials source without values, parallel isolation, cleanup, and stop conditions. Define how unavailable dependencies are reported rather than silently skipped.

### Test oracles and assertions

A test oracle is the authority that determines the expected result. For each scenario, bind its oracle to an approved contract, invariant, independently computed result, or fixed fixture with provenance. State exact output, state, event ordering, timing bound, and prohibited side effects to assert; identify which tier observes each one. Avoid deriving expected values with the production algorithm under test. Include a deliberately wrong result or forbidden effect as a negative control and require the assertion to fail, proving that the oracle detects the defect rather than merely observing execution.

### Coverage and mutation authority

Assign every source file to the E2E coverage scope and the mutation scope using architecture nodes; files never loaded count as 0%. Require 100% E2E line and branch coverage; report unit coverage without a gate. Require a 100% mutation score with the unit and component suites together, using the `AGENTS.md` section 6 Code formula; E2E has no mutation gate. Mutate changed files during build and the whole scope at final gate. Every survivor needs a killing test or a proven-equivalent inline `# pragma: no mutate` marker. Generate granularity checks from scenario tags.

### Required diagrams

Create an **architecture** main diagram showing each tier's real composition, port fakes, and external boundaries. Add a **flowchart** of build-time versus final gate order and failure stops.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Bound test commands

Before approval, bind one README command per tier plus granularity, coverage, mutation, formatter/static checks to real definitions. Record absolute working directory, exact command, definition path:line, scope, expected exit/output, baseline/result. Require exit 0, zero skipped required scenarios, all coverage/mutation targets met, and zero granularity gaps. Missing commands remain blocked until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Exercise invalid input, missing access, malformed response, dependency failure, boundary, timeout, and cancellation in every covering tier. No fake substituted in live/E2E, mutation score without per-mutant outcomes, or green result from an empty suite. Retain evidence, unresolved verifiers, review verdict, and final Diagrams table.

---

## Scenario-to-test traceability matrix

Expose missing test obligations before a test run can be called complete.

### Matrix selection and authoritative sets

Select when requirements/scenarios, architecture scope, suites, or platforms change. Bind the product leaves, use cases, scenario tag files, architecture source inventory, and test strategy. Record how each set is enumerated and its current counts; exclude nothing merely because no test exists.

### Coverage obligations

| Capability/use case | Scenario tag/name | Positive/negative kind | Required tiers | Suite/test path | Environment variant | Gate/result evidence |
|---|---|---|---|---|---|---|
| {exact capability} | {scenario identity} | {success/failure condition} | {unit/component/live/E2E} | {absolute path} | {variant} | {bound command/run} |

Expand negatives into actual cases, not a checkbox. Record invalid input, access, malformed response, dependency failure, boundary, timeout, and cancellation per covering tier. Explain genuinely inapplicable tier relationships with architecture evidence; do not waive `AGENTS.md` section 6 Code for code scope.

### Reconciliation rules

Define uniqueness of scenario identity, renamed/deleted scenario handling, orphan test detection, and precedence when source inventory differs from test reports. Generated checks consume scenario tags and fail on any missing suite, scenario, negative, or gate. Keep the matrix traceable to source rather than copying test outcomes manually.

Record every coverage gap with the missing requirement/tier/variant, affected use case, evidence, responsible owner, corrective suite, and closure gate. A missing or skipped test is an open gap, not an exclusion. Reconcile gap counts against the generated granularity report and fail the matrix gate until every required gap is closed and its test evidence exists.

### Required diagrams

Create a **flowchart** main diagram for requirement/scenario enumeration → tier expansion → suite mapping → report reconciliation → fail/pass. Show missing/orphan/duplicate branches.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Matrix integrity gate

Bind the actual tag-generated granularity/report check with absolute working directory, exact command, definition path:line, inputs, expected exit/output. Require exit 0, zero missing/duplicate/orphan mappings, zero absent negative/tier obligations, and reported counts equal enumerated source counts. Bind a deliberately removed scenario mapping fixture: its validator must fail nonzero, proving missing coverage is detected. Missing checks block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No green matrix based only on executed files, collapsed negative families, stale test identities, or unchecked manual pass labels. Retain source counts, discrepancy decisions, unknown verifiers, review result, and final Diagrams table.

---

## End-to-end use-case proof

Prove the user's outcome through the real composition root and real dependency boundaries.

### E2E trigger and journey

Select for each new/changed product use case or composition-root behavior. Name actor, capability, scenario identity, real runtime entry point, observable success, data state, supported environment matrix, and out-of-scope journeys. Follow specification-first, test-first delivery: bind the specification and draft every applicable test with an independent oracle before implementation; capture red evidence, implement the smallest behavior, and record green evidence. E2E scenarios are drafted before implementation and run last through the real composition root; never delete, skip or weaken a test.

### Environment contract

Name the actual composition root and dependencies, provisioning source, synthetic dataset, identity roles, endpoint/version evidence, readiness probe, isolated namespace, deterministic clocks/seeds, and teardown ownership. State credential locations without values. No port fakes or hidden bypasses in this tier.

### Journey script

| Step | Actor action/input | Expected external response | Durable effect | Evidence capture |
|---|---|---|---|---|
| {step} | {literal fixture/action} | {observable result} | {state} | {trace/screenshot/query} |

Define polling deadline, terminal assertions, cleanup, and failure evidence. Cover invalid input, missing access, malformed dependency response, dependency outage, boundary, timeout, and cancellation with observable state preservation/recovery.

### Required diagrams

Create a **sequence** main diagram per use case from actor through real entry adapter, core, outbound adapters, and dependencies, including negative branches. Add a **context** diagram for provisioned services and evidence collection.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Independent E2E gates

Bind real provision/readiness, E2E, E2E-only coverage, granularity, and teardown commands to inspected definitions. Record absolute working directory, exact invocation, definition path:line, source scope, expected exit/output, and baseline/result. Require exit 0, all journey/negative assertions passing, exact 100% line coverage and exact 100% branch coverage over the assigned E2E scope including unloaded assigned files measured from this E2E run alone with no rounding or tier merging, under `AGENTS.md` section 6 Code. E2E has no mutation gate. Teardown must prove owned resources absent. Missing commands block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No passing from mocked integration, swallowed timeout, unconditional retry, leaked test resources, or another tier's coverage. A failed journey must preserve diagnostics without secrets. Retain run evidence, unverified environments/owners, review verdict, and final Diagrams table.

---

## Mutation adequacy design

Prove tests detect meaningful changes rather than only executing source lines.

### Mutation trigger and scope

Select for changed production code or a changed mutation setup. Bind exact architecture-assigned source inventories, the unit and component suites, mutation-tool/version evidence, baseline, operators, and exclusions. Include unloaded files; do not remove difficult code from measurement.

### Run separation and score

Score = (killed + timeout) ÷ (killed + timeout + survived + no coverage). Require 100% with the unit and component suites together as the killing tests. During build mutate changed files. At final gate mutate the whole assigned scope. E2E has no mutation gate (`AGENTS.md` section 6 Code). Explain empty denominator handling and prove scope enumeration is nonempty where code exists.

### Mutant disposition

| File:line/operator | Tier | Observed category | Missing assertion or equivalent proof | Corrective test/`# pragma: no mutate` marker | Rerun evidence |
|---|---|---|---|---|---|
| {mutant} | {unit/component} | {survived/no coverage/etc.} | {semantic argument} | {absolute path:line} | {run} |

Every survivor gets a killing test or an inline `# pragma: no mutate` marker whose comment names the operator and proves semantic equivalence. Explain timeout calibration from measured normal runtime, isolation, worker/resource limits, deterministic replay, and baseline-failure handling. No arbitrary timeouts chosen to inflate kills.

### Required diagrams

Create a **flowchart** main diagram for inventory → baseline → mutate → classify → improve test/prove equivalence → independent rerun, with failures and stopping conditions. Add an **architecture** diagram showing the source scope and the unit and component suites that run against each mutant.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Adequacy gates

Bind actual baseline, changed-file mutation, full-scope mutation, and report validation commands from inspected project definitions. Record absolute working directory, exact command, definition path:line, scope, expected exit/output. Require exit 0, score 100%, survived/no-coverage count 0 after justified exclusions, and every `# pragma: no mutate` marker naming its operator and carrying equivalence proof. Missing commands block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Reject merged tier scores, broad ignores, removed source, empty suites, nondeterministic timeout inflation, and silent tool crashes. Test the report gate with a surviving/no-coverage fixture and require nonzero rejection. Retain raw reports, verifier-owned uncertainties, review verdict, and final Diagrams table.
