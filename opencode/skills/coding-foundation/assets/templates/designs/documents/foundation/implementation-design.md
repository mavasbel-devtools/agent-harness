# Implementation design

## Code change design

Specify a bounded behavioral delta and prove unchanged behavior remains intact.

### Change trigger

Select for an implementation change, including a defect correction or refactor. Record request, reproduction or motivation, current revision, affected use cases, and out-of-scope behavior. Link product and architecture authorities instead of redefining them.

### Before and after

| Entry condition | Current observable result | Required result | Preserved invariant | Evidence/scenario |
|---|---|---|---|---|
| {input and state} | {reproduced result} | {new result} | {what cannot change} | {path/run} |

### Implementation boundary

Name writable paths, untouched paths, exact architecture nodes, contract/data changes, and composition-root changes. Explain the simplest algorithm and why existing components cannot already satisfy it. List compatibility constraints, rollout order, and a recovery action that preserves user work and data.

Define rollback separately from forward repair: trigger, authorized owner, last reversible point, exact prior code/configuration/data state, and compatibility of effects created after rollout. Bind the rollback rehearsal and post-rollback invariant checks to real project commands in Regression gates. If data effects cannot be reversed safely, name the irreversible boundary and forward-repair procedure; block rollout until its authorization and rehearsal evidence exist.

### Directory ownership and UI stack decisions

Record the approved framework, styling and state-management choices for UI work, their evidence, the owning directories and the attributes that must not change. Link the architecture tree's directory responsibility map instead of repeating its dependency edges.

| Decision | Approved choice | Evidence | Owning directory | Preserved invariant |
|---|---|---|---|---|
| Framework | {choice} | {source and approval} | {absolute directory} | {what cannot change} |
| Styling | {choice} | {source and approval} | {absolute directory} | {what cannot change} |
| State management | {choice} | {source and approval} | {absolute directory} | {what cannot change} |

Record one port map of local service ports and URLs per environment; generate the live OpenAPI viewer from routes, grouped by screen for each product group. Record a canonical name table for the repository, workspace directory, compose project, container and service; scan for every retired name and require zero occurrences before implementation closes. When React is the approved framework, always use Model-View-ViewModel (MVVM) and record View, ViewModel and Model ownership. Dependencies point View -> ViewModel -> Model; View has no direct domain or API dependency and ViewModel has no DOM dependency. UI build is blocked until these decisions and the component-state matrix in user experience and interaction design are approved. A later change to the framework, styling, state management or directory map returns to planning before code changes.

### Test allocation

Assign behavior/branch tests to unit, feature tests with port fakes to component, real dependency tests to live, and real composition-root use cases to E2E. Include negatives in each covering tier. Write unit/component/live with each feature; write and run E2E last. Apply `AGENTS.md` section 6 Code coverage, mutation, and granularity requirements without waivers.

### Required diagrams

Create an **architecture** diagram showing changed and preserved nodes and dependency edges. Create a **sequence** per changed use case with success, dependency failure, and recovery branches.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Regression gates

Bind actual formatter, static checks, affected test commands, and the whole gate to their source definitions. Each binding records absolute working directory, exact command, expected exit/output, baseline, and post-change result. Expected: exit 0, zero new failures, all mapped scenarios present, E2E line and branch coverage 100%, and unit-plus-component mutation score 100%. A missing command is blocked with its implementation owner, never a fictional executable. Also run the diagram gate of `AGENTS.md` section 8.4 Diagrams.

### Negative requirements and handoff

Do not widen scope to fix unrelated failures or discard existing changes. Prove invalid input, missing access, boundary values, timeout, cancellation, and malformed dependency responses leave defined state. Record evidence paths, remaining unknowns, review verdict, and the final Diagrams table.

---

## Component implementation design

Define one architecture component's internal behavior without creating new public abstractions.

### Component selection

Select when one module needs algorithm, state, or concurrency detail beyond the architecture tree. Name the exact architecture node, responsibility, callers, owned state, and excluded responsibilities. This is not the visual component specification.

### Operation walkthrough

For each operation, state inputs, preconditions, validation order, state reads/writes, returned value, and postconditions. Explain ordering, atomicity, reentrancy, resource acquisition/release, and the bounded work per call.

| Owned state | Initial value/source | Allowed writer | Invariant | Lifetime |
|---|---|---|---|---|
| {state} | {value/evidence} | {operation} | {rule} | {scope} |

### Port interactions

Reference existing ports and their contracts. Specify call order, deadlines, cancellation propagation, idempotency, and compensation. Select functions and data structures first; justify any class or additional abstraction by a production requirement.

### Required diagrams

Create an **architecture** diagram of the component, its ports, and callers. Add a **state** diagram for owned mutable state, with guards and terminal states; add a **sequence** per component use case showing failure and cleanup.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Component proof

Bind actual unit and component commands from the project, recording absolute working directory, exact invocation, definition path:line, and expected output. Require exit 0, every operation/branch and negative covered, and zero invariant violations. Bind changed-file mutation with the unit and component suites together: expected 100% score under `AGENTS.md` section 6 Code. If absent, identify the planned check and block running until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Failure obligations

Specify invalid input, repeated calls, partial writes, out-of-order completion, malformed response, timeout, cancellation, and cleanup failure. No leaked resource, hidden retry loop, or success response before required durable effects. Retain algorithm evidence, unresolved constraints/owners, review decision, and final Diagrams table.
