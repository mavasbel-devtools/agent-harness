---
name: coding-operations
description: >-
  Establish service operations, operator procedures, release evidence, incident analysis and corrective actions, and
  plan dependency upgrades and capability deprecation or removal with consumer evidence. Use for production and
  runbook changes, release and deployment boundaries, reproducible operational defects, manifest or lock changes,
  retirement notices and old-consumer rejection or recovery. Not for fault-tolerance or performance design (use
  `coding-reliability`), the meaning of restored data (use `coding-data`) or changing a wire contract (use
  `coding-interfaces`).
---

# Service operations and compatible change over time

Produce an executable, bounded operator path and honest evidence of cause and release.
This skill does not authorize live actions.

Prove a transition without inventing consumer clearance.

## When to use

### Operate and recover from evidence

- A production procedure or runbook changes.
- A release or deployment.
- An incident, or a defect whose root cause must be found.

### Compatible change over time

- A dependency version changes in a manifest or lock file.
- A capability is deprecated, disabled or removed.

## Inputs

### Operate and recover from evidence

- The environment and service identity, the on-call owner, access, the deployed version and the actual signals.
- The planning controls for rollout and integration, the reliability budgets and the data recovery prerequisites.

### Compatible change over time

- The current and proposed identities, manifests and locks.
- The consumer inventory and the supported runtimes and platforms.
- Advisory and release evidence; current documentation of the changed API where it applies.

## Steps

Follow specification-first, test-first delivery: author the operational, release and upgrade specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

### Operate and recover from evidence

Record a canonical name table for the repository, workspace directory, compose project, container and service; scan for every retired name and require zero occurrences before implementation closes.

1. Inspect the environment and service identity, on-call owner, access, deployed version and actual signals.
   Preserve logs and the timeline before changing state. Missing telemetry or access blocks a readiness claim.
2. Use the [operations](assets/templates/designs/documents/operations/operations.md) document for the objectives that link each signal to an action.
   Use the [runbook](assets/templates/designs/documents/operations/operator-runbook.md) for preconditions, exact actions, stop and undo, and verification.
   Adopt the [incident drills](assets/templates/designs/scenarios/operations/incident-drill-cases.md) in a permitted isolated environment.
3. For a defect complete the [root cause](assets/templates/designs/documents/operations/root-cause-analysis.md).
   For an incident complete the [postmortem](assets/templates/designs/documents/operations/root-cause-analysis.md) and the [remediation](assets/templates/plans/extensions/incident-remediation.md).
   - Separate observed events, hypotheses and the confirmed cause.
   - Test competing explanations and the corrective prevention with a safe reproducer.
4. For a release complete the [deployment](assets/templates/plans/extensions/release-deployment.md) and the [release notes](assets/templates/designs/documents/operations/release-notes.md).
   - Bind the immutable artifact, the real target and configuration identity, the compatible prior state, health windows and positive and negative smoke checks.
   - A green build cannot prove a healthy deployment.
5. Link the planning rollout and integration controls, reliability budgets and data recovery prerequisites.
6. Get the operator decision flowcharts and rollout state diagrams from `coding-diagrams`.

### Compatible change over time

1. Inspect the current and proposed identities, manifests, locks, consumer inventory, supported runtimes and release evidence.
   Unknown version behaviour or unobserved consumers block compatibility claims.
2. For an upgrade complete the [dependency upgrade](assets/templates/plans/extensions/upgrade-or-retirement.md).
   - Record reproducible resolution inputs, transitive changes, the handling of each breaking call, the runtime matrix, protected lock entries and downgrade limits.
   - Pair baseline and candidate installs with old and new consumer fixtures.
3. For a retirement complete the [deprecation removal](assets/templates/plans/extensions/upgrade-or-retirement.md).
   - Record audiences, notice period, static and runtime usage evidence, migration acknowledgment, the disable, cutoff and removal decision and the reversal deadline.
   - Test late callers and a safe restore. The absence of one log entry is not proof of zero usage.
4. Link the actual contract, migration, security and operations obligations instead of restating them.
5. Get the consumer architecture and cutover flowchart from `coding-diagrams`.

## Gate

### Operate and recover from evidence

- The plan binds the actual operator, smoke and health commands from the project definitions, each with its expected output.
- Every runbook action has a verification and an undo.

### Compatible change over time

- The plan binds the actual install, compatibility and consumer-clearance commands, each with its expected output.
- Every supported runtime and every known consumer has a passing compatibility check.
- A retirement has a test for a late caller and for the restore.

## Stop and recovery

### Operate and recover from evidence

- Stop promotion on missing signals, a wrong target, an incompatible recovery or unresolved causal evidence.
- Main performs containment or rollback only with existing authority; keep sanitized evidence and the last verified mitigation.
- A failed correction must not remove containment or blindly downgrade persistent data.
- Return changed release criteria to planning.

### Compatible change over time

- Stop on unexplained lock drift, an unsupported consumer or an unsafe downgrade, and hold the transition.
- Main may restore an owned compatible prior artifact after checking data and configuration compatibility.
- Preserve manual lock edits and the evidence.
- Loading this skill grants neither registry access nor permission to delete a capability.

## Outputs

### Operate and recover from evidence

- The completed operations, runbook, root cause, postmortem, remediation, deployment and release notes the selection requires,
  at the destinations recorded in the plan.
- The adopted incident drills and the bound operator gates in the plan.

### Compatible change over time

- The completed dependency upgrade or deprecation removal at the destination recorded in the plan.
- The bound install, compatibility and clearance gates in the plan.
