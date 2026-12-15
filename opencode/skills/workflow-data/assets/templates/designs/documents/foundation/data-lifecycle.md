# Data lifecycle and deletion design

Track a data class from acquisition to verified disposal, including every copy.

## Lifecycle trigger

Select when collection, retention, archival, export, restoration, or deletion changes. Name data classes, business purpose, accountable owner, model/privacy references, jurisdictions verified by the owner, and excluded stores.

## Copy inventory

| Copy/location | Acquisition and writer | Recipients | Retention clock/start | Deletion mechanism | Verification |
|---|---|---|---|---|---|
| {primary/cache/log/backup/export} | {event/owner} | {roles/processors} | {duration/event} | {action} | {evidence} |

## Transition rules

Define creation, validation, active use, correction, export, archive, hold, expiration, and disposal. Specify actor/guard, deadline, audit record, retry ceiling, and recovery for each transition. Explain how holds override deletion, how consent or purpose changes propagate, and how restored backups reapply deletion records.

## Sharing controls

For every sharing path, record originating data class, receiving party, permitted purpose, minimum fields, authorization/consent condition, transfer location, retention obligation, and correction/deletion acknowledgment. Define revocation and unreachable-recipient handling. Include unauthorized sharing and failed revocation fixtures in the lifecycle tests; require zero disclosed excluded fields and proof that revoked access cannot obtain another copy.

## Required diagrams

Create a **state** main diagram showing lifecycle states, clocks, legal-hold guards, failure states, and disposal proof. Add a **flowchart** tracing copies and deletion propagation through stores, processors, logs, and backups.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Disposal and restoration gates

Bind retention-clock, deletion-propagation, and backup-restore tests to inspected project commands. Record absolute working directory, exact command, definition path:line, test clock/fixtures, expected exit/output. Require exit 0, zero expired accessible copies after the stated deadline, holds preserved, and zero resurrected deleted records after restore. If checks do not exist, block execution pending their named implementation. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

No indefinite retention by default, silent deletion failure, untracked export, deletion of held data, or renewed visibility after restore. Cover unreachable processor, partial purge, clock boundary, concurrent correction, invalid request identity, and cancellation. Retain policy evidence, unknowns and verifiers, review decision, and final Diagrams table.
