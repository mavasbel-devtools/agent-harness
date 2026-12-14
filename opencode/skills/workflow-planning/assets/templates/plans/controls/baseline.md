# Baseline control

Use before the first change and when an approved rebaseline is required. The main session runs this gate; capture existing failures without treating them as new successes.

## Starting-state ledger
| Item | Command | Expected result | Saved evidence |
|---|---|---|---|
| Branch and existing work | `git status --short --branch` | recorded branch and exact pre-existing status | <absolute path> |
| Toolchain | `<version commands>` | exact versions | <path> |
| Whole gate | <every applicable command from delivery-plan Whole gate> | exact exit codes and measured pass/fail counts | <absolute path> |

## Isolation
Resolve session scratch before changing `TMPDIR`. Set `TMPDIR` and every tool, package, coverage, mutation, and bytecode cache used by the gate below scratch. Record prior environment/configuration values and restoration commands. Compare `git status --porcelain` before and after: no additional paths or changes, rather than assuming the user's starting tree is clean.

## Baseline failure
Stop before changes on a failure or unavailable gate. Record failing command, output path, affected scope, and owner. Include unavailable credentials, cache leakage and a gate that unexpectedly writes tracked files as negative cases. Recovery restores only session-owned configuration/cache effects, then compares the original status and configuration; preserve foreign work.

## Required diagram
In the delivery plan, use a **plan** diagram showing evidence capture → baseline → pass/build or fail/stop. Store source/SVG in `docs/design/`; apply AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
Complete each ledger row with an executable command and exact expected result. `<baseline-ledger-check>` → exit `0`, missing rows `0`; `<status-and-config-comparison>` → exit `0`, unintended differences `0`. Record gate commands/results and green/total count; missing evidence fails. These placeholders must be replaced before execution.
