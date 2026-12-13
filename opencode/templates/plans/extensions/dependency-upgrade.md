# Dependency upgrade plan

Select when a runtime, build, test or tool dependency version changes. Capture current release notes/API evidence through the required documentation workflow before selecting migration commands.

## Version compatibility

| Dependency | From | To | Breaking API | Security advisories | Test evidence |
|---|---|---|---|---|---|

## Resolution inputs
| Manifest/lockfile (absolute) | Current resolved version/digest | Proposed version | Registry/source provenance | Transitive change | Release/advisory evidence |
|---|---|---|---|---|---|
| <paths> | <measured inventory> | <exact version> | <source> | <added/removed/version delta> | <dated source> |

## Runtime and platform compatibility matrix
| Runtime/version | OS/architecture | Install mode | Consumer/build target | Baseline command/result | Candidate command/result | Supported decision |
|---|---|---|---|---|---|---|
| <exact runtime> | <platform/arch> | <locked/offline/native build> | <adapter/tool> | <command → exit/output> | <command → exit/output> | <supported/blocked with evidence> |

Record every supported combination separately; an unrun platform is unknown, not passing. Include native modules or generated clients only where present in the measured inventory.

## Breaking-change dispositions
| Removed/changed API or default | Affected consumer path | Current call/configuration | Required replacement | Migration step | Regression scenario | Disposition evidence |
|---|---|---|---|---|---|---|
| <release-note item> | <absolute path> | <before> | <after or remove usage> | <Step contract title> | <test path/case> | <migrated/not used with search proof/blocked> |

### Advisory treatment
| Advisory and affected range | Reachable asset/path | Upgrade/control | Remaining exposure | Acceptance authority and expiry |
|---|---|---|---|---|
| <verified advisory> | <evidence> | <treatment> | <none or explicit risk> | <decision or none> |

## Ordered lock and consumer updates
| Operation | Writable absolute paths | Protected lock entries | Command | Stop rule | Recovery source |
|---|---|---|---|---|---|
| resolve candidate | <manifest/lock> | <unrelated dependency set> | <locked update command> | <unexpected transitive changes> | <prior manifest/lock identity> |
| migrate consumers | <adapter/config paths> | <domain contracts> | <build/test command> | <matrix failure> | <owned prior versions> |

Bind operations to delivery-plan Step contracts; put installer/tool caches under plan scratch. Example negative to adapt: installation succeeds but a supported runtime cannot load a changed native binary.

## Upgrade acceptance reports
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Resolution reproducibility | <locked install and manifest/lock check> | exit 0; unexpected resolution/lock changes = 0 |
| Runtime/API compatibility | <supported matrix and consumer suites> | exit 0; failed combinations = 0 |
| Security disposition | <scanner and advisory policy check> | exit 0; unresolved findings above approved threshold = 0 |

Save old/new resolved inventories, scan outputs and gates green/total. Unavailable platform evidence blocks that compatibility claim.

## Required diagrams
Use **architecture** showing affected consumers, ports/adapters and old/new external dependencies; use **sequence** per changed dependency use case when call/error semantics change. Sources/SVG belong in `docs/design/`; follow AGENTS section 8.4 and the delivery-plan Diagram contract for max-15/zoom links, embeds/table and export/link/box gates. Main plan kind remains **plan**.

## Downgrade compatibility and failure ledger
| Failure | Required safe state | Previous artifact/lock identity | Authorized reversal command | Data/config compatibility check | Verification |
|---|---|---|---|---|---|
| <install/load/API/timeout failure> | <hold candidate; old version usable> | <identity> | <main-session command> | <safe downgrade or migration prerequisite> | <old matrix and inventory match> |

Exercise unsupported runtime, removed API, install failure and dependency error/timeout in the affected scenarios. On failure hold promotion. Record main-session authorization, exact previous manifest/lock/artifact sources, owned-file restoration commands and locked reinstall/redeployment. Verify the old resolved inventory and full affected suite after rollback; if new data/configuration is incompatible, require its migration recovery before downgrading.
