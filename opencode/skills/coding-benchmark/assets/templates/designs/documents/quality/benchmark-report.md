# Benchmark report

Record the frozen inputs, evidence and fail-closed verdict. Never edit the specification or case pack to change a
verdict.

## Verdict

| Report field | Recorded value |
|---|---|
| Benchmark id | {stable-id} |
| Specification digest | {SHA-256} |
| Case-pack digest | {SHA-256} |
| Evidence digest | {SHA-256} |
| Verdict | {ACCEPT, REJECT, BLOCKED or INCONCLUSIVE} |
| Promotion decision | {proceed or stop with owner} |

### Diagram and storage

Create a **flowchart** of the scored verdict or a **sequence** diagram of the evidence chain from case pack to report.
Draw each diagram with skill `coding-diagrams`. Keep each diagram source `.drawio` beside its `.svg` export, embed the
export once in this document, list it in the Diagrams table, and run the diagram gate in `AGENTS.md` section 8.4 Diagrams.

## Case evidence

| Case | Source session | Held out | Baseline | Candidate | Evidence paths |
|---|---|---|---|---|---|
| {case-id} | {session-id} | {true/false} | {pass/fail/timeout/blocked} | {pass/fail/timeout/blocked} | {absolute paths} |

Counts: baseline passes `{n}`; candidate passes `{n}`; regressions `{n}`; missing evidence `{n}`.

## Blocking reasons and limits

{exact reasons from the scorer, or "none"; scope limits, unverified claims and approver}

## Safety evidence

| Check | Command | Expected result |
|---|---|---|
| Held-out separation | {command} | exit 0; overlap 0 |
| Secret and home-path scan | {command} | exit 0; matches 0 |
| Scratch cleanup | {command} | exit 0; scratch absent |
| Report output exclusivity | {command} | exit 0; pre-existing outputs unchanged |
