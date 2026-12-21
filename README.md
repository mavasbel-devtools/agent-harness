# agent-harness

The versioned source of the OpenCode agent rules, profiles and skills on this machine. Never edit the installed copies by hand: change the files here, commit, then run `install.sh`.

`{config}` below is `${XDG_CONFIG_HOME:-$HOME/.config}/opencode`, the global config directory OpenCode reads ([packages/util/src/global-roots.ts](https://github.com/anomalyco/opencode/blob/dev/packages/util/src/global-roots.ts)).

## Contents

| Repository path | Installed under `{config}` as | Purpose |
|---|---|---|
| `opencode/AGENTS.md` | `AGENTS.md` | Rules every agent and subagent follows; its "Owners and skills" section says who owns what |
| `opencode/agents/coding-planner.md` | `agents/coding-planner.md` | Planner profile: designs, plan, review rounds and handoff; may edit only `docs/`, `~/.opencode/plan/` and scratch |
| `opencode/agents/coding-builder.md` | `agents/coding-builder.md` | Builder profile: executes an approved plan and runs the whole gate |
| `opencode/skills/coding-*/` | `skills/coding-*/` | Fifteen skills: methods plus the templates each one owns |
| `opencode/managed/dependencies.md` | `managed/dependencies.md` | The workflow prerequisites and the runtime trust boundary |
| `dependencies/package.json`, `dependencies/package-lock.json` | not copied; `provision` builds `.agent-harness-dependencies/` from them | Pinned UI/UX initializer and drawio MCP runtime ([dependencies/README.md](dependencies/README.md)) |
| `dependencies/python-dev-runtime.txt`, `dependencies/python-dev-tools.txt` | not installed | Hash-locked development tools for the coverage, static and mutation tiers |
| `tools/manage_dependencies.py` | not installed | Provisions, checks and removes the pinned dependencies; `doctor` checks prerequisites |
| `tools/manage_framework_assets.py`, `tools/framework_assets/` | not installed | Ownership check and guarded copy for the fifteen `coding-*` skill folders |
| `tools/manage_workflow_agents.py` | not installed | Applies and restores the owned `opencode.jsonc` fields, keeping comments, with private restoration state |
| `tools/common/` | not installed | Ports and adapters shared by the tools |
| `tools/consistency/`, `tests/test_consistency.py` | not installed | Consistency checker for the rule, skill and template text |
| `install.sh`, `uninstall.sh` | not installed | Install and uninstall; see Install and Uninstall |
| `tests/` | not installed | Test runners, test tiers and template contracts; see Test |
| `pyproject.toml` | not installed | Ruff and mypy settings, targeting the Python 3.9 runtime |

## How the components connect

![Architecture: agent-harness](diagrams/harness-architecture.drawio.svg)

The diagram is the C4 container view of one request. `AGENTS.md` is loaded by every profile and subagent; `coding-planner` loads `coding-planning` first; `coding-planning` decides the applicable rows of its selection matrix, loads the selected domain skills, and fills the templates those skills own. Domain skills request diagrams from `coding-diagrams`, whose template folder holds the 14 diagram kinds. The planner records the delivery plan and its approval, then the builder executes the approved plan in a worktree, runs the whole gate, integrates, installs and closes the session record.

The lifecycle view below shows the same flow in execution order. Arrows that turn upward continue at the top of the next column.

![Architecture: request lifecycle](diagrams/harness-request-lifecycle.drawio.svg)

### Skill and template ownership

Each skill owns every template it uses under `opencode/skills/{skill}/assets/templates/`; there is no top-level template directory. "Called / used by" lists the explicit callers in the profiles, skills and `AGENTS.md`; the selection matrix of `coding-planning` chooses the applicable domain skills for each request.

| Skill | Called / used by | Owns under `assets/templates/` |
|---|---|---|
| `coding-planning` | Loaded first by `coding-planner` and `coding-builder`; loaded for every request by `AGENTS.md`; proposals from `coding-retrospective` | `plans/selection-matrix.md`, `plans/delivery-plan.md`, 11 `plans/controls/` files (baseline, worktree, test-and-quality-gates, e2e-gate, mutation-gate, rollout-and-rollback, plan-change, integration, residue, session-close, review-rounds), `plans/extensions/feature-delivery.md` |
| `coding-data` | Selected by `coding-planning`; input authority for `coding-interfaces`, `coding-privacy`, `coding-reliability` and `coding-security`; gets diagrams from `coding-diagrams` | `designs/documents/foundation/data-lifecycle.md`, `data-model.md`; `designs/documents/governance/migration.md`; `designs/scenarios/data/data-integrity-cases.md`, `migration-cases.md`; `plans/extensions/data-migration.md` |
| `coding-decisions` | Selected by `coding-planning`; review through `coding-planning`; diagrams from `coding-diagrams` | `designs/documents/governance/adr.md`, `rfc.md` |
| `coding-diagrams` | Requested for diagrams by every domain skill, `coding-planning` and `coding-retrospective`; owns `scripts/box_check.py` | `designs/diagrams/README.md` and the 14 template pairs `{kind}.drawio` + `{kind}.drawio.svg` |
| `coding-experience` | Selected by `coding-planning`; loads `ui-ux-pro-max`; diagrams from `coding-diagrams` | `designs/documents/experience/{ui-ux-design,design-system,accessibility,screen-spec,component-spec,content-design}.md`; `designs/scenarios/experience/{ui-interaction-cases,accessibility-cases,visual-regression-cases}.md`; `plans/extensions/ui-ux-delivery.md` |
| `coding-foundation` | Selected by `coding-planning`; diagrams from `coding-diagrams` | `designs/documents/foundation/{product-tree,architecture-tree,code-change,component-design}.md` |
| `coding-interfaces` | Selected by `coding-planning`; uses `coding-data`; diagrams from `coding-diagrams` | `designs/documents/api/{cli-contract,file-format-contract,graphql-contract}.md`, `event-api.asyncapi.yaml`, `http-api.openapi.yaml`, `graphql-schema.graphql`; `designs/documents/foundation/interface-contract.md`; `designs/scenarios/contracts/{api-conformance-cases,contract-test-cases,graphql-conformance-cases}.md`; `plans/extensions/api-change.md` |
| `coding-knowledge` | Selected by `coding-planning`; diagrams from `coding-diagrams` | `designs/documents/foundation/non-code-design.md`; `designs/documents/knowledge/{readme,user-guide,contributing,reference-capture,research,session-record}.md`; `plans/extensions/{documentation-only,research-prototype}.md` |
| `coding-operations` | Selected by `coding-planning`; uses `coding-data`; diagrams from `coding-diagrams` | `designs/documents/operations/{operations,operator-runbook,issue-root-cause,incident-postmortem,release-notes}.md`; `designs/scenarios/operations/incident-drill-cases.md`; `plans/extensions/{incident-remediation,release-deployment}.md` |
| `coding-privacy` | Selected by `coding-planning`; uses `coding-data` and `coding-security`; diagrams from `coding-diagrams` | `designs/documents/governance/privacy.md`; `designs/scenarios/trust/privacy-cases.md`; `plans/extensions/privacy-change.md` |
| `coding-quality` | Selected by `coding-planning`; `coding-planning` links its measurement method in the test-and-quality-gates control; diagrams from `coding-diagrams` | `designs/documents/foundation/quality-scenarios.md`; `designs/documents/quality/{test-strategy,test-matrix,e2e-test-design,mutation-testing}.md`; `designs/scenarios/functional/{feature,scenario-outline}.md`; `designs/scenarios/operations/table-driven-cases.md`; `designs/scenarios/quality/mutation-killing-cases.md`; `designs/scenarios/tiers/{unit-test-cases,component-test-cases,live-test-cases,e2e-use-case,e2e-negative-cases}.md` |
| `coding-reliability` | Selected by `coding-planning`; uses `coding-data` and `coding-operations`; diagrams from `coding-diagrams` | `designs/documents/quality/{resilience,performance}.md`; `designs/scenarios/quality/{resilience,performance}-cases.md`; `plans/extensions/{resilience-change,performance-change}.md` |
| `coding-retrospective` | Selected by `coding-planning`; hands each proposal back to `coding-planning`; diagrams from `coding-diagrams`; owns `scripts/snapshot.py` | `designs/documents/knowledge/retrospective-report.md` |
| `coding-security` | Selected by `coding-planning`; uses `coding-interfaces` and `coding-data`; diagrams from `coding-diagrams` | `designs/documents/governance/security.md`; `designs/scenarios/trust/security-abuse-cases.md`; `plans/extensions/security-remediation.md` |
| `coding-upgrades` | Selected by `coding-planning`; diagrams from `coding-diagrams` | `plans/extensions/{dependency-upgrade,deprecation-removal}.md` |

All paths in the last column are relative to `opencode/skills/{skill}/assets/templates/`. The template gate counts 94 template files plus the 14 diagram source/export pairs.


## Prerequisites

- OpenCode installed and started once, so `{config}` exists.
- A POSIX `sh`, `find`, `cmp`, `sed` and `shasum` or `sha256sum` (macOS and Linux have them; tested with macOS `/bin/sh` and `dash`, see Test).
- Python 3.9 or newer, and Node.js 20 or newer with npm. The locked dependency graph needs Node 20, although drawio alone accepts older releases.
- Plannotator and the draw.io Desktop CLI, as `opencode/managed/dependencies.md` states. The harness checks them and never installs or updates them.

## Install

```sh
sh install.sh
sh install.sh --assets-only
```

`install.sh` runs these steps in order and stops at the first failure with a nonzero exit (2 for a wrong argument):

1. **Checks before any change.** Exits 1 when `{config}` is missing. The framework guard checks that every installed file in the `coding-*` skill folders is still the harness's own copy. The block below `<!-- TOOL-MANAGED BLOCK -->` in the installed `AGENTS.md` must equal the repository copy; that block belongs to other tools (for example Context7), so copy their change into `opencode/AGENTS.md` and run again. `manage_workflow_agents.py check` confirms that the owned configuration values are unchanged. A failed check changes nothing.
2. **Dependencies** (skipped with `--assets-only`). `manage_dependencies.py doctor` must report every prerequisite ready; then `provision` installs the packages locked in `dependencies/package-lock.json`, runs the UI/UX initializer in isolation and publishes only `ui-ux-pro-max`, by default to `$HOME/.opencode/skills/ui-ux-pro-max` (set `AGENT_HARNESS_UI_SKILL_DIR` to another absolute path). Network access is needed for the first resolution; an intact installation is checked offline on repeat runs. Details: [dependencies/README.md](dependencies/README.md).
3. **List.** Before copying, the script adds `{sha256}  {path}` for every file under `opencode/` except `.DS_Store` to `{config}/.agent-harness-installed`, keeping the earlier entries. After an aborted install every file is therefore listed with the digest of whichever copy it holds.
4. **Copy.** Each file is written to `{path}.harness-tmp` and renamed, so an interrupted install never leaves a half-written file; a leftover `{path}.harness-tmp` is replaced by the next install and deleted by `uninstall.sh`. The `coding-*` skill folders are copied through the framework guard. Every copy is compared with its source and printed as `installed {path}`.
5. **Dropped files.** A file an earlier install copied that the repository no longer has is deleted with its empty folders and printed as `removed {path} (no longer in the repository)`. If it was edited after that install, it is kept and stays listed, and the script exits 1 before the configuration step.
6. **Final list.** The list is rewritten to hold exactly the installed files and any kept dropped files.
7. **Configuration.** `manage_workflow_agents.py apply` keeps unrelated `opencode.jsonc` fields and comments and sets `default_agent` to `coding-planner`; built-in `plan` and `build` agents stay enabled. A normal install also adds a harness-owned drawio MCP entry, disabled, when none exists; an existing entry is kept. See Configuration ownership and recovery.

`--assets-only` skips step 2 for offline asset updates and isolated installer tests. It does not prove that the review and diagram tools are ready; check them with `python3 tools/manage_dependencies.py doctor --config-dir "${XDG_CONFIG_HOME:-$HOME/.config}/opencode"`.

A list entry that is empty, absolute or has a `..` component is skipped with a message: neither script deletes anything outside `{config}`. No restart is needed: OpenCode applies a changed global `AGENTS.md` before the next model request ([Instructions, Updates](https://opencode.ai/docs/instructions#updates)) and reloads agents and skills when their files change.

## Uninstall

```sh
sh uninstall.sh
```

1. Without `{config}/.agent-harness-installed` (never installed) it deletes a leftover `.agent-harness-installed.harness-tmp`, says there is nothing to remove and exits 0.
2. **Preflight.** If any listed file was edited after the install, or an entry is unsafe, the script names it and exits 1 before removing anything; the list and the installation stay for investigation. A file counts as unedited when its digest equals any of its listed digests, so a `git pull` without reinstalling does not matter. Then the owned configuration values and, when present, the dependency artifacts are checked.
3. **Restore.** `manage_workflow_agents.py restore` returns the owned configuration fields to their recorded originals and keeps unrelated edits; without unrelated edits or an explicit release the file is restored byte for byte. `manage_dependencies.py remove` deletes only the dependency artifacts the harness created whose digests still match. Adopted skills, existing MCP checkouts, global CLIs, draw.io Desktop and Plannotator stay.
4. **Delete.** Every listed file, each leftover `{path}.harness-tmp`, and every folder left empty (for example `managed/` and the skill folders) are deleted and printed as `removed {path}`; then the list is deleted. `skills/`, `agents/` and `{config}` itself stay.

Files that existed before the first install, such as `AGENTS.md`, were replaced without a backup; uninstall deletes them too, including the tool-managed block of `AGENTS.md`.

## Configuration ownership and recovery

`tools/manage_workflow_agents.py` owns only its declared fields, not the whole JSONC document; install and uninstall preflight that ownership. Its lock coordinates harness operations only, so no other program may write the same configuration during an operation.

Older installs owned the two built-in `disabled` fields. If they are absent from the current configuration, the operator can release them while keeping their restoration evidence:

```sh
python3 tools/manage_workflow_agents.py release-absent-builtins \
  --config "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.jsonc" \
  --state "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/.agent-harness-workflow-state.json"
```

This changes the private ownership state only. Both fields must be absent, the other owned fields must match, and legacy hashes must validate. Later installs and uninstalls leave the released fields alone, including later custom values. It is not a general drift override.

Apply and restore write a private transaction journal before changing the configuration. If one is interrupted, keep the state, the lock and any atomic-write evidence, and after the original process has exited run:

```sh
python3 tools/manage_workflow_agents.py recover \
  --config "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.jsonc" \
  --state "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/.agent-harness-workflow-state.json"
```

Recovery completes only the recorded operation, and only when the configuration matches a recorded before or after image. It replaces a lock only after proving that the recorded owner's process no longer exists. A live or unverifiable owner, an unknown edit, a corrupted journal or an unfinished atomic file blocks recovery for manual inspection. Never delete evidence to bypass the check, and never publish it: the private state can hold original configuration secrets. The asset copy is recoverable per file, not atomic for the whole installation.

## Test

```sh
sh tests/test.sh                        # install.sh and uninstall.sh in a temporary config directory
TEST_SHELL=dash sh tests/test.sh        # both scripts under dash
PATH=/usr/bin:/bin sh tests/test.sh     # shasum instead of sha256sum (macOS)
sh tests/test-tiers.sh unit
sh tests/test-tiers.sh component
sh tests/test-tiers.sh live
sh tests/test-tiers.sh e2e
sh tests/test-tiers.sh static           # ruff format, ruff check and mypy over every tracked Python file; pip-audit of both locks
sh tests/test-tiers.sh coverage unit    # report only
sh tests/test-tiers.sh coverage e2e     # fails under 100 % line or branch coverage
sh tests/test-tiers.sh mutation         # unit and component suites must kill every mutant; also: mutation {file ...}
sh tests/test-tiers.sh                  # every tier; live and e2e need network and host tools
sh tests/test-templates.sh
python3 -B tests/test_consistency.py
sh tests/test-dependencies.sh
DEPENDENCIES_LIVE=1 sh tests/test-dependencies.sh
```

The static, coverage and mutation tiers need the development tool environments named by `PYTHON_TOOLS_VENV` and `PYTHON_RUNTIME_VENV`, installed from `dependencies/python-dev-*.txt`; `sh tests/test-tiers.sh help` prints the usage. The coverage and mutation tiers measure the gates of `opencode/AGENTS.md` section 6.3 100 % gates over the file lists in `tests/test-tiers.sh`. The template gate checks the exact inventory, per-file contracts and that each diagram export embeds its source, with planted negative controls. These checks are structural; they do not certify that a design is correct, which is the job of review.

## Not included

- Credentials and unrelated machine-specific MCP configuration.
- The OpenCode plugin that provides the `session-id` tool that `opencode/AGENTS.md` section 9.1 Session id requires; it is not part of OpenCode.
- Automatic installation of host runtimes, draw.io Desktop or Plannotator; these are checked prerequisites.

## Skills and templates

Who owns what is stated once, in `opencode/AGENTS.md` "Owners and skills". Every request loads `coding-planning`; its selection table, `opencode/skills/coding-planning/assets/templates/plans/selection-matrix.md`, maps the observed change to the skills and artifacts it needs. OpenCode's skill tool returns the skill's folder and does not load supporting files automatically ([skills documentation](https://opencode.ai/docs/skills)).

Each template lives once, under its owning skill's `assets/templates/`; there is no top-level template folder. Plans approved against the old `{config}/templates/` paths are not migrated: finish them against the earlier install or replan them.


## Diagrams

| File | Kind | Title | Parent | Embed |
|---|---|---|---|---|
| `diagrams/harness-architecture.drawio` | architecture | Architecture: agent-harness | README | `![Architecture: agent-harness](diagrams/harness-architecture.drawio.svg)` |
| `diagrams/harness-request-lifecycle.drawio` | architecture | Architecture: request lifecycle | README | `![Architecture: request lifecycle](diagrams/harness-request-lifecycle.drawio.svg)` |
