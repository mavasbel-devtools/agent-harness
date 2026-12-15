# E2E negative cases

Prove safe failure and recovery for a use case through the real entry point, composition root and dependencies.

## Selection trigger

Select beside each e2e use-case record when invalid input, denied access or operational failure can reach the user. Bind that record and the approved failure policy by absolute paths. Each omitted failure mode needs a documented reason, not an empty row.

## Failure campaign: illustrative document upload

| Fault at boundary | Injection and evidence | User-visible oracle | State and recovery oracle |
|---|---|---|---|
| Positive control | Upload valid synthetic 10-byte document | Ready document opens with exact bytes | One metadata row and one object |
| Invalid input | Submit empty required title | Field error; form remains editable | Zero rows/objects; valid correction succeeds |
| Missing access | Revoke test upload permission | Denied, no sensitive details | Zero new rows/objects; no alternate identity fallback |
| Size boundary | Send limit + 1 bytes after binding the limit | Explicit too-large result | Zero completed document or orphan object |
| Malformed dependency result | Approved test dependency fault route returns invalid metadata | Controlled failure, no internal stack | Zero completed records; reconciliation handles any staging object |
| Dependency failure/timeout | Isolate owned storage route or delay beyond deadline | Bounded failure with safe retry affordance | Retry after recovery creates exactly one complete document |
| Cancellation | Cancel during owned transfer | Cancelled state, no later success | No active transfer or published partial document |

## Required data, fixtures and oracles

Supply synthetic bytes and digest, approved size/deadline values, run-owned identity and tenant, independent datastore/object inventory and fault-controller receipts proving when each fault took effect. Bind absolute entry-point, composition-root, failure-policy and fault-route paths. Use real dependencies with authorized fault controls; a port fake is not e2e evidence. Record expected staging-object policy and cleanup deadline explicitly.

## Isolation and cleanup

Limit fault routes and access changes to the run's resources. Register restoration before injection; a failed restoration stops further cases. Restore routes/access, cancel transfers, delete owned metadata and objects and verify healthy positive control again. Cleanup proves zero active faults, transfers and owned records; preexisting data remains unchanged.

## Required diagrams

Require `Sequence: upload document` showing entry point, composition root, metadata store and object adapter with each failure boundary and absence of publication. Require `State: upload recovery` with idle, transferring, ready, failed, cancelled and retry states; label cleanup and no-late-success guard.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Project-command bindings and binary gates

The e2e/fault owner binds exact baseline, injection, fault-observation, negative-runner, restoration and inventory commands with absolute working directories, case tags and evidence paths. These are **unbound**. Pass requires control succeeds before/after, every selected rejection is asserted by a runner exiting 0, expected side effects exactly match, no late completion, restored-fault count 0, residue count 0 and granularity missing count 0. Run every selected negative case inside the host E2E suite's own measurement: the host suite must still report exact 100% E2E-only line coverage and exact 100% E2E-only branch coverage over its assigned scope (unloaded files count as 0%, no rounding, no tier merging) and an exact 100% E2E-only mutation score; these negative cases supply failure evidence and never replace those gates.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Unknown limits or unsafe fault controls block the affected case. Runtime gates are inapplicable only to authoring this documentation template.
