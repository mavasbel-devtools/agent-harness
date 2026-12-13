"""Filesystem lifecycle checks, confined to a temporary directory."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


HELPER = Path(__file__).resolve().parents[2] / 'tools' / 'manage_workflow_agents.py'
SPEC = importlib.util.spec_from_file_location('ownership_component_helper', HELPER)
config = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = config
SPEC.loader.exec_module(config)


class AbruptStop(BaseException):
    """Simulate a stop that intentionally bypasses ordinary rollback."""


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.path = self.directory / 'opencode.jsonc'
        self.state = self.directory / 'state.json'

    def test_fresh_repeat_restore_with_unrelated_drift(self):
        self.path.write_text('// heading\n{"default_agent":"user","agents":{"plan":{"disabled":false,"color":"red"}}}')
        self.assertEqual(config.apply(self.path, self.state), 'applied')
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o600)
        self.assertEqual(config.apply(self.path, self.state), 'already applied')
        self.path.write_text(config.set_field(self.path.read_text(), ('theme',), '"dark"') + '\n// later comment\n')
        drift = self.path.read_text()
        self.assertEqual(config.apply(self.path, self.state), 'already applied')
        self.assertEqual(self.path.read_text(), drift)
        self.assertEqual(config.restore(self.path, self.state), 'restored')
        restored = self.path.read_text()
        self.assertIn('// later comment', restored)
        self.assertIn('// heading', restored)
        self.assertEqual(config.semantic(restored), {'default_agent': 'user', 'agents': {'plan': {'disabled': False, 'color': 'red'}}, 'theme': 'dark'})
        self.assertFalse(self.state.exists())

    def test_exact_original_bytes_and_original_absence(self):
        original = b'// heading\r\n{ "default_agent" : "user", "emoji": "\xc3\xa9" }\r\n'
        self.path.write_bytes(original)
        config.apply(self.path, self.state)
        config.apply(self.path, self.state, ['drawio'])
        config.restore(self.path, self.state)
        self.assertEqual(self.path.read_bytes(), original)
        self.path.unlink()
        config.apply(self.path, self.state)
        config.restore(self.path, self.state)
        self.assertFalse(self.path.exists())

    def test_exact_legacy_original_bytes(self):
        legacy = self.legacy()
        config.apply(self.path, self.state)
        config.restore(self.path, self.state)
        self.assertEqual(self.path.read_text(), legacy['original'])

    def test_restore_preflight_never_writes_and_rejects_owned_drift(self):
        self.assertEqual(config.check_restore(self.path, self.state), 'nothing to restore')
        config.apply(self.path, self.state)
        before = self.path.read_bytes(), self.state.read_bytes(), list(self.directory.iterdir())
        self.assertEqual(config.check_restore(self.path, self.state), 'restore preflight passed')
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes(), list(self.directory.iterdir())), before)
        self.path.write_text(config.set_field(self.path.read_text(), ('default_agent',), '"user"'))
        with self.assertRaises(config.ConfigError):
            config.check_restore(self.path, self.state)

    def test_owned_drift_rejects_every_action(self):
        config.apply(self.path, self.state)
        self.path.write_text(config.set_field(self.path.read_text(), ('default_agent',), '"changed"'))
        original = self.path.read_bytes(), self.state.read_bytes()
        for action in (config.check, config.check_restore, config.apply, config.restore):
            with self.subTest(action=action.__name__), self.assertRaises(config.ConfigError):
                action(self.path, self.state)
            self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), original)

    def legacy(self):
        original = '// original\n{"default_agent":"user","other":1}'
        installed = config.managed_document(original)
        state = {'version': 1, 'original': original, 'original_exists': True,
                 'original_sha256': config.digest(original), 'installed_sha256': config.digest(installed)}
        self.path.write_text(installed)
        self.state.write_text(json.dumps(state))
        return state

    def remove_builtin_disabled(self):
        current = self.path.read_text()
        for path in config.RELEASABLE_PATHS:
            current = config.set_field(current, path, None)
        self.path.write_text(current + '\n// released behavior\n')

    def test_explicit_legacy_release_is_state_only_and_preserves_evidence(self):
        legacy = self.legacy()
        self.remove_builtin_disabled()
        before = self.path.read_bytes()
        evidence = self.state.read_text()
        with self.assertRaises(config.ConfigError):
            config.check(self.path, self.state)
        self.assertIn('configuration unchanged', config.release_absent_builtins(self.path, self.state))
        self.assertEqual(self.path.read_bytes(), before)
        released = json.loads(self.state.read_text())
        self.assertEqual(released['legacy_evidence'], legacy)
        self.assertEqual(released['pre_release_state'], evidence)
        self.assertEqual(released['released_paths'], [list(path) for path in config.RELEASABLE_PATHS])
        self.assertEqual(len(released['fields']), 3)
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o600)
        self.assertEqual(config.check(self.path, self.state), 'preflight passed')
        self.assertEqual(config.apply(self.path, self.state), 'already applied')
        self.assertEqual(self.path.read_bytes(), before)
        state_bytes = self.state.read_bytes()
        self.assertIn('already released', config.release_absent_builtins(self.path, self.state))
        self.assertEqual(self.state.read_bytes(), state_bytes)
        config.restore(self.path, self.state)
        restored = config.semantic(self.path.read_text())
        self.assertEqual(restored['default_agent'], 'user')
        self.assertIsNone(config.raw_field(self.path.read_text(), ('agents', 'plan', 'disabled')))
        self.assertIsNone(config.raw_field(self.path.read_text(), ('agents', 'build', 'disabled')))
        self.assertIn('// released behavior', self.path.read_text())

    def test_v2_release_preserves_later_builtin_customizations_and_drawio(self):
        self.path.write_text('{"agents":{"plan":{"disabled":false},"build":{"disabled":false}}}')
        config.apply(self.path, self.state, ['drawio'])
        before_release = self.state.read_text()
        self.remove_builtin_disabled()
        config.release_absent_builtins(self.path, self.state)
        released = json.loads(self.state.read_text())
        self.assertEqual(released['pre_release_state'], before_release)
        current = config.set_field(self.path.read_text(), ('agents', 'plan', 'disabled'), 'false')
        current = config.set_field(current, ('agents', 'build'), '{"disabled":"custom","color":"blue"}')
        self.path.write_text(current)
        config.check(self.path, self.state)
        config.apply(self.path, self.state)
        self.assertEqual(self.path.read_text(), current)
        config.check_restore(self.path, self.state)
        config.restore(self.path, self.state)
        self.assertEqual(config.semantic(self.path.read_text())['agents'],
                         {'plan': {'disabled': False}, 'build': {'disabled': 'custom', 'color': 'blue'}})
        self.assertIsNone(config.raw_field(self.path.read_text(), ('mcp', 'servers', 'drawio')))

    def test_release_rejects_present_fields_and_other_owned_drift(self):
        for absent_count in (0, 1, 2):
            self.legacy()
            current = self.path.read_text()
            for path in config.RELEASABLE_PATHS[:absent_count]:
                current = config.set_field(current, path, None)
            if absent_count == 2:
                current = config.set_field(current, ('default_agent',), '"different"')
            self.path.write_text(current)
            before = self.path.read_bytes(), self.state.read_bytes()
            with self.subTest(absent_count=absent_count), self.assertRaises(config.ConfigError):
                config.release_absent_builtins(self.path, self.state)
            self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)

    def test_released_default_drift_still_rejects(self):
        self.legacy()
        self.remove_builtin_disabled()
        config.release_absent_builtins(self.path, self.state)
        self.path.write_text(config.set_field(self.path.read_text(), ('default_agent',), '"different"'))
        before = self.path.read_bytes(), self.state.read_bytes()
        for action in (config.check, config.apply, config.check_restore, config.restore):
            with self.subTest(action=action.__name__), self.assertRaises(config.ConfigError):
                action(self.path, self.state)
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)

    def test_release_rejects_bad_legacy_hashes(self):
        for key in ('original_sha256', 'installed_sha256'):
            state = self.legacy()
            self.remove_builtin_disabled()
            state[key] = 'invalid'
            self.state.write_text(json.dumps(state))
            before = self.path.read_bytes(), self.state.read_bytes()
            with self.subTest(key=key), self.assertRaises(config.ConfigError):
                config.release_absent_builtins(self.path, self.state)
            self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)

    def test_release_state_shapes_and_integrity(self):
        self.legacy()
        self.remove_builtin_disabled()
        config.release_absent_builtins(self.path, self.state)
        original = self.state.read_text()
        changes = ({'released_paths': [['default_agent']]},
                   {'released_paths': [['agents', 'plan', 'disabled']]},
                   {'released_paths': None}, {'pre_release_state': None},
                   {'unknown_release_flag': True}, {'version': True})
        for change in changes:
            state = json.loads(original)
            state.update(change)
            state.pop('state_sha256')
            state['state_sha256'] = config.digest(json.dumps(state, sort_keys=True))
            self.state.write_text(json.dumps(state))
            with self.subTest(change=change), self.assertRaises(config.ConfigError):
                config.check(self.path, self.state)
        self.state.write_text(original.replace('pre_release_state', 'invalid_evidence'))
        with self.assertRaises(config.ConfigError):
            config.check(self.path, self.state)

    def test_release_failed_atomic_write_retains_original_state(self):
        self.legacy()
        self.remove_builtin_disabled()
        before = self.path.read_bytes(), self.state.read_bytes()
        real = config.atomic_write
        failed = False

        def write(path, text, mode):
            nonlocal failed
            real(path, text, mode)
            if not failed:
                failed = True
                raise OSError('injected after replace')

        with patch.object(config, 'atomic_write', side_effect=write):
            with self.assertRaises(OSError):
                config.release_absent_builtins(self.path, self.state)
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)
        self.assertFalse((self.directory / '.agent-harness-workflow-lock').exists())

    def test_release_cli_is_explicit(self):
        self.legacy()
        self.remove_builtin_disabled()
        before = self.path.read_bytes()
        result = subprocess.run([sys.executable, str(HELPER), 'release-absent-builtins',
                                 '--config', str(self.path), '--state', str(self.state)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.path.read_bytes(), before)

    def interrupt(self, action, config_path, state_path, boundary):
        real_write = config.atomic_write
        real_unlink = config.unlink_durable
        state_writes = 0

        def write(path, text, mode):
            nonlocal state_writes
            if path == state_path:
                state_writes += 1
                if boundary == 'before-journal' and state_writes == 1:
                    raise AbruptStop()
            real_write(path, text, mode)
            if (path == state_path and state_writes == 1 and boundary == 'after-journal'
                    or path == config_path and boundary == 'after-config'
                    or path == state_path and state_writes == 2 and boundary == 'after-final'):
                raise AbruptStop()

        def unlink(path):
            real_unlink(path)
            if path == state_path and boundary == 'after-final':
                raise AbruptStop()

        with patch.object(config, 'atomic_write', side_effect=write), patch.object(config, 'unlink_durable', side_effect=unlink):
            with self.assertRaises(AbruptStop):
                action(config_path, state_path)

    def test_abrupt_apply_and_restore_boundaries_recover_consistently(self):
        for operation in ('apply', 'restore'):
            for boundary in ('before-journal', 'after-journal', 'after-config', 'after-final'):
                with self.subTest(operation=operation, boundary=boundary):
                    directory = self.directory / (operation + '-' + boundary)
                    directory.mkdir()
                    path, state = directory / 'config.jsonc', directory / 'state.json'
                    original = '// original secret-value\n{"default_agent":"user","other":1}\n'
                    path.write_text(original)
                    if operation == 'restore':
                        config.apply(path, state)
                    before = path.read_bytes(), state.read_bytes() if state.exists() else None
                    self.interrupt(getattr(config, operation), path, state, boundary)
                    pending = boundary in ('after-journal', 'after-config')
                    if pending:
                        envelope = json.loads(state.read_text())
                        self.assertEqual(envelope['pending_transaction']['operation'], operation)
                        self.assertEqual(state.stat().st_mode & 0o777, 0o600)
                        for action in (config.check, config.check_restore, config.apply, config.restore):
                            unchanged = path.read_bytes(), state.read_bytes()
                            with self.assertRaises(config.PendingTransaction):
                                action(path, state)
                            self.assertEqual((path.read_bytes(), state.read_bytes()), unchanged)
                    config.recover(path, state)
                    if boundary == 'before-journal':
                        self.assertEqual((path.read_bytes(), state.read_bytes() if state.exists() else None), before)
                    elif operation == 'apply':
                        self.assertEqual(config.check(path, state), 'preflight passed')
                        self.assertEqual(config.semantic(path.read_text())['default_agent'], 'workflow-planner')
                        self.assertNotIn('pending_transaction', json.loads(state.read_text()))
                    else:
                        self.assertFalse(state.exists())
                        self.assertEqual(path.read_text(), original)
                    self.assertFalse((directory / '.agent-harness-workflow-lock').exists())

    def test_recovery_handles_original_absence(self):
        self.interrupt(config.apply, self.path, self.state, 'after-journal')
        self.assertFalse(self.path.exists())
        config.recover(self.path, self.state)
        self.assertTrue(self.path.exists())
        self.interrupt(config.restore, self.path, self.state, 'after-final')
        self.assertFalse(self.path.exists())
        self.assertFalse(self.state.exists())
        config.recover(self.path, self.state)
        self.assertFalse(self.path.exists())

    def test_recovery_rejects_any_unrecorded_config_edit(self):
        self.path.write_text('{}')
        self.interrupt(config.apply, self.path, self.state, 'after-journal')
        self.path.write_text('{}\n// user changed this after interruption\n')
        before = self.path.read_bytes(), self.state.read_bytes()
        with self.assertRaisesRegex(config.RecoveryError, 'differs from transaction evidence'):
            config.recover(self.path, self.state)
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)

    def test_recovery_rejects_live_and_unverifiable_lock_owners(self):
        self.interrupt(config.apply, self.path, self.state, 'after-journal')
        lock = config.with_lock(self.directory)
        before = self.state.read_bytes(), (lock / 'owner.json').read_bytes()
        with self.assertRaisesRegex(config.RecoveryError, 'still running'):
            config.recover(self.path, self.state)
        self.assertEqual((self.state.read_bytes(), (lock / 'owner.json').read_bytes()), before)
        with patch.object(config.os, 'kill', side_effect=PermissionError()):
            with self.assertRaisesRegex(config.RecoveryError, 'cannot be proved'):
                config.recover(self.path, self.state)
        config.release_lock(lock)
        lock.mkdir()
        with self.assertRaisesRegex(config.RecoveryError, 'cannot be verified'):
            config.recover(self.path, self.state)
        self.assertTrue(lock.exists())
        lock.rmdir()

    def test_real_process_exit_retains_lock_and_recovery_proves_exit(self):
        for operation, boundary in (('apply', 'journal'), ('restore', 'config'), ('apply', 'final'), ('restore', 'final')):
            with self.subTest(operation=operation):
                directory = self.directory / (operation + '-' + boundary)
                directory.mkdir()
                path, state = directory / 'config', directory / 'state'
                original = '// private-secret\n{"default_agent":"user"}'
                path.write_text(original)
                if operation == 'restore':
                    config.apply(path, state)
                program = '''
import importlib.util, os, pathlib, sys
spec = importlib.util.spec_from_file_location('crash_config', sys.argv[1])
helper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = helper
spec.loader.exec_module(helper)
config_path, state_path = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
operation, boundary = sys.argv[4], sys.argv[5]
real = helper.atomic_write
real_unlink = helper.unlink_durable
state_writes = 0
def crash(path, text, mode):
    global state_writes
    if path == state_path:
        state_writes += 1
    real(path, text, mode)
    if (boundary == 'journal' and path == state_path or boundary == 'config' and path == config_path
            or boundary == 'final' and path == state_path and state_writes == 2):
        os._exit(87)
def unlink(path):
    real_unlink(path)
    if boundary == 'final' and path == state_path:
        os._exit(87)
helper.atomic_write = crash
helper.unlink_durable = unlink
getattr(helper, operation)(config_path, state_path)
'''
                child = subprocess.Popen([sys.executable, '-B', '-c', program, str(HELPER), str(path), str(state), operation, boundary])
                self.assertEqual(child.wait(timeout=10), 87)
                lock = directory / '.agent-harness-workflow-lock'
                self.assertEqual(json.loads((lock / 'owner.json').read_text())['pid'], child.pid)
                before = path.read_bytes(), state.read_bytes() if state.exists() else None, (lock / 'owner.json').read_bytes()
                result = subprocess.run([sys.executable, '-B', str(HELPER), 'check', '--config', str(path), '--state', str(state)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn('configuration lock exists' if boundary == 'final' else 'pending configuration transaction', result.stderr)
                self.assertIn('recover', result.stderr)
                self.assertNotIn('private-secret', result.stdout + result.stderr)
                self.assertEqual((path.read_bytes(), state.read_bytes() if state.exists() else None, (lock / 'owner.json').read_bytes()), before)
                result = subprocess.run([sys.executable, '-B', str(HELPER), 'recover', '--config', str(path), '--state', str(state)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(lock.exists())
                if operation == 'apply':
                    config.check(path, state)
                else:
                    self.assertEqual(path.read_text(), original)
                    self.assertFalse(state.exists())

    def test_recovery_refuses_corrupted_journal(self):
        self.interrupt(config.apply, self.path, self.state, 'after-journal')
        original = self.state.read_text()
        mutations = ('unknown-field', 'bad-image-hash', 'bad-operation', 'bad-after-state')
        for mutation in mutations:
            envelope = json.loads(original)
            transaction = envelope['pending_transaction']
            if mutation == 'unknown-field':
                transaction['unknown'] = True
            elif mutation == 'bad-image-hash':
                transaction['after_config']['sha256'] = 'wrong'
            elif mutation == 'bad-operation':
                transaction['operation'] = 'release-all'
            else:
                transaction['after_state'] = None
            self.state.write_text(config.render_state(envelope))
            before = self.state.read_bytes()
            with self.subTest(mutation=mutation), self.assertRaises(config.ConfigError):
                config.recover(self.path, self.state)
            self.assertEqual(self.state.read_bytes(), before)
            self.assertFalse(self.path.exists())

    def test_recovery_preserves_released_builtin_behavior(self):
        self.legacy()
        self.remove_builtin_disabled()
        config.release_absent_builtins(self.path, self.state)
        current = config.set_field(self.path.read_text(), ('agents', 'plan'), '{"disabled":"custom"}')
        self.path.write_text(current)
        self.interrupt(config.restore, self.path, self.state, 'after-config')
        config.recover(self.path, self.state)
        self.assertFalse(self.state.exists())
        restored = self.path.read_text()
        self.assertEqual(config.semantic(config.raw_field(restored, ('agents', 'plan'))), {'disabled': 'custom'})
        self.assertIsNone(config.raw_field(restored, ('agents', 'build', 'disabled')))

    def test_recovery_can_restart_after_its_own_interruption(self):
        self.interrupt(config.apply, self.path, self.state, 'after-journal')
        real = config.atomic_write

        def write(path, text, mode):
            real(path, text, mode)
            if path == self.path:
                raise AbruptStop()

        with patch.object(config, 'atomic_write', side_effect=write):
            with self.assertRaises(AbruptStop):
                config.recover(self.path, self.state)
        self.assertIn('pending_transaction', json.loads(self.state.read_text()))
        config.recover(self.path, self.state)
        self.assertEqual(config.check(self.path, self.state), 'preflight passed')

    def test_failed_rollback_keeps_a_recoverable_journal(self):
        config.apply(self.path, self.state)
        before = self.path.read_text()
        real = config.atomic_write
        journal_written = False

        def write(path, text, mode):
            nonlocal journal_written
            if journal_written:
                raise OSError('both operation and rollback fail')
            real(path, text, mode)
            if path == self.state:
                journal_written = True

        with patch.object(config, 'atomic_write', side_effect=write):
            with self.assertRaises(OSError):
                config.apply(self.path, self.state, ['drawio'])
        self.assertEqual(self.path.read_text(), before)
        self.assertIn('pending_transaction', json.loads(self.state.read_text()))
        config.recover(self.path, self.state)
        self.assertEqual(config.check(self.path, self.state), 'preflight passed')

    def test_recovery_final_write_failure_retains_restart_evidence(self):
        self.interrupt(config.apply, self.path, self.state, 'after-config')
        before = self.path.read_bytes(), self.state.read_bytes()
        with patch.object(config, 'atomic_write', side_effect=OSError('final write fails')):
            with self.assertRaises(OSError):
                config.recover(self.path, self.state)
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)
        config.recover(self.path, self.state)
        config.check(self.path, self.state)

    def test_migration_adopts_only_unrelated_drift(self):
        legacy = self.legacy()
        drift = config.set_field(self.path.read_text(), ('other',), '2') + '\n// retained\n'
        self.path.write_text(drift)
        self.assertEqual(config.check(self.path, self.state), 'preflight passed')
        self.assertEqual(json.loads(self.state.read_text()), legacy)
        config.apply(self.path, self.state)
        self.assertEqual(self.path.read_text(), drift)
        self.assertEqual(json.loads(self.state.read_text())['legacy_evidence'], legacy)
        config.restore(self.path, self.state)
        self.assertEqual(config.semantic(self.path.read_text()), {'default_agent': 'user', 'other': 2})
        self.assertIn('// retained', self.path.read_text())

    def test_legacy_owned_drift_and_corruption_preserve_evidence(self):
        self.legacy()
        self.path.write_text(config.set_field(self.path.read_text(), ('agents', 'plan', 'disabled'), 'false'))
        before = self.path.read_bytes(), self.state.read_bytes()
        with self.assertRaises(config.ConfigError):
            config.apply(self.path, self.state)
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)
        legacy = self.legacy()
        legacy['installed_sha256'] = 'wrong'
        self.state.write_text(json.dumps(legacy))
        with self.assertRaises(config.ConfigError):
            config.restore(self.path, self.state)

    def test_drawio_removal_retains_new_sibling_and_comments(self):
        config.apply(self.path, self.state, ['drawio'])
        current = config.set_field(self.path.read_text(), ('mcp', 'servers', 'other'), '{"type":"local","command":["other"]}')
        self.path.write_text(current + '\n// keep\n')
        config.restore(self.path, self.state)
        self.assertEqual(config.semantic(self.path.read_text()), {'mcp': {'servers': {'other': {'type': 'local', 'command': ['other']}}}})
        self.assertIn('// keep', self.path.read_text())

    def test_preflight_no_writes_even_when_parent_absent(self):
        missing = self.directory / 'missing'
        self.assertEqual(config.check(missing / 'config', missing / 'state', ['drawio']), 'preflight passed')
        self.assertFalse(missing.exists())
        config.check(self.path, self.state)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_failed_state_write_never_changes_config(self):
        self.path.write_text('{}')
        with patch.object(config, 'atomic_write', side_effect=OSError('injected')):
            with self.assertRaises(OSError):
                config.apply(self.path, self.state)
        self.assertEqual(self.path.read_text(), '{}')
        self.assertFalse(self.state.exists())
        self.assertFalse((self.directory / '.agent-harness-workflow-lock').exists())

    def test_failed_config_write_rolls_back(self):
        for exists in (False, True):
            if exists:
                self.path.write_text('{}')
            real = config.atomic_write
            failed = False

            def write(path, text, mode):
                nonlocal failed
                if path == self.path and not failed:
                    failed = True
                    raise OSError('injected')
                return real(path, text, mode)

            with self.subTest(exists=exists), patch.object(config, 'atomic_write', side_effect=write):
                with self.assertRaises(OSError):
                    config.apply(self.path, self.state)
            self.assertEqual(self.path.exists(), exists)
            if exists:
                self.assertEqual(self.path.read_text(), '{}')
            self.assertFalse(self.state.exists())

    def test_replace_then_write_failure_rolls_back(self):
        self.path.write_text('{}')
        real = config.atomic_write
        failed = False

        def write(path, text, mode):
            nonlocal failed
            real(path, text, mode)
            if path == self.path and not failed:
                failed = True
                raise OSError('injected after replace')

        with patch.object(config, 'atomic_write', side_effect=write):
            with self.assertRaises(OSError):
                config.apply(self.path, self.state)
        self.assertEqual(self.path.read_text(), '{}')
        self.assertFalse(self.state.exists())

    def test_failed_extension_preserves_previous_state(self):
        config.apply(self.path, self.state)
        before = self.path.read_bytes(), self.state.read_bytes()
        real = config.atomic_write

        def write(path, text, mode):
            if path == self.path:
                raise OSError('injected')
            real(path, text, mode)

        with patch.object(config, 'atomic_write', side_effect=write):
            with self.assertRaises(OSError):
                config.apply(self.path, self.state, ['drawio'])
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)

    def test_restore_failed_write_retains_evidence(self):
        config.apply(self.path, self.state)
        self.path.write_text(self.path.read_text() + '\n// user drift\n')
        before = self.path.read_bytes(), self.state.read_bytes()
        with patch.object(config, 'atomic_write', side_effect=OSError('injected')):
            with self.assertRaises(OSError):
                config.restore(self.path, self.state)
        self.assertEqual((self.path.read_bytes(), self.state.read_bytes()), before)

    def test_lock_and_stale_atomic_file_reject_safely(self):
        lock = self.directory / '.agent-harness-workflow-lock'
        lock.mkdir()
        with self.assertRaises(config.ConfigError):
            config.check(self.path, self.state)
        with self.assertRaises(config.ConfigError):
            config.apply(self.path, self.state)
        self.assertTrue(lock.is_dir())
        lock.rmdir()
        temporary = self.state.with_name('.state.json.harness-tmp')
        temporary.write_text('unowned evidence')
        with self.assertRaises(config.ConfigError):
            config.check(self.path, self.state)
        with self.assertRaises(config.ConfigError):
            config.apply(self.path, self.state)
        self.assertEqual(temporary.read_text(), 'unowned evidence')
        self.assertFalse(self.path.exists())

    def test_symlink_and_alias_rejected_without_changes(self):
        target = self.directory / 'target'
        target.write_text('{}')
        self.path.symlink_to(target)
        for action in (config.check, config.apply, config.check_restore, config.restore):
            with self.subTest(action=action.__name__), self.assertRaises(config.ConfigError):
                action(self.path, self.state)
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(target.read_text(), '{}')
        with self.assertRaises(config.ConfigError):
            config.check(target, target)

    def test_state_corruption_and_missing_config(self):
        config.apply(self.path, self.state)
        original = self.state.read_text()
        for corrupt in ('[]', '{broken', original.replace('workflow-planner', 'different')):
            self.state.write_text(corrupt)
            with self.subTest(corrupt=corrupt), self.assertRaises(config.ConfigError):
                config.check(self.path, self.state)
        self.state.write_text(original)
        self.path.unlink()
        with self.assertRaises(config.ConfigError):
            config.apply(self.path, self.state)

    def test_cli_compatibility_and_no_secrets_in_failure(self):
        for action in ('check', 'apply', 'check-restore', 'restore'):
            result = subprocess.run([sys.executable, str(HELPER), action, '--config', str(self.path), '--state', str(self.state)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.path.write_text('{"sensitive-secret":1,"sensitive-secret":2}')
        result = subprocess.run([sys.executable, str(HELPER), 'check', '--config', str(self.path), '--state', str(self.state)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('sensitive-secret', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
