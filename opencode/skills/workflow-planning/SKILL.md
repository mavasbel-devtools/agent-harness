---
name: workflow-planning
description: Select the skills and artifacts a request needs, assemble one delivery plan, run review rounds, hand off to the builder and handle plan changes. Load first for every request, including direct implementation and documentation-only work.
---

# Selection and delivery planning

Produce one evidence-based selection and one delivery plan. The planner and builder profiles own the phase order; AGENTS owns the universal rules.

## Select

1. Inspect the repository, the request and the current authorization.
2. Read the [selection table](assets/templates/plans/selection-matrix.md). Decide each row as applicable, not applicable or unknown, with the evidence. Missing access means unknown, never not applicable. Take every applicable row; rows combine rather than compete.
3. Load each selected skill before its work. A missing or denied skill blocks that work.
4. Record each selected row, its evidence and the destination of every artifact in the delivery plan. An unknown row blocks handoff.

## Plan

Complete the [delivery plan](assets/templates/plans/delivery-plan.md). Every step uses its nine fields and names real commands with their expected results; a placeholder is never a runnable gate. Link domain designs instead of repeating them.

Add the controls the change needs, each as a named section of the plan:

| Control | When |
|---|---|
| [Baseline](assets/templates/plans/controls/baseline.md), [worktree](assets/templates/plans/controls/worktree.md) | Every change: starting state and isolation |
| [Feature delivery](assets/templates/plans/extensions/feature-delivery.md) | Capability slices |
| [Test and quality gates](assets/templates/plans/controls/test-and-quality-gates.md), [E2E](assets/templates/plans/controls/e2e-gate.md), [mutation](assets/templates/plans/controls/mutation-gate.md) | Code changes; `workflow-quality` owns the measurement method |
| [Rollout and rollback](assets/templates/plans/controls/rollout-and-rollback.md) | Exposure changes; it authorizes no production action |
| [Plan change](assets/templates/plans/controls/plan-change.md) | An approved expectation must change; return to the planner |
| [Integration](assets/templates/plans/controls/integration.md), [residue](assets/templates/plans/controls/residue.md), [session close](assets/templates/plans/controls/session-close.md) | Closing every change; main owns integration, deletion and final gates |

## Review rounds

Only the planner opens document review rounds. Load `plannotator` and use the [review rounds control](assets/templates/plans/controls/review-rounds.md). Before opening, record the artifact, its version, the clean criterion (zero high and medium findings) and a new absolute result path. Every session runs with `PLANNOTATOR_SHARE=disabled NO_ANON_PING=1`.

Use the Plannotator tool when present. A file-based gate may use: `PLANNOTATOR_SHARE=disabled NO_ANON_PING=1 plannotator annotate "{absolute artifact}" --gate --json --require-approval --result-file "{absolute result path}"`. The result's parent must exist and the result must not. For a native plan-exit review use its hook instead of a second session. Wait for the real result; never infer a verdict from startup or prose.

The `decision` field is the verdict: approved, annotated or dismissed. Keep the result file outside the reviewed artifact. A tool failure is not a decision. Record the findings and rerun the affected gates after corrections.

## Review loop

At most three rounds per artifact. After each round record the high and medium finding counts. Repeat only while their total falls; stop at the first clean pass, an unchanged or higher count, a dismissed decision or the third round. A clean pass is zero high and medium findings, runnable gates green and an approved decision when review closes. An annotated round with zero findings is not approval. Report unresolved findings rather than looping.

## Handoff and plan changes

Hand the builder the approved plan, its digest, the selected skills and open blockers. For direct implementation, record the user's authorization and the phases it skips; never invent review evidence. A new boundary, changed scope or a gate that cannot pass without a design change returns to planning through the plan-change control.
