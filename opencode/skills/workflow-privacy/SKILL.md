---
name: workflow-privacy
description: >-
  Assess personal-data processing purpose, recipients, rights, consent, retention and deletion. Use for inferred or
  logged personal data as well as explicit user fields and privacy changes. Not for storage, retention or deletion
  mechanics (use `workflow-data`) or access control (use `workflow-security`).
---

# Personal-data accountability

Make each processing operation necessary, accountable and testable.
This skill gives no legal conclusion and does not replace the responsible privacy reviewer.

## When to use

- Personal data is collected, inferred, logged, shared, kept or deleted.

## Inputs

- The actual data sources, derived fields, recipients, backups and logs, and the rights procedures.
- The data-copy authority from `workflow-data` and the access policy from `workflow-security`.
- The accountable owner, who verifies the legal basis and deadlines.

## Steps

1. Inspect the actual data sources, derived fields, recipients, backups, logs and rights procedures.
   Ask the accountable owner to verify an unknown legal basis or deadline; technical access never implies permission.
2. Complete the [privacy assessment](assets/templates/designs/documents/governance/privacy.md): purpose and basis, recipient and location, retention authority,
   rights and consent mechanics, and harms. Link the data-copy authority and the access policy instead of restating them.
3. Adopt the [privacy cases](assets/templates/designs/scenarios/trust/privacy-cases.md) with synthetic identities, a fixed time model and independently checked deletion and export oracles.
   Cover the wrong subject, consent withdrawal, a delayed recipient acknowledgment, missing access and backup restrictions.
4. Complete the [privacy change](assets/templates/plans/extensions/privacy-change.md): enablement prerequisites, processing holds, rights deadlines,
   deletion propagation and lawful recovery. Record the actual responsible approval; a software deployment is not processing authorization.
5. Get the context and data-model diagrams from `workflow-diagrams`.

## Gate

- The plan binds the rights and deletion checks, each with its expected output.
- No check here establishes legal sufficiency; the responsible approval is recorded separately.

## Stop and recovery

- Stop on an unknown recipient, an incomplete rights scope or a failed erasure propagation.
- Hold the affected processing through main's authorized action, keep redacted evidence and escalate unresolved rights deadlines.
- A rollback keeps irreversible erasure and consent withdrawal; never restore personal records to match old software.

## Outputs

- The completed privacy assessment and privacy change, and the adopted privacy cases, at the destinations recorded in the plan.
- The bound rights and deletion gates in the plan.
