# Integration control

Use after a green final gate to present merge or pull-request options. Only the main session integrates after the user's choice; do not assume the target branch is named `main`.

## Integration decision
| Method | Source branch | Target | Commit/PR | Approval | Rollback point |
|---|---|---|---|---|---|
| merge / PR | <branch> | <verified target ref> | <id> | <user choice source> | <commit/tag> |

## Pre-integration proof
Record clean worktree, final gate results, changed-path inventory, and no unrelated modifications.

## Post-integration proof
Run the whole gate on the target, verify installed artifacts where applicable, and record the exact target HEAD.

## Conflict and rollback handling
Record exact integration commands, protected/unrelated paths, before/after HEAD, installation/configuration changes and inverse commands. Conflict, dirty target, missing user choice or post-integration failure stops promotion. Main session resolves or aborts only the owned integration after authorization; do not reset foreign work. For an already shared commit, propose an explicit revert/recovery action and get authorization. Re-run the target Whole gate and source/installed/configuration checks after recovery; a PR is not a claim of merged target verification.

## Required diagram
Create a **plan** diagram showing source verification, user choice, merge/PR, target gate and rollback/hold. Source/SVG live in `docs/design/`; use AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
`<pre-integration-check>` → exit `0`, unrelated/ambiguous changes `0`, final gates green; `<choice-check>` → exit `0`, recorded user choice matches action. Run each target Whole-gate command with its recorded expected exit/output; `<target-identity-check>` → exit `0`, HEAD equals recorded target result. Record green/total; missing access or any new failure blocks closure.
