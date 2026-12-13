# Resilience cases

Prove a system preserves its outcome and bounded resource use during a defined dependency fault, then recovers.

## Selection trigger and hypothesis

Select for retries, failover, timeouts, circuit behavior, queues or recovery changes. Bind absolute resilience policy and dependency-contract paths. Illustrative hypothesis: checkout never confirms an unpaid order, retries a payment only with the same idempotency identity, and recovers without duplicate charges. Approve the payment test environment and fault scope first.

## Fault experiment matrix

| Fault | Injection boundary and proof | During-fault invariant | After restoration oracle |
|---|---|---|---|
| Positive control | No fault; sanitized payment receipt | One paid order, one charge | Receipt retrievable |
| Connection refusal | Block only owned payment route; controller receipt | Bounded attempts/deadline; no paid-order confirmation | One successful retry, one charge |
| Reply lost after commit | Real test payment commits; response dropped | Outcome pending, not assumed failed; same key retained | Reconciliation finds original charge, no duplicate |
| Slow dependency | Delay response beyond bound deadline | User request ends within budget; worker count bounded | Late response cannot create second order |
| Corrupt response | Authorized fault route emits invalid result | Controlled dependency-data error, no fabricated approval | Valid subsequent request succeeds |
| Cancellation | Cancel while request is pending | No new retry after cancellation | Committed external effects reconciled by policy |

## Required data, fixtures and oracles

Supply synthetic cart, test payment identity, unique order/payment keys, independent charge and order ledgers, controller receipts and synchronized timing. Bind maximum attempts, backoff, timeout, resource ceiling and recovery objective before the run. Capture observed attempt count and identities, user outcome and external side effects. A timeout response alone does not prove that payment did not commit.

## Isolation and cleanup

Prove containment using an unaffected control identity and payment route outside the injected namespace. Poll that control during each fault and compare its availability, latency and charge ledger against the approved control bounds; no request may inherit the test route's delay, rejection or corrupted response. The fault controller must reject an attempted selector outside the allowlisted namespace without changing any route. A control-bound breach aborts the experiment and triggers restoration, even if checkout's own resilience invariant still holds.

Inject only into a dedicated authorized test route; register restore action first. Abort on scope breach, safety-limit breach or lost observation. Restore routing, reconcile/void owned test charges as approved, stop retries and delete owned orders. Verify zero active faults, pending retry tasks and unresolved owned payments; a cleanup failure is a failed experiment, not a warning.

## Result and regression response

Record each fault's start/stop, hypothesis outcome, attempt count, deadline/resource maxima, charge/order counts and recovery duration. Link sanitized traces and policy revision. Assign any failed invariant to an owner and corrective scenario; retest only after a specific fix or corrected experiment input.

## Required diagrams

Require `Sequence: checkout payment recovery` with caller, checkout domain, payment adapter and payment dependency; show lost reply after commit, reconciliation and same-key retry. Require `State: payment outcome` with pending, paid, failed and cancelled states and allowed reconciliation transitions. Apply AGENTS.md section 8.4 timestamped main/supplementary source/SVG pairs in docs/design, 15-box limit, one file per diagram, unchanged tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The resilience owner binds exact preflight, fault injection/observation, workload, reconciliation, restoration and cleanup commands with absolute working directories and report paths. These and project safety thresholds are **unbound**. Pass requires all invariants, attempts/deadlines/resources within bound limits, recovery within objective, duplicate charges 0, unresolved outcomes 0 and active faults/residue 0; verifier exits 0 even when it asserts expected application failure. Missing authorized fault route blocks that case, never converts it to a fake live result.

Bind concrete section 8.4 checks: fresh export/source count 1, target checks exit 0, box check `ok`. Tag cases by fault and applicable tier; this experiment does not replace code coverage/mutation gates. Template documentation alone has no runtime gate.
