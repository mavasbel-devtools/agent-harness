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
  tools/installer/__init__.py tools/installer/paths.py tools/installer/listing.py tools/installer/managed_block.py tools/installer/install.py tools/installer/uninstall.py tools/installer/ports.py tools/installer/service.py tools/installer/commands.py'
e2e_scope=${E2E_SCOPE:-'tools/common/local_filesystem.py tools/common/subprocess_runner.py tools/common/process_host.py tools/common/standard_console.py tools/framework_assets/cli.py tools/manage_dependencies.py tools/manage_framework_assets.py tools/manage_workflow_agents.py tests/test_template_contracts.py tools/template_contracts/cli.py opencode/skills/workflow-diagrams/scripts/box_check.py tools/dependencies/cli.py tools/workflow_agents/os_lock_owner_probe.py tools/workflow_agents/cli.py tools/installer/cli.py'}

usage() {
  printf '%s\n' 'usage: sh tests/test-tiers.sh [unit|component|live|e2e|all]' \
    '       sh tests/test-tiers.sh e2e [e2e test file ...]' \
    '       sh tests/test-tiers.sh static' \
    '       sh tests/test-tiers.sh coverage unit|e2e' \
    '       sh tests/test-tiers.sh mutation unit|e2e [file ...]' \
    'PYTHON_TOOLS_VENV (static, mutation) and PYTHON_RUNTIME_VENV (coverage, mutation e2e' \
    '  without a map) name venvs installed from dependencies/python-dev-*.txt.' \
    'E2E_COVERAGE_MAP: file of lines "module test-file ..."; coverage e2e writes it,' \
    '  mutation e2e reads it and builds it with coverage e2e when unset.' \
    'E2E_SCOPE, E2E_TESTS: replace the e2e module scope and the e2e test files (fixtures).' >&2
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
  if [ -n "${E2E_TESTS:-}" ]; then
    printf '%s\n' "$E2E_TESTS"
    return
  fi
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

score() { # tier, then label=dump pairs; prints per-label and total scores
  # Score per AGENTS.md section 6: (killed + timeout) / all; cosmic-ray
  # reports a timeout as killed, an incompetent mutant counts as a timeout,
  # and a mutant without a result counts as no coverage.
  "$(dirname "$cosmic")/python" - "$@" << 'EOF'
import json
import sys

tier, *dumps = sys.argv[1:]
total = {"killed": 0, "incompetent": 0, "survived": 0, "no result": 0}
survivors = []


def line(label, counts):
    score = counts["killed"] + counts["incompetent"]
    count = sum(counts.values())
    percent = 100.0 if count == 0 else 100.0 * score / count
    return f"mutation {tier}: {label}score {score}/{count} ({percent:.1f}%)"


for argument in dumps:
    label, dump = argument.split("=", 1)
    counts = dict.fromkeys(total, 0)
    with open(dump, encoding="utf-8") as stream:
        for row in stream:
            item, result = json.loads(row)
            outcome = (result or {}).get("test_outcome") or "no result"
            counts[outcome] += 1
            if outcome in ("survived", "no result"):
                for mutation in item["mutations"]:
                    row, column = mutation["start_pos"]
                    place = f"{mutation['module_path']}:{row}:{column}"
                    name = f"{mutation['operator_name']} #{mutation['occurrence']}"
                    survivors.append(f"  {outcome}: {place} {name}")
    if label:
        print(line(f"{label}: ", counts))
    for outcome, count in counts.items():
        total[outcome] += count
print(line("", total))
breakdown = ", ".join(f"{name} {count}" for name, count in total.items())
print(f"mutation {tier}: {breakdown}")
print("\n".join(survivors))
sys.exit(0 if total["survived"] + total["no result"] == 0 else 1)
EOF
}

e2e_prepare() { # module index: copy, baseline of the selected files, init
  dir="$work/m$1"
  module=$(cat "$dir/module")
  tests=$(cat "$dir/tests")
  export TMPDIR="$dir/tmp"
  mkdir -p "$TMPDIR"
  copy_repo "$dir/repo"
  cd "$dir/repo"
  cosmic_config 3600 "sh tests/test-tiers.sh e2e $tests" "$module" > "$dir/cosmic-ray.toml"
  if [ -n "$tests" ]; then
    start=$(date +%s)
    "$cosmic" baseline "$dir/cosmic-ray.toml"
    echo $(($(date +%s) - start)) > "$dir/seconds"
  fi
  "$cosmic" init "$dir/cosmic-ray.toml" "$dir/session.sqlite"
  "$cosmic" dump "$dir/session.sqlite" | wc -l | tr -d ' ' > "$dir/mutants"
  : > "$dir/e2e_prepare.done"
}

e2e_execute() { # module index: run the mutants against the selected files
  dir="$work/m$1"
  export TMPDIR="$dir/tmp"
  cd "$dir/repo"
  if [ -s "$dir/tests" ]; then
    cosmic_config $(($(cat "$dir/seconds") * 3 + 30)) "sh tests/test-tiers.sh e2e $(cat "$dir/tests")" \
      "$(cat "$dir/module")" > "$dir/cosmic-ray.toml"
    "$cosmic" exec "$dir/cosmic-ray.toml" "$dir/session.sqlite"
  fi
  "$cosmic" dump "$dir/session.sqlite" > "$dir/dump.jsonl"
  : > "$dir/e2e_execute.done"
}

in_parallel() { # worker function, then module indexes; at most $parallel at once
  worker=$1
  shift
  pids=''
  running=0
  failed=0
  for index in "$@"; do
    "$worker" "$index" > "$work/m$index/$worker.log" 2>&1 &
    pids="$pids $!"
    running=$((running + 1))
    if [ "$running" -ge "$parallel" ]; then
      for pid in $pids; do wait "$pid" || failed=1; done
      pids=''
      running=0
    fi
  done
  for pid in $pids; do wait "$pid" || failed=1; done
  [ "$failed" -eq 0 ] && return 0
  for index in "$@"; do
    [ -e "$work/m$index/$worker.done" ] || {
      printf '%s\n' "mutation e2e: $worker failed for $(cat "$work/m$index/module"):" >&2
      cat "$work/m$index/$worker.log" >&2
    }
  done
  return 1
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
      # One run per e2e test file, its path as the coverage context.
      for test in $(e2e_tests); do
        "$coverage" run --rcfile="$work/coveragerc" --context="$test" "$work/launch.py" \
          sh "$repo/tests/test-tiers.sh" e2e "$test" || { status=1; printf '%s\n' "coverage e2e: $test failed" >&2; }
      done
    fi
    [ "$status" -eq 0 ] || printf '%s\n' "coverage $2: the $2 tier failed" >&2
    "$coverage" combine --quiet --rcfile="$work/coveragerc"
    "$coverage" json --quiet --rcfile="$work/coveragerc" --include="${include%,}" -o "$work/coverage.json"
    # shellcheck disable=SC2086
    python3 - "$2" "$work/coverage.json" $scope << 'EOF' || status=1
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
    if [ "$2" = e2e ]; then
      map=${E2E_COVERAGE_MAP:-${TMPDIR:-/tmp}/agent-harness-e2e-coverage-map.txt}
      # shellcheck disable=SC2086
      python3 - "$COVERAGE_FILE" $scope > "$map" << 'EOF'
import os
import sys

from coverage import CoverageData

data_file, *scope = sys.argv[1:]
data = CoverageData(basename=data_file)
data.read()
measured = data.measured_files()
for name in scope:
    path = os.path.realpath(name)
    tests = set()
    if path in measured:
        for contexts in data.contexts_by_lineno(path).values():
            tests.update(contexts)
    tests.discard("")
    print(" ".join([name, *sorted(tests)]))
EOF
      printf '%s\n' "coverage e2e: map (module, then the e2e test files that execute it): $map"
      sed 's/^/coverage e2e: map /' "$map"
    fi
    "$coverage" report --rcfile="$work/coveragerc" --include="${include%,}" --show-missing --fail-under=100 || status=1
    exit "$status"
    ;;
  mutation)
    [ $# -ge 2 ] || usage
    tier=$2
    scope=$(scope_of "$tier")
    shift 2
    # shellcheck disable=SC2086
    [ $# -gt 0 ] || set -- $scope
    for file in "$@"; do
      [ -f "$repo/$file" ] || { printf '%s\n' "test-tiers.sh: no file $file in $repo" >&2; usage; }
    done
    cosmic=$(venv_tool PYTHON_TOOLS_VENV "${PYTHON_TOOLS_VENV:-}" cosmic-ray)
    make_work
    if [ "$tier" = unit ]; then
      copy_repo "$work/repo"
      cd "$work/repo"
      cosmic_config 3600 "sh tests/test-tiers.sh unit" "$@" > "$work/cosmic-ray.toml"
      start=$(date +%s)
      if ! "$cosmic" baseline "$work/cosmic-ray.toml"; then
        printf '%s\n' "mutation unit: the unmutated unit tier fails; no score" >&2
        exit 1
      fi
      baseline=$(($(date +%s) - start))
      cosmic_config $((baseline * 3 + 30)) "sh tests/test-tiers.sh unit" "$@" > "$work/cosmic-ray.toml"
      "$cosmic" init "$work/cosmic-ray.toml" "$work/session.sqlite"
      "$cosmic" exec "$work/cosmic-ray.toml" "$work/session.sqlite"
      "$cosmic" dump "$work/session.sqlite" > "$work/dump.jsonl"
      score unit "=$work/dump.jsonl"
      exit
    fi
    # e2e: each module runs only the e2e test files whose coverage context
    # executed it (the coverage map), in its own copy and cosmic-ray session.
    if [ -n "${E2E_COVERAGE_MAP:-}" ]; then
      map=$E2E_COVERAGE_MAP
      [ -f "$map" ] || { printf '%s\n' "test-tiers.sh: no coverage map $map" >&2; usage; }
    else
      map="$work/coverage-map.txt"
      E2E_COVERAGE_MAP=$map E2E_SCOPE="$*" sh "$repo/tests/test-tiers.sh" coverage e2e > "$work/coverage-e2e.log" 2>&1 || :
      [ -f "$map" ] || { cat "$work/coverage-e2e.log" >&2; printf '%s\n' "mutation e2e: no coverage map" >&2; exit 1; }
    fi
    parallel=$(sysctl -n hw.ncpu 2> /dev/null) || parallel=1
    case $parallel in '' | *[!0-9]* | 0) parallel=1 ;; esac
    index=0
    all=''
    selected=''
    for module in "$@"; do
      index=$((index + 1))
      all="$all $index"
      mkdir -p "$work/m$index"
      printf '%s\n' "$module" > "$work/m$index/module"
      row=$(awk -v module="$module" '$1 == module' "$map")
      [ -n "$row" ] || { printf '%s\n' "test-tiers.sh: $module is not in $map" >&2; usage; }
      printf '%s\n' "$row" | cut -s -d ' ' -f 2- > "$work/m$index/tests"
      tests=$(cat "$work/m$index/tests")
      printf '%s\n' "mutation e2e: select $module: ${tests:-(no e2e test file executes it)}"
      [ -z "$tests" ] || selected="$selected $index"
    done
    # shellcheck disable=SC2086 # module indexes are numbers
    in_parallel e2e_prepare $all || exit 1
    sessions=$(printf '%s\n' "$selected" | wc -w | tr -d ' ')
    [ "$sessions" -le "$parallel" ] || sessions=$parallel
    estimate=0
    for i in $selected; do
      mutants=$(cat "$work/m$i/mutants")
      seconds=$(cat "$work/m$i/seconds")
      printf '%s\n' "mutation e2e: $(cat "$work/m$i/module"): $mutants mutants, baseline $seconds s"
      estimate=$((estimate + mutants * seconds))
    done
    [ "$sessions" -eq 0 ] || estimate=$((estimate / sessions))
    printf '%s\n' "mutation e2e: estimate $estimate s = sum(mutants x baseline) / $sessions parallel sessions"
    # shellcheck disable=SC2086
    in_parallel e2e_execute $all || exit 1
    labels=''
    i=0
    while [ "$i" -lt "$index" ]; do
      i=$((i + 1))
      labels="$labels $(cat "$work/m$i/module")=$work/m$i/dump.jsonl"
    done
    # shellcheck disable=SC2086 # module paths hold no spaces
    score e2e $labels
    ;;
  all)
    for tier in unit component live e2e; do
      sh "$repo/tests/test-tiers.sh" "$tier"
    done
    ;;
  *) usage ;;
esac
