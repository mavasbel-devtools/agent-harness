# ruff: noqa: CPY001, PT009, PT027
"""Unit tests of `tools.consistency.checks`: one fixture pair per check."""

from __future__ import annotations

import unittest
from typing import TypeVar

from tools.consistency.checks import (
    ALL_CHECKS,
    MATRIX,
    STALE_TERMS,
    Check,
    Corpus,
    check_links,
    check_number_only_references,
    check_placeholders,
    check_section_references,
    check_selection_matrix,
    check_single_definitions,
    check_skill_skeleton,
    check_stale_terms,
    check_table_pipes,
    check_term_variants,
    parse_terms,
    run_all,
)

T = TypeVar("T")


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


AGENTS = "opencode/AGENTS.md"
SKILL = "opencode/skills/workflow-x/SKILL.md"
PLANNING = "opencode/skills/workflow-planning"
FOUNDATION = "opencode/skills/workflow-foundation"
QUALITY = "opencode/skills/workflow-quality"


def corpus(
    documents: dict[str, str],
    extra_paths: tuple[str, ...] = (),
    terms: tuple[tuple[str, str], ...] = (),
) -> Corpus:
    """Build a corpus whose tracked paths are the documents plus extras."""
    return Corpus(documents, frozenset(documents) | frozenset(extra_paths), terms)


# (a) section references ------------------------------------------------------

REFERENCES_AGENTS = "## 8. Documents: x\n4. **Diagrams** y\n"
REFERENCES_BASE = {
    AGENTS: REFERENCES_AGENTS,
    "opencode/agents/p.md": "## Order of work\n",
    SKILL: "## Steps\n",
}
REFERENCES_GOOD = (
    'See `p.md` "Order of work", skill `workflow-x` "Steps",\n'
    '`workflow-x` "Steps", `README.md` "Usage", `--flag` "value",\n'
    '`AGENTS.md` section **Documents**, section "Usage", section 8.4 Diagrams.\n'
    "```\n"
    'section "Fenced" and section 99\n'
    "```\n"
    "## Usage\n"
)
REFERENCES_BAD = (
    'See `p.md` "Nope", skill `workflow-y` "Steps", `missing.md` "X".\n'
    'Also section "Absent" and `AGENTS.md` section **Documents: diagrams**.\n'
    "Also section 12 and rule 8.9.\n"
)

# (b) stale terms --------------------------------------------------------------

STALE_GOOD = "The planner agent, drawio-designer, xcatalog.json, plan-agent.\n"
STALE_BAD = "The Plan Agent here\nuse drawio-design.\n"

# (c) number-only references ---------------------------------------------------

NUMBERS_AGENTS = "## 6. Code\n## 9. Session continuity\n1. plain item\n"
NUMBERS_GOOD = (
    "See section 6 Code and Section 9 Session continuity, rule 6 code.\n"
    "AGENTS.md section 7 is unknown here; (c) leaves it to (a).\n"
    "```\nsection 6\n```\n"
)
NUMBERS_BAD = "Read section 6.\nItem rule 9.1 here.\nSee AGENTS 9 Sessions.\n"

# (d) placeholders --------------------------------------------------------------

PLACEHOLDERS_GOOD = "Use {name}, <https://example.org> and a < b > c.\n"
PLACEHOLDERS_BAD = (
    "Use <name>\n"
    "  ```gherkin\nWhen <qty>\nThen <total>\n```\n"
    "and <replace-with-x>.\n"
    "```sh\nrun <arg>\n```\n"
)

# (f) links ---------------------------------------------------------------------

LINKS_PATHS = ("img/a.svg", "dir/sub/f.txt")
LINKS_GOOD = (
    "[a](../img/a.svg) [b](#top) [c](https://e.org) [d](/abs) [e](mailto:x)\n"
    '[f]({file}.svg) [g](../dir) [h](x.md#anchor "title") `[i](missing.md)`\n'
    "```\n[j](missing.md)\n```\n"
)
LINKS_BAD = "[a](missing.svg)\n[b](../img/a.svg)\n[c](../di) [d](../dir2)\n"

# (g) table pipes ---------------------------------------------------------------

TABLES_GOOD = "| a | b |\n|---|---|\n| 1 | 2 \\| x |\n| 3 | 4 |\n\ntext\n| c |\n| d |\n"
TABLES_BAD = (
    "| a | b |\n|---|\n| 1 |\n| 2 | 3 |\n```\n| fenced |\n```\n"
    "| x |\n|---|\n| y | z |\n"
)

# (h) single definitions --------------------------------------------------------

TERMS_AGENTS = (
    "## Terms\n- **Gate**: a command.\n## Other\nA gate is green when it passes.\n"
)
TERMS_TEMPLATE = (
    "## Terms\n"
    "| Term | Meaning |\n"
    "|---|---|\n"
    "| Port | a protocol |\n"
    "| {term} | {meaning} |\n"
    "| <term> | <meaning> |\n"
    "### Detail\n"
    "| Term | Meaning |\n"
    "|---|---|\n"
    "| Adapter | a module |\n"
)
TERMS_BAD = (
    "# U\n"
    "## Terms\n"
    "| Term | Meaning |\n"
    "|---|---|\n"
    "| `Gate` | again |\n"
    "## Notes\n"
    "A gate is a command. An adapter means one module.\n"
    "**Port**: a thing. A port has no state.\n"
    "## Terms\n"
    "- **Port**: once more\n"
    "# Top\n"
    "**Adapter**: again.\n"
)

# (i) skill skeleton ------------------------------------------------------------

SKELETON_GOOD = (
    "# X\n## When to use\n## Inputs\n## Steps\n## Kinds\n## Extra\n"
    "### Detail\n## Gate\n## Stop and recovery\n## Outputs\n### Example\n"
)
SKELETON_SHORT = (
    "## When to use\n## Inputs\n## Steps\n## Stop and recovery\n## Outputs\n"
)
SKELETON_ORDER = (
    "## When to use\n## Extra\n## Inputs\n## Steps\n## Gate\n"
    "## Stop and recovery\n## Outputs\n"
)
SKELETON_TAIL = (
    "## When to use\n## Inputs\n## Steps\n## Gate\n## Outputs\n## Stop and recovery\n"
)
SKELETON_SWAPPED = (
    "## When to use\n## Steps\n## Inputs\n## Gate\n## Stop and recovery\n## Outputs\n"
)

# (j) selection matrix ----------------------------------------------------------

MATRIX_PATHS = (
    f"{PLANNING}/SKILL.md",
    f"{PLANNING}/assets/templates/plans/delivery-plan.md",
    f"{FOUNDATION}/SKILL.md",
    f"{FOUNDATION}/assets/templates/a.md",
    f"{QUALITY}/SKILL.md",
    f"{QUALITY}/assets/templates/b.md",
)
MATRIX_GOOD = (
    "| Skill | Artifacts |\n"
    "|---|---|\n"
    "| `workflow-planning` | `assets/templates/plans/delivery-plan.md` |\n"
    "\n"
    "| Evidence | Skill | Required artifacts | Required scenarios | Notes |\n"
    "|---|---|---|---|---|\n"
    "| Code | `workflow-foundation`, `workflow-quality` | "
    "`assets/templates/a.md`, `workflow-quality/assets/templates/b.md` | — | x |\n"
    "| Plan | `workflow-planning` | `{p}` `assets/templates/plans/delivery-plan.md` "
    "| - | |\n"
    "| Short | `workflow-planning` |\n"
    "\n"
    "| Candidate | Artifacts |\n"
    "|---|---|\n"
    "| x | prose only |\n"
)
MATRIX_BAD = (
    "| Evidence | Skill | Required artifacts | Required scenarios |\n"
    "|---|---|---|---|\n"
    "| Code | `workflow-foundation` | product tree | `assets/templates/zzz.md` |\n"
    "| Other | `workflow-quality` | `assets/templates/a.md` |\n"
    "| Prefixed | `workflow-quality` | `workflow-quality/assets/templates/none.md` "
    "| `workflow-foundation/assets/templates/a.md` |\n"
)

SKELETON_MESSAGE = (
    "level-2 headings must be When to use, Inputs, Steps, …, Gate, "
    "Stop and recovery, Outputs"
)

TERMS = (("supplementary", "supplemental"),)

POSITIVE: dict[str, tuple[Check, Corpus]] = {
    "a": (
        check_section_references,
        corpus({**REFERENCES_BASE, "README.md": REFERENCES_GOOD}),
    ),
    "b": (check_stale_terms, corpus({"a.md": STALE_GOOD})),
    "c": (
        check_number_only_references,
        corpus({AGENTS: NUMBERS_AGENTS, "a.md": NUMBERS_GOOD}),
    ),
    "d": (check_placeholders, corpus({"a.md": PLACEHOLDERS_GOOD, "a.yaml": "<x>"})),
    "e": (
        check_term_variants,
        corpus({"a.md": "supplemental kinds; supplementary-x\n"}, terms=TERMS),
    ),
    "f": (check_links, corpus({"docs-a/x.md": LINKS_GOOD}, LINKS_PATHS)),
    "g": (check_table_pipes, corpus({"a.md": TABLES_GOOD, "b.yaml": "| a |\n|"})),
    "h": (
        check_single_definitions,
        corpus({AGENTS: TERMS_AGENTS, "t.md": TERMS_TEMPLATE, "x.yaml": "a gate is a"}),
    ),
    "i": (
        check_skill_skeleton,
        corpus({SKILL: SKELETON_GOOD, "README.md": "## Other\n"}),
    ),
    "j": (check_selection_matrix, corpus({MATRIX: MATRIX_GOOD}, MATRIX_PATHS)),
}

NEGATIVE: dict[str, tuple[Check, Corpus, list[str]]] = {
    "a": (
        check_section_references,
        corpus({**REFERENCES_BASE, "README.md": REFERENCES_BAD}),
        [
            "(a) README.md:1: \"Nope\" is no heading of ['opencode/agents/p.md']",
            (
                '(a) README.md:1: "Steps" is no heading of '
                "['opencode/skills/workflow-y/SKILL.md']"
            ),
            '(a) README.md:1: "X" is no heading of []',
            "(a) README.md:2: \"Absent\" is no heading of ['README.md']",
            (
                '(a) README.md:2: "Documents: diagrams" is no heading of '
                "['opencode/AGENTS.md']"
            ),
            "(a) README.md:3: opencode/AGENTS.md has no section 12",
            "(a) README.md:3: opencode/AGENTS.md has no section 8.9",
        ],
    ),
    "b": (
        check_stale_terms,
        corpus({"a.md": STALE_BAD}),
        [
            "(b) a.md:1: stale term 'plan agent'",
            "(b) a.md:2: stale term 'drawio-design'",
        ],
    ),
    "c": (
        check_number_only_references,
        corpus({AGENTS: NUMBERS_AGENTS, "a.md": NUMBERS_BAD}),
        [
            "(c) a.md:1: number-only 'section 6'; write 'section 6 Code'",
            "(c) a.md:2: 'rule 9.1' cites an item without a bold label",
            "(c) a.md:3: number-only 'AGENTS 9'; write 'AGENTS 9 Session continuity'",
        ],
    ),
    "d": (
        check_placeholders,
        corpus({"a.md": PLACEHOLDERS_BAD}),
        [
            "(d) a.md:1: placeholder '<name>'; write '{name}'",
            "(d) a.md:6: placeholder '<replace-with-x>'; write '{replace-with-x}'",
            "(d) a.md:8: placeholder '<arg>'; write '{arg}'",
        ],
    ),
    "e": (
        check_term_variants,
        corpus({"a.md": "x\nSupplementary kinds\n"}, terms=TERMS),
        ["(e) a.md:2: 'supplementary'; write 'supplemental'"],
    ),
    "f": (
        check_links,
        corpus({"docs-a/x.md": LINKS_BAD}, LINKS_PATHS),
        [
            "(f) docs-a/x.md:1: link target 'missing.svg' does not exist",
            "(f) docs-a/x.md:3: link target '../di' does not exist",
            "(f) docs-a/x.md:3: link target '../dir2' does not exist",
        ],
    ),
    "g": (
        check_table_pipes,
        corpus({"a.md": TABLES_BAD}),
        [
            "(g) a.md:2: 2 pipes; the header has 3",
            "(g) a.md:3: 2 pipes; the header has 3",
            "(g) a.md:10: 3 pipes; the header has 2",
        ],
    ),
    "h": (
        check_single_definitions,
        corpus({AGENTS: TERMS_AGENTS, "t.md": TERMS_TEMPLATE, "u.md": TERMS_BAD}),
        [
            "(h) u.md:5: '`Gate`' is also defined at opencode/AGENTS.md:2",
            "(h) u.md:10: 'Port' is also defined at t.md:4",
            (
                "(h) u.md:7: 'Gate' is defined again; "
                "the definition is opencode/AGENTS.md:2"
            ),
            "(h) u.md:8: 'Port' is defined again; the definition is t.md:4",
            "(h) u.md:7: 'Adapter' is defined again; the definition is t.md:10",
            "(h) u.md:12: 'Adapter' is defined again; the definition is t.md:10",
        ],
    ),
    "i": (
        check_skill_skeleton,
        corpus(
            {
                "opencode/skills/a/SKILL.md": SKELETON_SHORT,
                "opencode/skills/b/SKILL.md": SKELETON_ORDER,
                "opencode/skills/c/SKILL.md": SKELETON_TAIL,
                "opencode/skills/d/SKILL.md": SKELETON_SWAPPED,
            }
        ),
        [
            (
                f"(i) opencode/skills/a/SKILL.md:1: {SKELETON_MESSAGE}; "
                "found ['when to use', "
                "'inputs', 'steps', 'stop and recovery', 'outputs']"
            ),
            (
                f"(i) opencode/skills/b/SKILL.md:1: {SKELETON_MESSAGE}; "
                "found ['when to use', "
                "'extra', 'inputs', 'steps', 'gate', 'stop and recovery', 'outputs']"
            ),
            (
                f"(i) opencode/skills/c/SKILL.md:1: {SKELETON_MESSAGE}; "
                "found ['when to use', "
                "'inputs', 'steps', 'gate', 'outputs', 'stop and recovery']"
            ),
            (
                f"(i) opencode/skills/d/SKILL.md:1: {SKELETON_MESSAGE}; "
                "found ['when to use', "
                "'steps', 'inputs', 'gate', 'stop and recovery', 'outputs']"
            ),
        ],
    ),
    "j": (
        check_selection_matrix,
        corpus({MATRIX: MATRIX_BAD}, MATRIX_PATHS),
        [
            f"(j) {MATRIX}:3: 'product tree' names no template path",
            f"(j) {MATRIX}:3: `assets/templates/zzz.md` exists under no skill",
            (
                f"(j) {MATRIX}:4: `assets/templates/a.md` belongs to "
                "['workflow-foundation'], not ['workflow-quality']"
            ),
            (
                f"(j) {MATRIX}:5: `workflow-quality/assets/templates/none.md` exists "
                "under no skill"
            ),
            (
                f"(j) {MATRIX}:5: `workflow-foundation/assets/templates/a.md` "
                "belongs to ['workflow-foundation'], not ['workflow-quality']"
            ),
        ],
    ),
}


class ChecksTest(unittest.TestCase):
    """Each check accepts its positive and rejects its negative fixture."""

    def test_each_check_accepts_its_positive_fixture(self) -> None:
        """Ten checks, no findings.

        Scenario: consistency-checker/check-documents/unit/positive
        """
        equal(self, [letter for letter, _ in ALL_CHECKS], list("abcdefghij"))
        for letter, (check, fixture) in POSITIVE.items():
            with self.subTest(check=letter):
                self.assertIs(dict(ALL_CHECKS)[letter], check)
                equal(self, check(fixture), [])

    def test_each_check_rejects_its_negative_fixture(self) -> None:
        """Ten checks, each with its exact findings.

        Scenario: consistency-checker/check-documents/unit/negative
        """
        for letter, (check, fixture, expected) in NEGATIVE.items():
            with self.subTest(check=letter):
                equal(self, check(fixture), expected)

    def test_missing_selection_matrix_is_a_finding(self) -> None:
        """Without the matrix file, check (j) reports it."""
        equal(
            self,
            check_selection_matrix(corpus({})),
            [f"(j) {MATRIX}:1: the selection matrix is missing"],
        )

    def test_without_agents_every_numbered_reference_is_unknown(self) -> None:
        """Checks (a) and (c) read section numbers from AGENTS.md only."""
        documents = corpus({"a.md": "section 6 Code\n"})
        equal(
            self,
            check_section_references(documents),
            ["(a) a.md:1: opencode/AGENTS.md has no section 6"],
        )
        equal(self, check_number_only_references(documents), [])

    def test_stale_terms_are_the_audited_list(self) -> None:
        """The denylist is the one of the plan's step 6."""
        equal(
            self,
            STALE_TERMS,
            (
                "plan agent",
                "build agent",
                "Plan-mode",
                "current planner",
                "{config}/managed",
                "drawio-design",
                "catalog.json",
                "validate_artifacts",
            ),
        )

    def test_run_all_keeps_check_order(self) -> None:
        """Findings come check by check, (a) first."""
        documents = corpus(
            {"a.md": "Use drawio-design <x>.\n", "b.md": "section 3\n"},
        )
        equal(
            self,
            run_all(documents),
            [
                "(a) b.md:1: opencode/AGENTS.md has no section 3",
                "(b) a.md:1: stale term 'drawio-design'",
                "(d) a.md:1: placeholder '<x>'; write '{x}'",
                f"(j) {MATRIX}:1: the selection matrix is missing",
            ],
        )


class ParseTermsTest(unittest.TestCase):
    """The terms file format."""

    def test_rows_are_read_in_order(self) -> None:
        """Header, then variant and preferred term per row."""
        equal(
            self,
            parse_terms('variant\tpreferred\nsupplementary\tsupplemental\n"a\tb\n'),
            (("supplementary", "supplemental"), ('"a', "b")),
        )
        equal(self, parse_terms("variant\tpreferred\n"), ())

    def test_malformed_files_are_rejected(self) -> None:
        """Missing or wrong header, wrong field count or empty field."""
        cases = {
            "": "the header must be",
            "term\tpreferred\n": "the header must be",
            "zz\tpreferred\n": "the header must be",
            "variant\tpreferred\none\n": "line 2: expected two non-empty fields",
            "variant\tpreferred\na\tb\tc\n": "line 2: expected two",
            "variant\tpreferred\na\tb\n\tb\n": "line 3: expected two",
            "variant\tpreferred\na\t\n": "line 2: expected two",
        }
        for text, message in cases.items():
            with self.subTest(text=text), self.assertRaises(ValueError) as caught:
                parse_terms(text)
            self.assertIn(message, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
