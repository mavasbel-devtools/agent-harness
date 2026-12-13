# Migration and cutover design

Move existing users or data to a new representation while preserving declared invariants.

## Migration necessity

Select when existing data, protocol consumers, configurations, or runtime traffic must transition. Record source/target versions and schemas, measured population, owners, downtime allowance, authorization for irreversible actions, and exclusions. Link model, lifecycle, and compatibility contracts.

## Transformation specification

| Source fact | Target fact | Conversion rule | Invalid/unmappable handling | Reconciliation proof |
|---|---|---|---|---|
| <field/state> | <field/state> | <deterministic rule> | <quarantine/reject> | <count/checksum/invariant> |

Define stable identifiers, ordering, deduplication, replay/idempotency, checkpoints, batching bounds, writer coordination, and handling of writes during backfill. Bind fixture provenance and clock assumptions to evidence.

## Cutover stages

Specify expand, backfill, reconcile, switch readers/writers, observe, and contract stages as applicable. For each stage name entry criteria, owner, bounded duration, stop signal, command authorization, rollback, and retained evidence. Mark the exact point of irreversibility and recovery after it; do not describe a lossy reverse transform as rollback.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **state** main diagram for migration stages, guards, checkpoints, rollback, and irreversibility. Add a **data model** diagram of source/target correspondence and a **sequence** per cutover use case showing concurrent reads/writes and failure. Apply AGENTS.md section 8.4 storage, exports, embeds, inventory, and gates.

## Rehearsal gates

Bind dry-run, reconciliation, compatibility, interrupted-resume, and restore commands to inspected project definitions. Record absolute working directory, exact invocation, definition path:line, safe environment, and expected exit/output. Require exit 0, zero unexplained losses/duplicates, all invariants preserved, mixed-version cases passing, and restore within the approved bound. Missing checks block cutover until implemented. Record section 8.4 diagram gates.

## Negative requirements

Exercise partial batch, malformed source, duplicate replay, concurrent writer, missing access, timeout, and cancellation. No destructive cleanup before reconciliation and explicit authorization. Retain rehearsals, unresolved verifiers, review verdict, and final Diagrams table.
