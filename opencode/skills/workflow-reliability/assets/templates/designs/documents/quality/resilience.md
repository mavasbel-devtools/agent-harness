# Fault containment and recovery design

Keep failures bounded and recover to a provably correct state.

## Resilience trigger and failure boundary

Select for changed dependencies, retry/recovery behavior, availability objectives, or stateful failure risk. Record critical journeys, measured failure modes, recovery time/data-loss objectives with owners, blast-radius boundary, and excluded faults. Link operations and data lifecycle authorities.

## Fault-response catalog

| Fault and injection point | Detection signal/deadline | Containment | User-visible degradation | Recovery/compensation | State invariant |
|---|---|---|---|---|---|
| <fault> | <signal/time> | <boundary> | <behavior> | <bounded action> | <rule> |

Specify timeout budgets, cancellation propagation, retry eligibility/ceiling/backoff, idempotency/deduplication, circuit thresholds, queue bounds, fail-open/closed choices, and reconciliation. Justify every process/store/cache/queue from a use case or measured constraint. Define restoration order and when manual intervention is required.

## Safe drill design

Record isolated environment, synthetic data, injection command authority, abort signals, observer, cleanup, and recovery proof. Distinguish a handled fault from an unnoticed failed dependency. Bind observability and escalation to real owners.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **state** main diagram for healthy/degraded/isolated/recovering states with guards, deadlines, and failed-recovery exits. Add a **sequence** per fault-affected use case showing fault, containment, retries, and compensation; add a **context** diagram of blast-radius boundaries. Apply AGENTS.md section 8.4 storage/export, embeds, inventory, and gates.

## Fault-injection gates

Bind actual injection, invariant/reconciliation, recovery timing, and cleanup commands to inspected definitions. Record absolute working directory, exact command, definition path:line, safe environment, expected exit/output. Require test-runner exit 0, every injected fault detected, bounds respected, zero duplicate/lost committed effects beyond approved objectives, and recovery within its limit. Missing checks block execution until implemented. Record section 8.4 diagram gates.

## Negative requirements

Cover partial response, outage, exhausted retries, failed compensation, restart during recovery, stale/duplicate delivery, denied access, timeout, and cancellation. No infinite retry, silent data loss, uncontrolled blast radius, or unsafe production injection. Retain drill evidence, unresolved verifiers, review decision, and final Diagrams table.
