---
name: workflow-operations
description: >-
  Establish service operations, operator procedures, release evidence, incident analysis and corrective actions. Use for
  production and runbook changes, release and deployment boundaries and reproducible operational defects. Not for
  fault-tolerance or performance design (use `workflow-reliability`) or the meaning of restored data (use
  `workflow-data`).
---

# Operate and recover from evidence

Produce an executable, bounded operator path and honest evidence of cause and release.
This skill does not authorize live actions.

## When to use

- A production procedure or runbook changes.
- A release or deployment.
- An incident, or a defect whose root cause must be found.

## Inputs

- The environment and service identity, the on-call owner, access, the deployed version and the actual signals.
- The planning controls for rollout and integration, the reliability budgets and the data recovery prerequisites.

## Steps

1. Inspect the environment and service identity, on-call owner, access, deployed version and actual signals.
   Preserve logs and the timeline before changing state. Missing telemetry or access blocks a readiness claim.
2. Use the [operations](assets/templates/designs/documents/operations/operations.md) document for the objectives that link each signal to an action.
   Use the [runbook](assets/templates/designs/documents/operations/operator-runbook.md) for preconditions, exact actions, stop and undo, and verification.
   Adopt the [incident drills](assets/templates/designs/scenarios/operations/incident-drill-cases.md) in a permitted isolated environment.
3. For a defect complete the [root cause](assets/templates/designs/documents/operations/issue-root-cause.md).
   For an incident complete the [postmortem](assets/templates/designs/documents/operations/incident-postmortem.md) and the [remediation](assets/templates/plans/extensions/incident-remediation.md).
   - Separate observed events, hypotheses and the confirmed cause.
   - Test competing explanations and the corrective prevention with a safe reproducer.
4. For a release complete the [deployment](assets/templates/plans/extensions/release-deployment.md) and the [release notes](assets/templates/designs/documents/operations/release-notes.md).
   - Bind the immutable artifact, the real target and configuration identity, the compatible prior state, health windows and positive and negative smoke checks.
   - A green build cannot prove a healthy deployment.
5. Link the planning rollout and integration controls, reliability budgets and data recovery prerequisites.
6. Get the operator decision flowcharts and rollout state diagrams from `workflow-diagrams`.

## Gate

- The plan binds the actual operator, smoke and health commands from the project definitions, each with its expected output.
- Every runbook action has a verification and an undo.

## Stop and recovery

- Stop promotion on missing signals, a wrong target, an incompatible recovery or unresolved causal evidence.
- Main performs containment or rollback only with existing authority; keep sanitized evidence and the last verified mitigation.
- A failed correction must not remove containment or blindly downgrade persistent data.
- Return changed release criteria to planning.

## Outputs

- The completed operations, runbook, root cause, postmortem, remediation, deployment and release notes the selection requires,
  at the destinations recorded in the plan.
- The adopted incident drills and the bound operator gates in the plan.
