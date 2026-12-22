# Rollout and rollback control

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Use when a change reaches an environment, audience or traffic wave. Require verified artifacts, authorized wave owner, monitoring access, compatible data state and a known recovery point before promotion.

## Rollout waves
| Wave | Audience/traffic | Health signal | Proceed rule | Rollback trigger |
|---|---|---|---|---|
| {wave} | {scope} | {metric} | {threshold} | {threshold} |

## Rollback procedure
State authority, exact reversible action, data-compatibility limit, customer communication, and post-rollback verification.

## Failure rehearsal
| Stimulus | Expected safe state | Detection command | Recovery command/owner | Restoration proof |
|---|---|---|---|---|
| {bad health, missing telemetry, partial deployment or incompatible data} | {held/reverted wave} | {command/output} | {authorized action} | {command/output} |

Record backup/restore evidence and the last reversible point. Irreversible state requires an approved forward-recovery procedure or demonstrated restoration, not a fictitious rollback. Main session owns wave gates and irreversible actions; isolate rehearsal fixtures and caches under scratch.

## Required diagrams

In a plan, each rollout wave is a step or group of steps inside a stage; this control adds no stage of its own and draws no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram of the rollout waves with measured hold, proceed, rollback and forward-recovery transitions.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
For each wave complete `{health-command}` → exit `0`, exact metrics within the wave's numeric thresholds for its recorded observation window; `{artifact-check}` → exit `0`, exact expected version/digest; `{recovery-drill}` → exit `0`, required state/data restored and post-recovery health within thresholds. Missing telemetry or failure holds the wave. Record green/total and promotion/rollback decision; no wave advances without evidence.
