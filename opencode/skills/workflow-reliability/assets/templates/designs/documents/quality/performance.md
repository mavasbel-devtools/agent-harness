# Performance workload and capacity design

Prove user-visible performance under a reproducible workload and cost boundary.

## Performance trigger and baseline

Select for changed latency, throughput, startup, memory, capacity, or cost requirements. Name critical journeys, hardware/runtime versions, production evidence, fixed comparison revision, owner-approved targets, and exclusions. Distinguish client and server measurement points.

## Workload model

| Journey | Arrival/burst profile | Payload distribution | Concurrency | Duration/warmup | Dataset/cache state |
|---|---|---|---|---|---|
| <journey> | <rate and evidence> | <sizes> | <count> | <periods> | <fixture/state> |

## Objectives and measurement

| Indicator | Numerator/denominator or percentile | Window/sample size | Limit/unit | Instrument/location | Uncertainty/regression rule |
|---|---|---|---|---|---|
| <latency/throughput/errors/resources> | <definition> | <window> | <bound> | <source> | <decision rule> |

Define saturation signals, safe operating limit, queue/backpressure bounds, scaling behavior, and cost ceiling. Justify optimization from measured bottlenecks, not intuition. Record run comparability controls and how noise or failed samples affect the decision.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram showing load source, system/dependency boundaries, telemetry, and candidate bottlenecks. Add a **flowchart** for admission, queues/backpressure, work, and overload rejection; add a **sequence** per measured journey showing timing spans. Apply AGENTS.md section 8.4 storage/export, embeds, inventory, and gates.

## Load gates

Bind actual load runner, telemetry extraction, and threshold-comparison commands to inspected project definitions. Record absolute working directory, exact invocation, definition path:line, profile, baseline, expected exit/output. Require exit 0, every numeric objective met, no material regression under the declared rule, and cost/resource ceilings respected. Missing instruments block execution until implemented. Record section 8.4 diagram gates.

## Negative requirements

Exercise overload, large payload, slow dependency, cold cache/start, queue exhaustion, timeout, cancellation, and load-generator saturation detection. No average-only report, dropped failed samples, or unbounded retry/queue hiding latency. Retain percentiles, throughput/error/saturation raw evidence, open verifiers, review verdict, and final Diagrams table.
