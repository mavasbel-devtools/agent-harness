# Upgrade or retirement

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

## Dependency upgrade plan

Select when a runtime, build, test or tool dependency version changes. Capture current release notes/API evidence through the required documentation workflow before selecting migration commands.

### Version compatibility

| Dependency | From | To | Breaking API | Security advisories | Test evidence |
|---|---|---|---|---|---|

### Resolution inputs
| Manifest/lockfile (absolute) | Current resolved version/digest | Proposed version | Registry/source provenance | Transitive change | Release/advisory evidence |
|---|---|---|---|---|---|
| {paths} | {measured inventory} | {exact version} | {source} | {added/removed/version delta} | {dated source} |

### Runtime and platform compatibility matrix
| Runtime/version | OS/architecture | Install mode | Consumer/build target | Baseline command/result | Candidate command/result | Supported decision |
|---|---|---|---|---|---|---|
| {exact runtime} | {platform/arch} | {locked/offline/native build} | {adapter/tool} | {command → exit/output} | {command → exit/output} | {supported/blocked with evidence} |

Record every supported combination separately; an unrun platform is unknown, not passing. Include native modules or generated clients only where present in the measured inventory.

### Breaking-change dispositions
| Removed/changed API or default | Affected consumer path | Current call/configuration | Required replacement | Migration step | Regression scenario | Disposition evidence |
|---|---|---|---|---|---|---|
| {release-note item} | {absolute path} | {before} | {after or remove usage} | {Step contract title} | {test path/case} | {migrated/not used with search proof/blocked} |

#### Advisory treatment
| Advisory and affected range | Reachable asset/path | Upgrade/control | Remaining exposure | Acceptance authority and expiry |
|---|---|---|---|---|
| {verified advisory} | {evidence} | {treatment} | {none or explicit risk} | {decision or none} |

### Ordered lock and consumer updates
| Operation | Writable absolute paths | Protected lock entries | Command | Stop rule | Recovery source |
|---|---|---|---|---|---|
| resolve candidate | {manifest/lock} | {unrelated dependency set} | {locked update command} | {unexpected transitive changes} | {prior manifest/lock identity} |
| migrate consumers | {adapter/config paths} | {domain contracts} | {build/test command} | {matrix failure} | {owned prior versions} |

Bind operations to delivery-plan Step contracts; put installer/tool caches under plan scratch. Example negative to adapt: installation succeeds but a supported runtime cannot load a changed native binary.

### Upgrade acceptance reports
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Resolution reproducibility | {locked install and manifest/lock check} | exit 0; unexpected resolution/lock changes = 0 |
| Runtime/API compatibility | {supported matrix and consumer suites} | exit 0; failed combinations = 0 |
| Security disposition | {scanner and advisory policy check} | exit 0; unresolved findings above approved threshold = 0 |

Save old/new resolved inventories, scan outputs and gates green/total. Unavailable platform evidence blocks that compatibility claim.

### Required diagrams

Use **architecture** showing affected consumers, ports/adapters and old/new external dependencies; use **sequence** per changed dependency use case when call/error semantics change. Main plan kind remains **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Downgrade compatibility and failure ledger
| Failure | Required safe state | Previous artifact/lock identity | Authorized reversal command | Data/config compatibility check | Verification |
|---|---|---|---|---|---|
| {install/load/API/timeout failure} | {hold candidate; old version usable} | {identity} | {main-session command} | {safe downgrade or migration prerequisite} | {old matrix and inventory match} |

Exercise unsupported runtime, removed API, install failure and dependency error/timeout in the affected scenarios. On failure hold promotion. Record main-session authorization, exact previous manifest/lock/artifact sources, owned-file restoration commands and locked reinstall/redeployment. Verify the old resolved inventory and full affected suite after rollback; if new data/configuration is incompatible, require its migration recovery before downgrading.

---

## Deprecation removal plan

Select when retiring a capability, API, configuration, data field or dependency. Require evidence that all consumers are migrated or an explicitly authorized breaking cutoff.

### Usage elimination

| Deprecated item | Consumers found | Migration complete | Removal gate | Evidence |
|---|---|---|---|---|

### Audience and notice schedule
| Audience/consumer cohort | Contact owner | Notice channel/evidence | Replacement instructions | Notice date | Cutoff date/timezone | Required notice period |
|---|---|---|---|---|---|---|
| {internal/external client group} | {owner} | {published notice} | {absolute guide/URL} | {date} | {date/time} | {policy or agreement} |

### Consumer clearance dossier
| Consumer | Static inventory scope/command | Runtime observation query/window | Observed old use | Migration acknowledgment | Clearance owner/result |
|---|---|---|---|---|---|
| {client/job/reader} | {command and search limits} | {query; start/end} | {exact count} | {evidence} | {clear/hold/authorized cutoff} |

A repository-only zero search cannot clear external consumers. Example to adapt: a monthly export reader needs an observation window covering its scheduled run, not one quiet day.

### Disable, cutoff and removal decisions
| Decision boundary | Entry evidence | Old caller behavior | Writable absolute paths | Authorized action/command | Reversal deadline |
|---|---|---|---|---|---|
| disable | {all affected cohorts notified} | {warning/redirect/defined rejection} | {routing/configuration} | {main-session command} | {time} |
| cutoff | {clearance or explicit breaking-change authorization} | {contract error; no silent loss} | {adapter/schema} | {command} | {last compatible checkpoint} |
| permanent removal | {window expired; retention obligations met} | {documented absence} | {source/data paths} | {irreversible authorization if needed} | {restore/forward-repair boundary} |

Map each decision to its delivery-plan Step contract, scenario and progress count. Link retention/legal restrictions and replacement compatibility evidence.

### Retirement proof
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Consumer clearance | {static search plus runtime usage query} | exit 0; active old consumers = 0 over approved window, or exact approved cutoff evidence |
| Replacement/removal correctness | {replacement suite and build} | exit 0; failures = 0; removed entry points absent |
| Communication readiness | {notice/migration-guide/release validation} | exit 0; missing audience/deadline/replacement instructions = 0 |

Record evidence scope, absolute outputs and green/total before authorizing removal.

### Required diagrams

Use a **flowchart** of consumer identification → migration → observation → disable/removal, with active-consumer hold and restoration branches. Main plan is **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Late-consumer and restoration record
| Late/failing consumer stimulus | Expected rejection or safe fallback | Escalation owner | Compatible restoration command | Post-restoration use-case check |
|---|---|---|---|---|
| {old scheduled client after disable} | {migration guidance; no lost writes} | {owner} | {authorized route/artifact reversal} | {old and replacement scenarios → pass} |

Test a late old consumer, stale configuration, missing replacement access and attempted use after cutoff. Specify explicit rejection/migration guidance and no silent data loss. Keep the last compatible artifact and routing/configuration until the approved rollback window ends; name main-session restoration commands and verify old/replacement use cases. Irreversible data erasure requires the migration/privacy recovery contract, not an unsupported resurrection promise.
