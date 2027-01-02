# Delivery plan

Use for a multi-step request that needs an approved plan. For an explicit direct-implementation request, record its authorization source instead of review or digest evidence (`AGENTS.md` section 2 The process).

![{name}](../design/{name}.drawio.svg)

## Header
| Field | Value |
|---|---|
| Objective | {outcome} |
| Repository | {absolute path} |
| Session record | {absolute path} |
| Worktree | {absolute path} |
| Base commit | {SHA} |
| Plan file | {absolute path} |
| Approval sidecar path | {absolute plan path}.sha256 |
| Authorization source | {approval evidence or explicit direct-implementation source} |
| Scratch | {absolute plan scratch path; `AGENTS.md` section 3.3 Scratch and residue} |

## Scope and exclusions
State every deliverable, preserved behavior, non-goal, credential boundary and irreversible action.

## Architecture and scenarios
Link the product tree, the architecture tree, the selected document templates, the required diagrams and the positive and negative scenarios.

Record one port map of local service ports and URLs per environment; generate the live OpenAPI viewer from routes, grouped by screen for each product group.

## Plan structure
A plan is composed of ordered stages 1 through N. Each stage is a complete working increment that can be tested on its own, contains one or more steps, and ends green before the next stage starts. A plan has at most seven stages; when work seems to need more, move shared groundwork into an existing stage rather than adding another stage. Controls, extensions, skills and templates apply inside those stages and steps; none adds a stage of its own. The **plan** diagram shows every stage in order, with its steps and who runs each one.

## Selected artifacts and requirements
| Trigger evidence | Template source (absolute) | Completed artifact (absolute) | Requirement or scenario authority | Applicable control |
|---|---|---|---|---|
| {observed change} | {source} | {destination} | {section} | {control section} |

1. Select artifacts with the `coding-planning` selection table.
2. Complete every selected requirement with evidence. Use `none` with a reason only for a meaningless property.
3. An unknown names its verifier and blocks the dependent step.

## Pre-UI-build gate

For any UI work, the plan records the approved component-state matrix, directory responsibility map and framework, styling and state-management choices before the first UI build step. Bind a real project check or mark the step blocked; never start UI build on unapproved choices. A duplicate component for an existing screen or block fails the gate and returns to coding-foundation design review. When React is the approved framework, the plan records Model-View-ViewModel (MVVM) ownership for View, ViewModel and Model; dependencies point View -> ViewModel -> Model, View has no direct domain or API dependency, and ViewModel has no DOM dependency.

## Step contracts
Group the steps under their stage headings 1 through N. Each stage is a complete working increment that can be tested on its own; each step belongs to exactly one stage.

### Test-first ledger
Every code or behavior change fills one ledger: specification authority; tests drafted with independent oracles; design-approved abstraction skeletons created; red evidence before implementation; implementation scope; green evidence after implementation. E2E scenarios are drafted before implementation and execute last through the real composition root. Tests cannot be deleted, skipped or weakened to pass a gate.

| Stage | Step | Outcome | Dependencies | Executor | Progress number |
|---|---|---|---|---|---|
| {1..N} | {title} | {one inspectable result} | {step titles or none} | {main or subagent role} | {done/total} |

Repeat this contract under each step title; the summary row alone is not enough.

| Contract field | Completed value |
|---|---|
| Outcome | {one result and its requirement or scenario links} |
| Inputs | {absolute paths, verified preconditions and dependency results} |
| Writable scope | {absolute paths allowed to change} |
| Untouched scope | {absolute paths and protected behavior} |
| Commands | {ordered commands, working directory, environment and stop conditions} |
| Expected binary gates | {command → exit code and exact output or threshold; evidence path} |
| Recovery | {failure stimulus, safe state, rollback owner, authorized reversal command and verification} |
| Retained items | {absolute paths and reasons, or none} |
| Progress number | {steps done/total or gates green/total} |

## Delegation map
| Step | Delegated to | Own scratch subdirectory | Gates main re-runs |
|---|---|---|---|
| {step title} | {subagent or main} | {absolute path} | {gate commands} |

Each delegated step gets one brief, as `AGENTS.md` section 4 Delegation states. The steps main never delegates stay with main.

## Execution and cache isolation
1. Name these as steps: approval check, worktree creation, baseline, feature steps, e2e last, final gate, integration choice, cleanup and session close.
2. Documents stay in the session's `docs/`; code changes happen in the named worktree.
3. Point `TMPDIR` and every tool, coverage, mutation, bytecode and package cache below the plan scratch. Record each changed environment or configuration value and prove its restoration.
4. State the maximum attempts and the progress number of each retried step or gate (`AGENTS.md` section 1.7 Measurable progress, never a loop). Review rounds follow skill `coding-planning` "Review loop".

## Whole gate
| Check | Command and working directory | Expected binary result | Evidence path | Applicability reason |
|---|---|---|---|---|
| {check} | {exact command} | {exit 0 and measured output} | {absolute path} | {scope or meaningless-property reason} |

1. Add one row per check of `coding-builder.md` "Whole gate", plus the security, contract and operational checks the project requires.
2. Run it before the first change and after the last; after each step, run the gates of what the step touched.
3. Missing access, a failed negative scenario or a new failure blocks. A failed gate never becomes an exemption.

## Required diagrams

1. Main diagram: one **plan** diagram titled `Plan: {plan name}`. It shows the stages in order; each stage box lists its steps and who runs them.
2. Each selected control contributes steps inside those stages to this one diagram; no control adds a stage of its own (skill `coding-diagrams` "Plan diagram exception").
3. List each changed design diagram in the Diagrams table with embed `host: {document path}`.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Failure and rollback
Link each step's Recovery field to its failure and rollback scenarios. State the last reversible point, the authorization for each irreversible action, data compatibility and the gates after recovery. A change to approved plan content follows `AGENTS.md` section 3.2 Approval binds one version and the plan-change control.

## Retained
| Absolute path | Reason |
|---|---|
| {deliverable, review result file or retained evidence} | {why it remains} |

## Completion
1. Run the review rounds of skill `coding-planning` "Review rounds" until a clean pass (`AGENTS.md` section 11 Terms) or a stop of its "Review loop".
2. Bind the approved version: `shasum -a 256 {plan} > {plan}.sha256` (`AGENTS.md` section 3.2 Approval binds one version).
3. Approval gate: command `shasum -a 256 -c {plan}.sha256` → expected exit `0` and output `{plan}: OK`.
4. Record the final gate evidence, the user's merge or pull-request choice, residue closure and the final session status.

## Diagrams

| File | Kind | Title | Parent | Embed |
|---|---|---|---|---|
| docs/design/{name}.drawio | plan | Plan: {plan name} | none | top |
| {changed design diagram file} | {kind} | {title} | {parent} | host: {document path} |
