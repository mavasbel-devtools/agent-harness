# API conformance cases

Verify a public request/response boundary against an approved HTTP contract, including failures and side effects.

## Selection trigger

Select for HTTP operation, authentication, serialization or status/header changes. Record the absolute contract path, operation identifier and revision. The following messages define an illustrative contract only, not universal HTTP behavior.

## Wire examples and conformance matrix

Example operation: create a note using an authenticated request with an idempotency key.

```text
Request: POST /notes
Content-Type: application/json
Idempotency-Key: spruce
Body: {"text":"collect parcel"}

Expected response: 201
Location: /notes/note-spruce
Body: {"id":"note-spruce","text":"collect parcel"}
```

| Variation | Contract result | Persistence oracle |
|---|---|---|
| Valid create | 201, exact required headers and body schema | One owned note |
| Same key and payload replay | 200, same note identity under this example policy | Still one note |
| Empty text | 422, field error names text | Zero notes |
| Missing access | 401, redacted authentication error | Zero notes |
| Unsupported media type | 415, documented error representation | Zero notes |
| Same key with changed payload | 409, key-conflict error | Original note unchanged |

## Method and pagination companion cases

Bind the allowed HTTP method set for each operation. Send an unsupported method to the create route: assert the contract's method-rejection status and allowed-method metadata, zero created notes and zero replay entries. A read method on a listing route must leave all note and replay inventories unchanged.

For a paginated list operation, seed five owned notes with unique ordering keys and bind stable ordering, page size, cursor validity and snapshot/concurrent-insert policy. With page size two, traverse all pages and independently compare the concatenated identities to the five seeded identities: no duplicate, omission or foreign note, and no continuation after the final page. Invalid and foreign-tenant cursors must produce the documented rejection without disclosing records. Add zero-item and exactly-one-page fixtures. If the selected API has no list operation, record pagination as inapplicable with the contract reference rather than inventing one.

## Required data, fixtures and oracles

Bind schema, error catalogue, access policy, size limits and replay policy to authoritative absolute paths and sections. Use synthetic identity, empty per-run store, deterministic note identifier and a raw request/response capture with credentials removed. Compare status, required and forbidden headers, body types, extra-field policy and independent datastore counts. Add exact boundary sizes, malformed encoding, dependency timeout and cancellation cases from the contract rather than inventing statuses.

## Isolation and cleanup

Assign a run-specific identity and idempotency-key prefix. Stop request workers, remove owned notes and replay entries, revoke run credentials and verify zero owned records and active workers. Never record authorization values in evidence.

## Required diagrams

Require `Sequence: create note` with caller, HTTP inbound adapter, application port, note store port and store adapter; show validation, authentication, create, replay and rejection paths at the contract boundary. When pagination applies, add `Sequence: list notes` showing caller, list entry point and store boundary, initial/continuation requests, final-page termination and invalid-cursor rejection before data release. Use one sequence for each additional use case. Follow AGENTS.md section 8.4 naming/source/SVG rules in docs/design, one file per diagram, at most 15 boxes, unchanged tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

Commands are **unbound** until the API owner records the exact conformance runner, contract revision input, operation selector, absolute working directory, report output and cleanup checker. Pass means every matrix row and selected boundary passes, zero undocumented status/schema/header deviations, exact side-effect counts, redaction checks pass and cleanup finds zero residue; verification commands exit 0. Map scenario tags to applicable component/live/e2e tests and preserve required tier gates.

Bind section 8.4 diagram checks with concrete filenames: export newer than source, embedded source count 1, link/embed target checks exit 0, box check `ok`. Missing contract decisions block conformance claims. Template documentation alone has no runtime coverage or mutation gate.
