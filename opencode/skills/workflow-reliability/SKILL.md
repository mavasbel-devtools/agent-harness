---
name: workflow-reliability
description: Design fault containment, timeout/retry/recovery or measured performance changes. Select resilience and performance independently; use for bounded load, capacity, failover and recovery claims, not generic optimization guesses.
---

# Bounded faults and measured capacity

Produce a measurable fault/workload model. Operations owns operator procedures; data owns reconciliation meaning.

1. Inspect actual workload, objectives, dependency failure modes, baseline reports and authorized drill boundary. Unknown capacity or missing telemetry is not a healthy baseline.
2. For faults, use [resilience](assets/templates/designs/documents/quality/resilience.md), [fault cases](assets/templates/designs/scenarios/quality/resilience-cases.md) and [resilience delivery](assets/templates/plans/extensions/resilience-change.md). Bind detection, containment, degraded result, retry/deadline/cancellation budgets, RTO/RPO, fencing and restored-state oracles. Include recovery failure and late responses.
3. For performance, use [performance](assets/templates/designs/documents/quality/performance.md), [load cases](assets/templates/designs/scenarios/quality/performance-cases.md) and [performance delivery](assets/templates/plans/extensions/performance-change.md). Lock baseline/candidate inputs, warmup/cache state, repetitions, limits and regression rule before measuring. Change one demonstrated bottleneck; retain correctness and error budgets under saturation.
4. Combine both branches when both apply. Link actual data invariants and operator recovery authority. Ask `workflow-diagrams` for fault states, affected context and timed sequences; bind real load/drill/reconciliation commands.

Stop on missing authorization, exceeded blast radius/cap, incomparable trials or absent restoration evidence. Main removes injected faults and restores the approved compatible policy; prove no residual injection and reconcile state. Preserve inconclusive results, do not repeat until favorable or infer a performance gain from one timing.
