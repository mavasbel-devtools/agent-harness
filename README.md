# agent-harness

The versioned source of the OpenCode agent rules and skills on this machine. The installed copies are never edited by hand: change the files here, commit, then run `install.sh`.

## Contents

| Repository path | Installed as | Purpose |
|---|---|---|
| `opencode/AGENTS.md` | `{config}/AGENTS.md` | Rules every agent and subagent follows |
| `opencode/agents/plan.md` | `{config}/agents/plan.md` | The plan agent: design, scenarios, review rounds, plans, approval |
| `opencode/agents/build.md` | `{config}/agents/build.md` | The build agent: executes an approved plan |
| `opencode/skills/drawio-design/SKILL.md` | `{config}/skills/drawio-design/SKILL.md` | Skill: draw.io diagrams through the drawio MCP and CLI |
| `opencode/skills/obsidian-docs/SKILL.md` | `{config}/skills/obsidian-docs/SKILL.md` | Skill: the `docs/` Obsidian vault and review rounds |
| `install.sh` | — | Copies every file under `opencode/` into `{config}`, replacing what is there |
| `uninstall.sh` | — | Deletes those files from `{config}` again |
| `tests/test.sh` | — | Tests both scripts against a throw-away config directory |

`{config}` is `${XDG_CONFIG_HOME:-$HOME/.config}/opencode`, the global config directory OpenCode reads ([packages/util/src/global-roots.ts](https://github.com/anomalyco/opencode/blob/dev/packages/util/src/global-roots.ts)).

## Prerequisites

- OpenCode installed and started once, so `{config}` exists.
- A POSIX `sh`, `find`, `cmp`, `sed` (macOS and Linux have them).

## Install

```sh
sh install.sh
```

- Prints `installed {path}` per file. Each file is written to `{path}.harness-tmp` and renamed, so an interrupted install never leaves a half-written file.
- Exits 1, changing nothing, when `{config}` is missing.
- Exits 1, changing nothing, when the block below `<!-- TOOL-MANAGED BLOCK -->` in the installed `AGENTS.md` differs from the repository copy. That block belongs to other tools (for example Context7); copy their change into `opencode/AGENTS.md` and run again.
- Files in `{config}` that are not in `opencode/` (for example `opencode.jsonc`) are never touched.
- Restart OpenCode afterwards; it reads rules, agents and skills at start.

## Uninstall

```sh
sh uninstall.sh
```

- Deletes every installed file that still equals its repository copy and prints `removed {path}`; removes the skill folders once empty. `agents/` and `{config}` itself stay.
- A file edited after the install is kept and named on stderr, and the script exits 1.
- Without `agents/plan.md` and `agents/build.md`, OpenCode falls back to its built-in plan and build agents.

## Test

```sh
sh tests/test.sh
```

Prints one `ok - …` line per check (19) and exits 0, or prints `FAIL - …` and exits 1. It sets `XDG_CONFIG_HOME` to a temporary directory and deletes it at the end; the real config is never touched. Run it with `sh`: zsh does not split unquoted variables.

## Not included

- `opencode.jsonc` (holds credentials and machine-specific MCP entries).
- The `obs` zsh function used by skill `obsidian-docs`; the skill also covers registering a vault without it.
