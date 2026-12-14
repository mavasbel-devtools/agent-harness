# Component implementation design

Define one architecture component's internal behavior without creating new public abstractions.

## Component selection

Select when one module needs algorithm, state, or concurrency detail beyond the architecture tree. Name the exact architecture node, responsibility, callers, owned state, and excluded responsibilities. This is not the visual component specification.

## Operation walkthrough

For each operation, state inputs, preconditions, validation order, state reads/writes, returned value, and postconditions. Explain ordering, atomicity, reentrancy, resource acquisition/release, and the bounded work per call.

| Owned state | Initial value/source | Allowed writer | Invariant | Lifetime |
|---|---|---|---|---|
| <state> | <value/evidence> | <operation> | <rule> | <scope> |

## Port interactions

Reference existing ports and their contracts. Specify call order, deadlines, cancellation propagation, idempotency, and compensation. Select functions and data structures first; justify any class or additional abstraction by a production requirement.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create an **architecture** diagram of the component, its ports, and callers. Add a **state** diagram for owned mutable state, with guards and terminal states; add a **sequence** per component use case showing failure and cleanup. Apply AGENTS.md section 8.4 to every source/export, embed, link, inventory, and gate.

## Component proof

Bind actual unit and component commands from the project, recording absolute working directory, exact invocation, definition path:line, and expected output. Require exit 0, every operation/branch and negative covered, and zero invariant violations. Bind changed-file unit mutation: expected 100% score under AGENTS.md section 6. If absent, identify the planned check and block running until implemented. Record section 8.4 diagram gate commands/results.

## Failure obligations

Specify invalid input, repeated calls, partial writes, out-of-order completion, malformed response, timeout, cancellation, and cleanup failure. No leaked resource, hidden retry loop, or success response before required durable effects. Retain algorithm evidence, unresolved constraints/owners, review decision, and final Diagrams table.
