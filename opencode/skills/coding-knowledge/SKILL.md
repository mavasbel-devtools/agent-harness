---
name: coding-knowledge
description: >-
  Produce verifiable documentation, research, references, user and contributor guidance and continuity artifacts, and
  read a bounded window of the OpenCode session database to compare how every harness artifact was really used
  against its contract and produce an execution-ready keep, improve, cut or create proposal backlog for the complete
  harness as one report. Use for non-code requests, reproducibility work, stale examples, bounded feasibility
  experiments, a retrospective or an artifact review after real use. Not for plans, session transitions or review
  rounds (use `coding-planning`) or for editing the session database.
---

# Reproducible knowledge, reader tasks and harness retrospectives

Make claims traceable and guidance executable for its actual reader.

Decide from recorded use, not from opinion, what each harness artifact should keep, improve, cut or create, and turn the evidence into a prioritized proposal backlog for the complete harness.

## When to use

### Reproducible knowledge and reader tasks

- A documentation-only change, a README, user guide or contributing guide.
- A research question, a feasibility prototype or a captured external reference.
- The content of a session record.

### Harness retrospective

- A retrospective over a bounded window of past sessions.
- A complete harness review that rests on how rules, profiles, skills, templates, scripts, references, managed docs and supporting repository artifacts were actually used.
- A request for an execution-ready report and proposal backlog that `coding-planning` can plan and execute.

## Inputs

### Reproducible knowledge and reader tasks

- The reader and task, the authoritative source versions, current examples and the publication scope.
- The selected rows of the `coding-planning` selection table.
- The non-code design template keeps the folder `documents/foundation/` from an earlier layout; its path stays because the template contracts list it.

### Harness retrospective

- The window, at most seven days.
- Optional session id for a focused latest-first snapshot of one session.
- The repository path and its complete harness inventory.
- The snapshot the script writes.
- The report and proposal template path.

## Steps

Follow specification-first, test-first delivery: author the documentation, retrospective and reproducibility specifications, their tests and design-approved abstraction skeletons before implementation, capture red evidence before behavior and green evidence after it, and never delete, skip or weaken a test. E2E scenarios are drafted before implementation and execute last through the real composition root.

This skill applies inside the plan's ordered stages and steps: a plan has stages 1..N (at most seven), each a complete working increment that can be tested on its own and contains one or more steps. This skill adds no stage of its own.

### Reproducible knowledge and reader tasks

1. Inspect the reader, the task, the source versions, current examples and the publication scope.
   Separate known observations, supported inferences and unknowns with their verifier. Missing evidence blocks the claim.
2. For non-code changes complete the [non-code design](assets/templates/designs/documents/foundation/non-code-design.md)
   and the [documentation delivery](assets/templates/plans/extensions/documentation-only.md).
   Choose the [README](assets/templates/designs/documents/knowledge/reader-document.md),
   [user guide](assets/templates/designs/documents/knowledge/reader-document.md)
   or [contributing guide](assets/templates/designs/documents/knowledge/reader-document.md) for the reader's first success, recovery and maintenance path.
3. For references use the [reference capture](assets/templates/designs/documents/knowledge/reference-capture.md): URL, date, version, excerpt, checksum and actual applicability.
4. For investigation use the [research](assets/templates/designs/documents/knowledge/research.md) document, comparing alternative explanations and source limits.
   A [prototype](assets/templates/plans/extensions/research-prototype.md) fixes its hypothesis, controls, limits and accept, reject or inconclusive criteria before trials.
   Adopting a prototype needs new scope authority.
5. Use the [session record](assets/templates/designs/documents/knowledge/session-record.md) for continuity content; its syntax is `AGENTS.md` section 9 Session continuity.
   Keep the fixed identity of plans and artifacts separate from the changing session snapshots.
6. Run the examples against the actual definitions and check stale, broken and denied paths.
7. Get the diagrams the host template requires from `coding-diagrams`.

### Harness retrospective

1. Build the complete harness inventory from every tracked repository file: `opencode/` rules, profiles, skills, templates, scripts, references and managed docs, plus tools, tests, installer scripts, documents, diagrams, dependency manifests and configuration.
   Generate it with `git -C {repository} ls-files | LC_ALL=C sort` and record one row per path; omit none.
2. Inspect the window, the inventory and the OpenCode data path.
3. Run `scripts/snapshot.py`; its method is in [snapshot method](references/snapshot.md).
   The snapshot orders sessions and messages latest-first; pass `--session ID` to focus one recently updated session.
4. Query the snapshot from the latest sessions and latest messages first, and attribute tool calls, script executions and template reads to inventory artifacts with session, part and query evidence.
5. Fill [retrospective report and proposals](assets/templates/designs/documents/knowledge/retrospective-report.md).
6. Classify every inventory artifact keep, improve, cut, create or no signal with its evidence.
   Allow zero, one or many findings and proposals per artifact, including cross-artifact workflow proposals that optimize the complete harness.
7. Detail every proposal with priority, targets, evidence, proposed change, expected workflow improvement, dependencies, owner skill, implementation steps, acceptance checks and rollback.
   Group the backlog into ordered plan-ready batches of at most seven; each batch is a complete increment that can be tested on its own.
8. Hand the report and proposal backlog to `coding-planning`, never applying any change here.
9. Obtain the diagrams the host template requires from `coding-diagrams`.
10. Run the gate.

## Gate

### Reproducible knowledge and reader tasks

- The plan binds the actual link, example, provenance or experiment checks, each with its expected output.
- Code metrics are exempt only for scope that is really non-code, with the reason written in the artifact.

### Harness retrospective

- The complete inventory gate passes: compare the report inventory paths with `git -C {repository} ls-files | LC_ALL=C sort`; every tracked path appears exactly once and the counts match.
- The report's own gate rows pass: each finding has artifact, evidence, contract, verdict, change and check; every non-keep proposal has evidence, targets, owner skill, implementation steps and acceptance checks.
- Multiple proposals per artifact and cross-artifact workflow proposals are permitted; none is applied here.
- The snapshot prints its one summary line and exits `0`.
- No claim is made from a refused or redacted window without saying so.

## Stop and recovery

### Reproducible knowledge and reader tasks

- Stop on stale or conflicting sources, failed examples or an exhausted experiment limit.
- Correct the authoritative claim, keep an inconclusive or rejected hypothesis and preserve prior evidence.
- Main owns publication withdrawal and the deletion of prototype residue it can prove it created.
- No source capture grants permission to publish private data.

### Harness retrospective

- Stop on a refused window, a missing table, an unreadable data path or an incomplete inventory.
- Never write to the database and never apply a proposal during the retrospective.
- Report the gap and keep partial evidence.

## Outputs

### Reproducible knowledge and reader tasks

- The completed knowledge documents the selection requires, at the destinations recorded in the plan.
- The bound link, example, provenance or experiment gates in the plan.

### Harness retrospective

- One complete report and proposal backlog at `docs/research/` per run, ready for repository storage, analysis, planning and execution by an agent.
- A complete artifact inventory and a prioritized proposal set with acceptance checks; zero or many proposals per artifact.
