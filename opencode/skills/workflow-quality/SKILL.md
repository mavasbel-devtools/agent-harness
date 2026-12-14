---
name: workflow-quality
description: Design independent scenarios, four test tiers, oracles, granularity, coverage and mutation evidence. Use for changed code and test behavior, including negative cases and separate unit/E2E exact measurements.
---

# Independent behavioral proof

Establish what falsifies a behavior claim before measuring implementation. Planning owns execution controls; this skill owns methods, source inventories and oracles. Read [measurement discipline](references/measurement.md).

1. Inspect product use cases, architecture-assigned files, dependencies, test commands and existing fixtures. Missing inventories or executable definitions block measurement; do not lower requirements to available reports.
2. Complete [test strategy](assets/templates/designs/documents/quality/test-strategy.md), [test matrix](assets/templates/designs/documents/quality/test-matrix.md) and [quality scenarios](assets/templates/designs/documents/foundation/quality-scenarios.md). Reconcile every behavior/use case, positive/negative, tier and gate through scenario tags.
3. Choose [feature](assets/templates/designs/scenarios/functional/feature.md), [outline](assets/templates/designs/scenarios/functional/scenario-outline.md) or [table cases](assets/templates/designs/scenarios/operations/table-driven-cases.md) for the specification. Keep finite concrete Examples for outline parameters; adopt worked examples with explicit replacement/acceptance links. Expected answers come from independent domain rules, not implementation output.
4. Allocate [unit](assets/templates/designs/scenarios/tiers/unit-test-cases.md), [component](assets/templates/designs/scenarios/tiers/component-test-cases.md) and [live](assets/templates/designs/scenarios/tiers/live-test-cases.md) per feature; use [E2E design](assets/templates/designs/documents/quality/e2e-test-design.md), [E2E journey](assets/templates/designs/scenarios/tiers/e2e-use-case.md) and [E2E negatives](assets/templates/designs/scenarios/tiers/e2e-negative-cases.md) last through the real composition root. Preserve the dependency rules of each tier.
5. Use [mutation design](assets/templates/designs/documents/quality/mutation-testing.md) and [killing cases](assets/templates/designs/scenarios/quality/mutation-killing-cases.md) to expose weak assertions. Run unit and E2E separately over their complete assigned source inventories, including unloaded files. Link planning's E2E/mutation/quality controls instead of copying lifecycle rules.

Bind real project test, coverage, mutation and granularity commands and check the six measurements in measurement discipline. Use `workflow-diagrams` where selected designs require models. Stop on missing tests, skips, survivors, incomplete source/operator inventory or mixed-tier results. Add an independent discriminating assertion or a proven inline equivalent exclusion; preserve failed evidence and return changed scope to planning. Access/environment failures remain blockers, never non-code exemptions.
