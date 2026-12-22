# Root-cause analysis

## Reproducible issue and root-cause record

Turn a reported defect into a reproducible failure, evidenced cause, and regression proof.

### Defect trigger and environment

Select for a bug investigation or blocked gate without a confirmed cause. Record report source, expected versus actual behavior, revision/version/platform, configuration with secrets removed, affected use case, frequency, and exclusions. This record may remain an investigation; do not fill a root cause by inference alone.

### Minimal reproduction

State exact input fixture, setup, working directory, command/action sequence, expected exit/output, actual exit/output, and evidence. Record positive control and clean-environment comparison. Preserve the original failing fixture before reducing it.

### Hypothesis ledger

| Hypothesis | Predicted observation | Discriminating check | Observed result | Supported/rejected/unknown |
|---|---|---|---|---|
| {cause} | {prediction} | {bound command} | {evidence} | {decision} |

### Confirmed cause and repair boundary

Explain the failing invariant, exact source/dependency boundary, why the evidence isolates it, and the smallest correction. Link the code-change design for implementation; record workaround, side effects, rollback, and constraints separately.

### Required diagrams

Create a **sequence** main diagram of the failing use case, showing the first divergent event and failure propagation. Add a **flowchart** of diagnostic decisions when several hypotheses were tested.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Reproduction and regression gates

Bind the real reproduction, positive control, regression test, and affected gate to inspected definitions; record absolute working directory, exact command, definition path:line, fixtures, expected exit/output. Require reproduction to fail with the specific original symptom before repair, then regression/controls exit 0 with zero new failures after repair. Missing checks keep the issue unverified until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Do not confuse correlation with cause, widen a fix to unrelated failures, or erase original evidence. Test malformed input, missing access, boundary, dependency failure, timeout, and cancellation relevant to the defect. Retain open hypotheses/verifiers, review decision, and final Diagrams table.

---

## Incident postmortem

Explain impact and contributing causes from recorded evidence, then assign verifiable prevention work.

### Incident selection and impact

Select after an outage, degradation, security event, or near miss requiring learning. Record incident identifier, accountable owner, start/end/detection times with timezone, affected users/journeys, data impact, error-budget effect, and scope exclusions. Distinguish measured counts, estimates with method, and unknowns with verifiers.

### Evidence-backed timeline

| Timestamp/time source | Observed event | Evidence path/URL | Decision/action | User effect |
|---|---|---|---|---|
| {time} | {fact} | {immutable record} | {action/owner} | {impact} |

### Causal analysis

Separate initiating trigger, root causes, contributing conditions, detection gaps, and recovery delays. For each causal claim cite evidence and a disconfirming alternative considered. Describe system conditions without attributing blame; record what went well as well as what amplified harm.

### Corrective commitments

| Action | Prevent/mitigate/detect | Cause addressed | Owner | Due date | Binary verification | Tracking link |
|---|---|---|---|---|---|---|
| {action} | {type} | {cause} | {role/person} | {date} | {bound check} | {issue} |

### Required diagrams

Create a **flowchart** main diagram of the causal chain, control failures, detection, mitigation, and recovery; label evidence-backed versus unresolved edges. Add a **sequence** for each reconstructed failed use case when cross-service order matters. A diagram is required, not optional for short incidents.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Evidence and prevention gates

Bind actual timeline/impact reconciliation and regression/drill commands to inspected definitions. Record absolute working directory, exact command, definition path:line, evidence window, expected exit/output. Require exit 0, zero unexplained count/time discrepancies, all causal assertions sourced, and recurrence fixture detected/prevented by the assigned action. Pending actions remain open, not validated. Missing checks block closure claims until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No invented root cause, omitted impact interval, exposed personal identifiers, or closure based only on deployment of a fix. Recheck recurrence, failed mitigation, missing telemetry, timeout, and partial recovery. Retain redacted evidence, open verifiers/actions, review verdict, and final Diagrams table.
