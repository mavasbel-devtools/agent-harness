# GraphQL contract

## Consumer operations

| Operation | Consumer goal | Query or mutation | Variables | Authorization |
|---|---|---|---|---|
| <name> | <goal> | <document> | <schema> | <policy> |

## Schema evolution

| Type.field | Nullability | Default | Deprecation path | Breaking-change rule |
|---|---|---|---|---|
| <field> | <type> | <default> | <replacement> | <rule> |

## Resolver behavior

Specify batching, authorization order, error-as-data versus GraphQL errors, timeout, and downstream failure semantics.

## Required diagrams

Create a sequence diagram for the highest-risk query or mutation and a context diagram for graph/subgraph boundaries.

## Gates

Validate SDL, execute operation conformance cases, enforce query depth/complexity limits, and verify no N+1 query in the representative trace.

## Negative requirements

Include invalid document, invalid variables, denied field access, nullable downstream failure, and complexity-limit cases.
