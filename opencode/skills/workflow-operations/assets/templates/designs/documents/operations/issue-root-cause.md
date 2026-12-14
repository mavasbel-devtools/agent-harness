# Reproducible issue and root-cause record

Turn a reported defect into a reproducible failure, evidenced cause, and regression proof.

## Defect trigger and environment

Select for a bug investigation or blocked gate without a confirmed cause. Record report source, expected versus actual behavior, revision/version/platform, configuration with secrets removed, affected use case, frequency, and exclusions. This record may remain an investigation; do not fill a root cause by inference alone.

## Minimal reproduction

State exact input fixture, setup, working directory, command/action sequence, expected exit/output, actual exit/output, and evidence. Record positive control and clean-environment comparison. Preserve the original failing fixture before reducing it.

## Hypothesis ledger

| Hypothesis | Predicted observation | Discriminating check | Observed result | Supported/rejected/unknown |
|---|---|---|---|---|
| <cause> | <prediction> | <bound command> | <evidence> | <decision> |

## Confirmed cause and repair boundary

Explain the failing invariant, exact source/dependency boundary, why the evidence isolates it, and the smallest correction. Link the code-change design for implementation; record workaround, side effects, rollback, and constraints separately.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **sequence** main diagram of the failing use case, showing the first divergent event and failure propagation. Add a **flowchart** of diagnostic decisions when several hypotheses were tested. Apply AGENTS.md section 8.4 supported kinds, storage, source/export, embeds, inventory, and gates.

## Reproduction and regression gates

Bind the real reproduction, positive control, regression test, and affected gate to inspected definitions; record absolute working directory, exact command, definition path:line, fixtures, expected exit/output. Require reproduction to fail with the specific original symptom before repair, then regression/controls exit 0 with zero new failures after repair. Missing checks keep the issue unverified until implemented. Record section 8.4 diagram gates.

## Negative requirements

Do not confuse correlation with cause, widen a fix to unrelated failures, or erase original evidence. Test malformed input, missing access, boundary, dependency failure, timeout, and cancellation relevant to the defect. Retain open hypotheses/verifiers, review decision, and final Diagrams table.
