# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The checker's command line: options, dispatch, exit status and messages.

Usage errors leave through argparse: a message on standard error and
SystemExit(2).
"""

import argparse
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Optional

from tools.common.ports import Console
from tools.template_contracts.diagrams import DIAGRAM_KINDS
from tools.template_contracts.ports import TemplateCheckUseCases

DESCRIPTION = """Validate template contracts using Python's standard library only.

TSV cells contain semicolon-separated required regular expressions; alternatives
use |. Matching ignores case, Markdown punctuation, and hyphenation. No heading
names are prescribed. Add a contract deliberately when adding a template.
"""
LIBRARY_OK = (
    "ok - {count} templates: exact inventory, semantic/artifact/gate/"
    "negative/diagram contracts, distinct bodies and substantive paragraphs\n"
    "ok - {pairs} diagram pairs: exact inventory, one page, titles, box limits, "
    "notation and source/embedded-SVG model equality (independent of checkout "
    "mtimes)\n"
)


class Options(argparse.Namespace):
    """Typed command-line options."""

    framework: Path
    schemas: Path
    content: Path
    self_test: bool
    scratch: Optional[Path]  # noqa: FA100 - Python 3.9 evaluates this annotation


def _parser(root: Path) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("--framework", type=Path, default=root / "opencode")
    parser.add_argument(
        "--schemas", type=Path, default=root / "tests/template-schemas.tsv"
    )
    parser.add_argument(
        "--content", type=Path, default=root / "tests/template-content.tsv"
    )
    parser.add_argument(
        "--self-test", action="store_true", help="run isolated validator controls only"
    )
    parser.add_argument(
        "--scratch", type=Path, help="owned scratch directory required for controls"
    )
    return parser


def main(
    argv: Sequence[str],
    use_cases: TemplateCheckUseCases,
    console: Console,
    root: Path,
) -> int:
    """Run the library check or the self-test; return the exit status."""
    parser = _parser(root)
    options = parser.parse_args(argv, namespace=Options())
    if options.self_test and options.scratch is None:
        parser.error("--self-test requires --scratch with an owned scratch directory")
    try:
        if options.scratch is not None and options.self_test:
            use_cases.self_test(options.scratch)
            return 0
        findings, count = use_cases.validate_library(
            options.framework, options.schemas, options.content
        )
    except (OSError, ValueError, KeyError, TypeError, re.error) as error:
        console.err(f"FAIL - template contracts: {error}\n")
        return 1
    if findings:
        console.err("".join(f"FAIL - {finding}\n" for finding in findings))
        console.err(
            f"FAIL - {len(findings)} contract findings across {count} templates\n"
        )
        return 1
    console.out(LIBRARY_OK.format(count=count, pairs=len(DIAGRAM_KINDS)))
    return 0
