---
name: workflow-security
description: Analyze trust/access boundaries, abuse paths, vulnerabilities and security controls. Use when authorization, authentication, secrets exposure, dependency reachability or protection changes, including local tools and non-network inputs.
---

# Trust-boundary treatment

Produce an evidence-backed threat model and bounded treatment. Privacy basis and production response authority have separate owners.

1. Inspect actors, assets, trust crossings, reachable entry points and existing policy. Establish safe reproduction permissions before testing. Missing access is a blocker, not evidence that an exposure is absent.
2. Complete [security design](assets/templates/designs/documents/governance/security.md): attacker preconditions, entry-to-asset path, preventive/detective controls, residual risk and accountable owner. Link interface/data authorities rather than inventing their semantics.
3. Adopt [abuse cases](assets/templates/designs/scenarios/trust/security-abuse-cases.md). Pair each denial with a legitimate positive action; test cross-subject/tenant access, malformed identifiers, expired identity and control dependency failure. Verify protected state and redacted audit behavior, not merely status codes.
4. Use [remediation](assets/templates/plans/extensions/security-remediation.md) for confirmed exposures: containment, permanent control, exact affected scope, residual-risk acceptance and non-exposing reversal. Main owns credentials, irreversible actions and production changes.
5. Request canonical context/sequence diagrams from `workflow-diagrams`; a supplemental threat model never replaces them. Bind actual safe regression/scanner commands and project policies.

Stop on unsafe reproduction scope, missing affected-asset evidence or a bypass. Preserve sanitized evidence and containment, escalate to main, and return changed acceptance to planning. Never restore compromised credentials or reopen an exploit merely to obtain a routine rollback.
