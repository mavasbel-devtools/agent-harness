# Request for comments

Invite a bounded decision on a proposed change before committing to its implementation.

## Proposal trigger and decision request

Select for a cross-owner, disputed, or consequential proposal needing feedback. Name author, decision maker, reviewers, comment deadline, proposal status, desired decision, affected users, and non-goals. Link existing decisions and evidence that make this proposal necessary.

State the problem independently of the proposed solution: observed current behavior, affected users, measured consequence, why existing mechanisms are insufficient, and the result that would resolve it. Include evidence for the cost of no change and an explicit non-goal boundary so reviewers can challenge the proposal without accepting its framing.

## Proposed experience and mechanism

Walk through the intended user outcome, changed contracts, architecture responsibilities, data effects, and operational consequences. Separate measured facts, inferences with their basis, and unknowns with verifiers. Identify assumptions that must be resolved before approval.

## Alternatives and tradeoffs

Compare the proposal, a simpler alternative, and no change against explicit criteria. Include costs, compatibility, security/privacy impact, failure containment, rollout, reversibility, and evidence needed to distinguish the options.

## Questions for reviewers

| Decision question | Options | Needed evidence | Accountable reviewer | Resolution |
|---|---|---|---|---|
| <question> | <choices> | <proof> | <role> | <pending/decision and rationale> |

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram showing affected parties and changed boundaries. Add an **architecture** diagram for the proposed mechanism and a **sequence** per proposed use case including refusal and recovery. Apply AGENTS.md section 8.4 storage, source/export, embeds, inventory, and gates.

## Decision-readiness gates

Bind proposal experiments/prototypes and evidence checks to existing project commands, with absolute working directory, exact invocation, definition path:line, and expected exit/output. Require exit 0, every decision question resolved or explicitly blocking, and all stated feasibility thresholds met. Missing experiments are named planned work, not runnable placeholders. Record section 8.4 diagram commands/results and Plannotator verdict before marking accepted; acceptance leads to an ADR where durable rules result.

## Negative requirements

Do not treat silence as approval, begin implementation on unresolved safety/cost/data questions, or hide a rejected alternative. Include at least one disconfirming experiment and the response if it fails. End with source provenance, open owners, and the Diagrams table.
