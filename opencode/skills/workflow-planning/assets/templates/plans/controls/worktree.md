# Worktree control

Use for code implementation in a named isolated worktree, after approval or explicit direct-implementation authorization. Documents stay in the session's `docs/`, not in the worktree.

## Identity
| Base ref | Branch | Worktree path | Writable scope | Protected scope |
|---|---|---|---|---|
| {commit} | `{type}-{name}` | `{repo}/worktrees/{branch}` | {paths} | {paths} |

## Creation and proof
Record the main session's creation command and authorization. Create from the recorded base; prove branch, HEAD, and worktree location with `git branch --show-current`, `git rev-parse HEAD`, and `git rev-parse --show-toplevel`. Expected outputs equal the identity row exactly, all exit `0`. No write happens on the default branch (`AGENTS.md` section 7.1 Never work on the default branch). Temporary files and caches go to the plan scratch, not the worktree.

## Handover and removal
State the integration commit, ownership evidence, main-session removal command, and `git worktree list` proof. A path collision, dirty existing worktree or base mismatch stops creation/use; never overwrite or force-remove it. Rollback removes only a newly created, owned, verified-clean worktree after main-session authorization; otherwise retain it with the blocking reason. Prove retained work is intact or removed path absent with `test ! -e {absolute path}` → exit `0`.

## Required diagrams

In a plan, this control adds the stage **worktree** (base → authorized worktree → build → integration and removal, with the collision hold) to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw the same path as a **flowchart**.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
`{identity-and-scope-check}` → exit `0`, identity mismatches `0`, writes outside writable scope `0`. Replace with the concrete project command. Fail if branch, path, writable scope, or base ref differs; record gates green/total.
