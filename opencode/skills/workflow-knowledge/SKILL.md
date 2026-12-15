---
name: workflow-knowledge
description: >-
  Produce verifiable documentation, research, references, user and contributor guidance and continuity artifacts. Use
  for non-code requests and reproducibility work, including stale examples and bounded feasibility experiments. Not for
  plans, session transitions or review rounds (use `workflow-planning`) or for recording a decision (use
  `workflow-decisions`).
---

# Reproducible knowledge and reader tasks

Make claims traceable and guidance executable for its actual reader.

## When to use

- A documentation-only change, a README, user guide or contributing guide.
- A research question, a feasibility prototype or a captured external reference.
- The content of a session record.

## Inputs

- The reader and task, the authoritative source versions, current examples and the publication scope.
- The selected rows of the `workflow-planning` selection table.
- The non-code design template keeps the folder `documents/foundation/` from an earlier layout; its path stays because the template contracts list it.

## Steps

1. Inspect the reader, the task, the source versions, current examples and the publication scope.
   Separate known observations, supported inferences and unknowns with their verifier. Missing evidence blocks the claim.
2. For non-code changes complete the [non-code design](assets/templates/designs/documents/foundation/non-code-design.md)
   and the [documentation delivery](assets/templates/plans/extensions/documentation-only.md).
   Choose the [README](assets/templates/designs/documents/knowledge/readme.md),
   [user guide](assets/templates/designs/documents/knowledge/user-guide.md)
   or [contributing guide](assets/templates/designs/documents/knowledge/contributing.md) for the reader's first success, recovery and maintenance path.
3. For references use the [reference capture](assets/templates/designs/documents/knowledge/reference-capture.md): URL, date, version, excerpt, checksum and actual applicability.
4. For investigation use the [research](assets/templates/designs/documents/knowledge/research.md) document, comparing alternative explanations and source limits.
   A [prototype](assets/templates/plans/extensions/research-prototype.md) fixes its hypothesis, controls, limits and accept, reject or inconclusive criteria before trials.
   Adopting a prototype needs new scope authority.
5. Use the [session record](assets/templates/designs/documents/knowledge/session-record.md) for continuity content; its syntax is `AGENTS.md` section 9 Session continuity.
   Keep the fixed identity of plans and artifacts separate from the changing session snapshots.
6. Run the examples against the actual definitions and check stale, broken and denied paths.
7. Get the diagrams the host template requires from `workflow-diagrams`.

## Gate

- The plan binds the actual link, example, provenance or experiment checks, each with its expected output.
- Code metrics are exempt only for scope that is really non-code, with the reason written in the artifact.

## Stop and recovery

- Stop on stale or conflicting sources, failed examples or an exhausted experiment limit.
- Correct the authoritative claim, keep an inconclusive or rejected hypothesis and preserve prior evidence.
- Main owns publication withdrawal and the deletion of prototype residue it can prove it created.
- No source capture grants permission to publish private data.

## Outputs

- The completed knowledge documents the selection requires, at the destinations recorded in the plan.
- The bound link, example, provenance or experiment gates in the plan.
