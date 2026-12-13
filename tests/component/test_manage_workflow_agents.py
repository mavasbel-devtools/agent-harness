import importlib.util
import tempfile
import unittest
from pathlib import Path


MODULE = Path(__file__).parents[2] / "tools" / "manage_workflow_agents.py"
SPEC = importlib.util.spec_from_file_location("manage_workflow_agents", MODULE)
workflow = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(workflow)


class LifecycleComponentTest(unittest.TestCase):
    def lifecycle_paths(self, directory: Path):
        config = directory / "opencode.jsonc"
        state = directory / ".agent-harness-workflow-state.json"
        return config, state

    def test_apply_and_restore_existing_configuration_exactly(self):
        with tempfile.TemporaryDirectory() as temporary:
            config, state = self.lifecycle_paths(Path(temporary))
            original = '{\n  // retained\n  "theme": "dark"\n}\n'
            config.write_text(original)

            self.assertEqual(workflow.apply(config, state), "applied")
            self.assertTrue(state.exists())
            self.assertEqual(workflow.apply(config, state), "already applied")
            self.assertEqual(workflow.restore(config, state), "restored")
            self.assertEqual(config.read_text(), original)
            self.assertFalse(state.exists())

    def test_apply_creates_and_restore_removes_absent_configuration(self):
        with tempfile.TemporaryDirectory() as temporary:
            config, state = self.lifecycle_paths(Path(temporary))

            self.assertEqual(workflow.apply(config, state), "applied")
            self.assertTrue(config.exists())
            self.assertEqual(workflow.restore(config, state), "restored")
            self.assertFalse(config.exists())

    def test_restore_refuses_changed_configuration_and_keeps_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            config, state = self.lifecycle_paths(Path(temporary))
            config.write_text('{}\n')
            workflow.apply(config, state)
            config.write_text('{ "user": "edit" }\n')

            with self.assertRaisesRegex(workflow.ConfigError, "harness-owned configuration field changed: default_agent"):
                workflow.restore(config, state)

            self.assertTrue(state.exists())
            self.assertEqual(config.read_text(), '{ "user": "edit" }\n')

    def test_apply_refuses_existing_state_with_changed_configuration(self):
        with tempfile.TemporaryDirectory() as temporary:
            config, state = self.lifecycle_paths(Path(temporary))
            config.write_text('{}')
            workflow.apply(config, state)
            config.write_text('{ "other": true }')

            with self.assertRaisesRegex(workflow.ConfigError, "harness-owned configuration field changed: default_agent"):
                workflow.apply(config, state)

    def test_lock_blocks_apply(self):
        with tempfile.TemporaryDirectory() as temporary:
            config, state = self.lifecycle_paths(Path(temporary))
            lock = config.parent / ".agent-harness-workflow-lock"
            lock.mkdir()

            with self.assertRaisesRegex(workflow.ConfigError, "lock exists"):
                workflow.apply(config, state)

    def test_restore_without_state_is_noop(self):
        with tempfile.TemporaryDirectory() as temporary:
            config, state = self.lifecycle_paths(Path(temporary))
            self.assertEqual(workflow.restore(config, state), "nothing to restore")


if __name__ == "__main__":
    unittest.main()
