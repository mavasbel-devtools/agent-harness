#!/bin/sh
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd -P)
# Python 3.9 unittest cannot discover namespace test directories with -t, so
# every tier runs from the repository root, where `tools` imports resolve.
cd "$repo"

# Files each tier must cover and mutate (architecture tree, "Coverage and
# mutation scope summary"), relative to the repository root.
unit_scope='tools/common/__init__.py tools/common/ports.py
  tools/framework_assets/__init__.py tools/framework_assets/inventory.py tools/framework_assets/preflight.py tools/framework_assets/publication.py tools/framework_assets/ports.py tools/framework_assets/service.py tools/framework_assets/commands.py
  tools/template_contracts/__init__.py tools/template_contracts/resources.py tools/template_contracts/contracts.py tools/template_contracts/diagrams.py tools/template_contracts/controls.py tools/template_contracts/ports.py tools/template_contracts/service.py tools/template_contracts/commands.py
  tools/consistency/__init__.py tools/consistency/corpus.py tools/consistency/headings.py tools/consistency/checks.py tools/consistency/granularity.py tools/consistency/ports.py tools/consistency/service.py tools/consistency/commands.py
  tools/dependencies/__init__.py tools/dependencies/model.py tools/dependencies/inventory.py tools/dependencies/bytecode.py tools/dependencies/publication.py tools/dependencies/ownership.py tools/dependencies/prerequisites.py tools/dependencies/provisioning.py tools/dependencies/ports.py tools/dependencies/service.py tools/dependencies/commands.py
  tools/workflow_agents/__init__.py tools/workflow_agents/errors.py tools/workflow_agents/jsonc.py tools/workflow_agents/fields.py tools/workflow_agents/state.py tools/workflow_agents/storage.py tools/workflow_agents/locking.py tools/workflow_agents/operations.py tools/workflow_agents/ports.py tools/workflow_agents/service.py tools/workflow_agents/commands.py
  tools/installer/__init__.py tools/installer/paths.py tools/installer/listing.py tools/installer/managed_block.py tools/installer/install.py tools/installer/uninstall.py tools/installer/ports.py tools/installer/service.py tools/installer/commands.py
  opencode/skills/coding-benchmark/scripts/build_cases.py opencode/skills/coding-benchmark/scripts/run_benchmark.py opencode/skills/coding-benchmark/scripts/score_benchmark.py opencode/skills/coding-benchmark/scripts/workspace_replay.py'
e2e_scope='tools/common/local_filesystem.py tools/common/subprocess_runner.py tools/common/process_host.py tools/common/standard_console.py tools/framework_assets/cli.py tools/manage_dependencies.py tools/manage_framework_assets.py tools/manage_workflow_agents.py tests/test_template_contracts.py tools/template_contracts/cli.py opencode/skills/coding-diagrams/scripts/box_check.py tools/dependencies/cli.py tools/workflow_agents/os_lock_owner_probe.py tools/workflow_agents/cli.py tools/installer/cli.py tools/consistency/cli.py tests/test_consistency.py opencode/skills/coding-knowledge/scripts/snapshot.py opencode/skills/coding-benchmark/scripts/build_cases.py opencode/skills/coding-benchmark/scripts/run_benchmark.py opencode/skills/coding-benchmark/scripts/score_benchmark.py opencode/skills/coding-benchmark/scripts/workspace_replay.py'

usage() {
  printf '%s\n' 'usage: sh tests/test-tiers.sh [unit|component|live|e2e|all]' \
    '       sh tests/test-tiers.sh e2e [e2e test file ...]' \
    '       sh tests/test-tiers.sh static' \
    '       sh tests/test-tiers.sh coverage unit|e2e' \
    '       sh tests/test-tiers.sh mutation [file ...]' \
    'coverage unit only reports; coverage e2e fails under 100 % line or branch coverage.' \
    'mutation mutates the unit scope, or the named files; the unit and component suites' \
    '  together must kill every mutant.' \
    'PYTHON_TOOLS_VENV (static, mutation) and PYTHON_RUNTIME_VENV (coverage) name venvs' \
    '  installed from dependencies/python-dev-*.txt.' >&2
  exit 2
}

venv_tool() { # variable name, its value, tool name inside the venv's bin/
  if [ -z "$2" ] || [ ! -x "$2/bin/$3" ]; then
    printf '%s\n' "test-tiers.sh: $1 must name a venv with bin/$3" >&2
    usage
  fi
  printf '%s\n' "$2/bin/$3"
}

scope_of() {
  case ${1:-} in
    unit) printf '%s\n' "$unit_scope" ;;
    e2e) printf '%s\n' "$e2e_scope" ;;
    *) usage ;;
  esac
}

e2e_tests() {
  for file in tests/e2e/test_*.py tests/e2e/test_*.sh; do
    [ ! -f "$file" ] || printf '%s\n' "$file"
  done
}

run_e2e_file() {
  case $1 in
    *.sh) sh "$repo/$1" ;;
    *.py) DEPENDENCIES_LIVE=1 python3 -B -m unittest discover -s "$repo/$(dirname "$1")" -p "$(basename "$1")" ;;
    *) printf '%s\n' "test-tiers.sh: $1 is not an e2e test file" >&2; usage ;;
  esac
}

make_work() {
  work=$(mktemp -d "${TMPDIR:-/tmp}/agent-harness-tiers.XXXXXX")
  trap 'chmod -R u+rwx "$work"; rm -rf "$work"' EXIT
}

static_check() { # name, then the command
  name=$1
  shift
  if "$@" > "$work/$name.txt" 2>&1; then code=0; else code=$?; fi
  cat "$work/$name.txt"
  count=$(grep -E '^(Found|Success|No known|All checks|[0-9]+ files? )' "$work/$name.txt" | tail -n 1)
  [ -n "$count" ] || count=$(tail -n 1 "$work/$name.txt")
  summary="$summary
static: $name exit $code: $count"
  [ "$code" -eq 0 ] || status=1
}

copy_repo() { # destination; mutants are written into a copy, never into the checkout
  mkdir -p "$1"
  git -C "$repo" ls-files --cached --others --exclude-standard | while IFS= read -r path; do
    if [ -f "$repo/$path" ]; then
      mkdir -p "$1/$(dirname "$path")"
      cp -p "$repo/$path" "$1/$path"
    fi
  done
}

cosmic_config() { # timeout in seconds, test command, then the files to mutate
  printf '%s\n' '[cosmic-ray]' "timeout = $1.0" 'excluded-modules = []' \
    "test-command = \"$2\"" 'module-path = ['
  shift 2
  for file in "$@"; do printf '    "%s",\n' "$file"; done
  printf '%s\n' ']' '[cosmic-ray.distributor]' 'name = "local"'
}

skip_proven() { # session: skip each mutant whose operator its line proves equivalent
  # A line may carry `# pragma: no mutate  equivalent: {operator}[, ...]: {proof}`,
  # or a comment-only line holding it may stand directly above. Only the named
  # operators are skipped there; every other mutant runs. A name is the
  # operator's class name or its tail after an underscore (Eq_Is names
  # ReplaceComparisonOperator_Eq_Is). A name that matches no mutant of its line
  # is an error, so no stale proof stays.
  "$(dirname "$cosmic")/python" - "$1" << 'EOF'
import re
import sys
from pathlib import Path

from cosmic_ray.work_db import WorkDB, use_db
from cosmic_ray.work_item import WorkerOutcome, WorkResult

PROOF = re.compile(r"#.*\bequivalent: ([A-Za-z_]+(?:, [A-Za-z_]+)*): \S")
lines = {}
named = {}
used = set()
with use_db(sys.argv[1], WorkDB.Mode.open) as db:
    for item in db.work_items:
        skip = True
        for mutation in item.mutations:
            path = str(mutation.module_path)
            if path not in lines:
                lines[path] = Path(path).read_text(encoding="utf-8").splitlines()
                for number, text in enumerate(lines[path], 1):
                    match = PROOF.search(text)
                    if match:
                        alone = text.lstrip().startswith("#")
                        named[(path, number + alone)] = match[1].split(", ")
            # The mutated range's last line, as cr-filter-pragma reads it.
            row, column = mutation.end_pos
            number = row - (column == 0)
            operator = mutation.operator_name.split("/")[-1]
            names = [
                name
                for name in named.get((path, number), ())
                if operator == name or operator.endswith("_" + name)
            ]
            used.update((path, number, name) for name in names)
            skip = skip and bool(names)
        if skip:
            for mutation in item.mutations:
                row, column = mutation.end_pos
                operator = mutation.operator_name.split("/")[-1]
                print(f"skipped: {mutation.module_path}:{row - (column == 0)} {operator}")
            db.set_result(
                item.job_id,
                WorkResult(worker_outcome=WorkerOutcome.SKIPPED),
            )
stale = [
    f"mutation: {path}:{number}: equivalent: names {operator}, which no mutant of the line has"
    for (path, number), operators in sorted(named.items())
    for operator in operators
    if (path, number, operator) not in used
]
print("\n".join(stale), end="\n" if stale else "")
sys.exit(1 if stale else 0)
EOF
}

score() { # cosmic-ray dump; prints the score, its breakdown and every survivor
  # Score per AGENTS.md section 6: (killed + timeout) / all; cosmic-ray
  # reports a timeout as killed, an incompetent mutant counts as a timeout,
  # and a mutant without a result counts as no coverage. A mutant skipped
  # by a proven `# pragma: no mutate` line (skip_proven) is not counted.
  "$(dirname "$cosmic")/python" - "$1" << 'EOF'
import json
import sys

counts = {"killed": 0, "incompetent": 0, "survived": 0, "no result": 0}
skipped = 0
survivors = []
with open(sys.argv[1], encoding="utf-8") as stream:
    for row in stream:
        item, result = json.loads(row)
        if (result or {}).get("worker_outcome") == "skipped":
            skipped += 1
            continue
        outcome = (result or {}).get("test_outcome") or "no result"
        counts[outcome] += 1
        if outcome in ("survived", "no result"):
            for mutation in item["mutations"]:
                row, column = mutation["start_pos"]
                place = f"{mutation['module_path']}:{row}:{column}"
                name = f"{mutation['operator_name']} #{mutation['occurrence']}"
                survivors.append(f"  {outcome}: {place} {name}")
score = counts["killed"] + counts["incompetent"]
count = sum(counts.values())
percent = 100.0 if count == 0 else 100.0 * score / count
print(f"mutation: score {score}/{count} ({percent:.1f}%)")
breakdown = ", ".join(f"{name} {number}" for name, number in counts.items())
print(f"mutation: {breakdown}, skipped (proven equivalent) {skipped}")
print("\n".join(survivors))
sys.exit(0 if counts["survived"] + counts["no result"] == 0 else 1)
EOF
}

case ${1:-all} in
  unit)
    python3 -B -m unittest discover -s "$repo/tests/unit"
    make_work
    python3 -B "$repo/tests/test_template_contracts.py" --self-test --scratch "$work"
    ;;
  component) python3 -B -m unittest discover -s "$repo/tests/component" ;;
  live)
    sh "$repo/tests/live/test_workflow_lifecycle.sh"
    DEPENDENCIES_LIVE=1 python3 -B -m unittest discover -s "$repo/tests/live"
    ;;
  e2e)
    shift
    # shellcheck disable=SC2046 # test file names hold no spaces
    [ $# -gt 0 ] || set -- $(e2e_tests)
    for file in "$@"; do run_e2e_file "$file"; done
    ;;
  static)
    ruff=$(venv_tool PYTHON_TOOLS_VENV "${PYTHON_TOOLS_VENV:-}" ruff)
    mypy=$(venv_tool PYTHON_TOOLS_VENV "${PYTHON_TOOLS_VENV:-}" mypy)
    audit=$(venv_tool PYTHON_TOOLS_VENV "${PYTHON_TOOLS_VENV:-}" pip-audit)
    make_work
    files=$(git ls-files '*.py')
    status=0
    summary="static: $(printf '%s\n' "$files" | wc -l | tr -d ' ') tracked Python files"
    # shellcheck disable=SC2086 # tracked file names hold no spaces
    static_check ruff-format "$ruff" format --check --no-cache $files
    # shellcheck disable=SC2086
    static_check ruff-check "$ruff" check --no-cache --output-format concise $files
    # shellcheck disable=SC2086
    static_check mypy "$mypy" --config-file pyproject.toml --cache-dir "$work/mypy" $files
    for lock in dependencies/python-dev-runtime.txt dependencies/python-dev-tools.txt; do
      static_check "pip-audit-$(basename "$lock" .txt)" "$audit" --require-hashes --disable-pip \
        --cache-dir "$work/pip-audit" -r "$lock"
    done
    printf '%s\n' "$summary"
    exit "$status"
    ;;
  coverage)
    scope=$(scope_of "${2:-}")
    [ $# -eq 2 ] || usage
    coverage=$(venv_tool PYTHON_RUNTIME_VENV "${PYTHON_RUNTIME_VENV:-}" coverage)
    venv_tool PYTHON_RUNTIME_VENV "${PYTHON_RUNTIME_VENV:-}" python3 > /dev/null
    make_work
    # Each run is measured under coverage; patch=subprocess (coverage 7.10)
    # measures every python3 child, which PATH resolves to the runtime venv.
    printf '%s\n' 'import subprocess, sys' 'sys.exit(subprocess.call(sys.argv[1:]))' > "$work/launch.py"
    {
      printf '%s\n' '[run]' 'branch = True' 'parallel = True' 'patch = subprocess' \
        'disable_warnings = no-data-collected' "data_file = $work/.coverage" 'source_dirs ='
      for file in $scope; do printf '    %s\n' "$repo/$(dirname "$file")"; done | sort -u
      printf '%s\n' '[report]' 'include_namespace_packages = True'
    } > "$work/coveragerc"
    include=$(for file in $scope; do printf '%s,' "$repo/$file"; done)
    export COVERAGE_FILE="$work/.coverage" PATH="$PYTHON_RUNTIME_VENV/bin:$PATH"
    status=0
    if [ "$2" = unit ]; then
      "$coverage" run --rcfile="$work/coveragerc" "$work/launch.py" sh "$repo/tests/test-tiers.sh" unit || status=1
    else
      for test in $(e2e_tests); do
        "$coverage" run --rcfile="$work/coveragerc" "$work/launch.py" \
          sh "$repo/tests/test-tiers.sh" e2e "$test" || { status=1; printf '%s\n' "coverage e2e: $test failed" >&2; }
      done
    fi
    [ "$status" -eq 0 ] || printf '%s\n' "coverage $2: the $2 tier failed" >&2
    "$coverage" combine --quiet --rcfile="$work/coveragerc"
    "$coverage" json --quiet --rcfile="$work/coveragerc" --include="${include%,}" -o "$work/coverage.json"
    # Only coverage e2e is gated; coverage unit reports.
    # shellcheck disable=SC2086
    python3 - "$2" "$work/coverage.json" $scope << 'EOF' || [ "$2" = unit ] || status=1
import json
import sys

tier, report, *scope = sys.argv[1:]
with open(report, encoding="utf-8") as stream:
    files = json.load(stream)["files"]


def percent(done, total):
    return 100.0 if total == 0 else 100.0 * done / total


failed = False
for name in scope:
    summary = files.get(name, {}).get("summary")
    if summary is None:
        print(f"coverage {tier}: {name}: never measured (0 %)")
        failed = True
        continue
    lines = summary["covered_lines"], summary["num_statements"]
    branches = summary["covered_branches"], summary["num_branches"]
    line_pct, branch_pct = percent(*lines), percent(*branches)
    failed = failed or line_pct < 100 or branch_pct < 100
    print(f"coverage {tier}: {name}: line {lines[0]}/{lines[1]} ({line_pct:.1f} %), "
          f"branch {branches[0]}/{branches[1]} ({branch_pct:.1f} %)")
sys.exit(1 if failed else 0)
EOF
    if [ "$2" = unit ]; then
      "$coverage" report --rcfile="$work/coveragerc" --include="${include%,}" --show-missing
    else
      "$coverage" report --rcfile="$work/coveragerc" --include="${include%,}" --show-missing --fail-under=100 || status=1
    fi
    exit "$status"
    ;;
  mutation)
    shift
    # shellcheck disable=SC2086 # scope file names hold no spaces
    [ $# -gt 0 ] || set -- $unit_scope
    for file in "$@"; do
      [ -f "$repo/$file" ] || { printf '%s\n' "test-tiers.sh: no file $file in $repo" >&2; usage; }
    done
    cosmic=$(venv_tool PYTHON_TOOLS_VENV "${PYTHON_TOOLS_VENV:-}" cosmic-ray)
    make_work
    copy_repo "$work/repo"
    cd "$work/repo"
    # cosmic-ray runs the command without a shell; the component suite runs
    # only when the unit suite passes.
    tests="sh -c 'sh tests/test-tiers.sh unit && sh tests/test-tiers.sh component'"
    cosmic_config 3600 "$tests" "$@" > "$work/cosmic-ray.toml"
    start=$(date +%s)
    if ! "$cosmic" baseline "$work/cosmic-ray.toml"; then
      printf '%s\n' "mutation: the unmutated unit or component suite fails; no score" >&2
      exit 1
    fi
    baseline=$(($(date +%s) - start))
    cosmic_config $((baseline * 3 + 30)) "$tests" "$@" > "$work/cosmic-ray.toml"
    "$cosmic" init "$work/cosmic-ray.toml" "$work/session.sqlite"
    skip_proven "$work/session.sqlite" || exit 1
    "$cosmic" exec "$work/cosmic-ray.toml" "$work/session.sqlite"
    "$cosmic" dump "$work/session.sqlite" > "$work/dump.jsonl"
    score "$work/dump.jsonl"
    ;;
  all)
    for tier in unit component live e2e; do
      sh "$repo/tests/test-tiers.sh" "$tier"
    done
    ;;
  *) usage ;;
esac
