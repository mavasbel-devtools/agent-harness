import importlib.util
import os
import unittest
from pathlib import Path


MODULE = Path(os.environ.get("WORKFLOW_MODULE", Path(__file__).parents[2] / "tools" / "manage_workflow_agents.py"))
SPEC = importlib.util.spec_from_file_location("manage_workflow_agents", MODULE)
workflow = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(workflow)


class ManagedDocumentTest(unittest.TestCase):
    def test_adds_all_managed_values_to_empty_object(self):
        document = workflow.managed_document("{}\n")

        self.assertEqual(
            document,
            '{\n  "default_agent": "workflow-planner",\n'
            '  "agents": {\n    "plan": { "disabled": true },\n'
            '    "build": { "disabled": true }\n  }\n}\n',
        )

    def test_preserves_comment_trailing_comma_and_custom_agent(self):
        original = """{
  // user comment
  \"theme\": \"dark\",
  \"agents\": { \"custom\": { \"mode\": \"keep\" }, },
}
"""

        document = workflow.managed_document(original)

        self.assertIn("// user comment", document)
        self.assertIn('"theme": "dark"', document)
        self.assertIn('"custom": { "mode": "keep" }', document)
        self.assertIn('"default_agent": "workflow-planner"', document)
        self.assertIn('"plan": { "disabled": true }', document)
        self.assertIn('"build": { "disabled": true }', document)
        workflow.JsoncParser(document).parse()

    def test_replaces_existing_managed_values(self):
        original = """{
  \"default_agent\": \"other\",
  \"agents\": {
    \"plan\": { \"disabled\": false },
    \"build\": {}
  }
}"""

        document = workflow.managed_document(original)

        self.assertIn('"default_agent": "workflow-planner"', document)
        self.assertIn('"plan": { "disabled": true }', document)
        self.assertIn('"build": {\n      "disabled": true', document)

    def test_rejects_non_object_and_duplicate_keys(self):
        for document in ('[]', '{ "agents": true }', '{ "a": 1, "a": 2 }'):
            with self.subTest(document=document), self.assertRaises(workflow.ConfigError):
                workflow.managed_document(document)

    def test_rejects_invalid_jsonc(self):
        for document in ('{', '{ /* unfinished', '{ "value": nope }'):
            with self.subTest(document=document), self.assertRaises(workflow.ConfigError):
                workflow.managed_document(document)

    def test_object_insert_for_empty_and_populated_objects(self):
        empty = workflow.JsoncParser("{}\n").parse().object_value
        populated = workflow.JsoncParser('{ "a": 1 }').parse().object_value
        self.assertIsNotNone(empty)
        self.assertIsNotNone(populated)
        self.assertEqual(workflow.object_insert("{}\n", empty, ['"b": 2']), (1, '\n  "b": 2\n'))
        self.assertEqual(workflow.object_insert('{ "a": 1 }', populated, ['"b": 2']), (9, ',\n  "b": 2\n'))


if __name__ == "__main__":
    unittest.main()
