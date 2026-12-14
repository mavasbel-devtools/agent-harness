---
name: workflow-privacy
description: Assess personal-data processing purpose, recipients, rights, consent, retention and deletion. Use for inferred or logged personal data as well as explicit user fields and privacy changes.
---

# Personal-data accountability

Make each processing operation necessary, accountable and testable. This method does not supply a legal conclusion or replace the responsible privacy reviewer.

1. Inspect actual data sources, derived fields, recipients, backups/logs and rights procedures. Ask the accountable owner to verify unknown legal basis or deadlines; do not infer permission from technical access.
2. Complete [privacy assessment](assets/templates/designs/documents/governance/privacy.md): purpose/basis, recipient/location, retention authority, rights/consent mechanics and harms. Link data-copy authority from `workflow-data` and access policy from `workflow-security`.
3. Adopt [privacy cases](assets/templates/designs/scenarios/trust/privacy-cases.md) using synthetic identities, a deterministic time model and independently checked deletion/export oracles. Cover wrong subject, withdrawal, delayed recipient acknowledgment, missing access and backup restrictions.
4. Complete [privacy change](assets/templates/plans/extensions/privacy-change.md): enablement prerequisites, processing holds, rights deadlines, deletion propagation and lawful recovery. Record actual responsible approval; a software deployment is not processing authorization.
5. Request canonical context/data-model diagrams and bound rights/deletion checks. No check here establishes legal sufficiency.

Stop on an unknown recipient, incomplete rights scope or failed erasure propagation. Hold affected processing through main's authorized action, retain redacted evidence, and escalate unresolved rights deadlines. Rollback must preserve irreversible erasure and consent withdrawal; never restore personal records merely to match old software.
