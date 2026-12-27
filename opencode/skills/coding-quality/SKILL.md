---
name: coding-quality
description: >-
  Design independent scenarios, the four test tiers, oracles, granularity, coverage and mutation evidence. Use for
  changed code and test behaviour, including negative cases, exact e2e coverage and unit-plus-component mutation. Not for the
  execution controls of the plan (use `coding-planning`) or for fault and load drills (use `coding-reliability`).
---

# Independent behavioural proof

Establish what would disprove a behaviour claim before measuring the implementation.
This skill owns the methods, source inventories and oracles; `coding-planning` owns the execution controls.

## When to use

- Any code change, and any change to test behaviour.

## Inputs

- The product use cases, the files the architecture tree assigns to each tier, dependencies, test commands and existing fixtures.
- [Measurement discipline](references/measurement.md): the three exact measurements.
- `AGENTS.md` section 6 Code, which states the tiers and the 100 % gates.
- Two templates keep folder names from an earlier layout (`documents/foundation/`, `scenarios/operations/`); their paths stay because the template contracts list them.

## Steps

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

1. Inspect the use cases, the assigned files, dependencies, test commands and fixtures.
   Missing inventories or executable definitions block measurement; never lower a requirement to match the available reports.
2. Complete the [test strategy](assets/templates/designs/documents/quality/quality-design.md), [test matrix](assets/templates/designs/documents/quality/quality-design.md)
   and [quality scenarios](assets/templates/designs/documents/quality/quality-design.md).
   Reconcile every use case, positive and negative case, tier and gate through the scenario tags.
3. Choose the [feature](assets/templates/designs/scenarios/functional/scenario-specification.md), [scenario outline](assets/templates/designs/scenarios/functional/scenario-specification.md)
   or [table cases](assets/templates/designs/scenarios/functional/scenario-specification.md) for the specification.
   - Keep finite concrete Examples for outline parameters; adopt worked examples with explicit replacement and acceptance links.
   - Expected answers come from independent domain rules, never from implementation output.
   - Specification-first, test-first order is mandatory: capture the authoritative specification, then draft every applicable test with an independent oracle and create only the design-approved abstraction skeletons before implementation. Record red evidence before behavior and green evidence after it; never delete, skip or weaken a test.
4. Allocate the [unit](assets/templates/designs/scenarios/tiers/tier-test-cases.md), [component](assets/templates/designs/scenarios/tiers/tier-test-cases.md)
   and [live](assets/templates/designs/scenarios/tiers/tier-test-cases.md) cases per feature.
   Draft all [e2e design](assets/templates/designs/documents/quality/quality-design.md), [e2e journey](assets/templates/designs/scenarios/tiers/tier-test-cases.md)
   and [e2e negatives](assets/templates/designs/scenarios/tiers/tier-test-cases.md) scenarios before implementation and execute them last through the real composition root.
   Keep the dependency rules of each tier.
5. Use the [mutation design](assets/templates/designs/documents/quality/quality-design.md) and the [killing cases](assets/templates/designs/scenarios/quality/mutation-killing-cases.md)
   to expose weak assertions. Mutate with the unit and component suites together; measure e2e coverage over its complete assigned inventory, files never loaded included.
6. Link the planning verification-gates control instead of copying their rules.
7. Get the diagrams the selected designs require from `coding-diagrams`.

## Gate

- The plan binds the real test, coverage, mutation and granularity commands, each with its expected output.
- The three measurements of measurement discipline hold exactly.

## Stop and recovery

- Stop on missing tests, skips, survivors, an incomplete source or operator inventory, or mixed-tier results.
- Add an independent discriminating assertion, or an inline equivalence exclusion with its proof.
- Preserve failed evidence and return changed scope to planning.
- Access and environment failures stay blockers, never non-code exemptions.

## Outputs

- The completed quality documents and adopted tier scenarios, at the destinations recorded in the plan.
- The bound test, coverage, mutation and granularity gates in the plan.
