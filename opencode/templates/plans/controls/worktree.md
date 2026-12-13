# Worktree control

Use for code implementation in a named isolated worktree, after approval or explicit direct-implementation authorization. Documents stay in the session's `docs/`, not in the worktree.

## Identity
| Base ref | Branch | Worktree path | Writable scope | Protected scope |
|---|---|---|---|---|
| <commit> | `<type>-<name>` | `<repo>/worktrees/<branch>` | <paths> | <paths> |

## Creation and proof
Record the main session's creation command and authorization. Create from the recorded base; prove branch, HEAD, and worktree location with `git branch --show-current`, `git rev-parse HEAD`, and `git rev-parse --show-toplevel`. Expected outputs equal the identity row exactly, all exit `0`. Never write on the default branch. Route temporary files and caches to the delivery plan's scratch, not the worktree.

## Handover and removal
State the integration commit, ownership evidence, main-session removal command, and `git worktree list` proof. A path collision, dirty existing worktree or base mismatch stops creation/use; never overwrite or force-remove it. Rollback removes only a newly created, owned, verified-clean worktree after main-session authorization; otherwise retain it with the blocking reason. Prove retained work is intact or removed path absent with `test ! -e <absolute path>` → exit `0`.

## Required diagram
Add a **plan** diagram of base → authorized worktree → build → integration/removal, including collision/hold. Source/SVG live in `docs/design/`; use AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
`<identity-and-scope-check>` → exit `0`, identity mismatches `0`, writes outside writable scope `0`. Replace with the concrete project command. Fail if branch, path, writable scope, or base ref differs; record gates green/total.
