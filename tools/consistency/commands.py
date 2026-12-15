# ruff: noqa: CPY001
"""Command line of the consistency checker: parse, call the port, report."""

from __future__ import annotations

# Runtime imports: an `if TYPE_CHECKING:` block would only add an equivalent
# mutant (`if not TYPE_CHECKING:`) to the mutation tier.
import argparse
from collections.abc import Sequence  # noqa: TC003
from pathlib import Path  # noqa: TC003
from typing import Callable

from tools.consistency.ports import ConsistencyUseCases  # noqa: TC001


class Options(argparse.Namespace):
    """Typed command-line options."""

    granularity: str


def _by_check(findings: list[str]) -> str:
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding[1]] = counts.get(finding[1], 0) + 1
    return ", ".join(f"{letter} {counts[letter]}" for letter in sorted(counts))


def main(
    argv: Sequence[str],
    use_cases: ConsistencyUseCases,
    out: Callable[[str], object],
    err: Callable[[str], object],
    root: Path,
) -> int:
    """Run the document checks, or the granularity report with `--granularity`.

    Exit 0 without findings, 1 with findings, 2 when an input cannot be read.
    """
    parser = argparse.ArgumentParser(prog="test_consistency.py", description=__doc__)
    parser.add_argument("--granularity", metavar="REGISTER", default="")
    options = parser.parse_args(argv, namespace=Options())
    try:
        if not options.granularity:
            findings = use_cases.check_documents(root)
            report = f"consistency: {len(findings)} findings ({_by_check(findings)})"
            done = "ok - 0 findings"
        else:
            findings, counts = use_cases.granularity(root, root / options.granularity)
            report = f"granularity: {counts}, {len(findings)} missing"
            done = f"ok - {counts}, 0 missing"
    except (OSError, ValueError, RuntimeError) as error:
        err(f"consistency: {error}\n")
        return 2
    for finding in findings:
        out(f"FAIL {finding}\n")
    out(f"{report if findings else done}\n")
    return 1 if findings else 0
