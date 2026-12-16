# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Named JSONC fields are read, set and removed without reformatting."""

from tests.fakes.workflow_agents_fixtures import Case
from tools.workflow_agents import fields as workflow
from tools.workflow_agents.errors import ConfigError
from tools.workflow_agents.jsonc import JsoncParser, ObjectValue


def parsed(text: str) -> ObjectValue:
    """Return the top-level object of text."""
    obj = JsoncParser(text).parse().object_value
    if obj is None:
        message = "obj is None"
        raise AssertionError(message)
    return obj


class ManagedDocumentTest(Case):
    """The default agent and the two disabled builtins are set in place."""

    def test_adds_all_managed_values_to_empty_object(self) -> None:
        """An empty object gains all three managed values.

        Scenario: workflow-configuration/apply/unit/positive
        """
        document = workflow.managed_document("{}\n")

        self.assertEqual(
            document,
            '{\n  "default_agent": "workflow-planner",\n'
            '  "agents": {\n    "plan": { "disabled": true },\n'
            '    "build": { "disabled": true }\n  }\n}\n',
        )

    def test_preserves_comment_trailing_comma_and_custom_agent(self) -> None:
        """Comments, trailing commas and other agents are kept."""
        original = """{
  // user comment
  \"theme\": \"dark\",
  \"agents\": { \"custom\": { \"mode\": \"keep\" }, },
}
"""

        document = workflow.managed_document(original)

        self.assertEqual(
            document,
            """{
  // user comment
  \"theme\": \"dark\",
  \"agents\": { \"custom\": { \"mode\": \"keep\" }, \n    \"plan\": \
{ \"disabled\": true },
    \"build\": { \"disabled\": true }
  },

  \"default_agent\": \"workflow-planner\"
}
""",
        )
        JsoncParser(document).parse()

    def test_replaces_existing_managed_values(self) -> None:
        """Existing managed values are replaced; a missing disabled is inserted."""
        original = """{
  \"default_agent\": \"other\",
  \"agents\": {
    \"plan\": { \"disabled\": false },
    \"build\": {}
  }
}"""

        document = workflow.managed_document(original)

        self.assertEqual(
            document,
            """{
  \"default_agent\": \"workflow-planner\",
  \"agents\": {
    \"plan\": { \"disabled\": true },
    \"build\": {
      \"disabled\": true
    }
  }
}""",
        )

    def test_inserts_disabled_after_existing_members(self) -> None:
        """A builtin with other members gains disabled after them."""
        document = workflow.managed_document(
            '{"default_agent":"x","agents":{"plan":{"color":"red"},"build":{"disabled":1}}}'
        )
        self.assertEqual(
            document,
            '{"default_agent":"workflow-planner","agents":{"plan":{"color":"red",\n'
            '  "disabled": true\n},"build":{"disabled":true}}}',
        )

    def test_rejects_non_object_and_duplicate_keys(self) -> None:
        """Non-object roots, agents and builtins are rejected with their reason."""
        cases = {
            "[]": "^the top-level JSONC value must be an object$",
            '{ "agents": true }': "^agents must be an object$",
            '{ "agents": { "plan": [] } }': "^agents.plan must be an object$",
            '{ "agents": { "build": 1 } }': "^agents.build must be an object$",
            '{ "a": 1, "a": 2 }': "^duplicate object key 'a'$",
        }
        for document, message in cases.items():
            with (
                self.subTest(document=document),
                self.assertRaisesRegex(ConfigError, message),
            ):
                workflow.managed_document(document)

    def test_rejects_invalid_jsonc(self) -> None:
        """Malformed JSONC is rejected before any edit.

        Scenario: workflow-configuration/preflight-apply/unit/negative
        """
        for document in ("{", "{ /* unfinished", '{ "value": nope }'):
            with self.subTest(document=document), self.assertRaises(ConfigError):
                workflow.managed_document(document)


class EditHelperTests(Case):
    """Indentation, entries, insertions and edits."""

    def test_object_insert_for_empty_and_populated_objects(self) -> None:
        """Entries go before the closing brace with the parent's indentation."""
        self.assertEqual(
            workflow.object_insert("{}\n", parsed("{}\n"), ['"b": 2']),
            (1, '\n  "b": 2\n'),
        )
        self.assertEqual(
            workflow.object_insert('{ "a": 1 }', parsed('{ "a": 1 }'), ['"b": 2']),
            (9, ',\n  "b": 2\n'),
        )
        self.assertEqual(
            workflow.object_insert(
                '{"a":1,}', parsed('{"a":1,}'), ['"b": 2', '"c": 3']
            ),
            (7, '\n  "b": 2,\n  "c": 3\n'),
        )
        self.assertEqual(
            workflow.object_insert(
                '{"a":1,"b":2}', parsed('{"a":1,"b":2}'), ['"c": 3']
            ),
            (12, ',\n  "c": 3\n'),
        )
        text = '{\n    "x": {\n    \t}}'
        inner = parsed(text).members[0].value.object_value
        if inner is None:
            message = "inner is None"
            raise AssertionError(message)
        self.assertEqual(
            workflow.object_insert(text, inner, ['"y": 1']),
            (18, '\n    \t  "y": 1\n    \t'),
        )

    def test_indent_and_entry(self) -> None:
        """Indentation is the leading blank run of the line before position."""
        self.assertEqual(workflow.indent_at("a\n  \tb", 5), "  \t")
        self.assertEqual(workflow.indent_at("  x", 3), "  ")
        self.assertEqual(workflow.indent_at("\n  x", 3), "  ")
        self.assertEqual(workflow.indent_at("\n\n  ", 3), " ")
        self.assertEqual(workflow.indent_at("\n\nx", 2), "")
        self.assertEqual(workflow.object_entry('a"b', "1"), '"a\\"b": 1')

    def test_edits_apply_from_the_end(self) -> None:
        """Later offsets are edited first so earlier offsets stay valid."""
        self.assertEqual(
            workflow.apply_edits("abcdef", [(0, 1, "X"), (4, 6, "YZW")]), "XbcdYZW"
        )
        self.assertEqual(workflow.apply_edits("abc", []), "abc")

    def test_member_lookup(self) -> None:
        """The first member with the name is returned, or None."""
        obj = parsed('{"a":1,"b":2}')
        found = workflow.member(obj, "b")
        self.assertEqual(found.key if found else None, "b")
        self.assertIsNone(workflow.member(obj, "c"))

    def test_constants(self) -> None:
        """The managed default and owned paths are as the product defines them."""
        self.assertEqual(workflow.MANAGED_DEFAULT, "workflow-planner")
        self.assertEqual(
            workflow.OWNED_PATHS,
            (
                ("default_agent",),
                ("agents", "plan", "disabled"),
                ("agents", "build", "disabled"),
            ),
        )
        self.assertEqual(
            workflow.RELEASABLE_PATHS,
            (("agents", "plan", "disabled"), ("agents", "build", "disabled")),
        )


class FieldRuleTests(Case):
    """Semantic decoding, location, reading and setting of fields."""

    def test_arrays_escapes_and_eof_comments(self) -> None:
        """Comments and trailing commas do not change the decoded value."""
        for text, expected in (
            ("[]", []),
            ("[1,2]", [1, 2]),
            ("[1,2,]", [1, 2]),
            ('"a\\"b\\\\c"', 'a"b\\c'),
            ("{}// eof", {}),
            ('{/* block */"a": [true,false,null,],}', {"a": [True, False, None]}),
            ('{"a": "x,}"}', {"a": "x,}"}),
        ):
            with self.subTest(text=text):
                self.assertEqual(workflow.semantic(text), expected)
        with self.assertRaises(ConfigError):
            workflow.semantic("{} x")

    def test_field_paths_and_removal_boundaries(self) -> None:
        """Paths through non-objects fail; absent removals change nothing."""
        cases = {
            ("{}", ()): "^empty ownership path$",
            ("[]", ("a",)): "^configuration parent must be an object$",
            ('{"a":3}', ("a", "x")): "^configuration parent must be an object$",
        }
        for (text, path), message in cases.items():
            with self.subTest(path=path), self.assertRaisesRegex(ConfigError, message):
                workflow.locate(text, path)
        for text, path in (("{}", ("a",)), ("{}", ("a", "b"))):
            self.assertEqual(workflow.set_field(text, path, None), text)
        self.assertEqual(workflow.set_field('{"a":1,"b":2}', ("b",), None), '{"a":1}')
        self.assertEqual(workflow.set_field('{"a":1}', ("a",), None), "{}")
        self.assertEqual(
            workflow.set_field('{"a":1,}', ("b",), "2"), '{"a":1,\n  "b": 2\n}'
        )
        managed = workflow.managed_document(
            '{"default_agent":"x","agents":{"plan":{"disabled":false},"build":{}}}'
        )
        self.assertEqual(
            workflow.semantic(managed),
            {
                "default_agent": "workflow-planner",
                "agents": {"plan": {"disabled": True}, "build": {"disabled": True}},
            },
        )

    def test_locate_returns_holder_and_member(self) -> None:
        """The holder of the last name is returned, with the member or None."""
        text = '{"a":{"b":1}}'
        holder, item = workflow.locate(text, ("a", "b"))
        self.assertEqual((holder.start, item.key if item else None), (5, "b"))
        holder, item = workflow.locate(text, ("a", "c"))
        self.assertEqual((holder.start, item), (5, None))
        holder, item = workflow.locate(text, ("x", "y"))
        self.assertEqual((holder.start, item), (0, None))

    def test_raw_field(self) -> None:
        """The value's exact source text is returned, or None when absent."""
        text = '{"a": { "b" : [1, 2] }}'
        self.assertEqual(workflow.raw_field(text, ("a", "b")), "[1, 2]")
        self.assertEqual(workflow.raw_field(text, ("a",)), '{ "b" : [1, 2] }')
        self.assertIsNone(workflow.raw_field(text, ("a", "c")))

    def test_remove_leaf_preserves_comments_and_siblings(self) -> None:
        """Removing a member keeps comments, siblings and valid commas.

        Scenario: workflow-configuration/restore/unit/positive
        """
        source = '{"a":{/* keep */"x":true, "y": 2,}, "z":3}'
        result = workflow.set_field(source, ("a", "x"), None)
        self.assertEqual(result, '{"a":{/* keep */ "y": 2,}, "z":3}')
        result = workflow.set_field(result, ("a", "y"), None)
        self.assertEqual(result, '{"a":{/* keep */ }, "z":3}')
        self.assertEqual(workflow.set_field('{"a":1, "b":2}', ("b",), None), '{"a":1 }')
        self.assertEqual(
            workflow.set_field('{"a":1, "b":2, "c":3}', ("b",), None), '{"a":1,  "c":3}'
        )
        self.assertEqual(
            workflow.set_field('{"a":1,"b":2,"c":3,"d":4}', ("d",), None),
            '{"a":1,"b":2,"c":3}',
        )
        self.assertEqual(
            workflow.set_field('{"a":1,"b":2,"c":3}', ("c",), None), '{"a":1,"b":2}'
        )

    def test_set_creates_ancestors_and_replaces_values(self) -> None:
        """Missing ancestors are created one by one; present values are replaced."""
        self.assertEqual(
            workflow.set_field("{}", ("a", "b"), "1"),
            '{\n  "a": {\n    "b": 1\n  }\n}',
        )
        self.assertEqual(
            workflow.set_field('{"a":{"b":1}}', ("a", "b"), "[2]"), '{"a":{"b":[2]}}'
        )
        self.assertEqual(
            workflow.set_field('{"a":{}}', ("a", "b", "c"), None), '{"a":{}}'
        )
