"""Real CLI composition-root tests; no helper imports, mocks, or process hooks."""

import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HELPER = Path(__file__).resolve().parents[2] / 'tools' / 'manage_workflow_agents.py'
RELEASED = [['agents', 'plan', 'disabled'], ['agents', 'build', 'disabled']]
SECRET = 'private-token-marker'


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def signed(value):
    result = copy.deepcopy(value)
    result.pop('state_sha256', None)
    result['state_sha256'] = digest(json.dumps(result, sort_keys=True))
    return result


def image(text, mode=0o600):
    return {'text': text, 'sha256': digest(text) if text is not None else None, 'mode': mode}


class ConfigCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='config-cli-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = self.root / 'opencode.jsonc'
        self.state = self.root / 'state.json'
        self.lock = self.root / '.agent-harness-workflow-lock'
        self.env = os.environ.copy()
        self.env.update(HOME=str(self.root), PYTHONDONTWRITEBYTECODE='1')

    def invoke(self, action, *options, success=True, config=None, state=None):
        result = subprocess.run([sys.executable, '-B', str(HELPER), action,
                                 '--config', str(config or self.config), '--state', str(state or self.state),
                                 *options], env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        self.assertNotIn(SECRET, result.stdout + result.stderr)
        return result

    def snapshot(self):
        return tuple(path.read_bytes() if path.is_file() else None for path in (self.config, self.state))

    def rejected_without_writes(self, action='check', *options):
        before = self.snapshot()
        result = self.invoke(action, *options, success=False)
        self.assertEqual(self.snapshot(), before)
        return result

    def install(self, original='{}', *options):
        self.config.write_text(original)
        self.invoke('apply', *options)
        return self.config.read_text(), json.loads(self.state.read_text())

    def legacy(self, original='{}'):
        installed, _ = self.install(original)
        state = {'version': 1, 'original': original, 'original_exists': True,
                 'original_sha256': digest(original), 'installed_sha256': digest(installed)}
        self.state.write_text(json.dumps(state))
        return installed, state

    def release_fixture(self, legacy=False):
        if legacy:
            self.legacy('{"default_agent":"user","other":1}')
        else:
            self.install('{"default_agent":"user","agents":{"plan":{"disabled":false},"build":{"disabled":false}}}')
        current = json.loads(self.config.read_text())
        for name in ('plan', 'build'):
            current['agents'][name].pop('disabled')
        self.config.write_text(json.dumps(current) + '\n// behavior intentionally retained\n')
        return self.config.read_bytes(), self.state.read_text()

    def journal(self, operation='apply'):
        installed, state = self.install('{"default_agent":"user","other":1}')
        original = state['restoration_source']['original']
        raw = self.state.read_text()
        transaction = {'phase': 'pending', 'operation': operation,
                       'before_config': image(original), 'after_config': image(installed),
                       'before_state': None, 'after_state': raw}
        if operation == 'restore':
            transaction.update(before_config=image(installed), after_config=image(original),
                               before_state=raw, after_state=None)
        return signed({'version': 2, 'pending_transaction': transaction})

    def write_pending(self, journal, phase='before_config'):
        text = journal['pending_transaction'][phase]['text']
        if text is None:
            if self.config.exists():
                self.config.unlink()
        else:
            self.config.write_text(text)
        self.state.write_text(json.dumps(journal))

    def test_absent_configuration_preflight_apply_repeat_restore(self):
        """Absent configuration preflight apply repeat restore.

        Scenario: workflow-configuration/preflight-apply/e2e/positive
        Scenario: workflow-configuration/preflight-restore/e2e/positive
        """
        self.assertIn('preflight passed', self.invoke('check').stdout)
        self.assertEqual(list(self.root.iterdir()), [])
        self.invoke('check-restore')
        self.invoke('restore')
        self.invoke('apply')
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        self.assertIn('already applied', self.invoke('apply').stdout)
        before = self.snapshot()
        self.invoke('check-restore')
        self.assertEqual(self.snapshot(), before)
        self.invoke('restore')
        self.assertFalse(self.config.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lock.exists())

    def test_exact_bytes_modes_arrays_escapes_and_comments(self):
        """Exact bytes modes arrays escapes and comments.

        Scenario: workflow-configuration/apply/e2e/positive
        """
        original = b'// heading\r\n{"default_agent":"user","array":[1,2,],"text":"a\\\"b\\\\c","agents":{"plan":{"disabled":false},"build":{}}}\r\n'
        self.config.write_bytes(original)
        self.config.chmod(0o640)
        self.invoke('apply')
        self.assertIn('"array":[1,2,]', self.config.read_text())
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)
        self.invoke('restore')
        self.assertEqual(self.config.read_bytes(), original)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)

    def test_trailing_object_commas_and_empty_arrays_remain_valid(self):
        original = '{"agents":{"plan":{"disabled":false,},},"other":[],}'
        self.install(original)
        self.invoke('check')
        self.invoke('restore')
        self.assertEqual(self.config.read_text(), original)

    def test_unrelated_drift_and_new_parent_comments_survive_restore(self):
        """Unrelated drift and new parent comments survive restore.

        Scenario: workflow-configuration/restore/e2e/positive
        """
        self.install('{"other":1}')
        current = json.loads(self.config.read_text())
        current.update(other=2, theme='dark')
        current['agents']['plan']['color'] = 'red'
        text = json.dumps(current).replace('"build": {', '"build": {/* user comment */')
        self.config.write_text(text + '\n// eof comment')
        self.invoke('apply')
        self.invoke('restore')
        restored = self.config.read_text()
        self.assertIn('"theme": "dark"', restored)
        self.assertIn('"color": "red"', restored)
        self.assertIn('/* user comment */', restored)
        self.assertIn('// eof comment', restored)
        self.assertNotIn('"disabled"', restored)

    def test_whole_new_parent_cleanup_and_line_comment_retention(self):
        self.install('{}')
        self.config.write_text(self.config.read_text() + '\n// unrelated')
        self.invoke('restore')
        self.assertNotIn('"agents"', self.config.read_text())
        self.install('{}')
        text = self.config.read_text().replace('"plan": {', '"plan": {// retain parent\n')
        self.config.write_text(text)
        self.invoke('restore')
        self.assertIn('// retain parent', self.config.read_text())

    def test_provision_disabled_and_explicitly_enabled_drawio(self):
        """Provision disabled and explicitly enabled drawio.

        Scenario: workflow-configuration/apply/e2e/positive
        """
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                options = ['--drawio-command', '["drawing-program","--stdio"]']
                if enabled:
                    options.append('--drawio-enabled')
                self.install('{}', *options)
                server = json.loads(self.config.read_text())['mcp']['servers']['drawio']
                self.assertEqual(server, {'type': 'local', 'command': ['drawing-program', '--stdio'], 'disabled': not enabled})
                self.invoke('apply', *options)
                self.invoke('restore')

    def test_existing_drawio_object_is_preserved_unowned(self):
        object_text = '{/* user */"command":["custom"],"disabled":false,"environment":{"TOKEN":"' + SECRET + '"}}'
        original = '{"mcp":{"servers":{"drawio":' + object_text + '}}}'
        self.install(original, '--drawio-command', '["new"]', '--drawio-enabled')
        self.assertIn(object_text, self.config.read_text())
        self.assertEqual(len(json.loads(self.state.read_text())['fields']), 3)
        self.invoke('restore')
        self.assertEqual(self.config.read_text(), original)

    def test_drawio_extension_and_sibling_preservation(self):
        for original in ('{}', '{"mcp":{}}', '{"mcp":{"servers":{}}}'):
            with self.subTest(original=original):
                self.install(original)
                self.invoke('apply', '--drawio-command', '["drawing-program"]')
                current = json.loads(self.config.read_text())
                current['mcp']['servers']['other'] = {'type': 'local', 'command': ['other']}
                self.config.write_text(json.dumps(current))
                self.invoke('restore')
                restored = json.loads(self.config.read_text())
                self.assertNotIn('drawio', restored['mcp']['servers'])
                self.assertIn('other', restored['mcp']['servers'])

    def test_parser_rejects_malformed_documents_without_writes(self):
        """Parser rejects malformed documents without writes.

        Scenario: workflow-configuration/preflight-apply/e2e/negative
        """
        for text in ('[]', '{} {}', '{x:1}', '{"a" 1}', 'invalid', '', '"unfinished',
                     '/* unfinished', '/', '{"x":}', '[1 2]', '{"agents":null}',
                     '{"agents":{"plan":false}}', '{"' + SECRET + '":1,"' + SECRET + '":2}'):
            with self.subTest(text=text):
                self.config.write_text(text)
                self.rejected_without_writes()
                self.rejected_without_writes('apply')
        self.config.write_text('{}// eof')
        self.invoke('apply')
        self.invoke('restore')

    def test_invalid_provisioning_and_incompatible_mcp_shapes(self):
        """Invalid provisioning and incompatible mcp shapes.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        self.config.write_text('{}')
        for command in ('not-json', '"string"', '[]', '[3]', '[""]'):
            with self.subTest(command=command):
                self.rejected_without_writes('check', '--drawio-command', command)
        self.rejected_without_writes('check', '--drawio-enabled')
        self.config.write_text('{"mcp":false}')
        self.rejected_without_writes('check', '--drawio-command', '["drawing-program"]')
        for action in ('release-absent-builtins', 'recover'):
            self.rejected_without_writes(action, '--drawio-command', '["drawing-program"]')
            self.rejected_without_writes(action, '--drawio-enabled')

    def test_owned_drift_rejects_apply_restore_and_preflights(self):
        """Owned drift rejects apply restore and preflights.

        Scenario: workflow-configuration/preflight-restore/e2e/negative
        """
        for path in (('default_agent',), ('agents', 'plan', 'disabled'), ('agents', 'build', 'disabled')):
            with self.subTest(path=path):
                self.install('{}')
                current = json.loads(self.config.read_text())
                parent = current
                for part in path[:-1]:
                    parent = parent[part]
                parent[path[-1]] = 'user-change'
                self.config.write_text(json.dumps(current))
                for action in ('check', 'apply', 'check-restore', 'restore'):
                    self.rejected_without_writes(action)
                self.state.unlink()

    def test_legacy_migration_unrelated_drift_and_exact_restore(self):
        """Legacy migration unrelated drift and exact restore.

        Scenario: workflow-configuration/migrate-legacy-state/e2e/positive
        """
        original = '// original\n{"default_agent":"user","other":1}'
        _, old = self.legacy(original)
        self.invoke('apply')
        self.assertEqual(json.loads(self.state.read_text())['legacy_evidence'], old)
        self.invoke('restore')
        self.assertEqual(self.config.read_text(), original)
        _, old = self.legacy('{"other":1}')
        current = json.loads(self.config.read_text())
        current['other'] = 2
        self.config.write_text(json.dumps(current) + '\n// later')
        before = self.config.read_bytes()
        self.invoke('check')
        self.invoke('apply')
        self.assertEqual(self.config.read_bytes(), before)
        self.assertEqual(json.loads(self.state.read_text())['legacy_evidence'], old)
        self.invoke('restore')
        self.assertIn('"other": 2', self.config.read_text())
        self.assertIn('// later', self.config.read_text())

    def test_legacy_invalid_shapes_and_hashes(self):
        """Legacy invalid shapes and hashes.

        Scenario: workflow-configuration/migrate-legacy-state/e2e/negative
        """
        _, old = self.legacy('{}')
        for change in ({'extra': True}, {'original': 3}, {'original_sha256': 'bad'},
                       {'original_exists': 1}, {'installed_sha256': 'bad'}):
            with self.subTest(change=change):
                self.state.write_text(json.dumps(dict(old, **change)))
                self.rejected_without_writes()
        self.state.write_text(json.dumps(old))
        current = json.loads(self.config.read_text())
        current.pop('default_agent')
        self.config.write_text(json.dumps(current))
        self.rejected_without_writes('apply')

    def test_state_roots_and_v2_integrity_are_rejected(self):
        _, valid = self.install('{}')
        for raw in ('[]', 'true', '3', '"string"', '{}', '{broken'):
            with self.subTest(raw=raw):
                self.state.write_text(raw)
                self.rejected_without_writes()
        self.state.write_text(json.dumps(dict(valid, state_sha256='bad')))
        self.rejected_without_writes()

    def test_null_state_is_rejected_without_adopting_or_overwriting_evidence(self):
        self.install('{}')
        for action in ('check', 'apply', 'recover', 'check-restore', 'restore', 'release-absent-builtins'):
            self.state.write_text('null')
            before = self.snapshot()
            result = subprocess.run([sys.executable, '-B', str(HELPER), action,
                                     '--config', str(self.config), '--state', str(self.state)],
                                    env=self.env, capture_output=True, text=True, timeout=20)
            with self.subTest(action=action, property='reject corrupted root'):
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            with self.subTest(action=action, property='preserve configuration and evidence'):
                self.assertEqual(self.snapshot(), before)

    def test_v2_optional_restoration_snapshot_uses_field_restoration(self):
        for absent in (True, False):
            with self.subTest(absent=absent):
                _, state = self.install('{}')
                if absent:
                    state.pop('restoration_source')
                else:
                    state['restoration_source'] = None
                self.state.write_text(json.dumps(signed(state)))
                self.invoke('check')
                self.invoke('restore')
                self.assertEqual(json.loads(self.config.read_text()), {})

    def test_v2_state_metadata_fields_and_parent_shapes(self):
        _, valid = self.install('{"default_agent":"user","agents":{"plan":{"disabled":false}}}')
        changes = ({'unknown': True}, {'version': True}, {'version': 3}, {'fields': None},
                   {'created_parents': None}, {'fields': []}, {'legacy_evidence': None},
                   {'restoration_source': []},
                   {'restoration_source': {'original': '{}', 'original_exists': True, 'installed_sha256': 1}},
                   {'restoration_source': {'original': 1, 'original_exists': True, 'installed_sha256': 'x'}},
                   {'restoration_source': {'original': '{}', 'original_exists': 1, 'installed_sha256': 'x'}},
                   {'pre_release_state': 'x'}, {'released_paths': []}, {'released_paths': [['default_agent']]})
        for change in changes:
            with self.subTest(change=change):
                self.state.write_text(json.dumps(signed(dict(valid, **change))))
                self.rejected_without_writes()
        for field in (None, {}, {'path': 'default_agent', 'original': None, 'installed': 'true'},
                      {'path': [1], 'original': None, 'installed': 'true'},
                      {'path': ['unowned'], 'original': None, 'installed': 'true'},
                      dict(valid['fields'][0], original=3), dict(valid['fields'][0], installed=3)):
            with self.subTest(field=field):
                changed = dict(valid, fields=[field] + valid['fields'][1:])
                self.state.write_text(json.dumps(signed(changed)))
                self.rejected_without_writes()
        changed = dict(valid, fields=valid['fields'] + [valid['fields'][0]])
        self.state.write_text(json.dumps(signed(changed)))
        self.rejected_without_writes()
        for parent in (None, [1], ['unowned']):
            self.state.write_text(json.dumps(signed(dict(valid, created_parents=[parent]))))
            self.rejected_without_writes()

    def test_explicit_release_and_later_customizations(self):
        """Explicit release and later customizations.

        Scenario: workflow-configuration/release-absent-builtins/e2e/positive
        """
        for old in (False, True):
            with self.subTest(legacy=old):
                before, evidence = self.release_fixture(legacy=old)
                self.rejected_without_writes()
                self.invoke('release-absent-builtins')
                self.assertEqual(self.config.read_bytes(), before)
                state = json.loads(self.state.read_text())
                self.assertEqual(state['released_paths'], RELEASED)
                self.assertEqual(state['pre_release_state'], evidence)
                if old:
                    self.assertEqual(state['legacy_evidence'], json.loads(evidence))
                self.invoke('release-absent-builtins')
                self.invoke('check')
                self.invoke('apply')
                self.invoke('apply', '--drawio-command', '["drawing-program"]')
                current = self.config.read_text().split('\n//')[0]
                current = json.loads(current)
                current['agents']['plan'] = {'disabled': 'custom', 'color': 'blue'}
                self.config.write_text(json.dumps(current))
                self.invoke('apply')
                self.invoke('check-restore')
                self.invoke('restore')
                restored = json.loads(self.config.read_text())
                self.assertEqual(restored['agents']['plan'], {'disabled': 'custom', 'color': 'blue'})
                self.assertNotIn('disabled', restored['agents']['build'])
                self.assertNotIn('drawio', restored.get('mcp', {}).get('servers', {}))

    def test_release_requires_absence_and_preserves_default_ownership(self):
        """Release requires absence and preserves default ownership.

        Scenario: workflow-configuration/release-absent-builtins/e2e/negative
        """
        self.install('{}')
        self.rejected_without_writes('release-absent-builtins')
        current = json.loads(self.config.read_text())
        current['agents']['plan'].pop('disabled')
        self.config.write_text(json.dumps(current))
        self.rejected_without_writes('release-absent-builtins')
        current['agents']['build'].pop('disabled')
        current['default_agent'] = 'changed'
        self.config.write_text(json.dumps(current))
        self.rejected_without_writes('release-absent-builtins')
        current['default_agent'] = 'workflow-planner'
        self.config.write_text(json.dumps(current))
        self.invoke('release-absent-builtins')
        current['default_agent'] = 'changed'
        self.config.write_text(json.dumps(current))
        for action in ('check', 'apply', 'restore', 'check-restore'):
            self.rejected_without_writes(action)

    def test_release_history_shapes_are_rejected(self):
        self.release_fixture()
        self.invoke('release-absent-builtins')
        valid = json.loads(self.state.read_text())
        previous = json.loads(valid['pre_release_state'])
        histories = (None, '{broken', '[]', '{}', json.dumps(dict(previous, released_paths=[])),
                     json.dumps(dict(previous, pre_release_state='x')), json.dumps(dict(previous, fields=None)),
                     json.dumps(dict(previous, fields=[None])), json.dumps(dict(previous, fields=[{'path': []}])),
                     json.dumps(dict(previous, fields=[{'path': [1], 'installed': 'true'}])),
                     json.dumps(dict(previous, fields=[{'path': ['default_agent'], 'installed': None}])))
        for history in histories:
            with self.subTest(history=history):
                self.state.write_text(json.dumps(signed(dict(valid, pre_release_state=history))))
                self.rejected_without_writes()

    def test_pending_transactions_recover_both_recorded_images(self):
        """Pending transactions recover both recorded images.

        Scenario: workflow-configuration/recover-transaction/e2e/positive
        """
        for operation in ('apply', 'restore'):
            for phase in ('before_config', 'after_config'):
                with self.subTest(operation=operation, phase=phase):
                    journal = self.journal(operation)
                    self.write_pending(journal, phase)
                    self.assertIn('pending configuration transaction', self.rejected_without_writes().stderr)
                    self.rejected_without_writes('restore')
                    self.invoke('recover')
                    target = journal['pending_transaction']['after_config']['text']
                    self.assertEqual(self.config.read_text(), target)
                    self.invoke('recover')
                    if operation == 'apply':
                        self.invoke('check')
                        self.invoke('restore')
                    else:
                        self.assertFalse(self.state.exists())

    def test_pending_absence_images_and_unchanged_config_finalize_state(self):
        journal = self.journal()
        pending = journal['pending_transaction']
        pending['before_config'] = image(None)
        journal = signed(journal)
        self.write_pending(journal)
        self.invoke('recover')
        self.invoke('restore')
        journal = self.journal('restore')
        journal['pending_transaction']['after_config'] = image(None)
        self.write_pending(signed(journal))
        self.invoke('recover')
        self.assertFalse(self.config.exists())
        self.assertFalse(self.state.exists())
        journal = self.journal()
        journal['pending_transaction']['before_config'] = copy.deepcopy(journal['pending_transaction']['after_config'])
        self.write_pending(signed(journal))
        self.invoke('recover')
        self.invoke('check')

    def test_pending_drift_is_refused_without_changing_evidence(self):
        """Pending drift is refused without changing evidence.

        Scenario: workflow-configuration/recover-transaction/e2e/negative
        """
        journal = self.journal()
        self.write_pending(journal)
        self.config.write_text(self.config.read_text() + '\n// unexpected user edit')
        self.assertIn('differs from transaction evidence', self.rejected_without_writes('recover').stderr)

    def test_corrupted_transaction_shapes_and_images(self):
        """Corrupted transaction shapes and images.

        Scenario: workflow-configuration/recover-transaction/e2e/negative
        """
        journal = self.journal()
        self.write_pending(journal)
        for change in ({'extra': 1}, {'version': True}, {'version': 3}):
            with self.subTest(change=change):
                self.state.write_text(json.dumps(signed(dict(journal, **change))))
                self.rejected_without_writes('recover')
        self.state.write_text(json.dumps(dict(journal, state_sha256='bad')))
        self.rejected_without_writes('recover')
        original = journal['pending_transaction']
        values = (None, {}, dict(original, phase='done'), dict(original, operation='unknown'))
        for value in values:
            self.state.write_text(json.dumps(signed(dict(journal, pending_transaction=value))))
            self.rejected_without_writes('recover')
        for entry in (None, {}, image('{}', True), image('{}', -1), image('{}', 0o10000),
                      {'text': None, 'sha256': 'bad', 'mode': 0o600},
                      {'text': 3, 'sha256': 'bad', 'mode': 0o600}, dict(image('{}'), sha256='bad')):
            with self.subTest(image=entry):
                changed = dict(original, before_config=entry)
                self.state.write_text(json.dumps(signed(dict(journal, pending_transaction=changed))))
                self.rejected_without_writes('recover')
        for evidence in (3, '{broken', '[]', '{"pending_transaction":{}}'):
            changed = dict(original, after_state=evidence)
            self.state.write_text(json.dumps(signed(dict(journal, pending_transaction=changed))))
            self.rejected_without_writes('recover')
        for changed in (dict(original, after_config=image(None)), dict(original, after_state=None),
                        dict(original, operation='restore', before_state=None)):
            self.state.write_text(json.dumps(signed(dict(journal, pending_transaction=changed))))
            self.rejected_without_writes('recover')

    def test_lock_owner_live_unknown_symlink_and_flock_contention(self):
        """Lock owner live unknown symlink and flock contention.

        Scenario: workflow-configuration/recover-transaction/e2e/negative
        """
        journal = self.journal()
        self.write_pending(journal)
        self.lock.mkdir()
        owner = self.lock / 'owner.json'
        self.assertIn('cannot be verified', self.rejected_without_writes('recover').stderr)
        for value in ([], {}, {'pid': True}, {'pid': 0}, {'pid': os.getpid(), 'extra': 1}):
            owner.write_text(json.dumps(value))
            self.assertIn('cannot be verified', self.rejected_without_writes('recover').stderr)
        owner.write_text('{broken')
        self.rejected_without_writes('recover')
        owner.write_text(json.dumps({'pid': os.getpid()}))
        self.assertIn('still running', self.rejected_without_writes('recover').stderr)
        # Signal zero performs a real, non-mutating permission/existence check.
        # PID 1 is either inaccessible to this user or alive; both must refuse.
        owner.write_text(json.dumps({'pid': 1}))
        result = self.rejected_without_writes('recover')
        self.assertTrue('cannot be proved' in result.stderr or 'still running' in result.stderr)
        owner.write_text(json.dumps({'pid': os.getpid()}))
        with owner.open() as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn('cannot be verified', self.rejected_without_writes('recover').stderr)
        owner.unlink()
        target = self.root / 'owner-target'
        target.write_text(json.dumps({'pid': os.getpid()}))
        owner.symlink_to(target)
        self.rejected_without_writes('recover')
        owner.unlink()
        self.lock.rmdir()
        target_directory = self.root / 'lock-target'
        target_directory.mkdir()
        self.lock.symlink_to(target_directory)
        self.rejected_without_writes('recover')

    def test_verified_exited_owner_lock_is_reclaimed_only_by_recovery(self):
        """Verified exited owner lock is reclaimed only by recovery.

        Scenario: workflow-configuration/recover-transaction/e2e/positive
        """
        journal = self.journal()
        self.write_pending(journal)
        child = subprocess.Popen([sys.executable, '-B', '-c', 'pass'], env=self.env)
        self.assertEqual(child.wait(timeout=20), 0)
        self.lock.mkdir()
        owner = self.lock / 'owner.json'
        owner.write_text(json.dumps({'pid': child.pid}))
        before = owner.read_bytes()
        self.rejected_without_writes()
        self.assertEqual(owner.read_bytes(), before)
        self.invoke('recover')
        self.assertFalse(self.lock.exists())
        self.invoke('check')

    def test_clean_stale_lock_preflights_and_active_apply_lock(self):
        """Clean stale lock preflights and active apply lock.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        self.install('{}')
        self.lock.mkdir()
        owner = self.lock / 'owner.json'
        owner.write_text(json.dumps({'pid': os.getpid()}))
        self.rejected_without_writes()
        self.rejected_without_writes('apply')
        self.rejected_without_writes('recover')
        owner.unlink()
        self.lock.rmdir()
        self.invoke('recover')

    def test_alias_symlink_and_unfinished_atomic_paths(self):
        """Alias symlink and unfinished atomic paths.

        Scenario: workflow-configuration/preflight-apply/e2e/negative
        """
        self.config.write_text('{}')
        self.invoke('check', config=self.config, state=self.config, success=False)
        target = self.root / 'target'
        target.write_text('{}')
        self.config.unlink()
        self.config.symlink_to(target)
        self.rejected_without_writes()
        self.config.unlink()
        self.config.write_text('{}')
        for path in (self.config, self.state):
            temporary = path.with_name('.' + path.name + '.harness-tmp')
            temporary.write_text('pre-existing evidence')
            self.rejected_without_writes('apply')
            self.rejected_without_writes('recover')
            self.assertEqual(temporary.read_text(), 'pre-existing evidence')
            temporary.unlink()

    def test_missing_config_state_and_directory(self):
        """Missing config state and directory.

        Scenario: workflow-configuration/restore/e2e/negative
        """
        self.rejected_without_writes('release-absent-builtins')
        _, state = self.install('{}')
        self.config.unlink()
        for action in ('check', 'apply', 'restore', 'check-restore', 'recover', 'release-absent-builtins'):
            self.rejected_without_writes(action)
        self.state.unlink()
        self.config.write_text('{}')
        self.rejected_without_writes('release-absent-builtins')
        missing = self.root / 'missing'
        self.invoke('check', config=missing / 'config', state=missing / 'state')
        self.invoke('recover', config=missing / 'config', state=missing / 'state')
        self.assertFalse(missing.exists())
        self.invoke('apply', config=missing / 'config', state=missing / 'state', success=False)
        self.state.mkdir()
        self.rejected_without_writes()

    def test_unwritable_state_parent_rolls_back_cleanly(self):
        """Unwritable state parent rolls back cleanly.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        self.config.write_text('{}')
        private = self.root / 'readonly-state'
        private.mkdir()
        self.addCleanup(private.chmod, 0o700)
        private.chmod(0o500)
        before = self.config.read_bytes()
        self.invoke('apply', state=private / 'state.json', success=False)
        self.assertEqual(self.config.read_bytes(), before)
        self.assertFalse((private / 'state.json').exists())
        self.assertFalse(self.lock.exists())

    def test_release_denied_state_write_retains_config_and_private_evidence(self):
        """Release denied state write retains config and private evidence.

        Scenario: workflow-configuration/release-absent-builtins/e2e/negative
        """
        before_config, before_state = self.release_fixture(legacy=True)
        private = self.root / 'readonly-evidence'
        private.mkdir()
        state = private / 'state.json'
        self.state.rename(state)
        self.addCleanup(private.chmod, 0o700)
        private.chmod(0o500)
        self.invoke('release-absent-builtins', state=state, success=False)
        self.assertEqual(self.config.read_bytes(), before_config)
        self.assertEqual(state.read_text(), before_state)
        self.assertFalse(self.lock.exists())


if __name__ == '__main__':
    unittest.main()
