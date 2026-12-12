# GraphQL contract

## Template contract

- **Select when:** the system exposes or changes a GraphQL schema.
- **Write to:** `docs/design/<timestamp>-graphql-contract.md`.
- **Owner:** API owner.
- **Inputs:** schema, clients, authorization policy, privacy classification, and rollout plan.
- **Completion:** every operation and externally visible field has an authorization and evolution rule.

## Graph boundary

| Type or operation | Purpose | Caller | Authorization | Data class | Resolver dependency |
|---|---|---|---|---|---|
| <name> | <purpose> | <consumer> | <policy> | <classification> | <port> |

## Validation and errors

- Variable coercion, document validation, depth and complexity limits: <rules>.
- Partial result policy and stable error extensions: <rules>.
- N+1 prevention, batching, caching, persisted-query policy: <rules or exemptions>.

## Evolution

| Change | Compatibility | Client impact | Migration | Removal gate |
|---|---|---|---|---|
| <change> | <compatible/breaking> | <evidence> | <steps> | <proof> |

## Conformance scenarios

| Scenario | Query or mutation | Expected data | Expected errors | Tier |
|---|---|---|---|---|
| <name> | <document> | <shape> | <shape> | <tier> |

## Exclusive authority: graphql-contract

This template owns graph-specific field authorization, resolver behavior, query complexity, partial errors, and schema evolution.
