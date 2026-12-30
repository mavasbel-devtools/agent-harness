---
name: coding-planning
description: >-
  Select the skills and artifacts a request needs, assemble one delivery plan, run review rounds, hand off to the
  builder and handle plan changes. Load first for every request, including direct implementation and documentation-only
  work. Not for a domain method (use the selected domain skill) or for drawing diagrams (use `coding-diagrams`).
---

# Selection and delivery planning

Produce one evidence-based selection and one delivery plan.
The planner and builder profiles own the phase order; `AGENTS.md` owns the universal rules.

## When to use

- Every request, at intake: selection and the delivery plan.
- A scope change: selection is reopened.
- A document review round, a builder handoff or an online amendment to an approved plan.

## Inputs

- The request, the user's authorization and the repository state.
- The [selection table](assets/templates/plans/selection-matrix.md).
- The [delivery plan](assets/templates/plans/delivery-plan.md) template and the control templates under `assets/templates/plans/controls/`.
- The skill `plannotator`, for review rounds.

## Steps

### Specification-first, test-first delivery

Every behavior has one authoritative specification before implementation. The plan records a test-first ledger per step: specification authority, tests drafted with independent oracles, design-approved abstraction skeletons, red evidence before behavior, implementation scope, and green evidence after implementation. Draft every applicable unit, component, live and E2E test before implementation; E2E scenarios execute last through the real composition root. Never delete, skip or weaken a test to pass a gate.

### Abstraction-first and design-artifact-first ordering

Non-visually-rich work plans place the completion and consistency gate for all abstractions and contracts (OpenAPI, ports, domain objects for port arguments and return types) before any step implementing business logic, adapters, controllers, presenters, services, validations or other implementation modules. Visually rich work plans place the completion and consistency gate for all OpenPencil design artifacts (styles, tokens, atoms, molecules, organisms, templates, pages, mockups, prototypes as actual OpenPencil components) before any step exporting tokens or implementing UI code; implementation follows atoms, fragments, primitives, components, containers, layouts and slots.

### Select

1. Inspect the repository, the request and the current authorization.
2. Read the selection table. Decide each row as applicable, not applicable or unknown, with the evidence.
   - Missing access means unknown, never not applicable.
   - Take every applicable row; rows combine rather than compete.
3. Load each selected skill before its work. A missing or denied skill blocks that work.
4. Record each selected row, its evidence and the destination of every artifact in the delivery plan. An unknown row blocks handoff.

### Plan

A plan is composed of ordered stages 1 through N. Each stage is a complete working increment that can be tested on its own, contains one or more steps, and ends green before the next stage starts. A plan has at most seven stages; when work seems to need more, move shared groundwork into an existing stage. Controls, extensions and skills apply inside those stages and steps; none adds a stage of its own. The **plan** diagram shows every stage in order with its steps and runner.

1. Complete the delivery plan. Every step uses the nine fields of `coding-planner.md` "Step contract" and names real commands with their expected results.
   A placeholder is never a runnable gate. Link domain designs instead of repeating them.
2. Add the controls and extensions the change needs, each as a named section of the plan:

| Control or extension | When |
|---|---|
| [Start: baseline and worktree](assets/templates/plans/controls/start.md) | Every change: starting state and isolation; worktree for code |
| [Feature delivery](assets/templates/plans/extensions/feature-delivery.md) (extension) | Capability slices |
| [Verification gates: test, quality, e2e and mutation](assets/templates/plans/controls/verification-gates.md) | Code changes; `coding-quality` owns the measurement method |
| [Rollout and rollback](assets/templates/plans/controls/rollout-and-rollback.md) | Exposure changes; it authorizes no production action |
| [Plan change](assets/templates/plans/controls/plan-change.md) | An approved expectation must change; amend online in the active session |
| [Closure: integration, residue and session close](assets/templates/plans/controls/closure.md) | Closing every change; main owns integration, deletion and final gates |

## Review rounds

1. Only the planner opens document review rounds. Load `plannotator` and use the [review rounds control](assets/templates/plans/controls/review-rounds.md).
2. Before opening, record the artifact, its version and a new absolute result path.
   - The result path is outside the reviewed artifact and outside `{scratch}`, and is listed in the plan's `Retained` table.
   - The result's parent directory exists and the result file does not.
3. Open the round with the Plannotator tool when present; otherwise run this command, the only Plannotator command of the framework:

```sh
PLANNOTATOR_SHARE=disabled NO_ANON_PING=1 plannotator annotate "{absolute artifact}" \
  --gate --json --require-approval --result-file "{absolute result path}"
```

4. For a native plan-exit review use its hook instead of a second session.
5. Wait for the real result; never infer a verdict from startup or prose.
   The `decision` field is the verdict: approved, annotated or dismissed. A tool failure is not a decision.
6. Record the findings by severity and re-run the affected gates after corrections.

## Review loop

1. At most three rounds per artifact. After each round record the high and medium finding counts.
2. Repeat only while their total falls. Stop at the first clean pass (`AGENTS.md` section 11 Terms), an unchanged or higher count, a dismissed decision or the third round.
3. An annotated round with zero findings is not approval. Report unresolved findings rather than looping.

## Handoff and plan changes

1. Hand the builder the approved plan, its digest, the selected skills and open blockers.
2. For direct implementation, record the user's authorization and the phases it skips; never invent review evidence.
3. A new boundary, changed scope or a gate that cannot pass without a design change is amended online in the active session through the plan-change control: update the affected plan or design artifact, rebind the digest and record the new approval, then resume. Do not stop or ask the user to switch profiles.

## Gate

- Selection: every row of the selection table decided with evidence; unknown rows = 0; every selected artifact has an absolute destination.
- Plan: every step has its nine fields and a runnable gate; placeholders in gates = 0.
- Ordering: no implementation step precedes its abstraction-first gate for non-visually-rich work or its design-artifact-first gate for visually rich work.
- Review: the last round's `decision` is `approved` with zero high and medium findings.
- Approval: `shasum -a 256 -c {plan}.sha256` prints `OK` (`AGENTS.md` section 3 Plans, approval, scratch).

## Stop and recovery

- A missing or denied skill, an unknown selection row or a missing template blocks handoff; report it with its evidence.
- A plan that places implementation before its abstraction-first or design-artifact-first gate blocks handoff.
- A dismissed decision stops for the user's decision. A non-improving count stops the loop with the open findings reported.
- A Plannotator failure is not a verdict: keep the artifact, report the failure and retry only within the review loop.
- A withdrawn scope returns to the previous verified selection; unrelated work is preserved.

## Outputs

- The delivery plan with its selection, controls, Diagrams table and digest file.
- One retained result file per review round, with its decision and finding counts recorded in the plan.
- The handoff to the builder, or an online amendment applied in the active session with its new approval and digest.
