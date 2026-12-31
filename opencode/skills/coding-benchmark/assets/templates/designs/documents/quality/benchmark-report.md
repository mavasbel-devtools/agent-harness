# Benchmark report

Record the frozen inputs, evidence and fail-closed verdict. Never edit the specification or case pack to change a
verdict.

## Verdict

| Report field | Recorded value |
|---|---|
| Benchmark id | {stable-id} |
| Proposal id and lane | {proposal-id}; {contract-probe, decision-point, workspace-replay or direct} |
| Specification digest | {SHA-256} |
| Case-pack digest | {SHA-256} |
| Evidence digest | {SHA-256} |
| Verdict | {ACCEPT, REJECT, BLOCKED or INCONCLUSIVE} |
| Proposal-gate decision | {allow or block; DIRECT or BLOCKED when applicable} |
| Promotion decision | {proceed or stop with owner} |

### Diagram and storage

Create a **flowchart** of the scored verdict or a **sequence** diagram of the evidence chain from case pack to report.
Draw each diagram with skill `coding-diagrams`. Keep each diagram source `.drawio` beside its `.svg` export, embed the
export once in this document, list it in the Diagrams table, and run the diagram gate in `AGENTS.md` section 8.4 Diagrams.

## Proposal gate decision

Record the `benchmark-decision/v1` output from `proposal_gate.py` when the proposal uses the proposal gate:

| Decision field | Recorded value |
|---|---|
| Decision JSON digest | {SHA-256} |
| Integration | {allow or block} |
| Gate command results | {command 1: exit 0; command 2: exit 0} |
| Reasons | {exact decision reasons, or "none"} |

The gate runs `build_probes.py`, `run_probe_benchmark.py` and `score_probe_benchmark.py` for `contract-probe`, then runs
each `--gate` command without a shell. It exits 0 only when the benchmark verdict is `ACCEPT` or `DIRECT` and every
gate exits 0; any failure exits 1 with integration `block`; invalid input exits 2. The adapter receives visible cases
only and never receives expected answers or oracle checks.

## Case evidence

| Case | Source session | Held out | Baseline | Candidate | Evidence paths |
|---|---|---|---|---|---|
| {case-id} | {session-id} | {true/false} | {pass/fail/timeout/blocked} | {pass/fail/timeout/blocked} | {absolute paths} |

Counts: baseline passes `{n}`; candidate passes `{n}`; regressions `{n}`; missing evidence `{n}`.

## Disposable agent-session attempts

| Attempt | Session | Harness digest | Gate results | Agent exit | Copy cleaned |
|---|---|---|---|---|---|
| {1} | {held-out session id} | {SHA-256} | {command 1: exit 0; command 2: exit 0} | {exit code} | {true/false} |

Valid attempts: `{n}` of at least `3`; failed attempts: `{n}`; all gates passed in all three attempts: `{true/false}`.

## Blocking reasons and limits

{exact reasons from the scorer, or "none"; scope limits, unverified claims and approver}

## Safety evidence

| Check | Command | Expected result |
|---|---|---|
| Held-out separation | {command} | exit 0; overlap 0 |
| Oracle separation | {command} | exit 0; adapter received visible cases only; oracles absent |
| Secret and home-path scan | {command} | exit 0; matches 0 |
| Scratch cleanup | {command} | exit 0; scratch absent |
| Disposable session isolation | {command} | exit 0; 3 attempt files, fresh copies, source unchanged |
| Attempt gate pass | {command} | exit 0; every gate exited 0 in all 3 valid attempts |
| Report output exclusivity | {command} | exit 0; pre-existing outputs unchanged |
