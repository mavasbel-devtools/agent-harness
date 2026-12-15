# Baseline control

Use before the first change and when an approved rebaseline is required. The main session runs this gate; capture existing failures without treating them as new successes.

## Starting-state ledger
| Item | Command | Expected result | Saved evidence |
|---|---|---|---|
| Branch and existing work | `git status --short --branch` | recorded branch and exact pre-existing status | {absolute path} |
| Toolchain | `{version commands}` | exact versions | {path} |
| Whole gate | {every applicable command from delivery-plan Whole gate} | exact exit codes and measured pass/fail counts | {absolute path} |

## Isolation
1. Resolve the plan scratch (`AGENTS.md` section 3.3 Scratch and residue) before changing `TMPDIR`.
2. Point `TMPDIR` and every tool, package, coverage, mutation and bytecode cache the gate uses below the plan scratch.
3. Record the prior environment and configuration values and their restoration commands.
4. Compare `git status --porcelain` before and after the baseline: no added paths or changes. Never assume the starting tree is clean.

## Baseline failure
Stop before changes on a failure or unavailable gate. Record failing command, output path, affected scope, and owner. Include unavailable credentials, cache leakage and a gate that unexpectedly writes tracked files as negative cases. Recovery restores only session-owned configuration/cache effects, then compares the original status and configuration; preserve foreign work.

## Required diagrams

In a plan, this control adds the stage **baseline** (evidence capture → baseline → pass to build, or fail and stop) to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw the same path as a **flowchart**.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
Complete each ledger row with an executable command and exact expected result. `{baseline-ledger-check}` → exit `0`, missing rows `0`; `{status-and-config-comparison}` → exit `0`, unintended differences `0`. Record gate commands/results and green/total count; missing evidence fails. These placeholders must be replaced before execution.
