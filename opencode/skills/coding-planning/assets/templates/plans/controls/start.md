# Start control

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

## Baseline control

Use before the first change and when an approved rebaseline is required. The main session runs this gate; capture existing failures without treating them as new successes.

### Starting-state ledger
| Item | Command | Expected result | Saved evidence |
|---|---|---|---|
| Branch and existing work | `git status --short --branch` | recorded branch and exact pre-existing status | {absolute path} |
| Toolchain | `{version commands}` | exact versions | {path} |
| Whole gate | {every applicable command from delivery-plan Whole gate} | exact exit codes and measured pass/fail counts | {absolute path} |

### Isolation
1. Resolve the plan scratch (`AGENTS.md` section 3.3 Scratch and residue) before changing `TMPDIR`.
2. Point `TMPDIR` and every tool, package, coverage, mutation and bytecode cache the gate uses below the plan scratch.
3. Record the prior environment and configuration values and their restoration commands.
4. Compare `git status --porcelain` before and after the baseline: no added paths or changes. Never assume the starting tree is clean.

### Baseline failure
Stop before changes on a failure or unavailable gate. Record failing command, output path, affected scope, and owner. Include unavailable credentials, cache leakage and a gate that unexpectedly writes tracked files as negative cases. Recovery restores only session-owned configuration/cache effects, then compares the original status and configuration; preserve foreign work.

### Required diagrams

In a plan, the baseline steps (evidence capture → baseline → pass to build, or fail and stop) run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw the same path as a **flowchart**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
Complete each ledger row with an executable command and exact expected result. `{baseline-ledger-check}` → exit `0`, missing rows `0`; `{status-and-config-comparison}` → exit `0`, unintended differences `0`. Record gate commands/results and green/total count; missing evidence fails. These placeholders must be replaced before execution.

---

## Worktree control

Use for code implementation in a named isolated worktree, after approval or explicit direct-implementation authorization. Documents stay in the session's `docs/`, not in the worktree.

### Identity
| Base ref | Branch | Worktree path | Writable scope | Protected scope |
|---|---|---|---|---|
| {commit} | `{type}-{name}` | `{repo}/worktrees/{branch}` | {paths} | {paths} |

### Creation and proof
Record the main session's creation command and authorization. Create from the recorded base; prove branch, HEAD, and worktree location with `git branch --show-current`, `git rev-parse HEAD`, and `git rev-parse --show-toplevel`. Expected outputs equal the identity row exactly, all exit `0`. No write happens on the default branch (`AGENTS.md` section 7.1 Never work on the default branch). Temporary files and caches go to the plan scratch, not the worktree.

### Handover and removal
State the integration commit, ownership evidence, main-session removal command, and `git worktree list` proof. A path collision, dirty existing worktree or base mismatch stops creation/use; never overwrite or force-remove it. Rollback removes only a newly created, owned, verified-clean worktree after main-session authorization; otherwise retain it with the blocking reason. Prove retained work is intact or removed path absent with `test ! -e {absolute path}` → exit `0`.

### Required diagrams

In a plan, the worktree steps (base → authorized worktree → build → integration and removal, with the collision hold) run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw the same path as a **flowchart**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
`{identity-and-scope-check}` → exit `0`, identity mismatches `0`, writes outside writable scope `0`. Replace with the concrete project command. Fail if branch, path, writable scope, or base ref differs; record gates green/total.
