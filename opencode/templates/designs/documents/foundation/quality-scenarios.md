# Quality-attribute scenarios

Turn a quality concern into a measurable response under a specified condition.

## Concern selection

Select for a reliability, performance, security, usability, operability, or maintainability constraint that affects design. Name the stakeholder, business consequence, measured baseline, risk priority, and excluded quality concerns. Link specialist designs rather than duplicating their thresholds.

## Six-part scenario

| Source of stimulus | Stimulus | Environment | Affected artifact | Required response | Response measure |
|---|---|---|---|---|---|
| <actor/system> | <event/fault> | <normal/peak/degraded> | <exact node> | <observable behavior> | <metric/unit/window/limit> |

Record workload, dataset, measurement point, clock, sample count, and uncertainty for each scenario. Rank conflicting quality goals and state which constraint wins with owner-approved evidence.

## Design consequence

Map each scenario to an architecture decision, measurement instrument, scenario source, owner, and recovery. Explain why a simpler mechanism cannot meet the measured limit; remove mechanisms not justified by a scenario.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** diagram showing stimulus source, affected boundary, and measurement points. Add a **sequence** per exercised use case showing fault injection and required response; use a **state** diagram for degraded/recovered modes. Apply AGENTS.md section 8.4 storage, exports, embeds, inventory, and gates.

## Measurement gates

Bind actual project measurement commands with absolute working directory, exact invocation, definition path:line, fixture/profile, and expected exit/output. Require exit 0 and every response measure within its numeric limit, with zero unmapped scenarios. A missing instrument is blocked until the named check exists; no guessed threshold or command is acceptable. Record section 8.4 diagram commands/results.

## Negative requirements

Measure denied access, overload, dependency failure, malformed response, boundary conditions, timeout, and cancellation where relevant. A favorable average cannot hide a failed tail/window constraint. Record raw measurement evidence, unverified claims and verifiers, review verdict, and final Diagrams table.
