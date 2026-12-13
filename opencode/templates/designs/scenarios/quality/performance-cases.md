# Performance cases

Measure latency, throughput and resource behavior against an approved workload and explicit limits.

## Selection trigger

Select for a performance requirement or changes to a hot path, capacity, payload size or concurrency. Bind absolute service-objective and workload-model sources. Example workload is catalogue search; values below are a proposed experiment, not a measured project baseline or approved target.

## Workload protocol

| Phase | Example offered load and population | Measurement | Required interpretation |
|---|---|---|---|
| Warm-up | 60 seconds, 5 requests/second, fixed 100-query corpus | Readiness, caches and connection state | Exclude warm-up from measured percentiles |
| Steady positive | 300 seconds, 20 requests/second, same query mix | End-to-end latency, achieved rate, errors and saturation | Meet bound latency/error/resource limits and required throughput |
| Payload boundary | Maximum approved query/result size | Size-specific latency and memory | Meet separately bound boundary budget |
| Overload negative | Approved ramp above capacity | Rejections, queue growth, recovery latency | Controlled rejection and bounded backlog; no corrupted search results |
| Recovery control | Return to steady load | Time to recover and correctness | Restore bound steady-state limits within recovery objective |

Before running, approve or replace durations/rates and bind request-count minimum, concurrency model, cache state, percentile definition, latency threshold, error ceiling, capacity and stop limits. Never choose thresholds after seeing candidate results.

## Required data, fixtures and oracles

Use a synthetic immutable catalogue with known expected results, deterministic query distribution and a seeded load schedule. Record environment size, revision, dependency versions, generator capacity and baseline/candidate runs under identical conditions. Keep timeout/error samples in the population under the approved accounting rule; do not silently remove slow requests. Report offered versus achieved load to detect generator saturation.

## Result record

For each phase record run identifier, revision, sample count, offered/achieved rate, p50/p95/p99 with units, error count, peak resources, baseline delta and pass/fail against each prebound threshold. Attach raw sanitized samples and configuration digest. Repeat only under the approved repetition bound and report every run, not just the best one.

## Regression decision

Bind both absolute service limits and allowed baseline-relative regression limits before execution. A candidate must satisfy both: for example, a slower candidate still below the service ceiling fails if its measured baseline delta exceeds the approved regression allowance. Define the statistical comparison, measurement-noise rule and maximum repeats in advance; an inconclusive sample population is blocked, not passed. Validate the evaluator using an unchanged-revision positive control and a deliberately delayed isolated workload whose regression exceeds the bound allowance; the latter must be rejected. Assign a failed budget to an owner and retest the same workload after a named fix, without silently replacing the baseline.

## Isolation and cleanup

Use an authorized dedicated test environment with cost and duration caps. Stop for safety-limit breach or observer loss. Stop generators, drain owned requests, restore scaling/configuration, delete owned data and prove zero generators, pending requests and owned resources. Retain measurements only under the stated policy.

## Required diagrams

Require `Context: search workload` showing load generator, system under test, real dependencies and observer with measurement boundaries and no shared production traffic. Require `Sequence: catalogue search` marking latency start/end and deadline at each participating boundary. Follow AGENTS.md section 8.4 timestamped source/SVG names in docs/design, 15-box limit, one file per diagram, exact tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The performance owner binds exact environment preflight, load, sample-validation, threshold-evaluation and cleanup commands with absolute working directory, configuration digest and report paths. Commands and project thresholds are **unbound**. Pass requires valid sample population, every prebound threshold met for steady/boundary/recovery, overload behavior within safety policy, correctness mismatches 0 and cleanup counts 0; verification commands exit 0. Unapproved objectives or missing samples block a performance claim.

Bind section 8.4 checks: fresh export/source count 1, target checks exit 0, box check `ok`. This experiment does not replace unit/e2e coverage or mutation gates; documentation authoring itself has none.
