---
name: workflow-security
description: >-
  Analyze trust and access boundaries, abuse paths, vulnerabilities and security controls. Use when authorization,
  authentication, secret exposure, dependency reachability or protection changes, including local tools and non-network
  inputs. Not for the legal basis of personal-data processing (use `workflow-privacy`) or production incident response
  (use `workflow-operations`).
---

# Trust-boundary treatment

Produce an evidence-backed threat model and a bounded treatment.

## When to use

- A change to authorization, authentication, secret handling, dependency reachability or protection.
- A confirmed or suspected exposure that needs remediation.

## Inputs

- The actors, assets, trust crossings, reachable entry points and existing policy.
- The permissions for safe reproduction.
- The interface and data authorities from `workflow-interfaces` and `workflow-data`.

## Steps

1. Inspect actors, assets, trust crossings, reachable entry points and existing policy.
   Establish safe reproduction permissions before testing. Missing access is a blocker, not evidence that an exposure is absent.
2. Complete the [security design](assets/templates/designs/documents/governance/security.md): attacker preconditions, the path from entry to asset,
   preventive and detective controls, residual risk and the accountable owner. Link the interface and data authorities instead of inventing their meaning.
3. Adopt the [abuse cases](assets/templates/designs/scenarios/trust/security-abuse-cases.md).
   - Pair each denial with a legitimate positive action.
   - Test cross-subject and cross-tenant access, malformed identifiers, expired identity and a failing control dependency.
   - Check the protected state and redacted audit behaviour, not only status codes.
4. For a confirmed exposure complete the [remediation](assets/templates/plans/extensions/security-remediation.md): containment, the permanent control,
   the exact affected scope, residual-risk acceptance and a reversal that exposes nothing. Main owns credentials, irreversible actions and production changes.
5. Get the context and sequence diagrams from `workflow-diagrams`; a supplemental threat model never replaces them.

## Gate

- The plan binds the actual safe regression and scanner commands and the project policies, each with its expected output.
- Every abuse case has a passing denial and a passing legitimate action.

## Stop and recovery

- Stop on an unsafe reproduction scope, missing affected-asset evidence or a bypass.
- Preserve sanitized evidence and containment, escalate to main and return changed acceptance to planning.
- Never restore compromised credentials or reopen an exploit to obtain a routine rollback.

## Outputs

- The completed security design, remediation and adopted abuse cases, at the destinations recorded in the plan.
- The bound regression and scanner gates in the plan.
