# agent-harness

The versioned source of the OpenCode agent rules and skills on this machine. The installed copies are never edited by hand: change the files here, commit, then run `install.sh`.

## Contents

| Repository path | Installed as | Purpose |
|---|---|---|
| `opencode/AGENTS.md` | `{config}/AGENTS.md` | Rules every agent and subagent follows |
| `opencode/agents/workflow-planner.md` | `{config}/agents/workflow-planner.md` | Planning, skill selection, review and handoff |
| `opencode/agents/workflow-builder.md` | `{config}/agents/workflow-builder.md` | Approved-scope execution and verification |
| `opencode/skills/drawio-design/SKILL.md` | `{config}/skills/drawio-design/SKILL.md` | Skill: draw.io diagrams through the drawio MCP and CLI |
| `opencode/skills/workflow-*/` | `{config}/skills/workflow-*/` | Fourteen skills: methods plus the templates each one owns |
| `opencode/managed/dependencies.md` | `{config}/managed/dependencies.md` | Installed workflow prerequisites and runtime trust boundary |
| `dependencies/` | `{config}/.agent-harness-dependencies/` | Pinned UI/UX initializer and drawio MCP runtime; see its README |
| `tools/manage_workflow_agents.py` | — | Comment-preserving JSONC management and private restoration state |
| `tools/manage_framework_assets.py` | — | Ownership check and guarded copy for the fourteen `workflow-*` skill folders |
| `install.sh` | — | Copies every file under `opencode/` except `.DS_Store` into `{config}` and records them in `{config}/.agent-harness-installed`. Ordinary files are replaced; the `workflow-*` skill folders are copied only when every installed file there is still the harness's own copy, otherwise the install stops before changing anything |
| `uninstall.sh` | — | Deletes those files from `{config}` again |
| `tests/test.sh` | — | Tests both scripts against a throw-away config directory |

`{config}` is `${XDG_CONFIG_HOME:-$HOME/.config}/opencode`, the global config directory OpenCode reads ([packages/util/src/global-roots.ts](https://github.com/anomalyco/opencode/blob/dev/packages/util/src/global-roots.ts)).

## Prerequisites

- OpenCode installed and started once, so `{config}` exists.
- A POSIX `sh`, `find`, `cmp`, `sed` and `shasum` or `sha256sum` (macOS and Linux have them; tested with macOS `/bin/sh` and `dash`, see Test).
- Python 3.9 or newer and Node.js 20 or newer with npm. The locked dependency graph requires Node 20 even though drawio alone accepts older Node releases.
- **Plannotator must be installed.** Its `annotate --help` must advertise `--gate`, `--json`, and `--result-file`. The harness does not install or update the standalone binary. Use the [official installation instructions](https://github.com/backnotprop/plannotator#install).
- **draw.io Desktop CLI must be installed** for SVG/PNG exports; the MCP package does not provide it. Use the [official desktop distribution](https://github.com/jgraph/drawio-desktop/releases).

The normal installation checks these review/export prerequisites without opening review sessions. It never uses a host package manager or changes a preexisting global CLI installation.

## Install

```sh
sh install.sh
```

Normal installation provisions the packages locked in `dependencies/package-lock.json`, runs the actual UI/UX CLI initializer in isolation, and publishes only `ui-ux-pro-max`. It does not publish the initializer's six sibling skills. Network access is required for initial package resolution; an intact managed installation is checked offline on repeat runs. See `dependencies/README.md` for provenance and limits.

The skill destination defaults to `$HOME/.opencode/skills/ui-ux-pro-max`; set `AGENT_HARNESS_UI_SKILL_DIR` to an absolute alternate path. Matching preexisting skill files are adopted without removal ownership; differing or incomplete existing skills block rather than being overwritten. Existing drawio server configuration is preserved. When absent, a harness-owned entry points directly to the pinned local runtime and is disabled until enabled for diagram work.

`sh install.sh --assets-only` explicitly skips dependency provisioning for offline asset-only updates and isolated installer tests; it does not prove that review/diagram dependencies are ready. To check readiness, run `python3 tools/manage_dependencies.py doctor --config-dir "${XDG_CONFIG_HOME:-$HOME/.config}/opencode"`.

- Prints `installed {path}` per file. Each file is written to `{path}.harness-tmp` and renamed, so an interrupted install never leaves a half-written file in place; it may leave a `{path}.harness-tmp`, which the next install replaces and `uninstall.sh` deletes.
- Writes `{sha256}  {path}` per installed file to `{config}/.agent-harness-installed`, the digest of the installed copy. A file an earlier install copied that the repository no longer has (for example a renamed skill) is deleted, with its empty folders, and printed as `removed {path} (no longer in the repository)`; if it was edited after that install it is kept, stays listed, and the script exits 1.
- The list is updated before copying, keeping the earlier entries, so after an aborted install every file is listed with the digest of whichever copy it holds; the next complete install writes the exact list. A file that existed before the first install and that the aborted run had not reached yet keeps its own content; `uninstall.sh` then keeps it as edited and exits 1 until a complete install has run.
- Exits 1 with a message if a copy does not equal its source afterwards.
- A list entry that is empty, absolute or has a `..` path component is skipped with a message: neither script ever deletes outside `{config}`.
- Exits 1, changing nothing, when `{config}` is missing.
- Exits 1, changing nothing, when the block below `<!-- TOOL-MANAGED BLOCK -->` in the installed `AGENTS.md` differs from the repository copy. That block belongs to other tools (for example Context7); copy their change into `opencode/AGENTS.md` and run again.
- Preserves unrelated `opencode.jsonc` fields/comments. Fresh installation sets `default_agent` to `workflow-planner` and disables built-in plan/build agents. Private restoration state records original and installed owned values. Preflight rejects changed owned values before asset copying; unrelated edits are retained. Legacy state migration verifies its hashes and retains historical restoration evidence rather than deleting it. Explicitly released fields remain user-owned; see Configuration ownership and recovery.
- No restart is needed: OpenCode applies a changed global `AGENTS.md` before the next model request ([Instructions, Updates](https://opencode.ai/docs/instructions#updates)) and reloads agents and skills when their files change.

## Uninstall

```sh
sh uninstall.sh
```

- Deletes every file listed in `{config}/.agent-harness-installed` whose digest still equals a listed one (so a `git pull` without reinstalling does not matter), any leftover `{config}/.agent-harness-installed.harness-tmp`, any leftover `{path}.harness-tmp`, and the skill folders once empty, printing `removed {path}`; then deletes the list. Files that existed before the first install (for example `AGENTS.md`) were replaced without a backup; uninstall deletes them too, including the tool-managed block of `AGENTS.md`. `skills/`, `agents/` and `{config}` itself stay. An unsafe list entry (empty, absolute or with a `..` path component) is skipped and makes the script exit 1.
- Preflights installed files, owned configuration and dependency artifacts before removal. A modified owned file/value blocks the operation; the list and installation are preserved for investigation.
- Without the list (never installed), it prints that and exits 0.
- Restores owned configuration fields, preserving unrelated edits, and removes only dependency artifacts the harness created whose digests still match. Adopted skills, existing MCP checkouts, global CLIs, Desktop and Plannotator survive. Without unrelated edits or explicit ownership release, configuration restoration is byte-for-byte.

## Configuration ownership and recovery

The helper owns only its declared fields, not the whole JSONC document. Installation and removal preflight that ownership. Other programs must not write the same configuration concurrently with an operation; the helper's lock coordinates harness operations, not arbitrary editors.

If both formerly managed built-in `disabled` fields were deliberately removed, the operator can explicitly relinquish them while preserving their historical restoration evidence:

```sh
python3 tools/manage_workflow_agents.py release-absent-builtins \
  --config "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.jsonc" \
  --state "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/.agent-harness-workflow-state.json"
```

This action changes private ownership state only. Both fields must be absent, the other owned fields must match, and legacy hashes must validate. Subsequent install/uninstall leaves the released fields untouched, including later custom values. It is not a general drift override.

Apply and restore persist a private transaction journal before changing configuration. If interrupted, preserve the state, lock and any atomic-write evidence. After the original process has exited, run:

```sh
python3 tools/manage_workflow_agents.py recover \
  --config "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.jsonc" \
  --state "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/.agent-harness-workflow-state.json"
```

Recovery completes only the already-recorded operation and only when the configuration matches a recorded before/after image. It proves a recorded lock owner's PID no longer exists before replacing that lock. A live/unverifiable owner, unknown edit, corrupted journal or unfinished atomic file blocks recovery for manual inspection. Do not delete evidence to bypass the check or publish its contents: private state can contain original configuration secrets. The shell asset-copy phase remains per-file recoverable, not whole-installation atomic.

## Test

```sh
sh tests/test.sh
TEST_SHELL=dash sh tests/test.sh   # both scripts under dash
PATH=/usr/bin:/bin sh tests/test.sh   # shasum instead of sha256sum (macOS)
sh tests/test-tiers.sh unit
sh tests/test-tiers.sh component
sh tests/test-tiers.sh live
sh tests/test-tiers.sh e2e
sh tests/test-tiers.sh mutation
sh tests/test-tiers.sh            # every tier; live/E2E require network and host tools
sh tests/test-templates.sh
sh tests/test-dependencies.sh
DEPENDENCIES_LIVE=1 sh tests/test-dependencies.sh
```

Installer smoke tests explicitly use asset-only mode in a temporary configuration directory. The default dependency test run reports live/E2E skips; `DEPENDENCIES_LIVE=1` exercises pinned packages, the real UI/UX CLI and full normal installer/uninstaller composition in isolation. Failures exit nonzero. The template gate checks exact inventory, per-file semantic contracts and source/export correspondence, with planted negative controls. These checks are not a substitute for substantive per-file review. Existing mutation smoke scripts exercise a small fixed mutant set; they do not establish exhaustive mutation coverage.

## Not included

- Credentials and unrelated machine-specific MCP configuration.
- The OpenCode plugin that provides the `session-id` tool required by `AGENTS.md` 9.1; it is not part of OpenCode.
- Automatic installation of host runtimes, draw.io Desktop, or Plannotator; these are checked prerequisites, not silently installed applications.

## Skill-first workflow

| Layer | Owns |
|---|---|
| `AGENTS.md` | Universal rules, stated once |
| `workflow-planner` and `workflow-builder` profiles | Phase order and handoffs |
| `workflow-planning` skill | Selection, delivery plan, review rounds, handoff and plan changes |
| Thirteen domain skills | Specialist methods, each pointing to its own templates |

Every request loads `workflow-planning`. Its selection table (`assets/templates/plans/selection-matrix.md`) maps the observed change to the skills and artifacts it needs; the agent loads only those skills and reads only the templates they point to. OpenCode's skill tool returns the skill's folder and does not load supporting files automatically ([skills documentation](https://opencode.ai/docs/skills)).

Each template lives once, under its owning skill. There is no top-level template folder. Plans that were approved against the old `{config}/templates/` paths are not migrated automatically: finish them against the earlier install or replan them.

The repository checks are structural: template inventory and required sections, diagram source/export pairs, installer ownership and source-to-installed equality. They do not certify that a design is correct; that is the job of review.
