# Release deployment plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select when publishing or promoting an artifact to an environment/audience. Link release notes, operator runbook and rollout-and-rollback control; wave gates and irreversible deployment actions stay with the main session.

## Release manifest

| Artifact | Version/digest | Environment | Health gate | Rollback artifact |
|---|---|---|---|---|

## Artifact provenance and compatibility
| Artifact/digest | Source revision/build evidence | Verification command/result | Runtime/schema compatibility | Previous immutable artifact | Release-note authority |
|---|---|---|---|---|---|
| {manifest artifact} | {build once; promote same bytes} | {command → exact identity} | {contract versions} | {identity} | {absolute path/URL} |

## Environment identity lock
| Environment/account/region | Deployed baseline identity | Configuration source/version | Secret references only | Intended audience | Change window/authority |
|---|---|---|---|---|---|
| {verified target identifiers} | {version/digest} | {absolute config path/version} | {reference; never value} | {cohort/traffic} | {time and authorization} |

## Deployment and wave decisions
| Wave | Artifact/environment binding | Deployment command/ID | Health rule authority | Observed report/window | Decision/owner/time | Next action |
|---|---|---|---|---|---|---|
| verify/staging | {locked identities} | {command/ID} | {rollout-control section} | {evidence} | {hold/promote/rollback; main session} | {command} |
| production | {same verified artifact} | {command/ID} | {rollout-control section} | {evidence} | {decision} | {post-release check} |

The rollout control owns numeric health thresholds and observation windows; this form records their actual decisions without duplicating those values. Bind deploy/promotion actions to delivery-plan Step contracts.

## Post-release identity and smoke record
| Target instance/cohort | Expected manifest version | Observed version command/output | Positive/negative smoke case | Configuration/install equality | Result/evidence |
|---|---|---|---|---|---|
| {target} | {digest/version} | {command → exact match} | {case → defined outcome} | {command → differences 0} | {pass/fail; report} |

Example to adapt: a healthy old instance does not prove the new artifact deployed; verify both version identity and user behavior.

## Release authorization evidence
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Artifact/environment identity | {digest/provenance and target check} | exit 0; exact manifest matches; unintended target writes = 0 |
| Wave promotion | {rollout-control health commands} | exit 0; all recorded thresholds/windows pass; missing signals = 0 |
| Recovery and final version | {rehearsal and deployed-version/smoke checks} | exit 0; recovery within limits; exact intended version and smoke outcomes |

Save deployment IDs, output paths and green/total. A green build alone does not prove a healthy deployment.

## Required diagrams

Use **state** for staged/held/promoted/rolled-back release states and measured transitions; **context** when target environments or artifact registries change. The main delivery diagram is **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Failed deployment and rollback bindings
| Failure/stage | Hold condition | Previous compatible artifact/configuration | Main-session reversal command | Data recovery prerequisite | Recovered identity/health proof |
|---|---|---|---|---|---|
| {wrong target/partial rollout/no telemetry} | {stop promotion} | {immutable identities} | {command} | {migration restore or none} | {checks/reports} |

Rehearse invalid artifact, wrong environment, partial deployment, missing telemetry and bad health. Hold before promotion; name main-session rollback authority, exact previous artifact/configuration/routing commands and post-recovery smoke/health gates. Record data/schema compatibility and the last reversible point; require migration restore or approved forward recovery for irreversible state. Never blindly downgrade incompatible persisted data.
