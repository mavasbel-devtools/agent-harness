# Performance specification

## Workload model

| Journey | Arrival profile | Payload distribution | Duration | Concurrency | Dataset |
|---|---|---|---|---|---|
| <journey> | <rate> | <distribution> | <duration> | <count> | <fixture> |

## Service objectives

| SLI | Numerator | Denominator | Window | Target | Measurement point |
|---|---|---|---|---|---|
| <SLI> | <good events> | <all events> | <window> | <threshold> | <client/server> |

## Capacity decision

Record saturation signal, safe operating limit, autoscaling behavior, and cost constraint.

## Required diagrams

Create a workload-flow diagram showing load generator, system boundaries, telemetry, and bottleneck candidates.

## Gates

Run the stated profile against a fixed baseline; report percentiles, throughput, errors, and saturation. Fail on a target breach or statistically material regression.

## Negative requirements

Exercise overload, large payload, slow dependency, cache cold start, and queue/backpressure behavior.
