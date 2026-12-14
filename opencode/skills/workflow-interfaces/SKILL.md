---
name: workflow-interfaces
description: Define or change internal ports and HTTP, event, GraphQL, CLI or file-format boundaries. Use for grammar, schema, serialization, errors, compatibility and consumer/provider changes; combine protocols when several boundaries change.
---

# Boundary contracts and conformance

Make producers and consumers agree on observable bytes and meaning. Data lifecycle, security policy and delivery authorization remain with their selected owners.

1. Inspect actual producers, consumers, existing versions, fixtures and parser/tool definitions. Enumerate every changed boundary independently. An unknown consumer or unsupported tool blocks compatibility claims.
2. Choose native resources: [CLI](assets/templates/designs/documents/api/cli-contract.md), [file format](assets/templates/designs/documents/api/file-format-contract.md), [HTTP source](assets/templates/designs/documents/api/http-api.openapi.yaml), [event source](assets/templates/designs/documents/api/event-api.asyncapi.yaml), [GraphQL contract](assets/templates/designs/documents/api/graphql-contract.md) plus [SDL](assets/templates/designs/documents/api/graphql-schema.graphql), or [internal port](assets/templates/designs/documents/foundation/interface-contract.md). Do not force an HTTP form onto another protocol.
3. Bind input/output semantics, version/absence rules, errors, bounds, authorization order and cancellation. For CLI include literal streams/exits and non-TTY behavior; for files include byte encoding, resource limits, write interruption and compatibility. Preserve native schema syntax; lexical framework checks do not replace protocol tools.
4. Use [API conformance](assets/templates/designs/scenarios/contracts/api-conformance-cases.md), [consumer/provider cases](assets/templates/designs/scenarios/contracts/contract-test-cases.md) and [GraphQL conformance](assets/templates/designs/scenarios/contracts/graphql-conformance-cases.md) for the actual variants. Adopt worked specimens into project fixtures with independent expected results. Test malformed, denied, old-version, duplicate, timeout and interrupted exchanges without unintended effects.
5. Complete [API change](assets/templates/plans/extensions/api-change.md) for cutover and consumer clearance. Link persistence/security obligations instead of defining them again. Use `workflow-diagrams` for boundary context and per-use-case sequences or parsing flowcharts.

Bind the actual installed protocol and conformance tools. Record exact definitions, versions, fixture identities and producer statuses. Missing executable checks block execution. Stop on conflicting authorities or undiscovered breaking consumers; hold the last verified compatible producer/consumer pairing and return changes to planning. A contract neither grants access nor authorizes publishing a schema.
