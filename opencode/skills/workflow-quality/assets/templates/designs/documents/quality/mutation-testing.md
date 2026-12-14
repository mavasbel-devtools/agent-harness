# Mutation adequacy design

Prove tests detect meaningful changes rather than only executing source lines.

## Mutation trigger and scope

Select for changed production code or a changed mutation setup. Bind exact architecture-assigned source inventories, unit and E2E suites, mutation-tool/version evidence, baseline, operators, and exclusions. Include unloaded files; do not remove difficult code from measurement.

## Run separation and score

Score = (killed + timeout) ÷ (killed + timeout + survived + no coverage). Require 100% separately for unit and E2E. During build mutate changed files with unit tests. At final gate mutate the whole assigned scope with unit alone and E2E alone; never combine their kills. Explain empty denominator handling and prove scope enumeration is nonempty where code exists.

## Mutant disposition

| File:line/operator | Tier | Observed category | Missing assertion or equivalent proof | Corrective test/inline ignore | Rerun evidence |
|---|---|---|---|---|---|
| <mutant> | <unit/E2E> | <survived/no coverage/etc.> | <semantic argument> | <absolute path:line> | <run> |

Every survivor gets a killing test or an inline ignore beside a comment proving semantic equivalence. Explain timeout calibration from measured normal runtime, isolation, worker/resource limits, deterministic replay, and baseline-failure handling. No arbitrary timeouts chosen to inflate kills.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram for inventory → baseline → mutate → classify → improve test/prove equivalence → independent rerun, with failures and stopping conditions. Add an **architecture** diagram showing isolated unit versus E2E mutation executions. Apply AGENTS.md section 8.4 storage/export, embeds, inventory, and gates.

## Adequacy gates

Bind actual baseline, changed-file unit mutation, full unit mutation, full E2E mutation, and report validation commands from inspected project definitions. Record absolute working directory, exact command, definition path:line, scope, expected exit/output. Require exit 0, each separate score 100%, survived/no-coverage count 0 after justified exclusions, and every ignore carrying equivalent proof. Missing commands block execution until implemented. Record section 8.4 diagram gates.

## Negative requirements

Reject merged tier scores, broad ignores, removed source, empty suites, nondeterministic timeout inflation, and silent tool crashes. Test the report gate with a surviving/no-coverage fixture and require nonzero rejection. Retain raw reports, verifier-owned uncertainties, review verdict, and final Diagrams table.
