---
name: coding-knowledge
description: >-
  Produce verifiable documentation, research, references, user and contributor guidance and continuity artifacts, and
  read a bounded window of the OpenCode session database to compare how harness artifacts were really used against
  their contracts and propose keep, improve, cut or create for each as one report. Use for non-code requests,
  reproducibility work, stale examples, bounded feasibility experiments, a retrospective or an artifact review after
  real use. Not for plans, session transitions or review rounds (use `coding-planning`) or for editing the session
  database.
---

# Reproducible knowledge, reader tasks and harness retrospectives

Make claims traceable and guidance executable for its actual reader.

Decide from recorded use, not from opinion, what each harness artifact should keep, improve, cut or create.

## When to use

### Reproducible knowledge and reader tasks

- A documentation-only change, a README, user guide or contributing guide.
- A research question, a feasibility prototype or a captured external reference.
- The content of a session record.

### Harness retrospective

- A retrospective over a bounded window of past sessions.
- An artifact review that must rest on how skills, templates and profiles were actually invoked.

## Inputs

### Reproducible knowledge and reader tasks

- The reader and task, the authoritative source versions, current examples and the publication scope.
- The selected rows of the `coding-planning` selection table.
- The non-code design template keeps the folder `documents/foundation/` from an earlier layout; its path stays because the template contracts list it.

### Harness retrospective

- The window, at most seven days.
- The artifact list under review.
- The snapshot the script writes.
- The report template path.

## Steps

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

1. Inspect the window, the artifacts and the OpenCode data path.
2. Run `scripts/snapshot.py`; its method is in [snapshot method](references/snapshot.md).
3. Fill [retrospective report](assets/templates/designs/documents/knowledge/retrospective-report.md).
4. Classify each artifact keep, improve, cut or create with its evidence.
5. Hand one proposal per artifact to `coding-planning`, never applying it here.
6. Obtain the diagrams the host template requires from `coding-diagrams`.
7. Run the gate.

## Gate

### Reproducible knowledge and reader tasks

- The plan binds the actual link, example, provenance or experiment checks, each with its expected output.
- Code metrics are exempt only for scope that is really non-code, with the reason written in the artifact.

### Harness retrospective

- The report's own gate rows pass: each finding has artifact, evidence, change and check.
- The snapshot prints its one summary line and exits `0`.
- No claim is made from a refused or redacted window without saying so.

## Stop and recovery

### Reproducible knowledge and reader tasks

- Stop on stale or conflicting sources, failed examples or an exhausted experiment limit.
- Correct the authoritative claim, keep an inconclusive or rejected hypothesis and preserve prior evidence.
- Main owns publication withdrawal and the deletion of prototype residue it can prove it created.
- No source capture grants permission to publish private data.

### Harness retrospective

- Stop on a refused window, a missing table or an unreadable data path.
- Never write to the database.
- Report the gap and keep partial evidence.

## Outputs

### Reproducible knowledge and reader tasks

- The completed knowledge documents the selection requires, at the destinations recorded in the plan.
- The bound link, example, provenance or experiment gates in the plan.

### Harness retrospective

- One report at `docs/research/` per run.
- One proposal per artifact.
