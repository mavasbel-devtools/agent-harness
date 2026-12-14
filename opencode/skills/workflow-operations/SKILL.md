---
name: workflow-operations
description: Establish service operations, operator procedures, release evidence, incident analysis and corrective actions. Use for production/runbook changes, release/deployment boundaries and reproducible operational defects.
---

# Operate and recover from evidence

Produce an executable, bounded operator path and honest causal/release evidence. This method does not authorize live actions.

1. Inspect environment/service identity, on-call owner, access, deployed version and actual signals. Preserve logs/timeline before changing state. Missing telemetry or access blocks a readiness claim.
2. Use [operations](assets/templates/designs/documents/operations/operations.md) for signal-to-action objectives and [runbook](assets/templates/designs/documents/operations/operator-runbook.md) for preconditions, exact actions, stop/undo and verification. Adopt [incident drills](assets/templates/designs/scenarios/operations/incident-drill-cases.md) in a permitted isolated environment.
3. For defects read [root cause](assets/templates/designs/documents/operations/issue-root-cause.md); for incidents read [postmortem](assets/templates/designs/documents/operations/incident-postmortem.md) and [remediation](assets/templates/plans/extensions/incident-remediation.md). Separate observed events, hypotheses and confirmed cause; test competing explanations and corrective prevention with a safe reproducer.
4. For release use [deployment](assets/templates/plans/extensions/release-deployment.md) and [release notes](assets/templates/designs/documents/operations/release-notes.md). Bind immutable artifact, real target/config identity, compatible prior state, health windows and positive/negative smoke evidence. A green build cannot prove healthy deployment.
5. Link planning's rollout/integration controls, reliability budgets and data recovery prerequisites. Use `workflow-diagrams` for operator decisions and rollout states. Bind actual command definitions.

Stop promotion on missing signals, wrong target, incompatible recovery or unresolved causal evidence. Main performs containment/rollback only with existing authority; retain sanitized evidence and the last verified mitigation. Failed correction must not remove containment or blindly downgrade persistent data. Return changed release criteria to planning.
