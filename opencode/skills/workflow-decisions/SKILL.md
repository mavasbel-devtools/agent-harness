---
name: workflow-decisions
description: >-
  Record a significant choice between alternatives, or a proposal that needs accountable review. Use for architectural
  tradeoffs, unresolved cross-owner decisions and decision records; not every implementation detail needs an ADR. Not
  for allocating code to modules (use `workflow-foundation`) or for the plan and its approval (use `workflow-planning`).
---

# Evidence-backed decisions

Create one authoritative decision, not an implementation plan disguised as a proposal.

## When to use

- An architectural tradeoff with credible alternatives.
- A decision that crosses owners and is still open.
- A proposal that needs review before it is adopted.

## Inputs

- The forcing context, current behaviour, ranked drivers, constraints and the decision owner.
- The evidence for each alternative and who can verify what is missing.

## Steps

1. Inspect the forcing context, current behaviour, ranked drivers, constraints and decision owner.
   Identify missing evidence and who can verify it before choosing.
2. Use the [RFC](assets/templates/designs/documents/governance/rfc.md) while alternatives or questions remain open.
   Use the [ADR](assets/templates/designs/documents/governance/adr.md) for an adopted rule and its consequences.
   Link a resolved proposal to its decision instead of keeping two copies that can disagree.
3. Compare credible alternatives, including no change, against the same drivers.
   - Record evidence, costs, reasons for rejection, reversibility and revisit conditions.
   - Keep the counterevidence; a preferred option is not yet an adopted decision.
4. Link the affected domain contracts. Get diagrams from `workflow-diagrams` only at the detail the host template requires.

## Gate

- The plan binds the confirmation and readiness checks of the decision, each with its expected output.
- Every alternative is compared against the same drivers, with its evidence.
- Review and approval run through `workflow-planning` "Review rounds".

## Stop and recovery

- Stop when the owner, the evidence or the required decision is absent.
- Keep unresolved questions and return to planning rather than implementing a speculative choice.
- A superseding decision keeps the historical reasoning and names the rule it changes.
- No decision record authorizes a deployment or a scope expansion.

## Outputs

- One RFC or ADR at the destination recorded in the plan, linked to the contracts it affects.
- The bound confirmation checks in the plan.
