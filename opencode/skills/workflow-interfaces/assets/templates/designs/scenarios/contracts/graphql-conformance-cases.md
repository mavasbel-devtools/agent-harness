# GraphQL conformance cases

Verify selected operations against the project's schema, authorization and error contract, not just transport success.

## Selection trigger

Select when a GraphQL schema, resolver, nullability, authorization or execution budget changes. Bind the exact schema revision and server policy before using these illustrative operation expectations.

## Operation specimen

```graphql
query ShelfCard($id: ID!) {
  shelf(id: $id) {
    id
    title
    curator { displayName }
  }
}
```

Example variables: `{"id":"shelf-fern"}`. Example contract: shelf title is required, curator is nullable, and a denied curator field leaves the shelf visible while returning a redacted error at the curator path. Confirm this policy against the adopting schema; it is not inferred from the query text.

| Execution fixture | Expected data and errors | Additional oracle |
|---|---|---|
| Authorized shelf and curator | Exact shelf id/title and displayName; no errors | Only requested fields returned |
| Curator access denied | Shelf retained; curator null; error path shelf.curator | No curator identity or internal stack in error |
| Unknown selected field | Contract-defined validation error; no execution | Resolver call count 0 |
| Missing required variable | Contract-defined variable error | Resolver call count 0 |
| Required title resolver fails | Exact null propagation required by bound schema | No partial required-title value fabricated |
| Execution budget exceeded | Project-defined budget rejection | No unbounded work or writes |

## Complexity boundary cases

Bind the schema owner's cost/complexity model, maximum budget and enforcement stage. Supply separately reviewed operations scoring one below, exactly at and one above the budget, including repeated aliases and nested selections where the model counts them. Below/at-budget operations must return the correct selected data; the over-budget operation must produce the bound budget error with zero protected writes and the contract-defined resolver-call count. Capture the computed complexity and independent expected score so a guard that counts only top-level selections is detected. If cost cannot be predicted independently, mark that oracle blocked rather than treating a timeout as successful complexity enforcement.

## Required data, fixtures and oracles

Record absolute schema, operation, access-policy and error-policy paths with digests; supply synthetic shelf/curator records, denied identity, resolver-call telemetry and configured execution budget. Bind exact data/error envelopes, null propagation and transport status from those sources. Test mutations separately with before/after write counts, including rejected operations causing zero writes. Do not accept a response solely because its transport status is successful.

## Isolation and cleanup

Use run-owned records and identity; reset resolver counters and caches per case. Cancel pending executions in teardown, remove owned records and revoke credentials. Cleanup proves zero active executions and zero owned data or cache entries without deleting unrelated fixtures.

## Required diagrams

Require `Sequence: shelf card query` showing caller, validation, execution entry point, shelf resolver port and curator resolver port; mark validation short-circuit, access denial, nullable error path and required-field failure propagation. Each additional operation use case gets its own sequence. Apply AGENTS.md section 8.4 naming, source/SVG pairs in docs/design, one file per diagram, at most 15 boxes, unchanged node names, zoom links and once-only embeds. End with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The API owner binds exact schema/operation verification and execution commands, absolute working directory, operation selectors, envelope assertions, report path and cleanup checker. These are **unbound**, not executable placeholders. Pass requires all operation rows match bound envelopes and call/write counts, zero schema drift, zero leaked sensitive fields, budget rejection observed and cleanup counts zero; verification commands exit 0. Map each case to applicable test tiers and retain their gates.

Bind section 8.4 diagram checks: fresh SVG/source count 1, all link/embed targets exist with exit 0, box check `ok`. Unknown schema or nullability policy blocks execution. Template documentation has no runtime coverage/mutation requirement; adopted code retains it.
