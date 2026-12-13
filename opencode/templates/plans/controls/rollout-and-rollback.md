# Rollout and rollback control

Use when a change reaches an environment, audience or traffic stage. Require verified artifacts, authorized stage owner, monitoring access, compatible data state and a known recovery point before promotion.

## Stages
| Stage | Audience/traffic | Health signal | Proceed rule | Rollback trigger |
|---|---|---|---|---|
| <stage> | <scope> | <metric> | <threshold> | <threshold> |

## Rollback procedure
State authority, exact reversible action, data-compatibility limit, customer communication, and post-rollback verification.

## Failure rehearsal
| Stimulus | Expected safe state | Detection command | Recovery command/owner | Restoration proof |
|---|---|---|---|---|
| <bad health, missing telemetry, partial deployment or incompatible data> | <held/reverted stage> | <command/output> | <authorized action> | <command/output> |

Record backup/restore evidence and the last reversible point. Irreversible state requires an approved forward-recovery procedure or demonstrated restoration, not a fictitious rollback. Main session owns stage gates and irreversible actions; isolate rehearsal fixtures and caches under scratch.

## Required diagram
Create a **state** diagram of staged rollout with measured hold/proceed/rollback and forward-recovery transitions. Source/SVG live in `docs/design/`; apply AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
For each stage complete `<health-command>` → exit `0`, exact metrics within the stage's numeric thresholds for its recorded observation window; `<artifact-check>` → exit `0`, exact expected version/digest; `<recovery-drill>` → exit `0`, required state/data restored and post-recovery health within thresholds. Missing telemetry or failure holds the stage. Record green/total and promotion/rollback decision; no stage advances without evidence.
