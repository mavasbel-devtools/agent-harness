---
name: workflow-decisions
description: Record a significant alternative choice or proposal requiring accountable review. Use for architectural tradeoffs, unresolved cross-owner decisions and decision records; not every implementation detail needs an ADR.
---

# Evidence-backed decisions

Create one authoritative decision, not an implementation plan disguised as a proposal.

1. Inspect forcing context, current behavior, ranked drivers, constraints and decision owner. Identify missing evidence and who can verify it before choosing.
2. Use [RFC](assets/templates/designs/documents/governance/rfc.md) while alternatives/questions remain open; use [ADR](assets/templates/designs/documents/governance/adr.md) for an adopted rule and consequences. Link a resolved proposal to its decision rather than maintaining contradictory copies.
3. Compare credible alternatives including no change against the same drivers. Record evidence, costs, rejected reasons, reversibility and revisit conditions. Preserve counterevidence; a preferred option is not automatically an adopted decision.
4. Link affected domain contracts and request diagrams through `workflow-diagrams` only at the appropriate canonical detail. Bind confirmation/readiness checks; planning owns the actual Plannotator review and approval.

Stop when the owner, evidence or required decision is absent. Retain unresolved questions and return to planning rather than implementing a speculative choice. A superseding decision preserves historical reasoning and explicitly identifies the changed rule; no decision record itself authorizes a deployment or scope expansion.
