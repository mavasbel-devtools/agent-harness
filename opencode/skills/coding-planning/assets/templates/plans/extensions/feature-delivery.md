# Feature delivery plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select for a new or changed user capability. Require approved product/architecture nodes, interface/data decisions and scenarios before implementation; link these authorities rather than redefining behavior here.

## Capability delivery

| User outcome | Capability | Architecture node | Scenarios | Release evidence |
|---|---|---|---|---|

## Vertical slices and architecture assignments
| User-visible slice | Product use case | Domain behavior | Inbound port/adapter | Outbound ports/adapters | Composition root | Writable absolute paths |
|---|---|---|---|---|---|---|
| {small complete outcome} | {product-tree node} | {architecture node} | {nodes} | {nodes or none} | {entry point} | {source/test paths} |

## Slice-to-tier implementation map
| Slice/use case | Unit behaviors/negatives | Component scenario with port fakes | Live dependency-use-case scenarios | Final E2E journey/negative | Gate and report |
|---|---|---|---|---|---|
| {slice} | {tests/unit paths/cases} | {tests/component paths/cases} | {tests/live paths/cases} | {tests/e2e paths/cases} | {commands → expected outputs} |

Each slice follows specification-first, test-first delivery: write the authoritative specification, draft every applicable unit, component, live and E2E test with an independent oracle, and create only design-approved abstraction skeletons before implementation. Capture red evidence before behavior and green evidence after it; never delete, skip or weaken tests. E2E scenarios execute last through the real composition root. The quality control owns completeness, coverage and mutation thresholds.

## Exposure decisions
| Slice | Hidden/held state | Intended audience | Enabling command/authority | Required gate evidence | Health observation window | Disable command |
|---|---|---|---|---|---|---|
| {slice} | {not deployed or existing exposure mechanism} | {cohort} | {main-session action} | {tier and operational reports} | {signal/threshold/duration} | {authorized reversal} |

Use an existing exposure mechanism only when justified by the architecture; do not add a speculative feature-flag system. Example to adapt: deliver a complete read journey before exposing a write journey, while preserving the old reader contract.

## Delivery dependencies and acceptance
| Slice | Prerequisite slice/contract/data | Acceptance observation | Step contract title | Owner | Done/total |
|---|---|---|---|---|---|
| {slice} | {authority links} | {user outcome and state invariant} | {delivery-plan step} | {role} | {n/total} |

UI slices select the experience artifacts and `ui-ux-pro-max`; external boundaries select their protocol contracts. Unresolved dependency decisions block the slice, not unrelated approved work.

## Capability acceptance evidence
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Capability behavior | {unit/component/live and final E2E commands} | each exit 0; positive/negative failures = 0 |
| Completeness and strength | {granularity, E2E coverage and unit-plus-component mutation commands} | exit 0; missing scenarios = 0; each required score = 100% |
| Release readiness | {feature exposure and health checks} | exit 0; exact intended audience/version; metrics within approved thresholds |

Save outputs and gates green/total; the quality controls own tier definitions and score accounting.

## Required diagrams

Use **product tree** for capability/use-case decomposition and **sequence** per changed use case for composition-root calls, success and failure. Reference the authoritative architecture diagram instead of cloning it. The plan main is **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Slice failure and withdrawal matrix
| Slice/fault stimulus | User-visible failure | State preserved/compensated | Disable/reversal command and owner | Old/new journey proof |
|---|---|---|---|---|
| {e.g. save timeout after validation} | {defined error} | {no duplicate/partial write} | {main-session command} | {commands/results} |

Cover invalid input, denied access, malformed dependency response, boundary, timeout and cancellation wherever relevant; require the scenario's explicit error and preserved/compensated state. Name main-session disable/revert commands, compatible artifact/data checkpoint and rollback verification journeys. Hold rollout on failure; return scope/design/gate changes to the planner rather than weakening a test.
