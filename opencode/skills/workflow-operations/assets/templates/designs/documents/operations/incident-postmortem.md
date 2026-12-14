# Incident postmortem

Explain impact and contributing causes from recorded evidence, then assign verifiable prevention work.

## Incident selection and impact

Select after an outage, degradation, security event, or near miss requiring learning. Record incident identifier, accountable owner, start/end/detection times with timezone, affected users/journeys, data impact, error-budget effect, and scope exclusions. Distinguish measured counts, estimates with method, and unknowns with verifiers.

## Evidence-backed timeline

| Timestamp/time source | Observed event | Evidence path/URL | Decision/action | User effect |
|---|---|---|---|---|
| <time> | <fact> | <immutable record> | <action/owner> | <impact> |

## Causal analysis

Separate initiating trigger, root causes, contributing conditions, detection gaps, and recovery delays. For each causal claim cite evidence and a disconfirming alternative considered. Describe system conditions without attributing blame; record what went well as well as what amplified harm.

## Corrective commitments

| Action | Prevent/mitigate/detect | Cause addressed | Owner | Due date | Binary verification | Tracking link |
|---|---|---|---|---|---|---|
| <action> | <type> | <cause> | <role/person> | <date> | <bound check> | <issue> |

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of the causal chain, control failures, detection, mitigation, and recovery; label evidence-backed versus unresolved edges. Add a **sequence** for each reconstructed failed use case when cross-service order matters. A diagram is required, not optional for short incidents. Apply AGENTS.md section 8.4 storage, exports, embeds, inventory, and gates.

## Evidence and prevention gates

Bind actual timeline/impact reconciliation and regression/drill commands to inspected definitions. Record absolute working directory, exact command, definition path:line, evidence window, expected exit/output. Require exit 0, zero unexplained count/time discrepancies, all causal assertions sourced, and recurrence fixture detected/prevented by the assigned action. Pending actions remain open, not validated. Missing checks block closure claims until implemented. Record section 8.4 diagram gates.

## Negative requirements

No invented root cause, omitted impact interval, exposed personal identifiers, or closure based only on deployment of a fix. Recheck recurrence, failed mitigation, missing telemetry, timeout, and partial recovery. Retain redacted evidence, open verifiers/actions, review verdict, and final Diagrams table.
