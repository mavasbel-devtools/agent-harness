# Security remediation plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select for a confirmed vulnerability, exposure or security-control gap. Link the security authority, affected versions/assets, safe reproducer and required treatment; keep secrets and exploit evidence out of public artifacts.

## Vulnerability treatment

| Threat/CVE | Exposure | Control | Exploit regression | Residual risk |
|---|---|---|---|---|

## Asset and exposure evidence
| Asset/version/environment | Trust boundary/entry point | Vulnerable behavior or advisory | Reachability/preconditions | Evidence and severity basis | Authorized test boundary |
|---|---|---|---|---|---|
| {affected asset} | {adapter/port} | {verified issue} | {attacker access and conditions} | {redacted report/source} | {isolated target; prohibited effects} |

## Treatment and containment assignments
| Exposure | Immediate containment | Permanent control/patch | Writable policy/code paths | Treatment owner | Delivery-plan Step contract |
|---|---|---|---|---|---|
| {asset/exposure row} | {restrict/disable command} | {mechanism and evidence} | {absolute paths} | {owner} | {title} |

Credential access/rotation, secrets, irreversible actions and production changes remain main-session operations. Record references and redacted evidence, never credential values.

## Abuse and legitimate-use pairs
| Control boundary | Attacker stimulus/preconditions | Expected denial/status/state | Authorized positive counterpart | Test command/report | Bypass/dependency-failure variant |
|---|---|---|---|---|---|
| {asset/entry point} | {safe exploit reproduction} | {no unauthorized read/write; exact error} | {legitimate action still works} | {command → exit 0; violations 0} | {fail-closed case where required} |

Example to adapt: blocking an unauthenticated request is insufficient when a lower-privilege authenticated identity can still access the same protected record.

## Residual-risk acceptance
| Remaining exposure | Why not eliminated | Compensating control/evidence | Accountable acceptance authority | Decision/expiry | Reassessment trigger |
|---|---|---|---|---|---|
| {explicit residual or none} | {constraint} | {control} | {named role and approval} | {accept/reject; date} | {condition} |

An accepted residual risk does not waive a failed gate or a required treatment; return any changed acceptance contract to the planner. Missing asset coverage stays open.

## Contained rollback options
| Candidate rollback artifact/policy | Reopens original exploit? evidence | Required containment retained | Main-session command | Credential/data compatibility limit | Post-rollback abuse proof |
|---|---|---|---|---|---|
| {identity} | {yes/no/unknown} | {control} | {command or blocked} | {no compromised credential reuse} | {command/result} |

## Exposure closure checks
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Exploit/control regression | {safe reproducer and abuse suite} | exit 0; exploit denied; unauthorized effects = 0 |
| Exposure and access | {dependency/secret/access checks under approved policy} | exit 0; unresolved prohibited exposures = 0; least-privilege assertions pass |
| Legitimate behavior | {authorized positive/negative use-case suites} | exit 0; failures = 0; required access preserved |

Record redacted output paths, scanner policy/versions and gates green/total. Missing access or untested affected assets block the relevant closure claim.

## Required diagrams

Use **context** to show actors/assets/trust boundaries and **sequence** per affected use case for attack path, control and denied result. These carry threat-model content without inventing a new diagram kind. The main plan diagram is **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Control failure and exposure escalation
| Failed negative case | Safe state/hold action | Detection evidence | Escalation owner | Forward recovery or contained reversal |
|---|---|---|---|---|
| {bypass/expired access/control outage} | {defined denial/containment} | {redacted report} | {owner} | {authorized command and verification} |

Exercise unauthorized/expired access, malformed input, bypass attempts and control dependency failure; require fail-closed behavior where the approved contract demands it. Name main-session rollback to a still-contained artifact/policy and exact verification commands. Do not reinstate compromised credentials or an exposed version as a routine downgrade; retain containment or use approved forward recovery, reporting residual exposure and responsible owner.
