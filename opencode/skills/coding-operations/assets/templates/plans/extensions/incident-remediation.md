# Incident remediation plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select when implementing corrective or preventive actions from an evidenced incident. Link the incident/postmortem timeline, affected scope, causal evidence and any emergency authorization; this plan does not invent root cause.

## Incident-action closure

| Incident finding | Corrective change | Preventive control | Regression drill | Owner |
|---|---|---|---|---|

## Causal evidence and uncertainty
| Timeline event/timezone | Observed symptom | Log/trace/deployment evidence | Confirmed cause or hypothesis | Counterevidence/missing proof | Verifier |
|---|---|---|---|---|---|
| {event} | {impact} | {absolute redacted evidence/URL} | {explicit classification} | {alternative explanation} | {owner} |

## Immediate containment record
| Active harm/blast radius | Containment command | Production/data restriction | Authority/time | Measured effect | Reversal/expiry condition |
|---|---|---|---|---|---|
| {affected requests/assets} | {main-session action} | {protected evidence/data} | {authorization} | {before/after metric} | {condition and command} |

Containment reduces current harm; it does not prove the causal defect is fixed. Example to adapt: stopping a failing worker contains duplicate writes but still requires a replay/idempotency correction.

## Permanent correction and prevention
| Confirmed contributing cause | Correction path/command | Why correction breaks causal chain | Safe regression drill | Preventive detection/control | Owner/due boundary |
|---|---|---|---|---|---|
| {causal row} | {absolute source/config paths} | {evidence-backed mechanism} | {scenario} | {alert/invariant} | {owner/time} |

Bind containment, correction and rollout separately to delivery-plan Step contracts. Keep unconfirmed causes open rather than closing actions by assertion.

## Detection and recovery measurements
| Drill/environment | Fault start | First correct signal/recipient | Containment complete | Recovery complete | Detection/recovery limits | Actual result/evidence |
|---|---|---|---|---|---|---|
| {authorized reproduction} | {time} | {time/evidence} | {time} | {time} | {numeric durations} | {computed durations; pass/fail} |

## Reproducer comparison
| Input/fault | Baseline symptom | Corrected safe result | Reproduction command | Data-integrity query | Report |
|---|---|---|---|---|---|
| {trigger and failed-containment variant} | {recorded failure} | {explicit invariant} | {command} | {query → zero violations} | {absolute path} |

## Incident-action closure checks
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Causal regression | {safe reproducer against baseline and correction} | baseline shows recorded failure; corrected run exit 0 and expected safe result |
| Detection and response | {incident drill/alert delivery check} | exit 0; detection/recovery within approved limits; expected recipient receives signal |
| Action closure | {finding-to-change/test/owner audit} | exit 0; unmapped or falsely closed actions = 0 |

Record drill environment, outputs and green/total; production fault injection needs explicit authorization.

## Required diagrams

Use **flowchart** for evidenced cause → failure → containment → correction → verification, distinguishing unknown hypotheses; **sequence** per affected use case when ordering caused the incident.

The plan's main diagram stays the **plan** diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Mitigation-preserving rollback decision
| Failed correction/drill | Last verified mitigation | Main-session reversal command | Residual exposure | Health and causal-containment proof |
|---|---|---|---|---|
| {failure} | {not necessarily original baseline} | {command} | {owner and follow-up} | {checks/results} |

Re-run the triggering fault and a failed-containment/partial-recovery case in an approved environment. Specify safe degraded state and data-integrity assertions. Name main-session rollback commands to the last verified mitigation/artifact, not necessarily the incident-causing baseline; verify service health and the original failure remains contained. Preserve forensic evidence and report residual exposure if the permanent fix is withdrawn.
