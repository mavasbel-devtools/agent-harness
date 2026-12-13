# GraphQL consumer and resolver contract

Define consumer operations and resolver semantics alongside the selected SDL source.

## Graph selection and authority

Select for a schema, query, mutation, subscription, resolver, or graph ownership change. Bind the selected GraphQL SDL template to its absolute project destination, verified server/tool versions, consumers, graph/subgraph owners, and baseline schema. Exclude unrelated operations explicitly.

## Operation documents

| Named operation | Consumer goal | Document/variables fixture | Authorization | Result/error fixture |
|---|---|---|---|---|
| <operation> | <goal> | <absolute paths> | <object/field policy> | <paths> |

Define nullability, scalar semantics, default versus omitted arguments, pagination/order, mutation idempotency, subscription lifetime, and authorization order. Specify error-as-data versus GraphQL errors and null propagation on downstream failure.

## Resolver cost and evolution

Record batching/cache scope, representative query count, depth/complexity bounds, payload limits, timeout/cancellation propagation, and per-consumer budget. List field deprecations, replacement operations, removal evidence, and mixed-version rollout constraints.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram for consumers, graph/subgraphs, ownership, and downstream trust boundaries. Create a **sequence** per changed use case showing resolver calls, authorization, batching, downstream failure, and error propagation. Apply AGENTS.md section 8.4 storage/export, embeds, inventory, and gates.

## Schema and execution gates

Bind installed SDL validation, operation conformance, schema compatibility, and query-trace commands to inspected project definitions. Record absolute working directory, exact command, source path:line, fixtures, and expected exit/output. Require exit 0, zero unintended breaking changes, exact result/error fixtures, rejected over-budget queries, and no N+1 calls in the declared trace. Missing tooling blocks execution until implemented. Record section 8.4 diagram commands/results.

## Negative requirements

Cover invalid documents/variables, denied fields, nullable and non-null downstream failure, excessive complexity, cancelled subscriptions, and duplicate mutation delivery. No cross-user cache leakage or unauthorized field resolution before checks. Retain schema/version evidence, review verdict, open verifiers, and final Diagrams table.
