# Delivery plan

Use for a multi-step request requiring an approval plan. Record an explicit direct-implementation exception by its authorization source instead of inventing approval evidence.

![{name}](../design/{name}.drawio.svg)

## Header
| Field | Value |
|---|---|
| Objective | <outcome> |
| Repository | <absolute path> |
| Session record | <absolute path> |
| Worktree | <absolute path> |
| Base commit | <SHA> |
| Plan file | <absolute path> |
| Approval sidecar path | <absolute plan path>.sha256; never put the digest value in this plan |
| Authorization source | <approval evidence or explicit direct-implementation source> |
| Scratch | <resolved absolute path under AGENTS section 3> |

## Scope and exclusions
State every deliverable, preserved behavior, non-goal, credential boundary, and irreversible action.

## Architecture and scenarios
Link the product tree, architecture tree, selected document templates, required diagrams, and positive/negative scenarios.

## Selected artifacts and requirements
| Trigger evidence | Template source (absolute) | Completed artifact (absolute) | Requirement/scenario authority | Applicable control |
|---|---|---|---|---|
| <observed change> | <source> | <destination> | <section> | <control section> |

Complete every selected requirement with evidence; use `none` and a reason only for a meaningless property. Unknowns name a verifier and block the dependent step. UI scope loads `ui-ux-pro-max` and selects UI/UX, design-system, screen/component, accessibility, and interaction artifacts through the selection matrix.

## Step contracts
| Step | Outcome | Dependencies | Executor | Progress number |
|---|---|---|---|---|
| <title> | <one inspectable result> | <step titles or none> | <main/session role> | <done/total> |

Repeat this exact contract under each step title; the summary row alone is insufficient.

| Contract field | Completed value |
|---|---|
| Outcome | <one result and requirement/scenario links> |
| Inputs | <absolute paths, verified preconditions and dependency results> |
| Writable scope | <absolute paths allowed to change> |
| Untouched scope | <absolute paths and protected behavior> |
| Commands | <ordered commands, working directory, environment and stop conditions> |
| Expected binary gates | <command → exit code and exact output/threshold; evidence path> |
| Recovery | <failure stimulus, safe state, rollback owner, authorized reversal command and verification> |
| Retained items | <absolute paths and reasons, or none> |
| Progress number | <steps done/total or gates green/total> |

## Delegation map
Each brief includes the step row and full contract, absolute paths, its own scratch subdirectory, gap reporting, and every created/changed/deleted path in the return. No commit, push, or release. Main session verifies returns. Never delegate user questions, approval, destructive/irreversible operations, secrets, baseline, stage, or final gates (AGENTS section 4). Allow at most two levels only when the brief explicitly permits them.

## Execution and cache isolation
Name approval verification, worktree creation, baseline, feature steps, E2E last, final gate, integration choice, cleanup, and session closure as steps. Documents stay in the session's `docs/`; code uses the named worktree. Resolve scratch before changing `TMPDIR`; point `TMPDIR` and every tool, coverage, mutation, bytecode, and package cache used by these commands beneath scratch. Record environment/configuration values to restore and prove restoration.

State the maximum attempts for each retrying step/gate and its progress measure before execution. Repeat only while that number improves; stop on an unchanged result or at the maximum and report the remaining blocker. Review rounds use their own stricter bound in Completion.

## Whole gate
| Check | Command and working directory | Expected binary result | Evidence path | Applicability reason |
|---|---|---|---|---|
| <check> | <exact command> | <exit 0 and measured output> | <absolute path> | <scope or meaningless-property reason> |

Expand the builder's Whole gate here: formatter, static checks, four test tiers, scenario granularity, unit/E2E line and branch coverage at 100%, unit/E2E mutation at 100% separately, diagrams, source/installed equality, configuration restoration, and residue scan. Include project-required security/contract/operational checks. Record baseline before changes, affected gates after each step, and final gates after the last change. Missing access, a failed negative scenario, or a new failure blocks; never turn a failed gate into an exemption.

## Diagram contract
Main kind: **plan**, showing ordered stages, dependencies, approval boundary, gates and rollback branches. All document diagram sources and SVG exports live in `docs/design/`, including this plan's `{name}.drawio`. Follow AGENTS section 8.4: title `Plan: <scope>`, one level and at most 15 boxes, unchanged tree names, linked zoom diagrams and labels where applicable, fresh editable SVG export, exactly one embed each, and the diagram gates (freshness/content count `1`, link existence exit `0`, box check `ok`). For more than 15 plan stages, merge related stages into a readable stage and retain all individual Step contracts in the plan text; never split the plan diagram into multiple plan diagrams. List changed design diagrams with `host: <document path>`.

## Failure and rollback
Link each step's Recovery field to its failure and rollback scenarios. State the last reversible point, irreversible-action authorization, data compatibility, and post-recovery gates. A changed requirement, scenario, gate, or any approved plan content returns to the planner for review, new approval and a new sidecar; never continue under a stale digest.

## Retained
| Absolute path | Reason |
|---|---|
| <deliverable or retained evidence> | <why it remains> |

## Completion
Use the review-rounds control: at most three rounds per artifact, repeat only with falling high/medium findings, stop at the first clean pass or unchanged count. A clean pass needs zero high/medium findings, runnable gates green, and an approved Plannotator decision when review closes; two clean rounds are not required. Bind the approved version using `shasum -a 256 {plan} > {plan}.sha256`; verify with `shasum -a 256 -c {plan}.sha256` → exit `0`, `{plan}: OK`. Record final gate evidence, the user's merge/PR choice, residue closure and final session status. Authorized direct implementation uses AGENTS section 2 rather than fabricated review/digest evidence.

## Diagrams
| File (absolute source and SVG paths) | Kind | Title | Parent | Embed |
|---|---|---|---|---|
| <docs/design/{name}.drawio and .drawio.svg> | plan | Plan: <scope> | none | top |
