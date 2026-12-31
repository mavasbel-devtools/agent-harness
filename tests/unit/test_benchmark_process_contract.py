# ruff: noqa: CPY001, PT009
"""Unit tests of the disposable agent-session attempt benchmark contract."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = "opencode/skills/coding-benchmark/SKILL.md"
METHOD = "opencode/skills/coding-benchmark/references/benchmark-method.md"
SPEC = "opencode/skills/coding-benchmark/assets/templates/designs/documents/quality/benchmark-spec.md"
REPORT = "opencode/skills/coding-benchmark/assets/templates/designs/documents/quality/benchmark-report.md"


def read(path: str) -> str:
    """Return the UTF-8 text of a repository file."""
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


class BenchmarkProcessContractTest(unittest.TestCase):
    """The benchmark process requires three disposable agent-session attempts."""

    def test_skill_requires_three_disposable_attempts(self) -> None:
        text = read(SKILL)
        for token in (
            "Run at least three disposable agent-session attempts.",
            "fresh, disposable copy of a held-out benchmark session workspace",
            "Never run in the source session or modify the source snapshot.",
            "benchmark-session-attempt/v1",
            "fewer than three valid attempts or any failed gate blocks integration",
        ):
            with self.subTest(token=token):
                self.assertIn(token, text)

    def test_method_defines_attempt_evidence_and_fail_closed_rules(self) -> None:
        text = read(METHOD)
        for token in (
            "### 8. Disposable agent-session attempts",
            "A held-out session is any session that is not listed in",
            "attempt-{n}.json",
            "benchmark-session-attempt/v1",
            "Fewer than three valid attempts",
            "Any attempt gate exits nonzero or agent run fails",
            "Three valid attempts, all gates exit 0 in each",
        ):
            with self.subTest(token=token):
                self.assertIn(token, text)

    def test_templates_record_three_attempts(self) -> None:
        spec = read(SPEC)
        report = read(REPORT)
        for token in (
            "## Disposable agent-session attempts",
            "At least `3` fresh independent copies under scratch",
            "Every gate exits `0` in all `3` valid attempts",
        ):
            with self.subTest(token=token):
                self.assertIn(token, spec)
        for token in (
            "## Disposable agent-session attempts",
            "Valid attempts: `{n}` of at least `3`",
            "Disposable session isolation",
            "Attempt gate pass",
        ):
            with self.subTest(token=token):
                self.assertIn(token, report)


if __name__ == "__main__":
    unittest.main()
