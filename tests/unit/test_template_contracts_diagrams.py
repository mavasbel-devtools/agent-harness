# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Unit tests of `tools.template_contracts.diagrams`."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar
from xml.parsers import expat

if TYPE_CHECKING:
    import xml.etree.ElementTree as ET

from tests.fakes.filesystem import FakeFileSystem
from tools.template_contracts import diagrams
from tools.template_contracts.diagrams import Cell

T = TypeVar("T")
ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "opencode/skills/workflow-diagrams/assets/templates/designs/diagrams"
FIXTURES = ROOT / "tests/fixtures/diagrams"
NONE: list[str] = []
DIRECTORY = Path("/d")
SVG = "http://www.w3.org/2000/svg"
# The defect each fixture holds and the assertion that reports it.
FIXTURE_ASSERTIONS = {
    "context-plain-system": "exactly one C4 software system",
    "product-tree-labelled-edge": "tree lines are unlabelled",
    "architecture-no-boundary": "one C4 boundary",
    "sequence-orthogonal": "messages use sequenceEdgeStyle",
    "state-no-guard": "at least one guarded transition",
    "data-model-plain-arrow": "crow's-foot ends on both sides",
    "flowchart-unlabelled-branch": "decision branches read yes and no",
    "plan-no-runner": "each step names its runner",
    "deployment-no-node": "at least one deployment node",
    "class-plain-arrow": "UML relation ends",
    "threat-model-no-boundary": "at least one trust boundary",
    "user-flow-unlabelled-choice": "user choices are labelled",
    "wireframe-region-outside": "regions lie inside the screen",
    "component-library-no-states": "each component lists its states",
}


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


def box(
    style: str = "",
    label: str = "",
    parent: str = "1",
    geometry: tuple[float, float, float, float] = (0, 0, 10, 10),
    **attrs: str,
) -> Cell:
    """Return a vertex cell."""
    return Cell(parent, style, True, False, None, None, label, attrs, geometry)  # noqa: FBT003


def line(
    source: str, target: str, label: str = "", style: str = "", **attrs: str
) -> Cell:
    """Return an edge cell."""
    return Cell("1", style, False, True, source, target, label, attrs, (0, 0, 0, 0))  # noqa: FBT003


def graph(**cells: Cell) -> dict[str, Cell]:
    """Return a page: the two layer cells plus `cells`."""
    layers = {
        "0": Cell(None, "", False, False, None, None, "", {}, (0, 0, 0, 0)),  # noqa: FBT003
        "1": Cell("0", "", False, False, None, None, "", {}, (0, 0, 0, 0)),  # noqa: FBT003
    }
    return {**layers, **cells}


def root_of(data: str) -> ET.Element:
    """Return the page root of a one-page document."""
    root = diagrams.parse_xml(data.encode()).find("./diagram/mxGraphModel/root")
    if root is None:
        raise AssertionError(data)
    return root


def page(cells: str) -> str:
    """Return a one-page document text holding the layer cells and `cells`."""
    return (
        '<mxfile><diagram id="p"><mxGraphModel><root><mxCell id="0"/>'
        f'<mxCell id="1" parent="0"/>{cells}</root></mxGraphModel></diagram></mxfile>'
    )


def slug_of(name: str) -> str:
    """Return the kind slug a fixture name starts with."""
    return max(
        (slug for slug in diagrams.DIAGRAM_KINDS if name.startswith(slug)), key=len
    )


def file_cells(path: Path) -> dict[str, Cell]:
    """Read the cells of a diagram file."""
    root = diagrams.parse_xml(path.read_bytes()).find("./diagram/mxGraphModel/root")
    if root is None:
        raise AssertionError(path)
    return diagrams.read_cells(root)[0]


class TemplateAndFixtureTest(unittest.TestCase):
    """The 14 templates pass their notation; each fixture fails one assertion."""

    def test_templates_pass_their_notation(self) -> None:
        """Every template of the library has no notation finding.

        Scenario: template-contracts/self-test-controls/unit/positive
        """
        for slug in diagrams.DIAGRAM_KINDS:
            with self.subTest(slug=slug):
                cells = file_cells(LIBRARY / f"{slug}.drawio")
                equal(self, diagrams.notation_errors(slug, cells), NONE)

    def test_each_fixture_reports_its_assertion(self) -> None:
        """Each of the 14 fixtures holds one defect, reported by its assertion.

        Scenario: template-contracts/self-test-controls/unit/negative
        """
        names = sorted(path.stem for path in FIXTURES.glob("*.drawio"))
        equal(self, names, sorted(FIXTURE_ASSERTIONS))
        for name, assertion in FIXTURE_ASSERTIONS.items():
            with self.subTest(name=name):
                found = diagrams.notation_errors(
                    slug_of(name), file_cells(FIXTURES / f"{name}.drawio")
                )
                self.assertIn(assertion, found)
                self.assertNotIn("every line joins two cells", found)


class ParseTest(unittest.TestCase):
    """XML parsing and the graph signature."""

    def test_entity_declaration_and_incomplete_document_are_rejected(self) -> None:
        """An entity declaration raises ValueError; a truncated document fails."""
        with self.assertRaisesRegex(ValueError, "^XML entity declarations are not"):
            diagrams.parse_xml(b'<!DOCTYPE a [<!ENTITY e "x">]><a/>')
        with self.assertRaises(expat.ExpatError):
            diagrams.parse_xml(b"<a>")

    def test_signature_ignores_attribute_order_and_escaping(self) -> None:
        """Order, double escaping and surrounding text whitespace do not matter."""
        first = diagrams.parse_xml(b'<a x="1" y="&amp;lt;b&amp;gt;"> t <c/></a>')
        second = diagrams.parse_xml(b'<a y="&lt;b&gt;" x="1">t<c/></a>')
        equal(self, diagrams.graph_signature(first), diagrams.graph_signature(second))
        equal(
            self,
            diagrams.graph_signature(first),
            ("a", (("x", "1"), ("y", "<b>")), "t", (("c", (), "", ()),)),
        )

    def test_signature_sees_tag_text_and_children(self) -> None:
        """A different tag, text or child changes the signature."""
        base = diagrams.graph_signature(diagrams.parse_xml(b"<a>t<c/></a>"))
        for other in (b"<b>t<c/></b>", b"<a>u<c/></a>", b"<a>t<d/></a>", b"<a>t</a>"):
            with self.subTest(other=other):
                changed = diagrams.graph_signature(diagrams.parse_xml(other))
                self.assertNotEqual(changed, base)


class ReadCellsTest(unittest.TestCase):
    """Cells, wrappers, labels, attributes, geometry and structural errors."""

    def test_cells_and_wrappers_are_read(self) -> None:
        """A wrapper's id, label and attributes win over its cell's."""
        root = root_of(
            page(
                '<mxCell id="a" value="&amp;lt;x&amp;gt;" style="s" vertex="1" '
                'parent="1"><mxGeometry x="1" y="2" width="3" height="4" '
                'as="geometry"/></mxCell>'
                '<object id="w" label="L" c4Type="Person"><mxCell id="i" value="V" '
                'edge="1" parent="1" source="a" target="a" c4Type="Other"/></object>'
            )
        )
        cells, errors = diagrams.read_cells(root)
        equal(self, errors, NONE)
        equal(
            self,
            cells["a"],
            Cell(
                "1",
                "s",
                True,  # noqa: FBT003
                False,  # noqa: FBT003
                None,
                None,
                "<x>",
                {
                    "id": "a",
                    "value": "&lt;x&gt;",
                    "style": "s",
                    "vertex": "1",
                    "parent": "1",
                },
                (1.0, 2.0, 3.0, 4.0),
            ),
        )
        wrapper = cells["w"]
        equal(self, (wrapper.edge, wrapper.vertex), (True, False))
        equal(self, (wrapper.source, wrapper.target, wrapper.label), ("a", "a", "L"))
        equal(self, wrapper.attrs["c4Type"], "Person")
        equal(self, wrapper.attrs["id"], "w")
        equal(self, wrapper.geometry, (0.0, 0.0, 0.0, 0.0))

    def test_partial_geometry_defaults_to_zero(self) -> None:
        """Missing geometry attributes read as zero."""
        root = root_of(
            page(
                '<mxCell id="a" vertex="1" parent="1"><mxGeometry width="5"/></mxCell>'
            )
        )
        equal(self, diagrams.read_cells(root)[0]["a"].geometry, (0.0, 0.0, 5.0, 0.0))

    def test_label_falls_back_to_the_cell_value(self) -> None:
        """A wrapper without a label takes the cell's value; flags are exact."""
        root = root_of(
            page(
                '<UserObject id="u"><mxCell value="V" vertex="true" edge="0"/>'
                "</UserObject>"
            )
        )
        cell = diagrams.read_cells(root)[0]["u"]
        equal(self, (cell.label, cell.vertex, cell.edge), ("V", False, False))

    def test_structural_errors_are_reported(self) -> None:
        """Unknown elements, missing and duplicate ids."""
        root = root_of(page('<mxPoint id="p"/><mxCell/><mxCell id="1"/>'))
        cells, errors = diagrams.read_cells(root)
        equal(
            self,
            errors,
            [
                "unexpected graph element mxPoint",
                "missing or duplicate cell id None",
                "missing or duplicate cell id '1'",
            ],
        )
        equal(self, sorted(cells), ["0", "1", "None"])


class CommonNotationTest(unittest.TestCase):
    """Assertions that hold for every kind."""

    def test_dangling_lines_and_links_are_reported(self) -> None:
        """A line to a missing cell and a `link` attribute fail for any kind."""
        cells = graph(
            a=box("shape=cube", link="x.drawio.svg"),
            c=box(c4Type="Container"),
            e=line("a", "gone", "x"),
            f=line("gone", "a", "x"),
        )
        found = diagrams.notation_errors("deployment", cells)
        equal(self, found, ["every line joins two cells", "templates carry no link"])
        cells = graph(
            a=box("shape=cube"), c=box(c4Type="Container"), e=line("a", "c", "x")
        )
        equal(self, diagrams.notation_errors("deployment", cells), NONE)


class C4NotationTest(unittest.TestCase):
    """Context, architecture and deployment."""

    def context(self, **changes: Cell) -> list[str]:
        """Return the context findings of a valid context page with changes."""
        cells = {
            "person": box(c4Type="Person"),
            "system": box("rounded=1;fillColor=#1061B0", c4Type="Software System"),
            "external": box("fillColor=#8C8496", c4Type="Software System"),
            "uses": line("person", "system", "uses", c4Type="Relationship"),
        }
        return diagrams.notation_errors("context", graph(**{**cells, **changes}))

    def test_context(self) -> None:
        """Person, one system, an external system and labelled relationships."""
        equal(self, self.context(), NONE)
        equal(self, self.context(person=box()), ["at least one C4 person"])
        two = box("fillColor=#1061B0", c4Type="Software System")
        equal(self, self.context(more=two), ["exactly one C4 software system"])
        plain = box("fillColor=#1061B0")
        equal(self, self.context(system=plain), ["exactly one C4 software system"])
        grey = box("fillColor=#8C8496", c4Type="Container")
        equal(self, self.context(external=grey), ["at least one external C4 system"])
        bare = line("person", "system", "uses")
        equal(self, self.context(uses=bare), ["lines are labelled C4 relationships"])
        blank = line("person", "system", " ", c4Type="Relationship")
        equal(self, self.context(uses=blank), ["lines are labelled C4 relationships"])

    def architecture(self, **changes: Cell) -> list[str]:
        """Return the findings of a valid architecture page with changes."""
        cells = {
            "boundary": box(c4Type="SystemScopeBoundary"),
            "adapter": box(label="a [adapter]", c4Type="Container"),
            "port": box(label="p [port]", c4Type="Component"),
            "core": box(label="c [core]", c4Type="Container"),
            "root": box(label="r [composition root]", c4Type="Container"),
            "user": box(c4Type="Person"),
            "r1": line("adapter", "port", "calls", c4Type="Relationship"),
            "r2": line("core", "port", "implements", c4Type="Relationship"),
            "r3": line("root", "adapter", "wires", c4Type="Relationship"),
            "r4": line("user", "adapter", "calls", c4Type="Relationship"),
        }
        return diagrams.notation_errors("architecture", graph(**{**cells, **changes}))

    def test_architecture(self) -> None:
        """Boundary, role-labelled containers, inward relationships."""
        equal(self, self.architecture(), NONE)
        container = box(c4Type="ContainerScopeBoundary")
        equal(self, self.architecture(boundary=container), NONE)
        equal(self, self.architecture(boundary=box()), ["one C4 boundary"])
        roles = ("adapter", "port", "core", "root")
        equal(
            self,
            self.architecture(**{name: box() for name in roles}),
            ["at least one C4 container or component"],
        )
        for label in ("a", "a [adapter] [port]"):
            with self.subTest(label=label):
                odd = box(label=label, c4Type="Container")
                equal(
                    self,
                    self.architecture(adapter=odd),
                    ["each container names one role"],
                )
        for source, target in (
            ("core", "adapter"),
            ("port", "adapter"),
            ("port", "core"),
            ("port", "root"),
        ):
            with self.subTest(source=source, target=target):
                outward = line(source, target, "x", c4Type="Relationship")
                equal(
                    self, self.architecture(bad=outward), ["dependencies point inward"]
                )
        bare = line("adapter", "port", "calls")
        equal(self, self.architecture(r1=bare), ["lines are labelled C4 relationships"])

    def test_deployment(self) -> None:
        """A node, a container and labelled connections."""
        cells = {
            "node": box("shape=cube;size=10"),
            "container": box(c4Type="Container"),
            "link": line("node", "container", "https"),
        }
        equal(self, diagrams.notation_errors("deployment", graph(**cells)), NONE)
        for change, message in (
            ({"node": box("rounded=0")}, "at least one deployment node"),
            ({"container": box(c4Type="Component")}, "at least one C4 container"),
            ({"link": line("node", "container")}, "connections are labelled"),
        ):
            with self.subTest(message=message):
                found = diagrams.notation_errors(
                    "deployment", graph(**{**cells, **change})
                )
                equal(self, found, [message])


class TreeNotationTest(unittest.TestCase):
    """Product tree and plan."""

    def test_product_tree(self) -> None:
        """One root, one parent per node, unlabelled lines."""
        cells = {
            "root": box(),
            "a": box(),
            "b": box(),
            "title": box("text;"),
            "ra": line("root", "a"),
            "rb": line("root", "b"),
        }
        equal(self, diagrams.notation_errors("product-tree", graph(**cells)), NONE)
        equal(self, diagrams.notation_errors("product-tree", graph(root=box())), NONE)
        for change, message in (
            ({"rb": line("a", "b", "uses")}, "tree lines are unlabelled"),
            ({"rb": line("root", "a")}, "one root and one parent per node"),
            ({"c": box()}, "one root and one parent per node"),
            ({"ar": line("a", "root")}, "one root and one parent per node"),
        ):
            with self.subTest(message=message, change=" ".join(change)):
                found = diagrams.notation_errors(
                    "product-tree", graph(**{**cells, **change})
                )
                equal(self, found, [message])
        found = diagrams.notation_errors("product-tree", graph())
        equal(self, found, ["one root and one parent per node"])

    def plan(self, **changes: Cell) -> list[str]:
        """Return the findings of a valid two-stage plan with changes."""
        cells = {
            "one": box(label="Prepare<br>1. a [main]<br/>2. b [builder]"),
            "two": box(label="Build\n3. c [builder]"),
            "next": line("one", "two"),
        }
        return diagrams.notation_errors("plan", graph(**{**cells, **changes}))

    def test_plan(self) -> None:
        """Two stages, every step with a runner, unlabelled acyclic lines."""
        equal(self, self.plan(), NONE)
        equal(
            self, self.plan(one=box("text;"), two=box("text;")), ["at least two stages"]
        )
        equal(self, self.plan(two=box("text;")), ["at least two stages"])
        for label in (
            "Build",
            "Build<br>3. c",
            "Build<br>3. c [x] tail",
            "Build<br>3. c []",
        ):
            with self.subTest(label=label):
                equal(
                    self,
                    self.plan(two=box(label=label)),
                    ["each step names its runner"],
                )
        equal(
            self,
            self.plan(next=line("one", "two", "x")),
            ["stage lines are unlabelled"],
        )
        equal(self, self.plan(back=line("two", "one")), ["stages form no cycle"])
        three = box(label="Ship<br>4. d [main]")
        chain = {"three": three, "n2": line("two", "three"), "n3": line("one", "three")}
        equal(self, self.plan(**chain), NONE)
        loop = {"three": three, "n2": line("two", "three"), "n3": line("three", "two")}
        equal(self, self.plan(**loop), ["stages form no cycle"])
        self_loop = line("one", "one")
        equal(self, self.plan(loop=self_loop), ["stages form no cycle"])


class SequenceStateNotationTest(unittest.TestCase):
    """Sequence and state."""

    def sequence(self, **changes: Cell) -> list[str]:
        """Return the findings of a valid sequence page with changes."""
        message = "edgeStyle=sequenceEdgeStyle;endArrow=block"
        cells = {
            "a": box("shape=umlLifeline;size=40"),
            "b": box("shape=umlLifeline"),
            "bar": box("", parent="b"),
            "alt": box("shape=umlFrame", label="alt [ok]"),
            "m": line("a", "b", "call", message),
            "r": line(
                "b", "a", "result", "edgeStyle=sequenceEdgeStyle;dashed=1;endArrow=open"
            ),
        }
        return diagrams.notation_errors("sequence", graph(**{**cells, **changes}))

    def test_sequence(self) -> None:
        """Lifelines, bars, sequence edges, a dashed return, an alt frame, labels."""
        equal(self, self.sequence(), NONE)
        equal(
            self,
            self.sequence(a=box(), b=box()),
            ["at least two lifelines", "activation bars on lifelines"],
        )
        equal(
            self,
            self.sequence(b=box(), bar=box()),
            ["at least two lifelines", "activation bars on lifelines"],
        )
        equal(
            self,
            self.sequence(bar=box("", parent="alt")),
            ["activation bars on lifelines"],
        )
        equal(
            self,
            self.sequence(bar=line("b", "a", "x", "edgeStyle=sequenceEdgeStyle")),
            ["activation bars on lifelines"],
        )
        orthogonal = line("a", "b", "call", "edgeStyle=orthogonalEdgeStyle")
        equal(self, self.sequence(m=orthogonal), ["messages use sequenceEdgeStyle"])
        for style in (
            "edgeStyle=sequenceEdgeStyle;dashed=1",
            "edgeStyle=sequenceEdgeStyle;endArrow=open",
        ):
            with self.subTest(style=style):
                equal(
                    self,
                    self.sequence(r=line("b", "a", "x", style)),
                    ["at least one dashed return"],
                )
        equal(
            self,
            self.sequence(alt=box("shape=umlFrame", label="opt")),
            ["an alt frame"],
        )
        equal(self, self.sequence(alt=box("rounded=1", label="alt")), ["an alt frame"])
        message = line("a", "b", "", "edgeStyle=sequenceEdgeStyle")
        equal(self, self.sequence(m=message), ["every message is labelled"])

    def state(self, **changes: Cell) -> list[str]:
        """Return the findings of a valid state page with changes."""
        cells = {
            "start": box("ellipse;shape=startState"),
            "s": box("rounded=1;arcSize=40"),
            "end": box("ellipse;shape=endState"),
            "t0": line("start", "s"),
            "t1": line("s", "end", "done [ok]"),
        }
        return diagrams.notation_errors("state", graph(**{**cells, **changes}))

    def test_state(self) -> None:
        """One initial and a final state, labelled and guarded transitions."""
        equal(self, self.state(), NONE)
        equal(
            self,
            self.state(start=box()),
            ["exactly one initial state", "transitions are labelled"],
        )
        equal(
            self,
            self.state(again=box("shape=startState")),
            ["exactly one initial state"],
        )
        equal(self, self.state(end=box()), ["at least one final state"])
        equal(self, self.state(s=box("rounded=0")), ["at least one state"])
        equal(
            self,
            self.state(t1=line("s", "end")),
            ["transitions are labelled", "at least one guarded transition"],
        )
        equal(
            self,
            self.state(t1=line("s", "end", "done []")),
            ["at least one guarded transition"],
        )


class DataNotationTest(unittest.TestCase):
    """Data model and class."""

    def entities(self) -> dict[str, Cell]:
        """Return two stacked-list boxes with one row each."""
        stack = "swimlane;childLayout=stackLayout"
        return {
            "a": box(stack),
            "b": box(stack),
            "a1": box("text;", parent="a"),
            "b1": box("text;", parent="b"),
        }

    def test_data_model(self) -> None:
        """Two entities with fields; labelled relations with crow's-foot ends."""
        er = (
            "edgeStyle=entityRelationEdgeStyle;"
            "startArrow=ERmandOne;endArrow=ERzeroToMany"
        )
        cells = {**self.entities(), "has": line("a", "b", "has", er)}
        equal(self, diagrams.notation_errors("data-model", graph(**cells)), NONE)
        for end in ("ERone", "ERmany", "ERoneToMany", "ERzeroToOne"):
            with self.subTest(end=end):
                style = (
                    f"edgeStyle=entityRelationEdgeStyle;startArrow={end};endArrow={end}"
                )
                found = diagrams.notation_errors(
                    "data-model",
                    graph(**{**cells, "has": line("a", "b", "has", style)}),
                )
                equal(self, found, NONE)
        for change, message in (
            ({"b1": box("text;", parent="a")}, "at least two entities with fields"),
            ({"b": box("swimlane;")}, "at least two entities with fields"),
            (
                {"b": box("rounded=0;childLayout=stackLayout")},
                "at least two entities with fields",
            ),
            ({"b1": box("text;", parent="1")}, "at least two entities with fields"),
            (
                {
                    "has": line(
                        "a", "b", "has", er.replace("entityRelation", "orthogonal")
                    )
                },
                "crow's-foot ends on both sides",
            ),
            (
                {
                    "has": line(
                        "a",
                        "b",
                        "has",
                        er.replace("startArrow=ERmandOne", "startArrow=block"),
                    )
                },
                "crow's-foot ends on both sides",
            ),
            (
                {
                    "has": line(
                        "a",
                        "b",
                        "has",
                        er.replace("endArrow=ERzeroToMany", "endArrow=block"),
                    )
                },
                "crow's-foot ends on both sides",
            ),
            ({"has": line("a", "b", "", er)}, "relations are labelled"),
        ):
            with self.subTest(message=message, change=change):
                found = diagrams.notation_errors(
                    "data-model", graph(**{**cells, **change})
                )
                equal(self, found, [message])

    def test_class(self) -> None:
        """Two classes; UML relation ends; named associations and compositions."""
        cells = {
            **self.entities(),
            "real": line("a", "b", "", "endArrow=block;endFill=0;dashed=1"),
            "comp": line(
                "a", "b", "has", "startArrow=diamondThin;startFill=1;endArrow=none"
            ),
            "assoc": line("b", "a", "uses", "endArrow=open"),
        }
        equal(self, diagrams.notation_errors("class", graph(**cells)), NONE)
        for change, message in (
            ({"b1": box("text;", parent="a")}, "at least two classes"),
            (
                {"real": line("a", "b", "", "endArrow=block;endFill=1")},
                "UML relation ends",
            ),
            ({"real": line("a", "b", "", "endArrow=classic")}, "UML relation ends"),
            (
                {"comp": line("a", "b", "x", "startArrow=diamondThin;startFill=0")},
                "UML relation ends",
            ),
            (
                {"comp": line("a", "b", "x", "startArrow=diamond;startFill=1")},
                "UML relation ends",
            ),
            (
                {"comp": line("a", "b", "x", "startArrow=diamondThin;startFill=2")},
                "UML relation ends",
            ),
            (
                {"comp": line("a", "b", "x", "startArrow=diamondThio;startFill=1")},
                "UML relation ends",
            ),
            (
                {"real": line("a", "b", "", "endArrow=block;endFill=")},
                "UML relation ends",
            ),
            (
                {"real": line("a", "b", "", "endArrow=blocj;endFill=0")},
                "UML relation ends",
            ),
            (
                {"real": line("a", "b", "", "endArrow=blocl;endFill=0")},
                "UML relation ends",
            ),
            (
                {"comp": line("a", "b", "", "startArrow=diamondThin;startFill=1")},
                "associations and compositions are labelled",
            ),
            (
                {"assoc": line("b", "a", "", "endArrow=open")},
                "associations and compositions are labelled",
            ),
        ):
            with self.subTest(message=message, change=change):
                found = diagrams.notation_errors("class", graph(**{**cells, **change}))
                equal(self, found, [message])


class ZeroCountTest(unittest.TestCase):
    """A page with none of the counted elements fails the "at least" rules."""

    def test_empty_pages(self) -> None:
        """Data model, class, flows and component library with nothing drawn."""
        empty = graph(box=box())
        for slug, message in (
            ("data-model", "at least two entities with fields"),
            ("class", "at least two classes"),
            ("flowchart", "a start and an outcome terminator"),
            ("user-flow", "an entry and an outcome terminator"),
            ("component-library", "each component lists its states"),
        ):
            with self.subTest(slug=slug):
                self.assertIn(message, diagrams.notation_errors(slug, empty))


class FlowNotationTest(unittest.TestCase):
    """Flowchart and user flow."""

    def flow(self, slug: str, yes: str, no: str, **changes: Cell) -> list[str]:
        """Return the findings of a two-terminator one-decision flow."""
        cells = {
            "start": box("shape=mxgraph.flowchart.terminator"),
            "ask": box("shape=mxgraph.flowchart.decision"),
            "end": box("shape=mxgraph.flowchart.terminator"),
            "n": line("start", "ask"),
            "y": line("ask", "end", yes),
            "x": line("ask", "start", no),
        }
        return diagrams.notation_errors(slug, graph(**{**cells, **changes}))

    def test_flowchart(self) -> None:
        """Two terminators, a decision, branches exactly `yes` and `no`."""
        equal(self, self.flow("flowchart", "yes", "no"), NONE)
        equal(
            self,
            self.flow("flowchart", "yes", "no", end=box()),
            ["a start and an outcome terminator"],
        )
        equal(
            self,
            self.flow("flowchart", "yes", "no", ask=box()),
            ["at least one decision"],
        )
        for yes, no in (("yes", ""), ("yes", "yes"), ("Yes", "no"), ("yes", "no ")):
            with self.subTest(yes=yes, no=no):
                equal(
                    self,
                    self.flow("flowchart", yes, no),
                    ["decision branches read yes and no"],
                )
        third = line("ask", "end", "maybe")
        equal(
            self,
            self.flow("flowchart", "yes", "no", third=third),
            ["decision branches read yes and no"],
        )

    def test_user_flow(self) -> None:
        """Two terminators, a decision, distinct non-empty choice labels."""
        third = line("ask", "end", "a")
        equal(
            self,
            self.flow("user-flow", "a", "a", third=third),
            ["user choices are labelled"],
        )
        equal(self, self.flow("user-flow", "save", "cancel"), NONE)
        equal(
            self,
            self.flow("user-flow", "a", "b", end=box()),
            ["an entry and an outcome terminator"],
        )
        equal(
            self, self.flow("user-flow", "a", "b", ask=box()), ["at least one decision"]
        )
        for first, second in (("a", ""), ("a", " "), ("a", "a"), ("a", " a")):
            with self.subTest(first=first, second=second):
                equal(
                    self,
                    self.flow("user-flow", first, second),
                    ["user choices are labelled"],
                )


class AreaNotationTest(unittest.TestCase):
    """Threat model and wireframe: geometry inside an area."""

    def threat(self, **changes: Cell) -> list[str]:
        """Return the findings of a valid threat model with changes."""
        cells = {
            "zone": box(
                "fillColor=none;dashed=1;strokeColor=#FF3333",
                geometry=(100, 0, 100, 100),
            ),
            "actor": box("shape=umlActor", geometry=(0, 40, 20, 20)),
            "process": box("ellipse", geometry=(120, 40, 20, 20)),
            "asset": box("shape=cylinder3", geometry=(160, 40, 20, 20)),
            "note": box("shape=note", geometry=(300, 0, 20, 20)),
            "f1": line("actor", "process", "data"),
            "f2": line("process", "asset", "data"),
        }
        return diagrams.notation_errors("threat-model", graph(**{**cells, **changes}))

    def test_threat_model(self) -> None:
        """Boundary, actor, asset, note, labelled flows, one crossing the boundary."""
        equal(self, self.threat(), NONE)
        for style in (
            "dashed=1;strokeColor=#FF3333",
            "fillColor=none;strokeColor=#FF3333",
            "fillColor=none;dashed=1",
        ):
            with self.subTest(style=style):
                found = self.threat(zone=box(style, geometry=(100, 0, 100, 100)))
                equal(
                    self,
                    found,
                    [
                        "at least one trust boundary",
                        "a data flow crosses the trust boundary",
                    ],
                )
        equal(
            self,
            self.threat(actor=box(geometry=(0, 40, 20, 20))),
            ["at least one actor"],
        )
        equal(
            self,
            self.threat(asset=box(geometry=(160, 40, 20, 20))),
            ["at least one asset"],
        )
        equal(self, self.threat(note=box()), ["at least one mitigation note"])
        equal(
            self, self.threat(f2=line("process", "asset")), ["data flows are labelled"]
        )
        inside = box("shape=umlActor", geometry=(110, 40, 20, 20))
        equal(
            self, self.threat(actor=inside), ["a data flow crosses the trust boundary"]
        )
        dangling = line("actor", "gone", "data")
        found = self.threat(f1=dangling)
        equal(
            self,
            found,
            ["every line joins two cells", "a data flow crosses the trust boundary"],
        )
        reverse = line("gone", "process", "data")
        found = self.threat(f1=reverse)
        equal(
            self,
            found,
            ["every line joins two cells", "a data flow crosses the trust boundary"],
        )
        outward = line("process", "actor", "data")
        equal(self, self.threat(f1=outward), NONE)
        outside = line("actor", "note", "data")
        equal(self, self.threat(f1=outside), ["a data flow crosses the trust boundary"])

    def test_inside_is_inclusive_at_every_edge(self) -> None:
        """A centre on the area's border counts as inside, one unit out does not."""
        area = box(geometry=(10, 20, 30, 40))
        for x, y, inside in (
            (0, 10, True),
            (30, 50, True),
            (-1, 10, False),
            (31, 10, False),
            (0, 9, False),
            (0, 51, False),
        ):
            with self.subTest(x=x, y=y):
                cell = box(geometry=(x, y, 20, 20))
                equal(self, diagrams._inside(cell, area), inside)  # noqa: SLF001
        # Odd sizes: the centre is a fraction, not rounded down.
        for cell in (box(geometry=(40, 20, 1, 2)), box(geometry=(10, 60, 2, 1))):
            with self.subTest(geometry=cell.geometry):
                self.assertFalse(diagrams._inside(cell, area))  # noqa: SLF001

    def wireframe(self, **changes: Cell) -> list[str]:
        """Return the findings of a valid wireframe with changes."""
        cells = {
            "screen": box(
                "shape=mxgraph.mockup.containers.window", geometry=(0, 0, 100, 100)
            ),
            "region": box("rounded=0;dashed=1", geometry=(0, 0, 100, 50)),
            "button": box(
                "shape=mxgraph.mockup.buttons.button", geometry=(50, 60, 50, 40)
            ),
            "note": box("shape=note", geometry=(200, 0, 10, 10)),
            "outside": box("rounded=0", geometry=(200, 200, 10, 10)),
            "dashed": box("dashed=1", geometry=(200, 200, 10, 10)),
        }
        return diagrams.notation_errors("wireframe", graph(**{**cells, **changes}))

    def test_wireframe(self) -> None:
        """One screen holding every region and button; a button; a note."""
        equal(self, self.wireframe(), NONE)
        equal(self, self.wireframe(screen=box()), ["exactly one screen"])
        twice = box("shape=mxgraph.mockup.containers.window", geometry=(0, 0, 100, 100))
        equal(self, self.wireframe(again=twice), ["exactly one screen"])
        for geometry in (
            (-1, 0, 10, 10),
            (0, -1, 10, 10),
            (91, 0, 10, 10),
            (0, 91, 10, 10),
        ):
            with self.subTest(geometry=geometry):
                region = box("rounded=0;dashed=1", geometry=geometry)
                equal(
                    self,
                    self.wireframe(region=region),
                    ["regions lie inside the screen"],
                )
                button = box("shape=mxgraph.mockup.buttons.button", geometry=geometry)
                equal(
                    self,
                    self.wireframe(button=button),
                    ["regions lie inside the screen"],
                )
        equal(self, self.wireframe(button=box()), ["a primary action button"])
        equal(self, self.wireframe(note=box()), ["at least one annotation"])

    def test_component_library(self) -> None:
        """A token; at least two components that list states; labelled uses."""
        states = "x<br>variants: a<br>states: default"
        cells = {
            "token": box("shape=hexagon"),
            "one": box("rounded=1", states),
            "two": box("rounded=1", states),
            "use": line("one", "token", "uses token", "dashed=1"),
            "compose": line("one", "two"),
        }
        equal(self, diagrams.notation_errors("component-library", graph(**cells)), NONE)
        for change, message in (
            ({"token": box()}, "at least one token"),
            (
                {"two": box("rounded=1", "x<br>variants: a")},
                "each component lists its states",
            ),
            (
                {"two": box("rounded=1", "x<br>states: a")},
                "each component lists its states",
            ),
            ({"use": line("one", "token", "", "dashed=1")}, "token uses are labelled"),
        ):
            with self.subTest(message=message):
                found = diagrams.notation_errors(
                    "component-library", graph(**{**cells, **change})
                )
                equal(self, found, [message])


class CountingBoxes:
    """A box counter returning a scripted answer and recording its calls."""

    def __init__(self, boxes: int = 3, nested: list[str] | None = None) -> None:
        """Script the answer."""
        self.answer = boxes, nested or []
        self.calls: list[ET.Element] = []

    def __call__(self, root: ET.Element) -> tuple[int, list[str]]:
        """Return the scripted answer."""
        self.calls.append(root)
        return self.answer


def svg_of(source: str, *, visible: str = '<rect width="1"/>') -> bytes:
    """Return an SVG export embedding `source`."""
    content = source.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    return f'<svg xmlns="{SVG}" content="{content}">{visible}</svg>'.encode()


PERSON = (
    '<mxCell id="title" value="Deployment: {scope}" style="text;" '
    'vertex="1" parent="1"/>'
    '<mxCell id="n" style="shape=cube" vertex="1" parent="1"/>'
    '<object id="c" c4Type="Container"><mxCell vertex="1" parent="1"/></object>'
)


class LibraryTest(unittest.TestCase):
    """Inventory, title, boxes, notation and export of the library."""

    def setUp(self) -> None:
        """Write one valid deployment pair and empty pairs for the other kinds."""
        self.fs = FakeFileSystem()
        self.counter = CountingBoxes()
        self.source = page(PERSON)
        for slug in diagrams.DIAGRAM_KINDS:
            if slug != "deployment":
                self.fs.add_file(DIRECTORY / f"{slug}.drawio", b"<x/>")
                self.fs.add_file(DIRECTORY / f"{slug}.drawio.svg", b"<x/>")
        self.write(self.source)

    def write(self, source: str, export: bytes | None = None) -> None:
        """Write the deployment pair."""
        self.fs.add_file(DIRECTORY / "deployment.drawio", source.encode())
        self.fs.add_file(DIRECTORY / "deployment.drawio.svg", export or svg_of(source))

    def deployment(self) -> list[str]:
        """Return the findings that name the deployment pair."""
        found = diagrams.validate_diagrams(self.fs, DIRECTORY, self.counter)
        return [error for error in found if "/d/deployment.drawio" in error]

    def test_valid_pair_has_no_finding(self) -> None:
        """The counter sees the page root; nothing is reported."""
        equal(self, self.deployment(), NONE)
        equal(self, [root.tag for root in self.counter.calls], ["root"])

    def test_inventory(self) -> None:
        """Missing members, unlisted files and a missing directory."""
        self.fs.unlink(DIRECTORY / "plan.drawio.svg")
        self.fs.add_file(DIRECTORY / "extra.svg")
        self.fs.add_file(DIRECTORY / "notes.txt")
        self.fs.add_file(DIRECTORY / "sub/context.drawio")
        found = diagrams.validate_diagrams(self.fs, DIRECTORY, self.counter)
        equal(
            self,
            [error for error in found if "pair member" in error or "unlisted" in error],
            [
                (
                    "designs/diagrams/plan.drawio.svg: missing diagram "
                    "source/export pair member"
                ),
                (
                    "designs/diagrams/extra.svg: unlisted diagram; "
                    "declare its kind in DIAGRAM_KINDS"
                ),
            ],
        )
        self.assertFalse(any("/d/plan.drawio" in error for error in found))
        missing = diagrams.validate_diagrams(self.fs, Path("/none"), self.counter)
        equal(self, len(missing), 28)
        equal(
            self,
            missing[0],
            "designs/diagrams/architecture.drawio: missing diagram "
            "source/export pair member",
        )
        self.fs.unlink(DIRECTORY / "plan.drawio")
        self.fs.add_dir(DIRECTORY / "plan.drawio.svg")
        found = diagrams.validate_diagrams(self.fs, DIRECTORY, self.counter)
        self.assertFalse(any("/d/plan.drawio" in error for error in found))

    def test_every_pair_is_checked_after_a_missing_one(self) -> None:
        """A missing pair early in the kinds does not stop the later checks."""
        self.fs.unlink(DIRECTORY / "context.drawio.svg")
        self.write(page(PERSON.replace("shape=cube", "rounded=0")))
        self.assertIn(
            "/d/deployment.drawio: deployment notation: at least one deployment node",
            self.deployment(),
        )

    def test_title_rule(self) -> None:
        """The title is a text cell holding '{Kind}: {scope}'."""
        message = (
            "/d/deployment.drawio: title must be a text cell named 'title' "
            "with 'Deployment: {scope}'"
        )
        for title in (
            "",
            (
                '<mxCell id="title" value="Deployment: {scope}" style="rounded=0;" '
                'vertex="1" parent="1"/>'
            ),
            (
                '<mxCell id="title" value="Deployment: &lt;scope&gt;" style="text;" '
                'vertex="1" parent="1"/>'
            ),
            (
                '<mxCell id="title" value="Deployment: {scope}x" style="text;" '
                'vertex="1" parent="1"/>'
            ),
        ):
            with self.subTest(title=title):
                self.write(page(title + PERSON[PERSON.index('<mxCell id="n"') :]))
                equal(self, self.deployment(), [message])

    def test_box_limit(self) -> None:
        """1 to 15 boxes and no nesting pass; anything else fails."""
        for boxes, nested, failed in (
            (1, [], False),
            (15, [], False),
            (0, [], True),
            (16, [], True),
            (2, ["x"], True),
        ):
            with self.subTest(boxes=boxes, nested=nested):
                self.counter.answer = boxes, nested
                expected = [
                    (
                        f"/d/deployment.drawio: box gate failed: boxes={boxes} "
                        f"(require 1..15), nested={nested}"
                    )
                ]
                equal(self, self.deployment(), expected if failed else NONE)

    def test_structure_and_notation_findings(self) -> None:
        """Cell errors and notation findings carry the file name and kind."""
        self.write(
            page(PERSON + '<mxPoint id="p"/>').replace("shape=cube", "rounded=0")
        )
        equal(
            self,
            self.deployment(),
            [
                "/d/deployment.drawio: unexpected graph element mxPoint",
                (
                    "/d/deployment.drawio: deployment notation: "
                    "at least one deployment node"
                ),
            ],
        )

    def test_page_rules(self) -> None:
        """Another root, two pages or no model fail before any other check."""
        for source, message in (
            ("<other><diagram/></other>", "diagram must have exactly one page"),
            ("<a><diagram/></a>", "diagram must have exactly one page"),
            ("<mxfile/>", "diagram must have exactly one page"),
            (
                "<mxfile><diagram/><diagram/></mxfile>",
                "diagram must have exactly one page",
            ),
            ("<mxfile><diagram/></mxfile>", "missing editable mxGraphModel/root"),
        ):
            with self.subTest(source=source):
                self.write(source)
                equal(self, self.deployment(), [f"/d/deployment.drawio: {message}"])
        equal(self, self.counter.calls, [])

    def test_export_rules(self) -> None:
        """The SVG embeds one page whose model equals the source and renders."""
        export = "/d/deployment.drawio.svg"
        stale = page(PERSON.replace("cube", "cube;size=1"))
        older = page(PERSON.replace("cube", "cub"))
        for svg, message in (
            (
                b'<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>',
                "SVG export lacks embedded draw.io content",
            ),
            (
                b'<svg xmlns="http://www.w3.org/2000/svg" content=""><rect/></svg>',
                "SVG export lacks embedded draw.io content",
            ),
            (
                b'<svg content="&lt;mxfile/&gt;"><rect/></svg>',
                "SVG export lacks embedded draw.io content",
            ),
            (
                svg_of(self.source, visible="<g/>"),
                "empty SVG rendering; export visible diagram content",
            ),
            (
                svg_of("<mxfile><diagram/></mxfile>"),
                "embedded diagram must have one editable page",
            ),
            (svg_of("<mxfile/>"), "embedded diagram must have one editable page"),
            (
                f'<z xmlns="{SVG}" content="x"><rect/></z>'.encode(),
                "SVG export lacks embedded draw.io content",
            ),
            (
                svg_of(older),
                (
                    "stale SVG embedded model differs from source; "
                    "re-export /d/deployment.drawio"
                ),
            ),
            (
                svg_of("<mxfile><diagram/><diagram/></mxfile>"),
                "embedded diagram must have one editable page",
            ),
            (
                svg_of(stale),
                (
                    "stale SVG embedded model differs from source; "
                    "re-export /d/deployment.drawio"
                ),
            ),
        ):
            with self.subTest(message=message, svg=svg[:60]):
                self.write(self.source, svg)
                equal(self, self.deployment(), [f"{export}: {message}"])
        for tag in ("path", "text", "image", "foreignObject"):
            with self.subTest(tag=tag):
                self.write(self.source, svg_of(self.source, visible=f"<{tag}/>"))
                equal(self, self.deployment(), NONE)

    def test_unreadable_pairs_are_reported(self) -> None:
        """Invalid XML, entity declarations and read errors become findings."""
        prefix = (
            "/d/deployment.drawio / /d/deployment.drawio.svg: invalid diagram XML: "
        )
        self.write("<mxfile")
        self.assertTrue(self.deployment()[0].startswith(prefix + "unclosed token"))
        self.write('<!DOCTYPE a [<!ENTITY e "x">]><a/>')
        equal(
            self,
            self.deployment(),
            [prefix + "XML entity declarations are not allowed"],
        )
        self.write(self.source)
        self.fs.before(
            "read_bytes", DIRECTORY / "deployment.drawio", PermissionError(13, "denied")
        )
        equal(self, self.deployment(), [prefix + "[Errno 13] denied"])


if __name__ == "__main__":
    unittest.main()
