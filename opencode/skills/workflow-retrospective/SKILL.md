---
name: workflow-retrospective
description: >-
  Read a bounded window of the OpenCode session database, compare how the harness artifacts were really used against
  their contracts, and propose keep, improve, cut or create for each as one report. Use for a retrospective or an
  artifact review after real use. Not for applying a change (use `workflow-planning` with the domain skill) or for
  editing the session database.
---

# Harness retrospective

Decide from recorded use, not from opinion, what each harness artifact should keep, improve, cut or create.

## When to use

- A retrospective over a bounded window of past sessions.
- An artifact review that must rest on how skills, templates and profiles were actually invoked.

## Inputs

- The window, at most seven days.
- The artifact list under review.
- The snapshot the script writes.
- The report template path.

## Steps

1. Inspect the window, the artifacts and the OpenCode data path.
2. Run `scripts/snapshot.py`; its method is in [snapshot method](references/snapshot.md).
3. Fill [retrospective report](assets/templates/designs/documents/knowledge/retrospective-report.md).
4. Classify each artifact keep, improve, cut or create with its evidence.
5. Hand one proposal per artifact to `workflow-planning`, never applying it here.
6. Obtain the diagrams the host template requires from `workflow-diagrams`.
7. Run the gate.

## Gate

- The report's own gate rows pass: each finding has artifact, evidence, change and check.
- The snapshot prints its one summary line and exits `0`.
- No claim is made from a refused or redacted window without saying so.

## Stop and recovery

- Stop on a refused window, a missing table or an unreadable data path.
- Never write to the database.
- Report the gap and keep partial evidence.

## Outputs

- One report at `docs/research/` per run.
- One proposal per artifact.
