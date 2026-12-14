---
name: workflow-foundation
description: Design code capabilities, implementation responsibilities and dependency boundaries. Use for new or changed code, product trees, ports, adapters, composition roots and component behavior, not only architecture rewrites.
---

# Capability-to-code allocation

Create a traceable product and architecture allocation before implementation. Interface wire semantics belong to `workflow-interfaces`; testing methods belong to `workflow-quality`.

1. Inspect entry points, existing capabilities, composition and dependency edges. Identify the changed user outcome and preserved observable behavior. If source or ownership is unavailable, report the unverified allocation rather than inventing a node.
2. Complete [product tree](assets/templates/designs/documents/foundation/product-tree.md): actors, goals, success, failure and recovery. Keep capability names stable across artifacts.
3. Complete [architecture tree](assets/templates/designs/documents/foundation/architecture-tree.md): exact node names, source paths, inbound/outbound ports, adapter responsibilities, composition root and tier source inventories. Draw only dependencies supported by inspected code or approved implementation scope.
4. Use [code change](assets/templates/designs/documents/foundation/code-change.md) for before/after observable behavior and [component design](assets/templates/designs/documents/foundation/component-design.md) for owned state, operation walkthroughs and port interactions. Introduce a component only for a concrete use case.
5. Walk invalid input, missing access, downstream failure, timeout and cancellation through the same allocation. Assign each preserved invariant to a negative scenario and responsible module.

Bind actual dependency/allocation and regression commands from project definitions. `workflow-diagrams` supplies canonical architecture/product/sequence models; no generic picture replaces their responsibilities. Stop on an unallocated source file, outward core dependency or unexplained abstraction. Recover by correcting the authoritative allocation and returning changed approved scope to planning; preserve unrelated user code.
