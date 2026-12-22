# Data migration plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select for schema, storage, key, encoding or ownership transitions of existing data. Link the migration design, data model, lifecycle and integrity scenarios.

## Transition ledger

| Dataset | Source schema | Target schema | Backfill | Reconciliation query | Rollback boundary |
|---|---|---|---|---|---|

## Dataset and restoration authorization
| Dataset/environment | Owner and approved access | Size and key order | Backup/checkpoint identity | Restore command and measured result | Downtime ceiling |
|---|---|---|---|---|---|
| {absolute source/target identifiers} | {authorization evidence} | {rows/bytes; stable key} | {snapshot and time} | {command → result; duration} | {seconds} |

## Backfill checkpoints
| Batch/key range | Read snapshot/watermark | Transform script (absolute) | Commit/checkpoint order | Idempotency key | Resume command | Stop condition |
|---|---|---|---|---|---|---|
| {range} | {consistent source point} | {path/version} | {data commit before checkpoint} | {stable record identity} | {command} | {error/lag threshold} |

### Concurrent-write handling
| Write during transition | Capture mechanism | Ordering/conflict rule | Replay/deduplication rule | Lag ceiling | Cutover fence |
|---|---|---|---|---|---|
| {insert/update/delete} | {dual write/change log/freeze} | {version winner} | {replay key and tombstone rule} | {seconds/events} | {verified quiescence condition} |

## Reconciliation acceptance
| Invariant | Source query | Target query | Comparison command | Permitted discrepancy and reason | Evidence before/after cutover |
|---|---|---|---|---|---|
| {key/count/checksum/referential invariant} | {query} | {query} | {command} | {exact numeric tolerance; 0 unless justified} | {absolute reports} |

Example to adapt: a replayed batch must leave the same primary-key set and checksum, not merely the same row count. Bind each batch/cutover action to a delivery-plan Step contract and progress number.

## Cutover and irreversible decision
| Migration phase | Read/write authority | Required reconciliation result | Reversal command | Last compatible checkpoint | Decision owner/evidence |
|---|---|---|---|---|---|
| expand/backfill | {old/new authority} | {acceptance row} | {command} | {checkpoint} | {owner} |
| switch reads/writes | {fenced authority} | {lag and integrity pass} | {routing reversal} | {checkpoint} | {main-session authorization} |
| contract/delete | {final authority} | {retention and restore proof} | {restore or approved forward repair} | {last reversible point} | {explicit irreversible decision} |

## Migration acceptance commands
| Check | Project command/query to complete | Expected binary result |
|---|---|---|
| Pre/post reconciliation | {count/key/checksum queries} | exit 0; missing/duplicate/mismatched rows = 0 or exact approved tolerance |
| Integrity and compatibility | {constraint and old/new read/write suites} | exit 0; violations/failed cases = 0 |
| Restore/cutover rehearsal | {isolated restore and switch verification} | exit 0; restored checkpoint matches; measured recovery within approved limits |

Record exact counts, tolerances, report paths and green/total; missing backup evidence blocks destructive phases.

## Required diagrams

Use **state** for expanded/backfilling/reconciled/cutover/contracted states and recovery boundaries; **data model** for old/new entities, keys and mapped constraints.

The plan's main diagram stays the **plan** diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Interrupted and inconsistent transition records
| Injected fault | Batch/checkpoint at fault | Expected safe state | Recovery command/owner | Post-recovery reconciliation |
|---|---|---|---|---|
| {crash after write before checkpoint} | {batch} | {replay without duplicates} | {resume command} | {key/checksum comparison → 0 differences} |
| {write races cutover or malformed record} | {watermark} | {hold/quarantine without lost writes} | {fence/repair command} | {lag and integrity acceptance} |

Inject interrupted backfill, duplicate replay, malformed record, unavailable source and writes during cutover. State whether each resumes, quarantines or holds without data loss. Name rollback authority, checkpoint, inverse routing/query commands, restore target and post-restore reconciliation. After a destructive boundary, use demonstrated restoration or an approved forward repair; never promise reversal of deleted data without a verified backup.
