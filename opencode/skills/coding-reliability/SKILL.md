---
name: coding-reliability
description: >-
  Design fault containment, timeout, retry and recovery, or measured performance changes. Select resilience and
  performance independently; use for bounded load, capacity, failover and recovery claims, not generic optimization
  guesses. Not for operator procedures (use `coding-operations`) or the meaning of reconciled data (use
  `coding-data`).
---

# Bounded faults and measured capacity

Produce a measurable model of faults and workload.

## When to use

- Resilience: a change to fault detection, containment, timeouts, retries, failover or recovery.
- Performance: a change claimed to affect load, latency or capacity.
- Both branches apply together when both kinds of change are present.

## Inputs

- The actual workload, objectives, dependency failure modes, baseline reports and the authorized drill boundary.
- The data invariants from `coding-data` and the operator recovery authority from `coding-operations`.

## Steps

Follow specification-first, test-first delivery: author the fault-containment, recovery and performance specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

1. Inspect the workload, objectives, failure modes, baseline reports and drill boundary.
   Unknown capacity or missing telemetry is not a healthy baseline.
2. For faults, use the [resilience](assets/templates/designs/documents/quality/resilience.md) document, the [fault cases](assets/templates/designs/scenarios/quality/resilience-cases.md)
   and the [resilience delivery](assets/templates/plans/extensions/resilience-change.md).
   - Bind detection, containment, the degraded result, retry, deadline and cancellation budgets, RTO and RPO, fencing and restored-state oracles.
   - Include a failing recovery and late responses.
3. For performance, use the [performance](assets/templates/designs/documents/quality/performance.md) document, the [load cases](assets/templates/designs/scenarios/quality/performance-cases.md)
   and the [performance delivery](assets/templates/plans/extensions/performance-change.md).
   - Fix baseline and candidate inputs, warmup and cache state, repetitions, limits and the regression rule before measuring.
   - Change one demonstrated bottleneck; keep the correctness and error budgets under saturation.
4. Link the actual data invariants and operator recovery authority.
5. Get the fault state, affected context and timed sequence diagrams from `coding-diagrams`.

## Gate

- The plan binds the real load, drill and reconciliation commands, each with its expected output and threshold.
- Baseline and candidate trials are comparable: same inputs, state and repetitions.

## Stop and recovery

- Stop on missing authorization, an exceeded blast radius or limit, incomparable trials or absent restore evidence.
- Main removes injected faults and restores the approved compatible policy; prove no injection remains and reconcile state.
- Keep inconclusive results; never repeat a trial until it is favourable or claim a gain from one timing.

## Outputs

- The completed resilience or performance documents, cases and delivery extensions, at the destinations recorded in the plan.
- The bound load, drill and reconciliation gates in the plan.
