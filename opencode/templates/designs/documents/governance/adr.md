# Architecture decision record

Preserve one consequential decision and the evidence that could later overturn it.

## Decision identity

Select when alternatives establish a durable architecture rule or supersede one. Record proposed/accepted/rejected/superseded status, date, decider roles, linked proposal, superseded ADR, and affected boundaries. An ADR records a decision; it does not replace an unapproved RFC.

## Forcing context and ranked drivers

State the problem, inspected facts, non-negotiable constraints, and excluded decisions. Rank correctness, security, compatibility, reversibility, operability, cost, and delivery time using stakeholder evidence rather than assumed priorities.

## Alternatives considered

| Option including no change | Drivers satisfied | Evidence | Cost/risk | Reason chosen or rejected |
|---|---|---|---|---|
| <option> | <drivers> | <path/URL/measurement> | <tradeoff> | <decision reason> |

## Adopted rule and consequences

Write the exact rule and its scope. Separate positive, negative, and neutral consequences, follow-up owners/dates, and migration obligations. Define the observable condition that reopens the decision and who can supersede it.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram of the decision's actors, affected boundary, and external constraints. Add an **architecture** diagram when internal dependency direction changes, contrasting chosen and preserved edges. Even a local decision needs its main diagram. Follow AGENTS.md section 8.4 files/exports, embeds, inventory, and gates.

## Confirmation gate

Bind a project architecture/conformance command or evidence-check command to a real inspected definition: absolute working directory, exact invocation, source path:line, expected exit/output, owner, and confirmation date. Required result: exit 0 and the adopted invariant holds on the named scope. If confirmation is future work, mark the decision unconfirmed and block claims of validation until the command exists/runs. Record section 8.4 diagram gates.

## Negative requirements

Do not erase rejected alternatives, rewrite historical accepted facts as if originally known, or call a preference measured evidence. Check a case that violates the rule and prove it is rejected. Retain uncertainty/verifiers and Plannotator verdict; finish with the Diagrams table.
