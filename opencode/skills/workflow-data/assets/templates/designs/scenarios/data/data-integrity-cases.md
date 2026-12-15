# Data integrity cases

Prove that committed state preserves named invariants under retries, concurrent writes and interrupted transactions.

## Selection trigger

Select for changes to persistence, uniqueness, relationships, atomicity or reconciliation. The transfer ledger below is a synthetic example contract, not a claim about a database engine.

## Invariant ledger and schedules

Initial balances: source 100, destination 20. Transfer amount: 30. Total balance must remain 120 and one transfer key may commit at most once.

| Schedule | Operations in order | Required final oracle |
|---|---|---|
| Successful commit | Debit 30; credit 30; commit transfer key cedar | Balances 70 and 50; one committed transfer; total 120 |
| Duplicate replay | Commit cedar; replay cedar with same payload | Same balances; same transfer identity; no second ledger pair |
| Mid-write failure | Debit staged; credit operation fails; abort | Balances 100 and 20; no committed transfer or orphan debit |
| Conflicting replay | Commit cedar; reuse cedar for amount 31 | Conflict result; original payload and balances unchanged |
| Concurrent exhaustion | Two independent keys each request 80 from source 100 | Exactly one commits; source 20, destination 100; no negative balance |

## Constraint and corruption recovery cases

Bind each invariant to its actual enforcing constraint or transaction rule. Attempt an orphan ledger entry, duplicate transfer key and negative committed balance through an authorized test writer; require the specified rejection, zero partial writes and unchanged reconciliation totals. Do not claim a datastore constraint when enforcement exists only in the application.

In a separate disposable copy, deliberately corrupt one ledger amount using an approved fault fixture. The independent reconciliation query must detect a nonzero account/ledger difference and block further transfers; an ordinary read returning successfully must not conceal corruption. Restore the copy from its known-good snapshot, rerun all invariant queries and verify exact snapshot digest, balance total 120, duplicate/orphan counts 0 and one successful new transfer. Record the restore command and snapshot identity; never automatically rewrite suspect ledger history as a test cleanup shortcut.

## Required data, fixtures and oracles

Bind absolute schema/invariant source paths, transaction boundary and isolation expectations. Use two synthetic accounts, deterministic transfer keys, transaction barriers for the concurrent schedule and an injectable failure at the credit boundary. Capture committed-state reads from an independent connection after transactions settle. Reconcile account totals against ledger sums and query duplicate keys and orphan entries; response status alone is not an oracle.

## Isolation and cleanup

Use a run-owned datastore namespace with no shared customer records. Release barriers and close connections on assertion failure. Remove ledger entries before their owned accounts using the approved cleanup order; verify zero namespace rows and zero open transactions. Preserve failure evidence separately from deleted test state.

## Required diagrams

Require `Data model: transfer integrity` showing Account, Transfer and LedgerEntry, keys, ownership and debit/credit relationships with cardinalities and uniqueness. Require `Sequence: concurrent transfer` showing both callers, transaction boundary and the serialization/conflict point that prevents overdraft; show commit and rejected contender.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Project-command bindings and binary gates

Datastore and test commands are **unbound**. The data owner records exact setup, schedule-runner, invariant-query, corruption-injection, restore and cleanup commands with absolute working directories, selectors and report paths. Pass means every schedule matches its final oracle, each constraint violation is rejected, deliberate corruption is detected before restore, restored digest matches, final reconciliation difference is 0, duplicate/orphan/negative-balance counts are 0, open transactions are 0, cleanup rows are 0, and each verification command exits 0. Bind scenario tags to applicable unit, component, live and e2e tests; a fake store cannot prove live transaction behavior.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Missing engine-specific isolation evidence or command bindings blocks completion. Runtime coverage/mutation is exempt only for this documentation template, not adopted persistence code.
