# Code change design

Specify a bounded behavioral delta and prove unchanged behavior remains intact.

## Change trigger

Select for an implementation change, including a defect correction or refactor. Record request, reproduction or motivation, current revision, affected use cases, and out-of-scope behavior. Link product and architecture authorities instead of redefining them.

## Before and after

| Entry condition | Current observable result | Required result | Preserved invariant | Evidence/scenario |
|---|---|---|---|---|
| <input and state> | <reproduced result> | <new result> | <what cannot change> | <path/run> |

## Implementation boundary

Name writable paths, untouched paths, exact architecture nodes, contract/data changes, and composition-root changes. Explain the simplest algorithm and why existing components cannot already satisfy it. List compatibility constraints, rollout order, and a recovery action that preserves user work and data.

Define rollback separately from forward repair: trigger, authorized owner, last reversible point, exact prior code/configuration/data state, and compatibility of effects created after rollout. Bind the rollback rehearsal and post-rollback invariant checks to real project commands in Regression gates. If data effects cannot be reversed safely, name the irreversible boundary and forward-repair procedure; block rollout until its authorization and rehearsal evidence exist.

## Test allocation

Assign behavior/branch tests to unit, feature tests with port fakes to component, real dependency tests to live, and real composition-root use cases to E2E. Include negatives in each covering tier. Write unit/component/live with each feature; write and run E2E last. Apply AGENTS.md section 6 coverage, mutation, and granularity requirements without waivers.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create an **architecture** diagram showing changed and preserved nodes and dependency edges. Create a **sequence** per changed use case with success, dependency failure, and recovery branches. Store, export, embed, inventory, and validate under AGENTS.md section 8.4.

## Regression gates

Bind actual formatter, static checks, affected test commands, and the whole gate to their source definitions. Each binding records absolute working directory, exact command, expected exit/output, baseline, and post-change result. Expected: exit 0, zero new failures, all mapped scenarios present, unit/E2E line and branch coverage 100%, and separate unit/E2E mutation scores 100%. A missing command is blocked with its implementation owner, never a fictional executable. Run the section 8.4 diagram commands too.

## Negative requirements and handoff

Do not widen scope to fix unrelated failures or discard existing changes. Prove invalid input, missing access, boundary values, timeout, cancellation, and malformed dependency responses leave defined state. Record evidence paths, remaining unknowns, review verdict, and the final Diagrams table.
