# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Unit tests of `tools.template_contracts.contracts`."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar

from tests.fakes.filesystem import FakeFileSystem
from tools.template_contracts import contracts

if TYPE_CHECKING:
    import xml.etree.ElementTree as ET

T = TypeVar("T")
NONE: list[str] = []
RULES = Path("/r/AGENTS.md")
SECTION = "4. **Diagrams** source svg export embeds gate\n5. **Review** x\n"
GATE = "Verification command: run. Expected result: exit 0."
README = "designs/diagrams/README.md"


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


def words(count: int, stem: str = "w") -> str:
    """Return `count` distinct words."""
    return " ".join(f"{stem}{n}" for n in range(count))


def fresh(text: str) -> str:
    """Return an equal string that is not the interned constant `text`."""
    return "".join(list(text))


def no_boxes(_: ET.Element) -> tuple[int, list[str]]:
    """Fail: the content checks never count boxes."""
    raise AssertionError


class NormalizeBodyTest(unittest.TestCase):
    """Text normalization and heading removal."""

    def test_normalize(self) -> None:
        """Case folds, punctuation and runs of space collapse, `_` stays."""
        equal(
            self, contracts.normalize("  Straße-Name,\n**A_b**  "), "strasse name a_b"
        )
        equal(self, contracts.normalize("x!!y"), "x y")

    def test_body_drops_headings_only(self) -> None:
        """One to six hashes and a space make a heading, also indented."""
        text = "# a\n  ### b\n###### c\n####### d\n#e\ntext\n## \n"
        equal(self, contracts.body(text), "####### d\n#e\ntext")


class SharedInvariantTest(unittest.TestCase):
    """Short storage and accounting statements are exempt."""

    def test_diagram_storage(self) -> None:
        """A storage sentence naming source, svg and export, at most 75 words."""
        for verb in ("store", "keep", "save", "copy"):
            for quantifier in ("each", "the", "both", "every"):
                with self.subTest(verb=verb, quantifier=quantifier):
                    text = f"{verb} {quantifier} diagram source as svg export"
                    self.assertTrue(contracts.shared_invariant(text))
        self.assertTrue(contracts.shared_invariant("keep the source svg export"))
        for text in (
            "keep the sources svg export",
            "x keep the source svg export",
            "keep the source and its export",
            "keep the source svg",
            "keep the source export",
            "make the source svg export",
            "keep a source svg export",
        ):
            with self.subTest(text=text):
                self.assertFalse(contracts.shared_invariant(text))

    def test_accounting(self) -> None:
        """A score sentence naming killed, timeout, survived and coverage."""
        tail = " killed timeout survived coverage"
        for head in ("score is", "mutation score equals", "score killed"):
            with self.subTest(head=head):
                self.assertTrue(contracts.shared_invariant(head + tail))
        for text in (
            "scores is" + tail,
            "the score is" + tail,
            "score was" + tail,
            "score is killed timeout survived",
            "score is killed timeout coverage",
            "score is killed survived coverage",
            "score is timeout survived coverage",
        ):
            with self.subTest(text=text):
                self.assertFalse(contracts.shared_invariant(text))

    def test_length_limit(self) -> None:
        """75 words are exempt, 76 are not."""
        base = "keep the source svg export "
        self.assertTrue(contracts.shared_invariant(base + words(70)))
        self.assertFalse(contracts.shared_invariant(base + words(71)))


class ParagraphTest(unittest.TestCase):
    """Paragraph splitting and substantive paragraphs."""

    def test_paragraphs(self) -> None:
        """Blank lines, also holding spaces, split paragraphs."""
        equal(self, contracts.paragraphs("a\nb\n\nc\n  \t\nd"), ["a\nb", "c", "d"])

    def test_substantive_paragraphs(self) -> None:
        """24 words count, 23 do not; table rows count one by one."""
        long = words(24)
        short = words(23, "s")
        row = "| " + words(24, "r") + " |"
        invariant = "keep the source svg export " + words(20, "i")
        text = (
            f"# {words(30, 'h')}\n{long}\n\n{short}\n\n"
            f"  {row}\n| {short} |\n\n{invariant}"
        )
        equal(
            self,
            contracts.substantive_paragraphs(text),
            {long, contracts.normalize(row)},
        )

    def test_unpiped_paragraph_stays_whole(self) -> None:
        """A paragraph not starting with a pipe is one chunk."""
        text = words(12) + "\n" + words(12, "x")
        equal(self, contracts.substantive_paragraphs(text), {contracts.normalize(text)})


class DiagramInstructionsTest(unittest.TestCase):
    """The text that diagram contracts read."""

    def test_diagram_sections(self) -> None:
        """Sections whose heading names a diagram, visual model or notation."""
        text = (
            "intro diagram\n# Diagrams\nflowchart\n## Other\nskip\n"
            "### Visual Model\nmodel\n#### NOTATION\numl\n#x diagram\nkept\n"
        )
        equal(
            self,
            contracts.diagram_instructions(text),
            "diagrams flowchart visual model model notation uml x diagram kept",
        )

    def test_fallback_to_diagram_paragraphs(self) -> None:
        """Without a diagram section, paragraphs naming diagram or drawio."""
        text = "# Title\nnone\n\nA Diagram here\n\nnothing\n\nthe DRAWIO file"
        equal(
            self, contracts.diagram_instructions(text), "a diagram here the drawio file"
        )
        equal(self, contracts.diagram_instructions("plain"), "")


class InheritedStorageTest(unittest.TestCase):
    """A reference to AGENTS.md 8.4 may replace the source and svg words."""

    def setUp(self) -> None:
        """Write a rules file with a complete Diagrams item."""
        self.fs = FakeFileSystem()
        self.fs.add_file(RULES, SECTION.encode())

    def inherited(self, instructions: str = "agents md section 8 4") -> bool:
        """Return whether the instructions inherit the storage obligations."""
        return contracts.inherited_diagram_storage(self.fs, instructions, RULES)

    def test_reference_forms(self) -> None:
        """`agents 8 4`, with `md` and `section` optional."""
        for text in (
            "agents 8 4",
            "agents md 8 4",
            "agents section 8 4",
            "x agents md section 8 4 y",
        ):
            with self.subTest(text=text):
                self.assertTrue(self.inherited(text))
        for text in ("agents 8 5", "agent 8 4", "agents md section 84", ""):
            with self.subTest(text=text):
                self.assertFalse(self.inherited(text))

    def test_rules_must_hold_every_term(self) -> None:
        """A missing file or term, or no Diagrams item, gives False."""
        self.fs.unlink(RULES)
        self.assertFalse(self.inherited())
        self.fs.add_dir(RULES)
        self.assertFalse(self.inherited())
        for term in ("source", "svg", "export", "embeds", "gate"):
            with self.subTest(term=term):
                self.fs.add_file(
                    Path("/s/AGENTS.md"), SECTION.replace(term, "x").encode()
                )
                found = contracts.inherited_diagram_storage(
                    self.fs, "agents 8 4", Path("/s/AGENTS.md")
                )
                self.assertFalse(found)
        for text in (
            "3. **Diagrams** source svg export embeds gate",
            "4. Diagrams source svg export embeds gate",
            " 4. **Diagrams** source svg export embeds gate",
        ):
            with self.subTest(text=text):
                self.fs.add_file(Path("/s/AGENTS.md"), text.encode())
                found = contracts.inherited_diagram_storage(
                    self.fs, "agents 8 4", Path("/s/AGENTS.md")
                )
                self.assertFalse(found)

    def test_section_ends_at_the_next_item(self) -> None:
        """Terms after the next numbered item do not count; the end of file does."""
        self.fs.add_file(
            RULES, b"4. **Diagrams** source svg\n5. **Review** export embeds gate\n"
        )
        self.assertFalse(self.inherited())
        self.fs.add_file(RULES, b"x\n4. **Diagrams** source\nsvg export\n\nembeds gate")
        self.assertTrue(self.inherited())
        self.fs.add_file(
            RULES, b"4. **Diagrams** source svg\n10. **R** export embeds gate\n"
        )
        self.assertFalse(self.inherited())
        self.fs.add_file(RULES, b"4. **Diagrams** source svg\r\nexport embeds gate\r\n")
        self.assertTrue(self.inherited())

    def test_terms_are_whole_words(self) -> None:
        """`sources` is not `source`."""
        self.fs.add_file(RULES, SECTION.replace("source", "sources").encode())
        self.assertFalse(self.inherited())


class GenericTablesTest(unittest.TestCase):
    """Generic two-column tables and the decision triad."""

    def tables(self, text: str) -> list[str]:
        """Return the generic table headers of `text`."""
        return list(contracts.generic_tables(text))

    def test_generic_headers(self) -> None:
        """Field/item/aspect by value/detail(s)/description, two columns."""
        for first in ("Field", "Item", "Aspect"):
            for second in ("Value", "Detail", "Details", "Description"):
                with self.subTest(first=first, second=second):
                    header = f"| {first} | {second} |"
                    equal(
                        self, self.tables(f"{header}\n|---|---|\n| a | b |"), [header]
                    )
        for header in (
            "| Field | Value | X |",
            "| Name | Value |",
            "| Field | Kind |",
            "| Field |",
        ):
            with self.subTest(header=header):
                equal(self, self.tables(f"{header}\n|---|---|\n| a | b |"), NONE)

    def test_metadata_tables_are_specific(self) -> None:
        """Three or more known metadata keys make a specific table."""
        rows = "| Objective | x |\n| Repository | y |\n"
        table = "  | Field | Value |\n|---|---|\n" + rows
        equal(self, self.tables(table), ["| Field | Value |"])
        equal(self, self.tables(table + "| Plan path | z |"), NONE)
        equal(self, self.tables(table + "| Plan path | z |\n| Phase | p |"), NONE)
        every = "".join(f"| {key} | v |\n" for key in sorted(contracts.METADATA_KEYS))
        equal(self, self.tables("| Field | Value |\n|-|-|\n" + every), NONE)
        equal(self, self.tables(table + "| Unknown | z |"), ["| Field | Value |"])

    def test_triad_is_generic_in_any_table(self) -> None:
        """Decision, required evidence and failure handling rows."""
        triad = "| Decision | a |\n| Required evidence | b |\n| Failure handling | c |"
        equal(
            self,
            self.tables("| Step | Rule | X |\n|-|-|-|\n" + triad),
            ["| Step | Rule | X |"],
        )
        equal(self, self.tables("| Step | Rule |\n|-|-|\n" + triad[:-28]), NONE)
        extra = triad + "\n| Owner | d |"
        equal(
            self, self.tables("| Step | Rule |\n|-|-|\n" + extra), ["| Step | Rule |"]
        )

    def test_tables_are_found_per_paragraph(self) -> None:
        """Prose paragraphs are skipped; each table paragraph is checked."""
        text = "prose\n\n| Field | Value |\n|-|-|\n\nmore\n\n| Item | Detail |\n|-|-|"
        equal(self, self.tables(text), ["| Field | Value |", "| Item | Detail |"])


class ContractErrorsTest(unittest.TestCase):
    """Required words, gate block, filler and diagram obligations."""

    def setUp(self) -> None:
        """Create the rules file."""
        self.fs = FakeFileSystem()
        self.fs.add_file(RULES, SECTION.encode())
        self.contracts = {
            "path": "a.md",
            "artifacts": "ledger",
            "gate": "verification command;expected result",
            "negative": "-",
            "diagram": "flowchart;source;svg",
        }
        self.text = (
            "# Title words here\n\n" + words(30) + " ledger\n\n" + GATE + "\n\n"
            "## Diagram\nflowchart source svg\n"
        )

    def errors(self, text: str | None = None, name: str = "a.md") -> list[str]:
        """Return the findings of one template."""
        return contracts.contract_errors(
            self.fs, name, self.text if text is None else text, self.contracts, RULES
        )

    def test_valid_template(self) -> None:
        """Every requirement met: no finding."""
        equal(self, self.errors(), NONE)

    def test_missing_requirements(self) -> None:
        """Each pattern that does not match is reported once."""
        text = self.text.replace("ledger", "book").replace("flowchart", "state")
        equal(
            self,
            self.errors(text),
            [
                "a.md: missing artifacts requirement /ledger/",
                "a.md: missing diagram requirement /flowchart/",
            ],
        )

    def test_title_words_do_not_count(self) -> None:
        """A requirement met only in the title line is missing."""
        text = self.text.replace(" ledger", "").replace(
            "# Title words here", "# ledger"
        )
        equal(self, self.errors(text), ["a.md: missing artifacts requirement /ledger/"])

    def test_diagram_words_outside_diagram_sections_do_not_count(self) -> None:
        """The diagram field reads only diagram sections."""
        text = "flowchart\n\n" + self.text.replace("flowchart source svg", "none")
        equal(
            self,
            self.errors(text),
            [
                "a.md: missing diagram requirement /flowchart/",
                "a.md: missing diagram requirement /source/",
                "a.md: missing diagram requirement /svg/",
            ],
        )

    def test_inherited_storage(self) -> None:
        """A verified 8.4 reference replaces source and svg, never other words."""
        text = self.text.replace(
            "flowchart source svg", "flowchart per AGENTS.md section 8.4"
        )
        equal(self, self.errors(text), NONE)
        self.contracts["artifacts"] = "source"
        equal(self, self.errors(text), ["a.md: missing artifacts requirement /source/"])
        self.contracts["diagram"] = "flowchart;svgs"
        equal(
            self,
            self.errors(text),
            [
                "a.md: missing artifacts requirement /source/",
                "a.md: missing diagram requirement /svgs/",
            ],
        )

    def test_readme_reads_whole_text_for_diagrams(self) -> None:
        """The diagram README's whole body is its diagram scope; it needs no gate."""
        text = (
            "# R\n" + words(40) + " ledger flowchart source svg "
            "verification command expected result\n"
        )
        equal(self, self.errors(text, README), NONE)
        equal(
            self,
            self.errors(text, "b.md"),
            [
                "b.md: missing diagram requirement /flowchart/",
                "b.md: missing diagram requirement /source/",
                "b.md: missing diagram requirement /svg/",
            ],
        )

    def test_names_after_the_readme_are_ordinary_templates(self) -> None:
        """Only the README itself is exempt; an equal built name is exempt too."""
        text = "flowchart\n\n" + self.text.replace("flowchart source svg", "none")
        found = self.errors(text, "z.md")
        self.assertIn("z.md: missing diagram requirement /flowchart/", found)
        gate = self.text.replace("run. Expected", "run.\n\nExpected")
        self.assertIn(
            "z.md: no coherent gate block binds a check/command to an "
            "expected output, exit status or threshold",
            self.errors(gate, "z.md"),
        )
        self.contracts["gate"] = "ledger"
        readme = "# R\n" + words(40) + " ledger flowchart source svg\n"
        equal(self, self.errors(readme, fresh(README)), NONE)

    def test_built_field_names_and_dash_cells(self) -> None:
        """Contracts read from a file hold non-interned keys and cells."""
        self.contracts = {
            fresh(key): fresh(value) for key, value in self.contracts.items()
        }
        equal(self, self.errors(), NONE)
        text = "flowchart\n\n" + self.text.replace("flowchart source svg", "none")
        self.assertIn(
            "a.md: missing diagram requirement /flowchart/", self.errors(text)
        )
        text = self.text.replace("flowchart source svg", "flowchart per AGENTS.md 8.4")
        equal(self, self.errors(text), NONE)

    def test_patterns_sorting_before_the_dash_are_checked(self) -> None:
        """A pattern such as `(ledger)` is a requirement, not a `-` cell."""
        self.contracts["artifacts"] = "(book)"
        equal(self, self.errors(), ["a.md: missing artifacts requirement /(book)/"])

    def test_only_diagram_patterns_are_inherited(self) -> None:
        """A gate pattern `source` is never satisfied by the 8.4 reference."""
        text = self.text.replace("flowchart source svg", "flowchart per AGENTS.md 8.4")
        self.contracts["gate"] = "verification command;source"
        found = self.errors(text)
        self.assertIn("a.md: missing gate requirement /source/", found)

    def test_word_minimum(self) -> None:
        """Markdown needs 35 body words; other files do not."""
        text = "ledger " + GATE + "\n\n# Diagram\nflowchart source svg\n" + words(23)
        message = (
            "a.md: template has fewer than 35 body words; "
            "provide usable fields/instructions"
        )
        equal(self, self.errors(text), [message])
        equal(self, self.errors(text + " w23"), NONE)
        equal(self, self.errors(text, "a.tsv"), NONE)

    def test_gate_block(self) -> None:
        """One paragraph must match every gate pattern and a runnable gate."""
        message = (
            "a.md: no coherent gate block binds a check/command to an "
            "expected output, exit status or threshold"
        )
        split = self.text.replace("run. Expected", "run.\n\nExpected")
        equal(self, self.errors(split), [message])
        self.contracts["gate"] = "expected result"
        weak = self.text.replace(GATE, "Expected result: exit 0.")
        equal(self, self.errors(weak), [message])
        equal(self, self.errors(weak, "a.tsv"), NONE)
        reversed_gate = self.text.replace(GATE, "Expected result: run the command.")
        equal(self, self.errors(reversed_gate), NONE)

    def test_dash_and_path_cells_are_not_patterns(self) -> None:
        """`-` and the path column require nothing."""
        self.contracts["negative"] = "-"
        self.contracts["path"] = "zzz"
        equal(self, self.errors(), NONE)

    def test_filler(self) -> None:
        """Generic filler phrases and tables are reported."""
        filler = (
            "\n\n**Decision:** <decision>\n\n"
            "Fill in the table as appropriate.\n\n| Field | Value |\n|-|-|\n"
        )
        equal(
            self,
            self.errors(self.text + filler),
            [
                "a.md: generic filler/table boilerplate /"
                + contracts.GENERIC_FILLER[0]
                + "/; use case-specific fields",
                "a.md: generic filler/table boilerplate /"
                + contracts.GENERIC_FILLER[1]
                + "/; use case-specific fields",
                (
                    "a.md: generic filler/table boilerplate '| Field | Value |'; "
                    "use case-specific fields (specific plan/session metadata "
                    "is permitted)"
                ),
            ],
        )
        for text in (
            "**Failure handling:**  <handling>",
            "fill out this section with relevant information",
            "**Required evidence:**<evidence>",
        ):
            with self.subTest(text=text):
                self.assertEqual(len(self.errors(self.text + "\n\n" + text)), 1)


class DuplicationTest(unittest.TestCase):
    """Copied documents, bodies and repeated paragraphs."""

    def test_full_and_body_copies(self) -> None:
        """Equal normalized text, or equal text without headings."""
        alpha = "# A\n" + words(30)
        equal(
            self,
            contracts.duplication_errors({"b": alpha.upper(), "a": alpha}),
            ["b: normalized full-body equality with a"],
        )
        equal(
            self,
            contracts.duplication_errors({"a": alpha, "b": "# B\n" + words(30)}),
            ["b: copied body from a (headings/titles stripped)"],
        )

    def test_repeated_paragraphs(self) -> None:
        """Two shared paragraphs, or 80 shared words, are reported."""
        one, two = words(30, "p"), words(30, "q")
        texts = {"a": f"{one}\n\n{two}\n\nalpha", "b": f"{one}\n\n{two}\n\nbeta"}
        equal(
            self,
            contracts.duplication_errors(texts),
            [
                (
                    "b: repeats 2 substantive paragraphs (60 words) from a; "
                    f"first repeated text: {one[:120]!r}"
                )
            ],
        )
        texts = {"a": f"{one}\n\nalpha", "b": f"{one}\n\nbeta"}
        equal(self, contracts.duplication_errors(texts), NONE)
        long = words(80, "l")
        texts = {"a": f"{long}\n\nalpha", "b": f"{long}\n\nbeta"}
        found = contracts.duplication_errors(texts)
        equal(
            self,
            found,
            [
                (
                    "b: repeats 1 substantive paragraphs (80 words) from a; "
                    f"first repeated text: {long[:120]!r}"
                )
            ],
        )
        shorter = words(79, "l")
        texts = {"a": f"{shorter}\n\nalpha", "b": f"{shorter}\n\nbeta"}
        equal(self, contracts.duplication_errors(texts), NONE)

    def test_unequal_texts_in_either_order_are_not_copies(self) -> None:
        """A first text sorting after the second is no copy."""
        texts = {"a": "# Z\nzz " + words(30), "b": "# A\naa " + words(30)}
        equal(self, contracts.duplication_errors(texts), NONE)
        texts = {"a": "# A\nzz " + words(30), "b": "# A\naa " + words(30)}
        equal(self, contracts.duplication_errors(texts), NONE)

    def test_only_shared_paragraphs_count(self) -> None:
        """Paragraphs found in one text only are not repetitions."""
        one, two, three = words(30, "p"), words(30, "q"), words(30, "r")
        texts = {"a": f"{one}\n\n{two}", "b": f"{one}\n\n{three}"}
        equal(self, contracts.duplication_errors(texts), NONE)

    def test_limits_are_minimums(self) -> None:
        """Three shared paragraphs and 81 shared words are reported too."""
        one, two, three = words(25, "p"), words(25, "q"), words(25, "r")
        texts = {
            "a": f"{one}\n\n{two}\n\n{three}\n\nx",
            "b": f"{one}\n\n{two}\n\n{three}\n\ny",
        }
        self.assertIn(
            "repeats 3 substantive paragraphs (75 words)",
            contracts.duplication_errors(texts)[0],
        )
        long = words(81, "l")
        texts = {"a": f"{long}\n\nalpha", "b": f"{long}\n\nbeta"}
        self.assertIn(
            "repeats 1 substantive paragraphs (81 words)",
            contracts.duplication_errors(texts)[0],
        )

    def test_sample_is_the_smallest_shared_paragraph(self) -> None:
        """The reported sample is the alphabetically first shared paragraph."""
        one, two = words(30, "z"), words(30, "a")
        texts = {"a": f"{one}\n\n{two}\n\nx", "b": f"{one}\n\n{two}\n\ny"}
        self.assertIn(repr(two[:120]), contracts.duplication_errors(texts)[0])

    def test_every_pair_is_compared(self) -> None:
        """A copy found for one pair does not stop the other pairs."""
        text = words(30)
        found = contracts.duplication_errors({"a": text, "b": text, "c": text})
        equal(
            self,
            found,
            [
                "b: normalized full-body equality with a",
                "c: normalized full-body equality with a",
                "c: normalized full-body equality with b",
            ],
        )
        body_copies = contracts.duplication_errors(
            {"a": "# A\n" + text, "b": "# B\n" + text, "c": "# C\n" + text}
        )
        equal(self, len(body_copies), 3)


class ValidateTest(unittest.TestCase):
    """The library check over inventories, templates and diagrams."""

    def setUp(self) -> None:
        """Write two manifests and one valid template."""
        self.fs = FakeFileSystem()
        self.fs.add_file(RULES, SECTION.encode())
        self.fs.add_file(
            Path("/c/schemas.tsv"),
            b"path\tartifacts\tgate\tnegative\tdiagram\n"
            b"a.md\tledger\tverification command\t-\t-\n",
        )
        self.fs.add_file(
            Path("/c/content.tsv"), b"path\trequired-semantics\na.md\tquorum\n"
        )
        text = words(40) + " ledger quorum\n\n" + GATE
        self.resources = {"a.md": self.fs.add_file(Path("/t/a.md"), text.encode())}

    def validate(self, directory: Path | None = None) -> tuple[list[str], int]:
        """Run the library check."""
        return contracts.validate(
            self.fs,
            Path("/c/schemas.tsv"),
            Path("/c/content.tsv"),
            self.resources,
            rules=RULES,
            diagram_directory=directory,
            count_boxes=no_boxes,
        )

    def test_options_are_keyword_only(self) -> None:
        """`rules`, `diagram_directory` and `count_boxes` cannot be positional."""
        arguments = (Path("/c/schemas.tsv"), Path("/c/content.tsv"), self.resources)
        with self.assertRaises(TypeError):  # noqa: PT027
            contracts.validate(self.fs, *arguments, RULES, None, no_boxes)  # type: ignore[misc]

    def test_valid_library(self) -> None:
        """No finding; the count is the number of resources.

        Scenario: template-contracts/validate-library/unit/positive
        """
        equal(self, self.validate(), (NONE, 1))

    def test_inventory_findings(self) -> None:
        """Unlisted resources and listed files that do not exist.

        Scenario: template-contracts/validate-library/unit/negative
        """
        self.resources["b.md"] = self.fs.add_file(Path("/t/b.md"), b"x")
        self.fs.add_file(
            Path("/c/content.tsv"), b"path\trequired-semantics\na.md\tquorum\nc.md\tq\n"
        )
        equal(
            self,
            self.validate(),
            (
                [
                    "b.md: unlisted file; add an independent schema contract",
                    "b.md: unlisted file; add an independent semantic contract",
                    "c.md: missing template required by semantic inventory",
                ],
                2,
            ),
        )

    def test_contracts_merge_and_texts_are_read_once(self) -> None:
        """Schema and content cells both apply; files read as UTF-8 text."""
        self.fs.add_file(Path("/t/a.md"), (words(40) + "\n\n" + GATE).encode())
        equal(
            self,
            self.validate()[0],
            [
                "a.md: missing artifacts requirement /ledger/",
                "a.md: missing required-semantics requirement /quorum/",
            ],
        )
        equal(
            self,
            self.fs.encodings[-3:],
            [("utf-8", ""), ("utf-8", ""), ("utf-8", None)][-3:],
        )

    def test_duplicates_and_diagrams_are_checked(self) -> None:
        """Duplicate bodies across templates; the diagram directory when given."""
        text = (words(40) + " ledger quorum\n\n" + GATE).encode()
        self.resources["b.md"] = self.fs.add_file(Path("/t/b.md"), text)
        self.fs.add_file(
            Path("/c/schemas.tsv"),
            b"path\tartifacts\tgate\tnegative\tdiagram\n"
            b"a.md\tledger\tverification command\t-\t-\n"
            b"b.md\tledger\tverification command\t-\t-\n",
        )
        self.fs.add_file(
            Path("/c/content.tsv"),
            b"path\trequired-semantics\na.md\tquorum\nb.md\tquorum\n",
        )
        found, count = self.validate(Path("/missing"))
        equal(self, count, 2)
        equal(self, found[0], "b.md: normalized full-body equality with a.md")
        equal(self, len(found), 29)
        self.assertTrue(
            found[1].startswith("designs/diagrams/architecture.drawio: missing")
        )


if __name__ == "__main__":
    unittest.main()
