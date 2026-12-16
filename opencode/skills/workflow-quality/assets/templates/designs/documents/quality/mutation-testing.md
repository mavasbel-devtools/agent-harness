# Mutation adequacy design

Prove tests detect meaningful changes rather than only executing source lines.

## Mutation trigger and scope

Select for changed production code or a changed mutation setup. Bind exact architecture-assigned source inventories, the unit and component suites, mutation-tool/version evidence, baseline, operators, and exclusions. Include unloaded files; do not remove difficult code from measurement.

## Run separation and score

Score = (killed + timeout) ÷ (killed + timeout + survived + no coverage). Require 100% with the unit and component suites together as the killing tests. During build mutate changed files. At final gate mutate the whole assigned scope. E2E has no mutation gate (`AGENTS.md` section 6 Code). Explain empty denominator handling and prove scope enumeration is nonempty where code exists.

## Mutant disposition

| File:line/operator | Tier | Observed category | Missing assertion or equivalent proof | Corrective test/`# pragma: no mutate` marker | Rerun evidence |
|---|---|---|---|---|---|
| {mutant} | {unit/component} | {survived/no coverage/etc.} | {semantic argument} | {absolute path:line} | {run} |

Every survivor gets a killing test or an inline `# pragma: no mutate` marker whose comment names the operator and proves semantic equivalence. Explain timeout calibration from measured normal runtime, isolation, worker/resource limits, deterministic replay, and baseline-failure handling. No arbitrary timeouts chosen to inflate kills.

## Required diagrams

Create a **flowchart** main diagram for inventory → baseline → mutate → classify → improve test/prove equivalence → independent rerun, with failures and stopping conditions. Add an **architecture** diagram showing the source scope and the unit and component suites that run against each mutant.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Adequacy gates

Bind actual baseline, changed-file mutation, full-scope mutation, and report validation commands from inspected project definitions. Record absolute working directory, exact command, definition path:line, scope, expected exit/output. Require exit 0, score 100%, survived/no-coverage count 0 after justified exclusions, and every `# pragma: no mutate` marker naming its operator and carrying equivalence proof. Missing commands block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Reject merged tier scores, broad ignores, removed source, empty suites, nondeterministic timeout inflation, and silent tool crashes. Test the report gate with a surviving/no-coverage fixture and require nonzero rejection. Retain raw reports, verifier-owned uncertainties, review verdict, and final Diagrams table.
