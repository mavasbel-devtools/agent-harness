---
name: workflow-foundation
description: >-
  Design code capabilities, implementation responsibilities and dependency boundaries. Use for new or changed code,
  product trees, ports, adapters, composition roots and component behaviour, not only architecture rewrites. Not for
  recording a choice between alternatives (use `workflow-decisions`), wire semantics (use `workflow-interfaces`) or test
  methods (use `workflow-quality`).
---

# Capability-to-code allocation

Create a traceable product and architecture allocation before implementation.

## When to use

- Any code change, and any new or changed user capability.

## Inputs

- The entry points, existing capabilities, composition root and dependency edges.
- The changed user outcome and the observable behaviour to preserve.
- `AGENTS.md` section 6 Code, which states the architecture rule.

## Steps

1. Inspect entry points, existing capabilities, composition and dependency edges.
   Identify the changed user outcome and the observable behaviour to preserve.
   If source or ownership is unavailable, report the allocation as unverified rather than inventing a node.
2. Complete the [product tree](assets/templates/designs/documents/foundation/product-tree.md): actors, goals, success, failure and recovery.
   Keep capability names stable across artifacts.
3. Complete the [architecture tree](assets/templates/designs/documents/foundation/architecture-tree.md).
   - Record exact node names, source paths, inbound and outbound ports, adapter responsibilities, the composition root and each tier's source inventory.
   - Draw only dependencies supported by inspected code or approved implementation scope.
4. Use the [code change](assets/templates/designs/documents/foundation/code-change.md) for before and after observable behaviour.
   Use the [component design](assets/templates/designs/documents/foundation/component-design.md) for owned state, operation walkthroughs and port interactions.
   Introduce a component only for a concrete use case.
5. Walk invalid input, missing access, downstream failure, timeout and cancellation through the same allocation.
   Assign each preserved invariant to a negative scenario and a responsible module.
6. Get the architecture, product tree and sequence diagrams from `workflow-diagrams`.

## Gate

- The plan binds the actual dependency, allocation and regression commands from the project definitions, each with its expected output.
- Every source file is allocated to one node; outward dependencies of the core = 0.

## Stop and recovery

- Stop on an unallocated source file, an outward core dependency or an unexplained abstraction.
- Recover by correcting the authoritative allocation; return changed approved scope to planning.
- Preserve unrelated user code.

## Outputs

- The completed product tree, architecture tree, code change and component design at the destinations recorded in the plan.
- The bound dependency and regression gates in the plan.
