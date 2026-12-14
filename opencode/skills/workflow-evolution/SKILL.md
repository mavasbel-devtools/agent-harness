---
name: workflow-evolution
description: Plan dependency upgrades and capability deprecation/removal with consumer evidence. Use for manifest/lock/version changes, compatibility migrations, retirement notices and old-consumer rejection or recovery.
---

# Compatible change over time

Prove a transition without inventing consumer clearance. Interface contracts and data transformation remain separate selected domains.

1. Inspect current/proposed identities, manifests/locks, consumer inventory, supported runtime/platforms and advisory/release evidence. Unknown version behavior or unobserved consumers block compatibility claims; use current API documentation where applicable.
2. For upgrades complete [dependency upgrade](assets/templates/plans/extensions/dependency-upgrade.md): reproducible resolution inputs, transitive changes, breaking-call dispositions, runtime matrix, protected lock entries and downgrade limits. Pair baseline/candidate installs and old/new consumer fixtures.
3. For retirement complete [deprecation removal](assets/templates/plans/extensions/deprecation-removal.md): audiences, notice period, static/runtime usage evidence, migration acknowledgment, disable/cutoff/removal decision and reversal deadline. Test late callers and safe restoration; absence of one log entry is not proof of zero usage.
4. Link actual contract/migration/security/operations obligations instead of embedding alternative authorities. Request `workflow-diagrams` for consumer architecture/cutover flow, plus actual install/compatibility/clearance project gates.

Stop on unexplained lock drift, unsupported consumers or an unsafe downgrade. Hold the transition; main may restore an owned compatible prior artifact after checking data/config compatibility. Preserve manual lock edits and evidence. A skill invocation grants neither registry access nor permission to delete a capability.
