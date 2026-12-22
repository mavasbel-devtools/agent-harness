# API change plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select when an HTTP, event, GraphQL, CLI or file-format boundary changes. Attach this delta to the single delivery plan; select the matching protocol contract and conformance scenarios, not an HTTP contract for every API.

## Contract delta

| Endpoint/message | Before | After | Compatibility | Consumer action |
|---|---|---|---|---|

## Producer and consumer bindings
| Boundary/protocol | Producer adapter (absolute) | Contract/schema authority | Consumer and owner | Supported versions | Authentication/error contract |
|---|---|---|---|---|---|
| {HTTP/event/GraphQL/CLI/file} | {entry point} | {absolute artifact/section} | {client/subscriber/reader} | {exact versions} | {section} |

## Version cutover agreement
| Producer version | Consumer version/cohort | Negotiation/routing rule | Compatibility window | Cutover evidence | Retirement owner |
|---|---|---|---|---|---|
| {new producer} | {old supported consumer} | {header/topic/schema/format selector} | {start/end and timezone} | {contract result and usage query} | {owner} |
| {new producer} | {migrated consumer} | {selector} | {window} | {successful new-contract run} | {owner} |

Record additive producer deployment, consumer migration, routing switch and removal as distinct delivery-plan Step contracts. Unsupported combinations must have a defined rejection, not unspecified behavior.

## Boundary conformance cases
| Binding/version | Input or stimulus | Expected response/exit/event | Expected persistent effects | Provider command | Consumer command |
|---|---|---|---|---|---|
| {supported binding} | {valid request/message/file} | {exact schema/status/output} | {specified writes} | {command → exit 0} | {command → exit 0} |
| {old supported binding} | {old payload} | {compatible result} | {same invariant} | {command} | {command} |
| {unsupported/malformed/unauthorized} | {rejected input} | {defined error/status/exit; no leak} | {no writes} | {negative command} | {error-handling command} |

### Protocol-specific obligations
| Actual protocol | Applicable obligations | Evidence/scenarios | Explicit exclusions |
|---|---|---|---|
| {selected protocol} | {e.g. event duplicate/order/retry; HTTP status/header; CLI stream/exit; file encoding/version} | {contract case links} | {not-applicable reason} |

## Consumer clearance and reversal binding
| Consumer | Migration notice/acknowledgment | Observed old-version use/window | Clearance decision | Reverse route/artifact | Compatibility limit |
|---|---|---|---|---|---|
| {owner/client} | {evidence} | {query → exact count} | {hold/retire} | {main-session command} | {last safe version/data state} |

## Contract acceptance commands
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Matching schema/CLI/file grammar validation | {validator and contract path} | exit 0; invalid definitions = 0 |
| Provider and consumer conformance | {positive/negative contract suite} | exit 0; failed cases = 0; supported versions pass |
| Retirement readiness | {consumer inventory check} | exit 0; unmigrated consumers = 0 before removal |

Save command output paths and green/total in the plan; missing consumer evidence blocks removal.

## Required diagrams

Use **context** for providers, consumers and trust boundaries; **sequence** per changed use case for success, invalid/unsupported input, authorization failure and timeout behavior. List these as changed design diagrams in the plan; its main diagram remains **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Failed cutover recovery
| Failure point | Safe producer/consumer combination | Rollback authority | Reversal command | Old/new conformance and integrity proof |
|---|---|---|---|---|
| {new consumer timeout or old client rejection} | {supported pair} | {main session} | {route/version reversal} | {commands → exit 0; unintended writes 0} |

Test old supported clients, malformed payloads, duplicate events where relevant, denied access and dependency timeout. Require documented error shape/exit/status and no unintended writes. Name the last compatible provider/client versions, cutover reversal command and main-session authority; reverse routing before retiring schemas, then rerun old/new consumer conformance and state-integrity checks. An incompatible persisted change follows data-migration recovery rather than assuming a binary downgrade is safe.
