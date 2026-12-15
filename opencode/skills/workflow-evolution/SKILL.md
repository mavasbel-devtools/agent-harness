---
name: workflow-evolution
description: >-
  Plan dependency upgrades and capability deprecation or removal with consumer evidence. Use for manifest, lock and
  version changes, retirement notices and old-consumer rejection or recovery. Not for changing a wire contract (use
  `workflow-interfaces`) or transforming stored data (use `workflow-data`).
---

# Compatible change over time

Prove a transition without inventing consumer clearance.

## When to use

- A dependency version changes in a manifest or lock file.
- A capability is deprecated, disabled or removed.

## Inputs

- The current and proposed identities, manifests and locks.
- The consumer inventory and the supported runtimes and platforms.
- Advisory and release evidence; current documentation of the changed API where it applies.

## Steps

1. Inspect the current and proposed identities, manifests, locks, consumer inventory, supported runtimes and release evidence.
   Unknown version behaviour or unobserved consumers block compatibility claims.
2. For an upgrade complete the [dependency upgrade](assets/templates/plans/extensions/dependency-upgrade.md).
   - Record reproducible resolution inputs, transitive changes, the handling of each breaking call, the runtime matrix, protected lock entries and downgrade limits.
   - Pair baseline and candidate installs with old and new consumer fixtures.
3. For a retirement complete the [deprecation removal](assets/templates/plans/extensions/deprecation-removal.md).
   - Record audiences, notice period, static and runtime usage evidence, migration acknowledgment, the disable, cutoff and removal decision and the reversal deadline.
   - Test late callers and a safe restore. The absence of one log entry is not proof of zero usage.
4. Link the actual contract, migration, security and operations obligations instead of restating them.
5. Get the consumer architecture and cutover flowchart from `workflow-diagrams`.

## Gate

- The plan binds the actual install, compatibility and consumer-clearance commands, each with its expected output.
- Every supported runtime and every known consumer has a passing compatibility check.
- A retirement has a test for a late caller and for the restore.

## Stop and recovery

- Stop on unexplained lock drift, an unsupported consumer or an unsafe downgrade, and hold the transition.
- Main may restore an owned compatible prior artifact after checking data and configuration compatibility.
- Preserve manual lock edits and the evidence.
- Loading this skill grants neither registry access nor permission to delete a capability.

## Outputs

- The completed dependency upgrade or deprecation removal at the destination recorded in the plan.
- The bound install, compatibility and clearance gates in the plan.
