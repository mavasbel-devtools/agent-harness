# Retrospective report

One report per retrospective run, deciding keep, improve, cut or create from recorded usage.

## Window and snapshot

| Parameter | Value |
|---|---|
| Window | {start} to {end}, at most seven days |
| Snapshot | {absolute path in scratch} |
| Source | {absolute source database path} |
| Snapshot summary | `snapshot {path}: {sessions} sessions, {messages} messages, {parts} parts` |
| Refused or redacted | {none, or the refusal reason and the redaction applied} |

State the window, the `--days` value and the `--now` value used for the snapshot. A refused or redacted window is reported as such before any claim.

## Method

Read the snapshot query by query and attribute each tool call and template read to one artifact. Record the query, the count and the part ordinal as evidence for every finding. Separate what the recorded usage shows from what you infer.

## Findings

| Artifact | Kind | Uses in the window | Contract it must meet | Verdict |
|---|---|---|---|---|
| {path} | {skill, template or profile} | {count and callers} | {section of its contract} | {keep, improve, cut or create} |

A verdict without evidence is "no signal", never a guess. Every evidence cell cites a session id plus a part ordinal or a query block.

## Proposals

| Artifact | Class | Reason with evidence | Owner skill | Next action |
|---|---|---|---|---|
| {path} | {keep, improve, cut or create} | {what the usage shows and the contract it misses} | {skill} | {one planning item} |

The class of a proposal is one of keep, improve, cut or create. Hand each proposal to `workflow-planning`; this report applies none of them.

## Limits and uncertainty

Record every limitation: a bounded window, a redaction that hid text, a table that was missing, a query that timed out. State what remains uncertain and which evidence would settle it.

## Provenance

| Provenance | Value |
|---|---|
| Source | {absolute source database path} |
| Window | {start} to {end} |
| Snapshot summary | {the one summary line verbatim} |
| Snapshot deleted | {`test ! -e {path}` result} |

## Required diagrams

Create a **context** main diagram of the window, the artifacts, the snapshot and the report boundary. Add a **flowchart** of the observe, classify, propose and gate method. Draw each with skill `workflow-diagrams`; keep each source beside its SVG export, and follow the files, links, embeds, Diagrams table and gate of `AGENTS.md` section 8.4 Diagrams.

## Evidence integrity gates

Each gate row states the check it runs, the expected output and the pattern the evidence must match.

Run the gate with `sh tests/test-templates.sh`; it must exit `0` with 94 of 94 templates and 14 of 14 diagram pairs. Re-run the snapshot command with the recorded `--now` and require one summary line and exit `0`.

- Every finding has artifact, verdict, evidence, change and check.
- The redaction scan finds no home path or secret in the cited excerpts.
- The diagram gate passes for both diagrams.

## Negative requirements

Do not invent usage, treat no signal as proof of absence, hide a contradictory session or generalize beyond the window. Keep failed queries, refused windows, redacted text and open questions in the report. State who can verify each uncertain point.
