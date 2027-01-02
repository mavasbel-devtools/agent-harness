---
name: coding-foundation
description: >-
  Design code capabilities, implementation responsibilities and dependency boundaries, and record evidence-backed
  decisions. Use for new or changed code, product trees, ports, adapters, composition roots and component behaviour,
  architectural tradeoffs, cross-owner decisions, decision records and proposals that need accountable review. Not for
  wire semantics (use `coding-interfaces`) or test methods (use `coding-quality`).
---

# Capability design and evidence-backed decisions

Create a traceable product and architecture allocation before implementation.

Create one authoritative decision, not an implementation plan disguised as a proposal.

## When to use

### React frontend architecture

When React is the approved frontend framework, always use Model-View-ViewModel (MVVM). Model owns domain data and API contracts; View renders and forwards user events; ViewModel owns presentation state, commands, validation and one-way data flow. Dependencies point View -> ViewModel -> Model; View has no direct domain or API dependency and ViewModel has no DOM dependency.

### Capability-to-code allocation

- Any code change, and any new or changed user capability.

### Evidence-backed decisions

- An architectural tradeoff with credible alternatives.
- A decision that crosses owners and is still open.
- A proposal that needs review before it is adopted.

## Inputs

### Capability-to-code allocation

- The entry points, existing capabilities, composition root and dependency edges.
- The changed user outcome and the observable behaviour to preserve.
- `AGENTS.md` section 6 Code, which states the architecture rule.

### Evidence-backed decisions

- The forcing context, current behaviour, ranked drivers, constraints and the decision owner.
- The evidence for each alternative and who can verify what is missing.

## Steps

Follow specification-first, test-first delivery: author the allocation and decision specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

### Abstraction-first principle (non-visually-rich work)

For backend, CLI, library, service, API and other non-visually-rich modules, define all abstractions and contracts before implementation:

1. Complete every applicable external contract specification, including OpenAPI for an HTTP API.
2. Define every inbound and outbound port.
3. Define every domain object used as a port argument or return type.
4. Verify that ports, domain objects and external contracts are complete and mutually consistent.

Record one port map of local service ports and URLs per environment; generate the live OpenAPI viewer from routes, grouped by screen for each product group.

Record a canonical name table for the repository, workspace directory, compose project, container and service; scan for every retired name and require zero occurrences before implementation closes.

Until this gate passes, do not implement business logic, adapters, controllers, presenters, services, validations or other implementation modules. The specification-first, test-first rule still applies: draft tests and create only design-approved abstraction skeletons before behavior.

### Capability-to-code allocation

1. Inspect entry points, existing capabilities, composition and dependency edges.
   Identify the changed user outcome and the observable behaviour to preserve.
   If source or ownership is unavailable, report the allocation as unverified rather than inventing a node.
2. Complete the [product tree](assets/templates/designs/documents/foundation/product-tree.md): actors, goals, success, failure and recovery.
   Keep capability names stable across artifacts.
3. Complete the [architecture tree](assets/templates/designs/documents/foundation/architecture-tree.md).
   - Record exact node names, source paths, inbound and outbound ports, adapter responsibilities, the composition root and each tier's source inventory.
   - Record the directory responsibility map: directory, responsibility, owning architecture nodes and forbidden reverse dependencies.
   - Draw only dependencies supported by inspected code or approved implementation scope.
4. For UI work, complete the component-state matrix in [user experience and interaction design](../coding-experience/assets/templates/designs/documents/experience/ui-ux-design.md) before the first UI build step.
   - One screen or block maps to one component; each state is a row of that component, never a new component.
   - Record the approved framework, styling and state-management choices and their owning directories in the [implementation design](assets/templates/designs/documents/foundation/implementation-design.md).
5. Use the [code change](assets/templates/designs/documents/foundation/implementation-design.md) for before and after observable behaviour.
   Use the [component design](assets/templates/designs/documents/foundation/implementation-design.md) for owned state, operation walkthroughs and port interactions.
   Introduce a component only for a concrete use case.
6. Walk invalid input, missing access, downstream failure, timeout and cancellation through the same allocation.
   Assign each preserved invariant to a negative scenario and a responsible module.
7. Get the architecture, product tree and sequence diagrams from `coding-diagrams`.

### Evidence-backed decisions

1. Inspect the forcing context, current behaviour, ranked drivers, constraints and decision owner.
   Identify missing evidence and who can verify it before choosing.
2. Use the [RFC](assets/templates/designs/documents/governance/decision-record.md) while alternatives or questions remain open.
   Use the [ADR](assets/templates/designs/documents/governance/decision-record.md) for an adopted rule and its consequences.
   Link a resolved proposal to its decision instead of keeping two copies that can disagree.
3. Compare credible alternatives, including no change, against the same drivers.
   - Record evidence, costs, reasons for rejection, reversibility and revisit conditions.
   - Keep the counterevidence; a preferred option is not yet an adopted decision.
4. Link the affected domain contracts. Get diagrams from `coding-diagrams` only at the detail the host template requires.

## Gate

### Capability-to-code allocation

- The plan binds the actual dependency, allocation and regression commands from the project definitions, each with its expected output.
- Every source file is allocated to one node; outward dependencies of the core = 0.
- Abstraction-first gate: every applicable external contract specification (including OpenAPI), every port and every domain object used as a port argument or return type is defined and consistent; business logic, adapters, controllers, presenters, services, validations and other implementation modules start only after this gate passes.
- UI build starts only after the component-state matrix, directory responsibility map and framework, styling and state choices are approved; duplicate components are rejected.

### Evidence-backed decisions

- The plan binds the confirmation and readiness checks of the decision, each with its expected output.
- Every alternative is compared against the same drivers, with its evidence.
- Review and approval run through `coding-planning` "Review rounds".

## Stop and recovery

### Capability-to-code allocation

- Stop on an unallocated source file, an outward core dependency or an unexplained abstraction.
- Stop when a port, port argument or return type, domain object or external contract is missing or inconsistent; complete the abstraction before implementation.
- Recover by correcting the authoritative allocation; return changed approved scope to planning.
- Preserve unrelated user code.

### Evidence-backed decisions

- Stop when the owner, the evidence or the required decision is absent.
- Keep unresolved questions and return to planning rather than implementing a speculative choice.
- A superseding decision keeps the historical reasoning and names the rule it changes.
- No decision record authorizes a deployment or a scope expansion.

## Outputs

### Capability-to-code allocation

- The completed product tree, architecture tree, code change and component design at the destinations recorded in the plan.
- The bound dependency and regression gates in the plan.

### Evidence-backed decisions

- One RFC or ADR at the destination recorded in the plan, linked to the contracts it affects.
- The bound confirmation checks in the plan.
