# Decision record

## Architecture decision record

Preserve one consequential decision and the evidence that could later overturn it.

### Decision identity

Select when alternatives establish a durable architecture rule or supersede one. Record proposed/accepted/rejected/superseded status, date, decider roles, linked proposal, superseded ADR, and affected boundaries. An ADR records a decision; it does not replace an unapproved RFC.

### Forcing context and ranked drivers

State the problem, inspected facts, non-negotiable constraints, and excluded decisions. Rank correctness, security, compatibility, reversibility, operability, cost, and delivery time using stakeholder evidence rather than assumed priorities.

### Alternatives considered

| Option including no change | Drivers satisfied | Evidence | Cost/risk | Reason chosen or rejected |
|---|---|---|---|---|
| {option} | {drivers} | {path/URL/measurement} | {tradeoff} | {decision reason} |

### Adopted rule and consequences

Write the exact rule and its scope. Separate positive, negative, and neutral consequences, follow-up owners/dates, and migration obligations. Define the observable condition that reopens the decision and who can supersede it.

### Required diagrams

Create a **context** main diagram of the decision's actors, affected boundary, and external constraints. Add an **architecture** diagram when internal dependency direction changes, contrasting chosen and preserved edges. Even a local decision needs its main diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Confirmation gate

Bind a project architecture/conformance command or evidence-check command to a real inspected definition: absolute working directory, exact invocation, source path:line, expected exit/output, owner, and confirmation date. Required result: exit 0 and the adopted invariant holds on the named scope. If confirmation is future work, mark the decision unconfirmed and block claims of validation until the command exists/runs. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Do not erase rejected alternatives, rewrite historical accepted facts as if originally known, or call a preference measured evidence. Check a case that violates the rule and prove it is rejected. Retain uncertainty/verifiers and Plannotator verdict; finish with the Diagrams table.

---

## Request for comments

Invite a bounded decision on a proposed change before committing to its implementation.

### Proposal trigger and decision request

Select for a cross-owner, disputed, or consequential proposal needing feedback. Name author, decision maker, reviewers, comment deadline, proposal status, desired decision, affected users, and non-goals. Link existing decisions and evidence that make this proposal necessary.

State the problem independently of the proposed solution: observed current behavior, affected users, measured consequence, why existing mechanisms are insufficient, and the result that would resolve it. Include evidence for the cost of no change and an explicit non-goal boundary so reviewers can challenge the proposal without accepting its framing.

### Proposed experience and mechanism

Walk through the intended user outcome, changed contracts, architecture responsibilities, data effects, and operational consequences. Separate measured facts, inferences with their basis, and unknowns with verifiers. Identify assumptions that must be resolved before approval.

### Alternatives and tradeoffs

Compare the proposal, a simpler alternative, and no change against explicit criteria. Include costs, compatibility, security/privacy impact, failure containment, rollout, reversibility, and evidence needed to distinguish the options.

### Questions for reviewers

| Decision question | Options | Needed evidence | Accountable reviewer | Resolution |
|---|---|---|---|---|
| {question} | {choices} | {proof} | {role} | {pending/decision and rationale} |

### Required diagrams

Create a **context** main diagram showing affected parties and changed boundaries. Add an **architecture** diagram for the proposed mechanism and a **sequence** per proposed use case including refusal and recovery.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Decision-readiness gates

Bind proposal experiments/prototypes and evidence checks to existing project commands, with absolute working directory, exact invocation, definition path:line, and expected exit/output. Require exit 0, every decision question resolved or explicitly blocking, and all stated feasibility thresholds met. Missing experiments are named planned work, not runnable placeholders. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams) and Plannotator verdict before marking accepted; acceptance leads to an ADR where durable rules result.

### Negative requirements

Do not treat silence as approval, begin implementation on unresolved safety/cost/data questions, or hide a rejected alternative. Include at least one disconfirming experiment and the response if it fails. End with source provenance, open owners, and the Diagrams table.
