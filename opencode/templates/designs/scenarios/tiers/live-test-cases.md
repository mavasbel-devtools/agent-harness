# Live test cases

Prove one outbound adapter's behavior against its real external dependency in an explicitly authorized test environment.

## Selection trigger and authorization

Select for dependency configuration, credentials, protocol or adapter changes. Bind the adapter and port by absolute source paths, dependency endpoint and version, test-account owner, access approval, cost cap and deadline. Missing authorization stops the run; do not substitute a fake and call it live.

## Dependency round-trip notebook

Illustrative object-store adapter contract; replace the operations with the project's approved port behavior.

| Step or case | Actual dependency action | Exact observable oracle |
|---|---|---|
| Positive round trip | Write synthetic bytes 00 7f ff under owned key; read them | Same 3 bytes and approved metadata; returned identifier belongs to run |
| Delete | Remove owned key; read again | Port returns not-found as specified |
| Missing access | Read with separately approved restricted identity | Access-denied port error; no fallback identity used |
| Missing object | Read unused owned key | Not-found error distinct from permission denial |
| Malformed dependency data | Store an owned object with metadata violating the bound port contract, then read through the real adapter | Controlled dependency-data error; no fabricated valid object or leaked raw metadata |
| Deadline | Exercise approved bounded-delay fault route | Timeout port error within configured deadline and tolerance |
| Cancellation | Cancel an active read | Cancelled result; no active transfer remains |

## Required data, fixtures and oracles

Use synthetic bytes, a run-specific resource prefix, permitted and restricted identities, independently computed content digest and an external listing/read to verify stored data. Bind error mapping and timeout tolerance from the port contract. Record dependency version and sanitized request identifiers; never copy credentials into reports. If the environment cannot safely produce a required fault, report that case blocked rather than passing it with a fake.

For the malformed case, first prove a valid object with the same supported metadata shape succeeds, then independently verify the malformed fixture exists before reading it. If the real dependency forbids constructing that state, use only a separately authorized dependency fault route that preserves the production adapter path; record the route and its observed response. Without either safe mechanism, the malformed live case is blocked, not replaced by a fake port or claimed covered by a not-found error.

## Isolation and cleanup

Restrict writes and deletes to the approved prefix. Track every created resource in a manifest; cancel transfers, delete owned objects and revoke temporary access in teardown. Query the real dependency to prove zero manifest resources and active transfers. Retain only sanitized evidence under its declared retention policy; cleanup failure makes the run fail.

## Required diagrams

Require `Sequence: object adapter round trip` with test caller, outbound port, production adapter, credential boundary and real dependency; show write/read/delete and permission/deadline error mapping. Require one sequence per additional dependency use case. Follow AGENTS.md section 8.4 timestamped source/SVG names in docs/design, one diagram per file, 15-box maximum, exact tree names, zoom links and once-only embeds. End with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The dependency owner binds exact identity preflight, live runner, resource inventory and cleanup commands with absolute working directories, environment allowlist, selectors, reports and approved cost/deadline values. Commands are **unbound** here. Pass requires verified test endpoint/account, all selected cases pass, no skipped required faults, exact byte/error assertions, spending within cap, zero owned resources/transfers and exit 0. Tag every dependency use case and negative; unit/component results cannot replace these gates.

Bind concrete section 8.4 diagram checks: fresh export/source count 1, target checks exit 0, box check `ok`. Unavailable access, cap or fault route is a named blocker. Documentation itself has no runtime coverage/mutation gate; adopted unit/e2e suites keep theirs.
