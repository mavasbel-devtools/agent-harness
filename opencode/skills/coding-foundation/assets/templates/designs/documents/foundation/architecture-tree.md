# Architecture and dependency tree

Assign each product behavior to a module and prove dependency direction before implementation.

## Selection and system boundary

Select for code work that adds or changes responsibilities, dependencies, or composition. Identify runtime entry points, external systems, existing module evidence, and excluded subsystems. Link the product tree without repeating its behavior definitions.

## Node allocation

| Exact node name | Parent | Kind | Responsibility | Absolute source path | Use case | Unit/E2E source scope |
|---|---|---|---|---|---|---|
| {name used unchanged in code} | {parent} | {core/port/adapter/composition root} | {single purpose} | {path} | {scenario} | {included files} |

The domain core depends on no external system. Inbound adapters use inbound ports; outbound adapters implement outbound ports. Each adapter is one module at the port level. Port arguments and returns use abstraction types. Name the one composition root and its wiring responsibilities.

## Directory responsibility map

Record each directory that owns source, locale, style, state or test files, the behavior it owns and the architecture nodes that may depend on it. Record forbidden reverse dependencies explicitly before implementation.

| Directory | Responsibility | Owning architecture node | Allowed dependents | Forbidden reverse dependency |
|---|---|---|---|---|
| {absolute directory path} | {single responsibility} | {exact node name} | {nodes} | {edges that must not appear} |

The map is the path authority for the product tree, implementation design and delivery plan; a file outside its owning directory fails allocation review.

## Allowed dependency edges

Record source node, target node, compile/runtime direction, reason, and forbidden reverse edge. Justify each abstraction by a port or two production implementations. Record processes, queues, caches, and stores only for an actual use case or measured constraint, including their failure modes.
## React Model-View-ViewModel architecture

When React is the approved frontend framework, always use Model-View-ViewModel (MVVM). Dependencies point View -> ViewModel -> Model. View renders and forwards user events and has no direct domain or API dependency; ViewModel owns presentation state, commands, validation and one-way data flow and has no DOM dependency; Model owns domain data and API contracts.


## Required diagrams

Create an **architecture** main diagram showing core, ports, adapters, external systems, composition root, and directed dependencies. Add a **context** diagram if external boundaries change.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Dependency and allocation gates

Bind the repository dependency checker and source-inventory/scenario checker before approval: absolute working directory, exact command, definition path:line, expected exit and report. Missing tools require a named planned check and block execution until it exists. Required results: exit 0, zero forbidden edges, zero unassigned modules/use cases, and unloaded files included as zero in coverage scope. Record diagram commands and results from `AGENTS.md` section 8.4 Diagrams.

## Negative requirements

Reject core imports from adapters, adapter hierarchies beyond a port, test-only abstractions, speculative extension points, and modules without product justification. Test denied entry, malformed dependency response, cancellation, timeout, and failed wiring through the assigned ports.

## Decision evidence

Retain inspected paths, measured constraints, alternatives rejected for complexity, unknowns with owners, and review decision. Finish with the AGENTS.md section 8.4 Diagrams table.
