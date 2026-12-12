# agent-harness

The versioned source of the OpenCode agent rules and skills on this machine. The installed copies are never edited by hand: change the files here, commit, then run `install.sh`.

## Contents

| Repository path | Installed as | Purpose |
|---|---|---|
| `opencode/AGENTS.md` | `{config}/AGENTS.md` | Rules every agent and subagent follows |
| `opencode/agents/workflow-planner.md` | `{config}/agents/workflow-planner.md` | The planner: template selection, design, scenarios, reviews and approval |
| `opencode/agents/workflow-builder.md` | `{config}/agents/workflow-builder.md` | The builder: approved-plan execution and gates |
| `opencode/managed/workflow-agents.jsonc` | managed by `tools/manage_workflow_agents.py` | Makes `workflow-planner` the default and disables built-in plan/build agents |
| `opencode/skills/drawio-design/SKILL.md` | `{config}/skills/drawio-design/SKILL.md` | Skill: draw.io diagrams through the drawio MCP and CLI |
| `opencode/templates/` | `{config}/templates/` | Reusable design, scenario, plan and draw.io template library |
| `install.sh` | — | Copies every file under `opencode/` except `.DS_Store` into `{config}`, replacing what is there, and records them in `{config}/.agent-harness-installed` |
| `uninstall.sh` | — | Deletes those files from `{config}` again |
| `tests/test.sh` | — | Tests both scripts against a throw-away config directory |

`{config}` is `${XDG_CONFIG_HOME:-$HOME/.config}/opencode`, the global config directory OpenCode reads ([packages/util/src/global-roots.ts](https://github.com/anomalyco/opencode/blob/dev/packages/util/src/global-roots.ts)).

## Prerequisites

- OpenCode installed and started once, so `{config}` exists.
- A POSIX `sh`, `find`, `cmp`, `sed` and `shasum` or `sha256sum` (macOS and Linux have them; tested with macOS `/bin/sh` and `dash`, see Test).
- Python 3.9 or newer. The installer uses only its standard library to update JSONC configuration safely.

## Install

```sh
sh install.sh
```

- Prints `installed {path}` per file. Each file is written to `{path}.harness-tmp` and renamed, so an interrupted install never leaves a half-written file in place; it may leave a `{path}.harness-tmp`, which the next install replaces and `uninstall.sh` deletes.
- Writes `{sha256}  {path}` per installed file to `{config}/.agent-harness-installed`, the digest of the installed copy. A file an earlier install copied that the repository no longer has (for example a renamed skill) is deleted, with its empty folders, and printed as `removed {path} (no longer in the repository)`; if it was edited after that install it is kept, stays listed, and the script exits 1.
- The list is updated before copying, keeping the earlier entries, so after an aborted install every file is listed with the digest of whichever copy it holds; the next complete install writes the exact list. A file that existed before the first install and that the aborted run had not reached yet keeps its own content; `uninstall.sh` then keeps it as edited and exits 1 until a complete install has run.
- Exits 1 with a message if a copy does not equal its source afterwards.
- A list entry that is empty, absolute or has a `..` path component is skipped with a message: neither script ever deletes outside `{config}`.
- Exits 1, changing nothing, when `{config}` is missing.
- Exits 1, changing nothing, when the block below `<!-- TOOL-MANAGED BLOCK -->` in the installed `AGENTS.md` differs from the repository copy. That block belongs to other tools (for example Context7); copy their change into `opencode/AGENTS.md` and run again.
- Preserves unrelated JSONC fields and comments in `{config}/opencode.jsonc`, sets `default_agent` to `workflow-planner`, and disables built-in `plan` and `build`. It records the exact prior document in mode-600 `{config}/.agent-harness-workflow-state.json`; a changed configuration stops a reinstall rather than being overwritten.
- No restart is needed: OpenCode applies a changed global `AGENTS.md` before the next model request ([Instructions, Updates](https://opencode.ai/docs/instructions#updates)) and reloads agents and skills when their files change.

## Uninstall

```sh
sh uninstall.sh
```

- Deletes every file listed in `{config}/.agent-harness-installed` whose digest still equals a listed one (so a `git pull` without reinstalling does not matter), any leftover `{config}/.agent-harness-installed.harness-tmp`, any leftover `{path}.harness-tmp`, and the skill folders once empty, printing `removed {path}`; then deletes the list. Files that existed before the first install (for example `AGENTS.md`) were replaced without a backup; uninstall deletes them too, including the tool-managed block of `AGENTS.md`. `skills/`, `agents/` and `{config}` itself stay. An unsafe list entry (empty, absolute or with a `..` path component) is skipped and makes the script exit 1.
- A file edited after the install is kept and named on stderr, the list is kept, and the script exits 1.
- Without the list (never installed), it prints that and exits 0.
- Restores the exact prior `opencode.jsonc` when the installed document is unchanged, then removes its mode-600 configuration state. A changed configuration is preserved and makes uninstall exit 1.

## Test

```sh
sh tests/test.sh
TEST_SHELL=dash sh tests/test.sh   # both scripts under dash
PATH=/usr/bin:/bin sh tests/test.sh   # shasum instead of sha256sum (macOS)
sh tests/test-tiers.sh                # unit, component, live, E2E and mutation
```

Prints one `ok - …` line per check and exits 0, or prints `FAIL - …` and exits 1. It copies the scripts, tools and `opencode/`, sets `XDG_CONFIG_HOME` into a temporary directory, and deletes it at the end; the real config is never touched. Run it with `sh`: zsh does not split unquoted variables.

## Not included

- Credentials and machine-specific MCP entries. The JSONC lifecycle changes only the workflow-agent values documented above.
- The OpenCode plugin that provides the `session-id` tool required by `AGENTS.md` 9.1; it is not part of OpenCode.
- The drawio MCP server and the draw.io desktop CLI used by skill `drawio-design`.

## Templates

Installed templates live under `{config}/templates/`. Start with `plans/selection-matrix.md`, select only templates whose trigger applies, copy them into the target repository's `docs/` tree, and replace every angle-bracket field with evidence. `workflow-planner` selects and populates templates; `workflow-builder` verifies their selected artifacts before implementation.
