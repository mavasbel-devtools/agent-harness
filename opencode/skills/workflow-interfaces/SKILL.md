---
name: workflow-interfaces
description: >-
  Define or change internal ports and HTTP, event, GraphQL, CLI or file-format boundaries. Use for grammar, schema,
  serialization, errors, compatibility and consumer or provider changes; combine protocols when several boundaries
  change. Not for stored-data migration (use `workflow-data`), dependency upgrades or capability retirement (use
  `workflow-evolution`) or security policy (use `workflow-security`).
---

# Boundary contracts and conformance

Make producers and consumers agree on the observable bytes and their meaning.

## When to use

- An internal port, HTTP API, event message, GraphQL schema, CLI or file format is added or changed.

## Inputs

- The actual producers, consumers, existing versions, fixtures and parser or tool definitions.
- The selected rows of the `workflow-planning` selection table.
- The internal port template keeps the folder `documents/foundation/` from an earlier layout; its path stays because the template contracts list it.

## Steps

1. Inspect the actual producers, consumers, versions, fixtures and tool definitions. List every changed boundary separately.
   An unknown consumer or an unsupported tool blocks compatibility claims.
2. Choose the native template for each boundary; never force an HTTP form onto another protocol:
   - [CLI contract](assets/templates/designs/documents/api/cli-contract.md) or [file format](assets/templates/designs/documents/api/file-format-contract.md);
   - [HTTP source](assets/templates/designs/documents/api/http-api.openapi.yaml) or [event source](assets/templates/designs/documents/api/event-api.asyncapi.yaml);
   - [GraphQL contract](assets/templates/designs/documents/api/graphql-contract.md) with its [schema](assets/templates/designs/documents/api/graphql-schema.graphql);
   - [internal port](assets/templates/designs/documents/foundation/interface-contract.md).
3. Bind input and output meaning, versions and absent values, errors, limits, authorization order and cancellation.
   - CLI: literal output streams, exit codes and behaviour without a terminal.
   - Files: byte encoding, resource limits, interrupted writes and compatibility.
   - Keep native schema syntax; the framework's text checks do not replace protocol tools.
4. Adopt the [API conformance](assets/templates/designs/scenarios/contracts/api-conformance-cases.md), [consumer and provider](assets/templates/designs/scenarios/contracts/contract-test-cases.md)
   and [GraphQL conformance](assets/templates/designs/scenarios/contracts/graphql-conformance-cases.md) cases for the variants that apply.
   - Turn worked examples into project fixtures with independent expected results.
   - Test malformed, denied, old-version, duplicate, timed-out and interrupted exchanges for unintended effects.
5. Complete the [API change](assets/templates/plans/extensions/api-change.md) for cutover and consumer clearance.
   Link persistence and security obligations instead of defining them again.
6. Get the boundary context, one sequence per use case, and parsing flowcharts from `workflow-diagrams`.

## Gate

- The plan binds the actual installed protocol and conformance tools, each with its expected output.
- It records exact definitions, versions, fixture identities and producer statuses.
- A boundary without an executable conformance check blocks execution.

## Stop and recovery

- Stop on conflicting authorities or a breaking consumer found late.
- Hold the last verified compatible producer and consumer pairing and return the change to planning.
- A contract neither grants access nor authorizes publishing a schema.

## Outputs

- One completed contract per changed boundary, the adopted conformance cases and the API change, at the destinations recorded in the plan.
- The bound conformance gates in the plan.
