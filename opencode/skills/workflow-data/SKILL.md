---
name: workflow-data
description: Establish data invariants, persistence, reconciliation, retention, deletion and migration. Use for integrity-sensitive files and in-memory records as well as databases; a database is not a prerequisite.
---

# Data correctness and transition

Prove meaning and preservation of records through writes and recovery. Personal-data purpose belongs to `workflow-privacy`; interface grammar belongs to `workflow-interfaces`.

1. Inspect authoritative records, writers, owners, constraints and copies. Identify invariants even when there is no database. Missing source, backup access or retention authority blocks the relevant claim.
2. For stored entities use [data model](assets/templates/designs/documents/foundation/data-model.md): identity, domains, relationships, transaction and query bounds. For copy/retention transitions use [data lifecycle](assets/templates/designs/documents/foundation/data-lifecycle.md), linking actual recipients and disposal mechanisms.
3. Adopt [integrity cases](assets/templates/designs/scenarios/data/data-integrity-cases.md) into concrete schedules with independent final-state oracles. Cover duplicate/conflicting replay, partial writes, corruption and concurrent interleavings; a successful process exit alone cannot prove integrity.
4. If existing data changes representation or authority, read [migration](assets/templates/designs/documents/governance/migration.md), [migration cases](assets/templates/designs/scenarios/data/migration-cases.md) and [data migration extension](assets/templates/plans/extensions/data-migration.md). Bind transformation, checkpoints, resume, concurrent writes, reconciliation and the last reversible point. Rehearse interrupted conversion and inaccessible restoration before cutover.
5. Link canonical data-model/state diagrams through `workflow-diagrams`. Bind actual query, corpus, reconciliation and restore commands plus expected tolerances.

Stop on unexplained discrepancies, ambiguous conversion or unmeasured restore. Preserve source/quarantined data and checkpoints. Main performs any authorized restore or destructive transition; never guess missing values, downgrade incompatible data or resurrect erased personal records through routine rollback.
