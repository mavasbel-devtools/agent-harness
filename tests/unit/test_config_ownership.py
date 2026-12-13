"""In-process field ownership and source-preservation checks (standard library only)."""

import importlib.util
from pathlib import Path
import sys
import unittest


HELPER = Path(__file__).resolve().parents[2] / "tools" / "manage_workflow_agents.py"
SPEC = importlib.util.spec_from_file_location("ownership_helper", HELPER)
config = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = config
SPEC.loader.exec_module(config)


class OwnershipTests(unittest.TestCase):
    def test_managed_fields_keep_unrelated_source(self):
        original = '// header\n{"agents":{"plan":{"color":"red"}},"provider":{/* secret */}}\n'
        candidate, state = config.prepare(original, None)
        self.assertIn('"color":"red"', candidate)
        self.assertIn('"provider":{/* secret */}', candidate)
        self.assertIn('// header', candidate)
        self.assertEqual(len(state['fields']), 3)
        self.assertEqual(config.semantic(config.raw_field(candidate, ('agents', 'build', 'disabled'))), True)

    def test_drawio_default_and_explicit_enable(self):
        for enabled in (False, True):
            candidate, state = config.prepare('{}', None, ['drawio', '--stdio'], enabled)
            server = config.semantic(config.raw_field(candidate, ('mcp', 'servers', 'drawio')))
            self.assertEqual(server, {'type': 'local', 'command': ['drawio', '--stdio'], 'disabled': not enabled})
            self.assertEqual(len(state['fields']), 4)

    def test_existing_drawio_is_not_owned_or_modified(self):
        raw = '{"mcp":{"servers":{"drawio":{/* user */"disabled":false,"command":["custom"]}}}}'
        candidate, state = config.prepare(raw, None, ['new'])
        self.assertEqual(config.raw_field(candidate, ('mcp', 'servers', 'drawio')),
                         config.raw_field(raw, ('mcp', 'servers', 'drawio')))
        self.assertEqual(len(state['fields']), 3)

    def test_invalid_shapes_and_commands(self):
        for raw in ('[]', '{"agents":null}', '{"agents":{"plan":false}}', '{"a":1,"a":2}'):
            with self.subTest(raw=raw), self.assertRaises(config.ConfigError):
                config.prepare(raw, None)
        for command in ('oops', [], [3], ['']):
            with self.subTest(command=command), self.assertRaises(config.ConfigError):
                config.prepare('{}', None, command)
        with self.assertRaises(config.ConfigError):
            config.prepare('{}', None, None, True)
        with self.assertRaises(config.ConfigError):
            config.prepare('{"mcp":false}', None, ['drawio'])

    def test_remove_leaf_preserves_comments_and_siblings(self):
        source = '{"a":{/* keep */"x":true, "y": 2,}, "z":3}'
        result = config.set_field(source, ('a', 'x'), None)
        self.assertIn('/* keep */', result)
        self.assertEqual(config.semantic(result), {'a': {'y': 2}, 'z': 3})
        result = config.set_field(result, ('a', 'y'), None)
        self.assertEqual(config.semantic(result), {'a': {}, 'z': 3})

    def test_legacy_hash_validation(self):
        original = '{}'
        installed = config.managed_document(original)
        state = {'version': 1, 'original': original, 'original_exists': True,
                 'original_sha256': config.digest(original), 'installed_sha256': config.digest(installed)}
        migrated = config.validate_state(state, installed)
        self.assertEqual(migrated['legacy_evidence'], state)
        for field in ('original_sha256', 'installed_sha256'):
            corrupt = dict(state, **{field: 'bad'})
            with self.assertRaises(config.ConfigError):
                config.validate_state(corrupt, installed)

    def test_released_fields_disable_exact_original_shortcut(self):
        current = '{"default_agent":"workflow-planner","agents":{"plan":{"custom":1},"build":{}}}'
        original = '{"agents":{"plan":{"disabled":true},"build":{"disabled":true}}}'
        state = config.ownership(original, list(config.OWNED_PATHS), config.managed_document(original))
        state['released_paths'] = [list(path) for path in config.RELEASABLE_PATHS]
        state['restoration_source'] = {'original': original, 'original_exists': True,
                                       'installed_sha256': config.digest(current)}
        restored = config.semantic(config.restored_document(current, state))
        self.assertEqual(restored, {'agents': {'plan': {'custom': 1}, 'build': {}}})


if __name__ == '__main__':
    unittest.main()
