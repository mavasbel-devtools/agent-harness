# Internal port contract

Make independently implemented callers and providers agree on one boundary.

## Contract selection and parties

Select when an internal port or shared boundary changes. Name caller, provider, owner, exact architecture port, source declaration, supported versions, and excluded transports. Public HTTP/event/GraphQL/CLI/file boundaries also select their native contract.

Identify producer and consumer roles per operation, including reversed roles for callbacks or returned data. Bind input, output, and error schemas to their authoritative declaration paths and versions; state units, required/optional fields, unknown-field policy, and schema evolution rules. Use abstraction type declarations as the schema when the port is in-process; do not add a transport serialization layer without a use case. Conformance fixtures must exercise both producer output and consumer acceptance against the same schema version.

## Signatures and meaning

| Operation | Input abstraction and constraints | Return abstraction | Preconditions | Postconditions |
|---|---|---|---|---|
| <name> | <types/units/ranges> | <type/meaning> | <caller obligation> | <provider guarantee> |

Distinguish absent, empty, zero, and unknown values. Define ownership of mutable data, ordering, concurrency, consistency, idempotency, deadlines, and cancellation. State whether effects can occur before an error.

## Error algebra

Enumerate each error type, observable cause, retry permission, remaining side effects, and caller recovery. Define unknown-error handling and compatibility rules for adding operations, fields, or errors. Name rollout order for mixed versions.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **sequence** main diagram per use case showing caller, port, provider, successful effects, error, cancellation, and timeout. Add a **context** diagram when the boundary spans ownership domains. Follow AGENTS.md section 8.4 for files, exports, embeds, inventory, and gates.

## Conformance gates

Bind provider and consumer conformance commands to inspected project definitions: absolute working directory, exact command, source path:line, expected exit/output. Require exit 0, every operation/error exercised on both sides, zero incompatible changes against the named baseline. Missing checks are planned work and block execution until present. Record the section 8.4 diagram commands/results.

## Negative requirements

Reject malformed values before side effects; do not expose adapter-specific types through the port or retry non-idempotent effects without a defined key. Cover denial, unknown error, expired deadline, cancellation race, duplicate request, and unsupported version. Retain source evidence, open verifier-owned questions, review verdict, and final Diagrams table.
