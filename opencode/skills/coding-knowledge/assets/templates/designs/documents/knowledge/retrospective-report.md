# Retrospective report and proposals

One repository-ready report per retrospective run over the complete harness, deciding keep, improve, cut or create from recorded usage and producing an execution-ready proposal backlog.

## Window and snapshot

| Parameter | Value |
|---|---|
| Window | {start} to {end}, at most seven days |
| Order | latest-first: sessions by update time, messages by descending sequence |
| Session filter | {all recently updated sessions, or one session id} |
| Snapshot | {absolute path in scratch} |
| Source | {absolute source database path} |
| Snapshot summary | `snapshot {path}: {sessions} sessions, {messages} messages, {parts} parts` |
| Refused or redacted | {none, or the refusal reason and the redaction applied} |

State the window, the `--days` value, the `--now` value and any `--session` value used for the snapshot. Read the latest sessions and latest messages first. A refused or redacted window is reported as such before any claim.

## Complete artifact inventory

Inventory every tracked repository file: `opencode/` rules, profiles, skills, templates, scripts, references and managed docs, plus tools, tests, installer scripts, documents, diagrams, dependency manifests and configuration. Generate the list with `git -C {repository} ls-files | LC_ALL=C sort` and record every path exactly once; an omitted or duplicated path fails the inventory gate.

| Artifact | Kind | Observed uses | Verdict | Evidence |
|---|---|---|---|---|
| {repository-relative path} | {rule, profile, skill, template, script, reference, managed, tool, test, document, diagram, dependency or configuration} | {count in the window, or zero} | {keep, improve, cut, create or no signal} | {query block, session id and part ordinal, or `no signal`} |

A zero-use artifact is still inventoried and gets `no signal` when nothing recorded supports another verdict. `no signal` is never proof of absence or a reason to omit the row.

## Method

Read the snapshot query by query and attribute each tool call, script execution and template or document read to one inventory artifact. Record every query in one register so each finding can cite it.

| Query | SQL or command | Purpose | Result used |
|---|---|---|---|
| {Q1} | {query text} | {what it measures} | {count and evidence reference} |

Separate what the recorded usage shows from what you infer. Cite a query block, session id and part ordinal for every finding and every observed use.

## Findings

| Finding | Artifact | Kind | Uses in the window | Contract requirement | Evidence | Verdict |
|---|---|---|---|---|---|---|
| {F1} | {path} | {kind} | {count and callers} | {section of its contract} | {session id plus part ordinal or query block} | {keep, improve, cut, create or no signal} |

An artifact may have several findings, and a finding may compare several artifacts. Every inventory artifact has at least one finding row, including artifacts with `no signal`.

## Proposals

Zero, one or many proposals may target an artifact. A proposal may also span several artifacts when one workflow optimization requires coordinated changes across rules, skills, templates, scripts, tools or tests. The class of each proposal is one of keep, improve, cut or create.

| Proposal | Class | Priority | Target artifacts | Evidence findings | Owner skill | Batch |
|---|---|---|---|---|---|---|
| {P1} | {keep, improve, cut or create} | {high, medium or low} | {one or more paths} | {F ids} | {skill} | {1..N} |

### {P1}: {short proposal title}

- **Class:** {keep, improve, cut or create}
- **Priority:** {high, medium or low}
- **Target artifacts:** {one or more absolute or repository-relative paths}
- **Evidence findings:** {F ids with the recorded usage that motivates the proposal}
- **Problem and recorded evidence:** {what the usage shows and the contract or workflow it misses}
- **Proposed change:** {the exact workflow optimization and the files, rules or templates to change}
- **Expected workflow improvement:** {measurable benefit and who benefits}
- **Dependencies:** {proposal ids to complete first, or none}
- **Owner skill:** {skill that owns the change}
- **Affected scope:** {every path and artifact the implementation will touch}
- **Implementation steps:** {ordered steps an agent can execute}
- **Acceptance checks:** {command and expected output or result for each check}
- **Risks and rollback:** {failure mode and the reversible recovery action}

Hand every proposal to `coding-planning`; this report applies none of them. The proposal document is written so an agent can analyze it, turn it into a plan and execute it later.

## Execution batches

Group the proposals into ordered batches 1 through N, with at most seven batches. Each batch is a complete increment that can be tested on its own and contains one or more proposals; merge related proposals when the list would exceed seven batches.

| Batch | Proposal ids | Complete outcome | Exit check |
|---|---|---|---|
| {1} | {P ids} | {working result delivered by the batch} | {command and expected result} |

## Limits and uncertainty

Record every limitation: a bounded window, a redaction that hid text, a table that was missing, a query that timed out, or an artifact with no observed use. State what remains uncertain, which evidence would settle it and who can verify it.

## Provenance

| Provenance | Value |
|---|---|
| Source | {absolute source database path} |
| Window | {start} to {end} |
| Snapshot summary | {the one summary line verbatim} |
| Snapshot deleted | {`test ! -e {path}` result} |

## Required diagrams

Create a **context** main diagram of the complete harness inventory, the window, the snapshot and the report and proposal boundary. Add a **flowchart** of the observe, inventory, classify, propose, batch and gate method. Draw each with skill `coding-diagrams`; keep each source beside its SVG export, and follow the files, links, embeds, Diagrams table and gate of `AGENTS.md` section 8.4 Diagrams.

## Evidence integrity gates

Each gate row states the check it runs, the expected output and the pattern the evidence must match.

Run `sh tests/test-templates.sh`; it must exit `0` with 71 of 71 templates and 14 of 14 diagram pairs. Re-run the snapshot command with the recorded `--now` and require one summary line and exit `0`.

- Complete inventory: compare the report inventory paths with `git -C {repository} ls-files | LC_ALL=C sort`; the row count equals `git -C {repository} ls-files | wc -l`, the path difference is zero and the check exits `0`.
- Every finding has id, artifact, evidence, contract and verdict; every non-keep proposal cites finding ids and has targets, owner skill, implementation steps and acceptance checks.
- Every proposal has all fields above; proposals may be zero or many per artifact and may span artifacts.
- The redaction scan finds no home path or secret in the cited excerpts.
- The diagram gate passes for both diagrams.

## Negative requirements

Do not invent usage, treat no signal as proof of absence, hide a contradictory session, omit an inventory artifact or generalize beyond the window. Keep failed queries, refused windows, redacted text and open questions in the report. State who can verify each uncertain point.
