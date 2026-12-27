---
name: coding-trust
description: >-
  Assess personal-data processing purpose, recipients, rights, consent, retention and deletion, and analyze trust and
  access boundaries, abuse paths, vulnerabilities and security controls. Use for inferred or logged personal data as
  well as explicit user fields and privacy changes, and when authorization, authentication, secret exposure,
  dependency reachability or protection changes, including local tools and non-network inputs. Not for storage,
  retention or deletion mechanics (use `coding-data`) or operator procedures (use `coding-operations`). This skill
  gives no legal conclusion and does not replace the responsible privacy reviewer.
---

# Personal-data and trust-boundary accountability

Make each processing operation necessary, accountable and testable.
This skill gives no legal conclusion and does not replace the responsible privacy reviewer.

Produce an evidence-backed threat model and a bounded treatment.

## When to use

### Personal-data accountability

- Personal data is collected, inferred, logged, shared, kept or deleted.

### Trust-boundary treatment

- A change to authorization, authentication, secret handling, dependency reachability or protection.
- A confirmed or suspected exposure that needs remediation.

## Inputs

### Personal-data accountability

- The actual data sources, derived fields, recipients, backups and logs, and the rights procedures.
- The data-copy authority from `coding-data` and the access policy from `coding-trust`.
- The accountable owner, who verifies the legal basis and deadlines.

### Trust-boundary treatment

- The actors, assets, trust crossings, reachable entry points and existing policy.
- The permissions for safe reproduction.
- The interface and data authorities from `coding-interfaces` and `coding-data`.

## Steps

Follow specification-first, test-first delivery: author the privacy and trust-boundary specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

### Personal-data accountability

1. Inspect the actual data sources, derived fields, recipients, backups, logs and rights procedures.
   Ask the accountable owner to verify an unknown legal basis or deadline; technical access never implies permission.
2. Complete the [privacy assessment](assets/templates/designs/documents/governance/privacy.md): purpose and basis, recipient and location, retention authority,
   rights and consent mechanics, and harms. Link the data-copy authority and the access policy instead of restating them.
3. Adopt the [privacy cases](assets/templates/designs/scenarios/trust/privacy-cases.md) with synthetic identities, a fixed time model and independently checked deletion and export oracles.
   Cover the wrong subject, consent withdrawal, a delayed recipient acknowledgment, missing access and backup restrictions.
4. Complete the [privacy change](assets/templates/plans/extensions/privacy-change.md): enablement prerequisites, processing holds, rights deadlines,
   deletion propagation and lawful recovery. Record the actual responsible approval; a software deployment is not processing authorization.
5. Get the context and data-model diagrams from `coding-diagrams`.

### Trust-boundary treatment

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
5. Get the context and sequence diagrams from `coding-diagrams`; a supplemental threat model never replaces them.

## Gate

### Personal-data accountability

- The plan binds the rights and deletion checks, each with its expected output.
- No check here establishes legal sufficiency; the responsible approval is recorded separately.

### Trust-boundary treatment

- The plan binds the actual safe regression and scanner commands and the project policies, each with its expected output.
- Every abuse case has a passing denial and a passing legitimate action.

## Stop and recovery

### Personal-data accountability

- Stop on an unknown recipient, an incomplete rights scope or a failed erasure propagation.
- Hold the affected processing through main's authorized action, keep redacted evidence and escalate unresolved rights deadlines.
- A rollback keeps irreversible erasure and consent withdrawal; never restore personal records to match old software.

### Trust-boundary treatment

- Stop on an unsafe reproduction scope, missing affected-asset evidence or a bypass.
- Preserve sanitized evidence and containment, escalate to main and return changed acceptance to planning.
- Never restore compromised credentials or reopen an exploit to obtain a routine rollback.

## Outputs

### Personal-data accountability

- The completed privacy assessment and privacy change, and the adopted privacy cases, at the destinations recorded in the plan.
- The bound rights and deletion gates in the plan.

### Trust-boundary treatment

- The completed security design, remediation and adopted abuse cases, at the destinations recorded in the plan.
- The bound regression and scanner gates in the plan.
