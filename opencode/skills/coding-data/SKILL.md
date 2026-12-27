---
name: coding-data
description: >-
  Establish data invariants, persistence, reconciliation, retention, deletion and migration. Use for integrity-sensitive
  files and in-memory records as well as databases; a database is not a prerequisite. Not for personal-data purpose and
  rights (use `coding-trust`), interface grammar (use `coding-interfaces`), operator restore procedures (use
  `coding-operations`) or recovery objectives (use `coding-reliability`).
---

# Data correctness and transition

Prove what records mean and that they survive writes and recovery.

## When to use

- A change to stored entities, their invariants or reconciliation, with or without a database.
- A change to how copies are kept, retained or deleted.
- Existing data changes representation or authority (a migration).

## Inputs

- The authoritative records, their writers, owners, constraints and copies.
- Backup access and the retention authority.
- The selected rows of the `coding-planning` selection table.
- Two templates keep the folder `documents/foundation/` from an earlier layout; their paths stay because the template contracts list them.

## Steps

Follow specification-first, test-first delivery: author the data-invariant, reconciliation, retention and migration specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

1. Inspect authoritative records, writers, owners, constraints and copies. Identify invariants even when there is no database.
   A missing source, backup access or retention authority blocks the claim that depends on it.
2. For stored entities complete the [data model](assets/templates/designs/documents/foundation/data-model.md): identity, domains, relationships, transaction and query bounds.
   For copy and retention changes complete the [data lifecycle](assets/templates/designs/documents/foundation/data-lifecycle.md), linking the actual recipients and disposal mechanisms.
3. Adopt the [integrity cases](assets/templates/designs/scenarios/data/data-integrity-cases.md) into concrete schedules with independent final-state oracles.
   - Cover duplicate or conflicting replay, partial writes, corruption and concurrent interleavings.
   - A successful process exit alone cannot prove integrity.
4. If existing data changes representation or authority, complete the [migration](assets/templates/designs/documents/governance/migration.md),
   the [migration cases](assets/templates/designs/scenarios/data/migration-cases.md) and the [data migration extension](assets/templates/plans/extensions/data-migration.md).
   - Bind the transformation, checkpoints, resume, concurrent writes, reconciliation and the last reversible point.
   - Rehearse an interrupted conversion and an inaccessible restore before cutover.
5. Get the data-model and state diagrams from `coding-diagrams`.

## Gate

- The plan binds the actual query, corpus, reconciliation and restore commands, each with its expected output and tolerance.
- Every invariant has a positive and a negative scenario with an independent final-state oracle.
- A migration has a rehearsed interrupted conversion and a measured restore before cutover.

## Stop and recovery

- Stop on an unexplained discrepancy, an ambiguous conversion or an unmeasured restore.
- Preserve source and quarantined data and the checkpoints.
- Main performs any authorized restore or destructive transition.
- Never guess missing values, downgrade incompatible data or bring back erased personal records through a routine rollback.

## Outputs

- The completed data model, data lifecycle, migration and data migration extension that the selection requires, at the destinations recorded in the plan.
- The adopted integrity and migration scenarios.
- The bound data gates in the plan.
