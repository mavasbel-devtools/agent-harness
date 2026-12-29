# agent-harness

The versioned source of the OpenCode agent harness: its rules, profiles, skills and templates. It installs them into an OpenCode configuration directory. Never edit the installed copies by hand: change the files here, commit, then run `install.sh`.

`{config}` below is `${XDG_CONFIG_HOME:-$HOME/.config}/opencode`, the global config directory OpenCode reads ([packages/util/src/global-roots.ts](https://github.com/anomalyco/opencode/blob/dev/packages/util/src/global-roots.ts)).

## Contents

| Repository path | Installed under `{config}` as | Purpose |
|---|---|---|
| `opencode/AGENTS.md` | `AGENTS.md` | Rules every agent and subagent follows; its "Owners and skills" section says who owns what |
| `opencode/agents/coding-planner.md` | `agents/coding-planner.md` | Planner profile: designs, plan, review rounds and handoff; may edit only `docs/`, `~/.opencode/plan/` and scratch |
| `opencode/agents/coding-builder.md` | `agents/coding-builder.md` | Builder profile: executes an approved plan and runs the whole gate |
| `opencode/skills/coding-*/` | `skills/coding-*/` | Twelve skills: methods plus the templates each one owns |
| `opencode/managed/dependencies.md` | `managed/dependencies.md` | The workflow prerequisites and the runtime trust boundary |
| `dependencies/package.json`, `dependencies/package-lock.json` | not copied; `provision` builds `.agent-harness-dependencies/` from them | Pinned UI/UX initializer and drawio MCP runtime ([dependencies/README.md](dependencies/README.md)) |
| `dependencies/python-dev-runtime.txt`, `dependencies/python-dev-tools.txt` | not installed | Hash-locked development tools for the coverage, static and mutation tiers |
| `tools/manage_dependencies.py` | not installed | Provisions, checks and removes the pinned dependencies; `doctor` checks prerequisites |
| `tools/manage_framework_assets.py`, `tools/framework_assets/` | not installed | Ownership check and guarded copy for the eleven `coding-*` skill folders |
| `tools/manage_workflow_agents.py` | not installed | Applies and restores the owned `opencode.jsonc` fields, keeping comments, with private restoration state |
| `tools/common/` | not installed | Ports and adapters shared by the tools |
| `tools/consistency/`, `tests/test_consistency.py` | not installed | Consistency checker for the rule, skill and template text |
| `install.sh`, `uninstall.sh` | not installed | Install and uninstall; see Install and Uninstall |
| `tests/` | not installed | Test runners, test tiers and template contracts; see Test |
| `pyproject.toml` | not installed | Ruff and mypy settings, targeting the Python 3.9 runtime |

## Tool roles

| Tool | Role | Owner | Never used for |
|---|---|---|---|
| OpenPencil MCP server | UI/UX visual authoring: `get_authoring_reference`, document inspection, design JSX, `.fig` save, PNG/SVG export | `coding-experience` and its UI templates | Plan or design diagrams |
| draw.io Desktop CLI | Plan and design diagrams: 14 diagram kinds, `.drawio` source plus `.drawio.svg` export, `box_check.py` | `coding-diagrams`, `AGENTS.md` section 8.4 Diagrams | UI/UX visual design |
| Plannotator | Review of plans and design documents | `coding-planner`, `coding-planning` review rounds | Authoring visuals or diagrams |

## How the components connect

![Architecture: agent-harness](diagrams/harness-architecture.drawio.svg)

The diagram is the C4 container view of one request. `AGENTS.md` is loaded by every profile and subagent; `coding-planner` loads `coding-planning` first; `coding-planning` decides the applicable rows of its selection matrix, loads the selected domain skills, and fills the templates those skills own. Domain skills request diagrams from `coding-diagrams`, whose template folder holds the 14 diagram kinds. The planner records the delivery plan and its approval, then the builder executes the approved plan in a worktree, runs the whole gate, integrates, installs and closes the session record.

A plan is composed of ordered stages 1 through N (at most seven); each stage is a complete working increment that can be tested on its own and contains one or more steps. Controls, extensions, skills and templates apply inside those stages and steps and add no stage of their own.

The lifecycle view below shows the same flow in execution order. Arrows that turn upward continue at the top of the next column.

![Architecture: request lifecycle](diagrams/harness-request-lifecycle.drawio.svg)

### Skill and template ownership

Each skill owns every template it uses under `opencode/skills/{skill}/assets/templates/`; there is no top-level template directory. "Called / used by" lists the explicit callers in the profiles, skills and `AGENTS.md`; the selection matrix of `coding-planning` chooses the applicable domain skills for each request.

| Skill | Called / used by | Owns under `assets/templates/` |
|---|---|---|
| `coding-planning` | Loaded first by `coding-planner` and `coding-builder`; loaded for every request by `AGENTS.md`; proposals from `coding-knowledge` | `plans/selection-matrix.md`, `plans/delivery-plan.md`, 6 `plans/controls/` files (start, verification-gates, closure, plan-change, review-rounds, rollout-and-rollback), `plans/extensions/feature-delivery.md` |
| `coding-benchmark` | Selected by `coding-planning` for behavioral harness changes; uses a read-only snapshot from `coding-knowledge` and the `coding-benchmark` scripts | `designs/documents/quality/benchmark-spec.md`; `designs/documents/quality/benchmark-report.md` |
| `coding-data` | Selected by `coding-planning`; input authority for `coding-interfaces`, `coding-trust` and `coding-reliability`; diagrams from `coding-diagrams` | `designs/documents/foundation/{data-lifecycle,data-model}.md`; `designs/documents/governance/migration.md`; `designs/scenarios/data/{data-integrity-cases,migration-cases}.md`; `plans/extensions/data-migration.md` |
| `coding-diagrams` | Requested for diagrams by every domain skill, `coding-planning` and `coding-knowledge`; owns `scripts/box_check.py` | `designs/diagrams/README.md` and the 14 template pairs `{kind}.drawio` + `{kind}.drawio.svg` |
| `coding-experience` | Selected by `coding-planning`; loads `ui-ux-pro-max`; authors UI visuals through the `open-pencil` MCP server; diagrams from `coding-diagrams` | `designs/documents/experience/{ui-ux-design,design-system,accessibility,ui-specification,content-design}.md`; `designs/scenarios/experience/{ui-interaction-cases,accessibility-cases,visual-regression-cases}.md`; `plans/extensions/ui-ux-delivery.md` |
| `coding-foundation` | Selected by `coding-planning`; diagrams from `coding-diagrams` | `designs/documents/foundation/{product-tree,architecture-tree,implementation-design}.md`; `designs/documents/governance/decision-record.md` |
| `coding-interfaces` | Selected by `coding-planning`; uses `coding-data`; diagrams from `coding-diagrams` | `designs/documents/api/{cli-or-file-contract,graphql-contract}.md`, `event-api.asyncapi.yaml`, `http-api.openapi.yaml`, `graphql-schema.graphql`; `designs/documents/foundation/interface-contract.md`; `designs/scenarios/contracts/{api-conformance-cases,contract-test-cases,graphql-conformance-cases}.md`; `plans/extensions/api-change.md` |
| `coding-knowledge` | Selected by `coding-planning`; hands the complete-harness retrospective report and proposal backlog to `coding-planning`; diagrams from `coding-diagrams`; owns `scripts/snapshot.py` | `designs/documents/foundation/non-code-design.md`; `designs/documents/knowledge/{reader-document,reference-capture,research,retrospective-report,session-record}.md`; `plans/extensions/{documentation-only,research-prototype}.md` |
| `coding-operations` | Selected by `coding-planning`; uses `coding-data`; diagrams from `coding-diagrams` | `designs/documents/operations/{operations,operator-runbook,root-cause-analysis,release-notes}.md`; `designs/scenarios/operations/incident-drill-cases.md`; `plans/extensions/{incident-remediation,release-deployment,upgrade-or-retirement}.md` |
| `coding-quality` | Selected by `coding-planning`; owns the measurement method linked from the verification-gates control; diagrams from `coding-diagrams` | `designs/documents/quality/quality-design.md`; `designs/scenarios/functional/scenario-specification.md`; `designs/scenarios/quality/mutation-killing-cases.md`; `designs/scenarios/tiers/tier-test-cases.md` |
| `coding-reliability` | Selected by `coding-planning`; uses `coding-data` and `coding-operations`; diagrams from `coding-diagrams` | `designs/documents/quality/{resilience,performance}.md`; `designs/scenarios/quality/{resilience,performance}-cases.md`; `plans/extensions/{resilience-change,performance-change}.md` |
| `coding-trust` | Selected by `coding-planning`; uses `coding-interfaces` and `coding-data`; diagrams from `coding-diagrams` | `designs/documents/governance/{privacy,security}.md`; `designs/scenarios/trust/{privacy-cases,security-abuse-cases}.md`; `plans/extensions/{privacy-change,security-remediation}.md` |

All paths in the last column are relative to `opencode/skills/{skill}/assets/templates/`. The template gate counts 73 template files plus the 14 diagram source/export pairs. The selection matrix maps each observed change to the owning skill and template.

## Specification-first, test-first delivery

For every code change, `coding-planning` selects `coding-quality` and records a test-first ledger in the delivery plan. The canonical order is: specify the behavior and oracles, draft all tier tests, create only the design-approved abstractions, run them red, implement the minimal behavior, refactor under green tests, and run the final whole gate. Each stage is a complete working increment; e2e tests are drafted before implementation and executed last because they run the real composition root and external dependencies. The exact rules live in `opencode/AGENTS.md` section 6 Code and `coding-quality` templates.

## Dynamic benchmarks: usage tutorial

Use `coding-benchmark` when a retrospective proposal or direct candidate changes rules, profiles, skills, templates or runtime behavior. Choose the lane from the change: `contract-probe` for deterministic script, schema, ordering or CLI contracts; `decision-point` for rule, profile, skill or template behavior (needs a configured answer adapter, otherwise `BLOCKED`); `workspace-replay` for filesystem changes with a declared manifest; and `direct` only for a non-behavioral change with a recorded `direct_reason`. The complete command, option, default, limit, verdict and safety reference is [`opencode/skills/coding-benchmark/references/benchmark-method.md`](opencode/skills/coding-benchmark/references/benchmark-method.md).

![Flowchart: benchmark pipeline](diagrams/harness-benchmark-pipeline.drawio.svg)

### Benchmark prerequisites

- Python 3.10+ standard library; no third-party packages.
- A read-only snapshot of the OpenCode session database produced with `coding-knowledge` `snapshot.py` for the same bounded window as the retrospective.
- A completed and frozen benchmark specification from `coding-benchmark/assets/templates/designs/documents/quality/benchmark-spec.md`; record its SHA-256 before any candidate runs.
- Baseline and candidate harness directories, plus an adapter command that accepts the case JSON path as its last argument and prints a JSON object with a string `answer` on stdout. The adapter receives `BENCHMARK_CANDIDATE`, `BENCHMARK_BASELINE`, `BENCHMARK_CASE_ID` and `BENCHMARK_MODE`.
- Fresh output paths: every script refuses an existing output directory or report file and leaves it untouched.

### Step 1: snapshot and build the case pack

```sh
python3 -B opencode/skills/coding-knowledge/scripts/snapshot.py \
  --out /tmp/bench-snapshot.db --source "$HOME/.local/share/opencode/opencode.db" --days 7

python3 -B opencode/skills/coding-benchmark/scripts/build_cases.py \
  --snapshot /tmp/bench-snapshot.db --output /tmp/bench-case-pack \
  --mode decision-point --max-cases 20 --seed 0 \
  --exclude-session "$PROPOSAL_SESSION_ID"
```

`build_cases.py` options: `--snapshot` (required), `--output` (required new directory), `--mode` (default `decision-point`; also `workspace-replay`), `--max-cases` (default `20`), `--seed` (default `0`), and repeatable `--exclude-session` (a presence sets `held_out: true`). It writes `cases.jsonl`, `manifest.json` and `coverage.json`. Success prints `cases: N`; refusal prints `error: ...` on stderr and exits 2. Emitted case text is bounded to 2000 characters, secret-like values and home paths are redacted, and the forbidden `credential`, `env_secret` and `account` tables are never read.

### Step 2: run baseline and candidate

```sh
python3 -B opencode/skills/coding-benchmark/scripts/run_benchmark.py \
  --spec /tmp/benchmark-spec.json --case-pack /tmp/bench-case-pack \
  --candidate /path/to/candidate-opencode --baseline /path/to/baseline-opencode \
  --adapter "python3 /path/to/adapter.py" --output /tmp/bench-evidence --timeout 30
```

`run_benchmark.py` options: `--spec` (required), `--case-pack` (required), `--candidate` and `--baseline` (required existing directories), `--adapter` (required shell-free command prefix split with `shlex.split`), `--output` (required new directory) and `--timeout` (default `30.0` seconds per case arm; non-positive values are refused). It writes `run.json` and `evidence/{baseline,candidate}/{case-id}.json`. Each case runs in fresh scratch. Exit 0 means every arm is `ok`; incomplete evidence exits 1; invalid input exits 2.

### Step 3: score fail-closed

```sh
python3 -B opencode/skills/coding-benchmark/scripts/score_benchmark.py \
  --spec /tmp/benchmark-spec.json --evidence /tmp/bench-evidence \
  --output /tmp/benchmark-report.md --json /tmp/benchmark-report.json
```

The scorer writes both report files exclusively and prints `verdict: {VERDICT}`. A missing or malformed evidence file, a proposal-session overlap or a non-held-out case yields `BLOCKED`; any deterministic regression (baseline pass, candidate fail) yields `REJECT`; more candidate than baseline passes on a non-empty held-out pack with zero regressions yields `ACCEPT`; valid evidence with no regression and no improvement yields `INCONCLUSIVE`. Corrected baseline answer must equal expected exactly.

### Step 4: optional workspace replay

Manifest JSON: `{"source_root": "/absolute/dir", "files": ["relative/a.txt"], "adapter": "optional command"}`.

```sh
python3 -B opencode/skills/coding-benchmark/scripts/workspace_replay.py \
  --manifest /tmp/replay-manifest.json --output /tmp/bench-replay --timeout 30
```

Replay accepts only relative paths under `source_root`; absolute paths, `..`, symlinks, missing files and escapes are refused. It copies declared files into fresh scratch, runs the optional adapter, and writes `result.json` with copied files, adapter status, changed and created files, and `cleanup_verified`. Success prints a summary and exits 0; unsafe input, missing source, symlink or existing output exits 2.

### Step 5: proposal gate

For a `contract-probe` or `direct` proposal, `proposal_gate.py` consumes a `benchmark-proposal/v1` JSON document and produces one decision:

```sh
python3 -B opencode/skills/coding-benchmark/scripts/proposal_gate.py \
  --proposal /tmp/proposal.json --candidate /path/to/candidate-opencode \
  --baseline /path/to/baseline-opencode --output /tmp/proposal-decision \
  --gate "python3 -B -m unittest tests.unit.test_probe_benchmark_contract" \
  --gate "python3 -B -m unittest tests.component.test_probe_benchmark_component"
```

The gate writes a frozen probe configuration with the proposal's `proposal_sessions`, requires the proposal, probe configuration and specification to agree on `proposal_sessions` and `benchmark_id`, runs `build_probes.py`, `run_probe_benchmark.py` and `score_probe_benchmark.py`, executes every `--gate` command without a shell, and writes `decision.json` with `benchmark_verdict`, `gates`, `reasons` and `integration`. It exits 0 only when the verdict is `ACCEPT` or `DIRECT` and every gate exits 0; any failure exits 1 with `integration: block`; invalid input exits 2. `decision-point` and `workspace-replay` report `BLOCKED` in this gate until a configured adapter exists. The adapter never receives expected answers or oracle checks.

### Safety and failure handling

1. Freeze the specification, case pack and proposal-session exclusions before running any candidate; never edit them to force an accept.
2. Never read `credential`, `env_secret` or `account` tables; keep real credentials and unredacted session content out of retained reports.
3. Stop on any nonzero exit or any verdict other than `ACCEPT` when promoting a candidate. Preserve raw evidence and return scope or contract defects to planning.
4. Delete only output directories created by the run after verifying they are under plan scratch; never delete pre-existing outputs.
5. The completed benchmark report template is `coding-benchmark/assets/templates/designs/documents/quality/benchmark-report.md`; it records commands, digests, per-case evidence, verdict and safety checks.


## Prerequisites

- OpenCode installed and started once, so `{config}` exists.
- A POSIX `sh`, `find`, `cmp`, `sed` and `shasum` or `sha256sum` (macOS and Linux have them; tested with macOS `/bin/sh` and `dash`, see Test).
- Python 3.9 or newer, and Node.js 20 or newer with npm. The locked dependency graph needs Node 20, although drawio alone accepts older releases.
- Plannotator and the draw.io Desktop CLI, as `opencode/managed/dependencies.md` states. The harness checks them and never installs or updates them.
- The `open-pencil` MCP server configured in OpenCode for UI/UX visual authoring only; the harness never installs, claims or edits its MCP configuration. Missing OpenPencil MCP blocks UI visual work with no fallback; draw.io remains the diagram authoring tool.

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

The static, coverage and mutation tiers need the development tool environments named by `PYTHON_TOOLS_VENV` and `PYTHON_RUNTIME_VENV`, installed from `dependencies/python-dev-*.txt`; `sh tests/test-tiers.sh help` prints the usage. The coverage and mutation tiers measure the gates of `opencode/AGENTS.md` section 6.3 100 % gates over the file lists in `tests/test-tiers.sh`. The template gate checks the exact inventory, per-file contracts and that each diagram export embeds its source, with planted negative controls. These checks are structural; they do not certify that a design is correct, which is the job of review. The coding-benchmark scripts have dedicated unit, component and e2e tests; run them directly with `python3 -B -m unittest tests.unit.test_benchmark_scripts tests.component.test_benchmark_component tests.e2e.test_benchmark_e2e`.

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
| `diagrams/harness-benchmark-pipeline.drawio` | flowchart | Flowchart: benchmark pipeline | README | `![Flowchart: benchmark pipeline](diagrams/harness-benchmark-pipeline.drawio.svg)` |
