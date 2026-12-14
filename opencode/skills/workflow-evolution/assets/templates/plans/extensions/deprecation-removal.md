# Deprecation removal plan

Select when retiring a capability, API, configuration, data field or dependency. Require evidence that all consumers are migrated or an explicitly authorized breaking cutoff.

## Usage elimination

| Deprecated item | Consumers found | Migration complete | Removal gate | Evidence |
|---|---|---|---|---|

## Audience and notice schedule
| Audience/consumer cohort | Contact owner | Notice channel/evidence | Replacement instructions | Notice date | Cutoff date/timezone | Required notice period |
|---|---|---|---|---|---|---|
| <internal/external client group> | <owner> | <published notice> | <absolute guide/URL> | <date> | <date/time> | <policy or agreement> |

## Consumer clearance dossier
| Consumer | Static inventory scope/command | Runtime observation query/window | Observed old use | Migration acknowledgment | Clearance owner/result |
|---|---|---|---|---|---|
| <client/job/reader> | <command and search limits> | <query; start/end> | <exact count> | <evidence> | <clear/hold/authorized cutoff> |

A repository-only zero search cannot clear external consumers. Example to adapt: a monthly export reader needs an observation window covering its scheduled run, not one quiet day.

## Disable, cutoff and removal decisions
| Decision boundary | Entry evidence | Old caller behavior | Writable absolute paths | Authorized action/command | Reversal deadline |
|---|---|---|---|---|---|
| disable | <all affected cohorts notified> | <warning/redirect/defined rejection> | <routing/configuration> | <main-session command> | <time> |
| cutoff | <clearance or explicit breaking-change authorization> | <contract error; no silent loss> | <adapter/schema> | <command> | <last compatible checkpoint> |
| permanent removal | <window expired; retention obligations met> | <documented absence> | <source/data paths> | <irreversible authorization if needed> | <restore/forward-repair boundary> |

Map each decision to its delivery-plan Step contract, scenario and progress count. Link retention/legal restrictions and replacement compatibility evidence.

## Retirement proof
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Consumer clearance | <static search plus runtime usage query> | exit 0; active old consumers = 0 over approved window, or exact approved cutoff evidence |
| Replacement/removal correctness | <replacement suite and build> | exit 0; failures = 0; removed entry points absent |
| Communication readiness | <notice/migration-guide/release validation> | exit 0; missing audience/deadline/replacement instructions = 0 |

Record evidence scope, absolute outputs and green/total before authorizing removal.

## Required diagrams
Use a **flowchart** of consumer identification → migration → observation → disable/removal, with active-consumer hold and restoration branches. Apply AGENTS section 8.4 and the delivery-plan Diagram contract: `docs/design/` sources/SVG, max 15 and zoom links, embeds/table and export/link/box gates. Main plan is **plan**.

## Late-consumer and restoration record
| Late/failing consumer stimulus | Expected rejection or safe fallback | Escalation owner | Compatible restoration command | Post-restoration use-case check |
|---|---|---|---|---|
| <old scheduled client after disable> | <migration guidance; no lost writes> | <owner> | <authorized route/artifact reversal> | <old and replacement scenarios → pass> |

Test a late old consumer, stale configuration, missing replacement access and attempted use after cutoff. Specify explicit rejection/migration guidance and no silent data loss. Keep the last compatible artifact and routing/configuration until the approved rollback window ends; name main-session restoration commands and verify old/replacement use cases. Irreversible data erasure requires the migration/privacy recovery contract, not an unsupported resurrection promise.
