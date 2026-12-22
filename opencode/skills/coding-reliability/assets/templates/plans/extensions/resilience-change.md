# Resilience change plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select when changing failure containment, availability, retry, timeout, failover, backup or recovery behavior. Link resilience scenarios and operational authority before fault injection.

## Fault-model delta

| Fault | Current behavior | Target degraded behavior | RTO/RPO | Drill |
|---|---|---|---|---|

## Per-fault containment budgets
| Fault/use case | Injection point/environment | Permitted blast radius | Required degraded result | Retry/timeout/cancellation budget | Stop signal/threshold |
|---|---|---|---|---|---|
| {dependency outage/partial response/repeated delivery} | {port/adapter; approved environment} | {users/data/components affected} | {contract outcome} | {attempts/durations/deadline} | {measured containment limit} |

## Recovery objectives and state reconciliation
Recovery-time objective (RTO) is the maximum restoration duration; recovery-point objective (RPO) is the maximum permitted data-loss interval. Record objectives per fault rather than using one unmeasured global claim.

| Fault | RTO/RPO | Backup/checkpoint/failover candidate | Recovery command | Authority/fencing rule | Reconciliation query and tolerance |
|---|---|---|---|---|---|
| {fault row} | {seconds/seconds or records} | {identity and restore evidence} | {main-session action} | {single writer/split-brain prevention} | {query → exact approved discrepancy} |

## Authorized drill timeline
| Fault | Authority and protected systems | Inject command/time | Detection time | Recovery start/end | Actual blast radius/loss | Fault removal proof |
|---|---|---|---|---|---|---|
| {fault row} | {approval} | {command/time} | {signal/time} | {times} | {measured values} | {command → injected faults 0} |

## Reconciliation and repeated-fault cases
| Scenario | Expected state during fault | Expected state after recovery | State comparison command | Result/report |
|---|---|---|---|---|
| {timeout followed by late response} | {bounded wait and defined failure} | {no duplicate commit} | {query} | {violations 0} |
| {recovery target also fails or cancelled recovery} | {fenced degraded state} | {approved next recovery path} | {query} | {expected result} |

Bind control changes, drills and staged enablement to delivery-plan Step contracts. Missing recovery measurements block promotion even if availability appears normal.

## Fault-model acceptance measurements
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Fault containment | {authorized fault drill and blast-radius check} | exit 0; observed impact within declared boundary; exact degraded behavior |
| Bounded recovery | {failover/restore and reconciliation check} | exit 0; measured RTO/RPO within numeric objectives; invalid/duplicate state = 0 |
| Restoration | {fault removal and environment/health comparison} | exit 0; injected faults/configuration differences = 0; health within thresholds |

Record drill evidence, actual times/data loss and green/total. Missing recovery measurements block the reliability claim.

## Required diagrams

Use **state** for healthy/degraded/recovering/failed states, triggers and recovery limits; **sequence** per changed use case for timeout/retry/cancellation ordering. Plan main stays **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Policy rollback without split-brain
| Failing new policy | Prior compatible policy/state | Fault removal and reversal command | Single-authority proof | Health/reconciliation result | Residual risk owner |
|---|---|---|---|---|---|
| {retry/failover/restore change} | {version/checkpoint} | {main-session command} | {fencing check} | {within objectives; invariants hold} | {owner or none} |

Inject dependency loss, partial response, repeated delivery, saturated retries, cancellation and failed recovery as applicable. Assert bounded retries, containment and integrity rather than merely a successful process exit. Name main-session fault-removal, previous policy/routing restoration and backup recovery commands; verify health and reconciliation afterward. If rollback lowers resilience or risks split-brain/data loss, hold and use the approved forward-recovery procedure.
