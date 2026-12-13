# End-to-end use-case proof

Prove the user's outcome through the real composition root and real dependency boundaries.

## E2E trigger and journey

Select for each new/changed product use case or composition-root behavior. Name actor, capability, scenario identity, real runtime entry point, observable success, data state, supported environment matrix, and out-of-scope journeys. Link unit/component/live evidence; E2E is written and run last.

## Environment contract

Name the actual composition root and dependencies, provisioning source, synthetic dataset, identity roles, endpoint/version evidence, readiness probe, isolated namespace, deterministic clocks/seeds, and teardown ownership. State credential locations without values. No port fakes or hidden bypasses in this tier.

## Journey script

| Step | Actor action/input | Expected external response | Durable effect | Evidence capture |
|---|---|---|---|---|
| <step> | <literal fixture/action> | <observable result> | <state> | <trace/screenshot/query> |

Define polling deadline, terminal assertions, cleanup, and failure evidence. Cover invalid input, missing access, malformed dependency response, dependency outage, boundary, timeout, and cancellation with observable state preservation/recovery.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **sequence** main diagram per use case from actor through real entry adapter, core, outbound adapters, and dependencies, including negative branches. Add a **context** diagram for provisioned services and evidence collection. Apply AGENTS.md section 8.4 naming/storage, exports, embeds, inventory, and gates.

## Independent E2E gates

Bind real provision/readiness, E2E, E2E-only coverage, E2E-only mutation, granularity, and teardown commands to inspected definitions. Record absolute working directory, exact invocation, definition path:line, source scope, expected exit/output, and baseline/result. Require exit 0, all journey/negative assertions passing, exact 100% line coverage and exact 100% branch coverage over the assigned E2E scope including unloaded assigned files measured from this E2E run alone with no rounding or tier merging, and exact 100% E2E-only mutation under AGENTS.md section 6. Teardown must prove owned resources absent. Missing commands block execution until implemented. Record section 8.4 diagram gates.

## Negative requirements

No passing from mocked integration, swallowed timeout, unconditional retry, leaked test resources, or another tier's coverage. A failed journey must preserve diagnostics without secrets. Retain run evidence, unverified environments/owners, review verdict, and final Diagrams table.
