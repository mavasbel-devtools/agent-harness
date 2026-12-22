# Performance change plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select for latency, throughput, memory, capacity or cost changes with measurable budgets. Link the performance design and benchmark scenarios; do not substitute an unmeasured optimization claim.

## Performance budget

| Journey | Baseline | Target | Load profile | Saturation limit |
|---|---|---|---|---|

## Controlled benchmark protocol
| Protocol field | Locked value and evidence |
|---|---|
| System/hardware/runtime identity | {versions, resource limits and environment} |
| Dataset/workload provenance | {size/distribution, absolute fixture path/digest} |
| Offered load | {concurrency/rate/arrival pattern and journey mix} |
| Warmup and measurement interval | {durations; cold/warm separation} |
| Metric definitions | {percentile population, throughput units and error denominator} |
| Repetitions and run order | {count, baseline/candidate order; identical inputs} |
| Variance/confidence rule | {maximum spread and exact acceptance calculation} |
| Time/cost cap and stop rule | {limits and command} |

## Paired measurements
| Repetition | Baseline identity/report | Candidate identity/report | Latency/throughput | Resource/cost/error measures | Comparable? reason |
|---|---|---|---|---|---|
| <1..declared count> | {commit and report} | {commit and report} | {measured values} | {measured values} | {yes/no} |

Never discard a slow run without the predeclared exclusion rule. Example to adapt: report cold-cache and warmed-cache results separately instead of comparing a warm candidate to a cold baseline.

## Protected correctness and capacity budgets
| Invariant/journey | Correct output/state oracle | Baseline budget | Candidate ceiling/floor | Saturation behavior | Verification command |
|---|---|---|---|---|---|
| {ordering/durability/error semantics} | {scenario/query} | {metric} | {numeric bound} | {bounded reject/degrade} | {command → exit 0; violations 0} |

## Bottleneck intervention record
| Measured bottleneck evidence | One proposed change | Absolute paths/tuning values | Capacity/cost tradeoff | Step contract | Rollback values |
|---|---|---|---|---|---|
| {profile/trace} | {justified intervention} | {before/after} | {measured or unknown} | {title} | {exact prior values} |

Isolate benchmark fixtures/caches; record environment restoration and gates green/total. An incomparable result blocks the improvement claim even if the candidate number looks better.

## Performance decision commands
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Fixed-profile improvement | {baseline/candidate benchmark and comparator} | exit 0; named percentiles/throughput meet exact target and confidence rule |
| Resource and error budget | {saturation/resource/error checker} | exit 0; memory/CPU/cost/error metrics within recorded ceilings |
| Correctness preservation | {affected behavior and negative suites} | exit 0; failures = 0; outputs/state match contract |

Complete numeric thresholds, repetitions, output paths and green/total before execution. Incomparable/noisy runs do not pass.

## Required diagrams

Use **context** for load generators/system/resources and **sequence** per measured use case for timed stages and bottleneck/failure points. Main plan kind is **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Saturation and reversal experiments
| Stimulus | Expected bounded behavior | Protected budget | Stop/reversal command | Post-reversal baseline comparison |
|---|---|---|---|---|
| {overload/large input/dependency delay} | {explicit degraded result} | {ceiling/invariant} | {main-session command} | {fixed-profile correctness/health results} |

Exercise overload, cold start, large boundary input and dependency latency/timeout as relevant; assert bounded resource use and explicit failure instead of silent corruption. Record main-session rollback commands, old tuning/artifact values and compatible cache/data handling. After reversal rerun fixed-profile health/correctness and verify configuration restoration; hold promotion if improvement sacrifices protected budgets.
