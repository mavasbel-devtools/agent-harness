"""Pure configuration rules and adapters tested against mocked, in-memory I/O."""

from contextlib import ExitStack
import io
import json
import runpy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_config_ownership import config, HELPER


def seal(state):
    return json.loads(config.render_state(state))


def legacy(original='{}'):
    return {'version': 1, 'original': original, 'original_exists': True,
            'original_sha256': config.digest(original),
            'installed_sha256': config.digest(config.managed_document(original))}


def owned(original='{}'):
    installed = config.managed_document(original)
    return installed, seal(config.ownership(original, list(config.OWNED_PATHS), installed))


def transaction(operation='apply'):
    installed, state = owned()
    raw = config.render_state(state)
    value = {'phase': 'pending', 'operation': operation,
             'before_config': config.config_image('{}', 0o600),
             'after_config': config.config_image(installed, 0o600),
             'before_state': None, 'after_state': raw}
    if operation == 'restore':
        value.update(before_config=config.config_image(installed, 0o600),
                     after_config=config.config_image('{}', 0o600),
                     before_state=raw, after_state=None)
    return seal({'version': 2, 'pending_transaction': value})


class MemoryHandle(io.StringIO):
    def __init__(self, fs, descriptor):
        self.fs, self.descriptor = fs, descriptor
        self.entry = fs.descriptors[descriptor]
        super().__init__(self.entry['text'])

    def fileno(self):
        return self.descriptor

    def close(self):
        if not self.closed:
            self.entry['text'] = self.getvalue()
        super().close()


class MemoryIO:
    """Replace every filesystem/process seam used by the production module."""

    root = Path('/virtual/opencode')
    path = root / 'opencode.jsonc'
    state = root / 'state.json'

    def __init__(self):
        self.entries, self.descriptors = {}, {}
        self.next_inode, self.next_descriptor = 1, 10
        self.put(self.root, directory=True)

    def put(self, path, text='', mode=0o600, directory=False, symlink=False):
        self.entries[path] = dict(text=text, mode=mode, directory=directory,
                                  symlink=symlink, ino=self.next_inode)
        self.next_inode += 1

    def text(self, path):
        if path not in self.entries:
            raise FileNotFoundError(str(path))
        return self.entries[path]['text']

    def stat(self, path):
        if path not in self.entries:
            raise FileNotFoundError(str(path))
        entry = self.entries[path]
        return SimpleNamespace(st_mode=entry['mode'], st_ino=entry['ino'])

    def mkdir(self, path, **kwargs):
        if path in self.entries:
            raise FileExistsError(str(path))
        if path.parent not in self.entries:
            raise FileNotFoundError(str(path.parent))
        self.put(path, directory=True, mode=kwargs.get('mode', 0o777))

    def unlink(self, path, **kwargs):
        if path not in self.entries:
            raise FileNotFoundError(str(path))
        del self.entries[path]

    def rmdir(self, path):
        if any(other.parent == path for other in self.entries):
            raise OSError('directory not empty')
        self.unlink(path)

    def os_open(self, path, flags, mode=0o777):
        path = Path(path)
        if flags & config.os.O_CREAT:
            if flags & config.os.O_EXCL and path in self.entries:
                raise FileExistsError(str(path))
            if path not in self.entries:
                if path.parent not in self.entries:
                    raise FileNotFoundError(str(path.parent))
                self.put(path, mode=mode)
        if path not in self.entries:
            raise FileNotFoundError(str(path))
        descriptor = self.next_descriptor
        self.next_descriptor += 1
        self.descriptors[descriptor] = self.entries[path]
        return descriptor

    def path_open(self, path, *args, **kwargs):
        return MemoryHandle(self, self.os_open(path, config.os.O_RDONLY))

    def replace(self, source, target):
        self.entries[target] = self.entries.pop(source)

    def __enter__(self):
        self.stack = ExitStack()
        methods = {'exists': lambda path: path in self.entries,
                   'is_symlink': lambda path: self.entries.get(path, {}).get('symlink', False),
                   'resolve': lambda path: path, 'stat': lambda path: self.stat(path),
                   'mkdir': lambda path, **kwargs: self.mkdir(path, **kwargs),
                   'rmdir': lambda path: self.rmdir(path), 'unlink': lambda path, **kwargs: self.unlink(path, **kwargs),
                   'open': lambda path, *args, **kwargs: self.path_open(path, *args, **kwargs),
                   'read_text': lambda path, **kwargs: self.text(path)}
        for name, method in methods.items():
            self.stack.enter_context(patch.object(Path, name, method))
        operations = {'open': self.os_open,
                      'fdopen': lambda descriptor, *args, **kwargs: MemoryHandle(self, descriptor),
                      'fsync': lambda descriptor: None, 'close': lambda descriptor: None,
                      'replace': self.replace, 'getpid': lambda: 123,
                      'kill': lambda pid, signal: None,
                      'fstat': lambda descriptor: SimpleNamespace(st_ino=self.descriptors[descriptor]['ino'])}
        for name, operation in operations.items():
            self.stack.enter_context(patch.object(config.os, name, operation))
        self.stack.enter_context(patch.object(config.fcntl, 'flock', return_value=None))
        return self

    def __exit__(self, *args):
        return self.stack.__exit__(*args)


class ParserRuleTests(unittest.TestCase):
    def test_arrays_escapes_and_eof_comments(self):
        for text, expected in (('[]', []), ('[1,2]', [1, 2]), ('[1,2,]', [1, 2]),
                               ('"a\\\"b\\\\c"', 'a"b\\c'), ('{}// eof', {}),
                               ('{/* block */"a": [true,false,null,],}', {'a': [True, False, None]})):
            with self.subTest(text=text):
                self.assertEqual(config.semantic(text), expected)

    def test_parser_errors(self):
        for text in ('{} {}', '{x:1}', '{"a" 1}', 'invalid', '', '"unfinished',
                     '/* unfinished', '/', '{"x":}', '[1 2]', '{"x":0,"x":1}'):
            with self.subTest(text=text), self.assertRaises(config.ConfigError):
                config.JsoncParser(text).parse()

    def test_field_paths_and_removal_boundaries(self):
        for text, path in (('{}', ()), ('[]', ('a',)), ('{"a":3}', ('a', 'x'))):
            with self.subTest(path=path), self.assertRaises(config.ConfigError):
                config.locate(text, path)
        for text, path in (('{}', ('a',)), ('{}', ('a', 'b'))):
            self.assertEqual(config.set_field(text, path, None), text)
        self.assertEqual(config.semantic(config.set_field('{"a":1,"b":2}', ('b',), None)), {'a': 1})
        self.assertEqual(config.semantic(config.set_field('{"a":1}', ('a',), None)), {})
        self.assertEqual(config.semantic(config.set_field('{"a":1,}', ('b',), '2')), {'a': 1, 'b': 2})
        self.assertEqual(config.semantic(config.managed_document('{"default_agent":"x","agents":{"plan":{"disabled":false},"build":{}}}'))['default_agent'], 'workflow-planner')


class StateRuleTests(unittest.TestCase):
    def invalid(self, state, current, released=False):
        with self.assertRaises(config.ConfigError):
            config.validate_state(seal(state) if isinstance(state, dict) and state.get('version') == 2 else state,
                                  current, allow_release=released)

    def test_legacy_shapes_and_all_integrity_fields(self):
        for value in (None, [], {}, dict(legacy(), extra=1), dict(legacy(), version=True),
                      dict(legacy(), version=3), dict(legacy(), original=3),
                      dict(legacy(), original_sha256='bad'), dict(legacy(), original_exists=1),
                      dict(legacy(), installed_sha256='bad')):
            with self.subTest(value=value), self.assertRaises(config.ConfigError):
                config.validate_legacy_evidence(value)
        config.validate_legacy_evidence(legacy())

    def test_state_envelope_shapes(self):
        current, valid = owned()
        for value in (None, [], {}, {'version': True}, {'version': 3}):
            self.invalid(value, current)
        self.invalid(dict(valid, unknown=True), current)
        with self.assertRaises(config.ConfigError):
            config.validate_state(dict(valid, state_sha256='bad'), current)
        self.assertEqual(config.validate_state(valid, current), valid)
        with self.assertRaises(config.PendingTransaction):
            config.validate_state(transaction(), current)
        for change in ({'fields': None}, {'created_parents': None}, {'fields': []},
                       {'legacy_evidence': None}, {'restoration_source': []},
                       {'restoration_source': {'original': '{}', 'original_exists': True, 'installed_sha256': 1}},
                       {'restoration_source': {'original': 1, 'original_exists': True, 'installed_sha256': 'x'}},
                       {'restoration_source': {'original': '{}', 'original_exists': 1, 'installed_sha256': 'x'}}):
            self.invalid(dict(valid, **change), current)
        for field in (None, {}, {'path': 'default_agent', 'original': None, 'installed': '"workflow-planner"'},
                      {'path': [1], 'original': None, 'installed': 'true'},
                      {'path': ['unowned'], 'original': None, 'installed': 'true'},
                      dict(valid['fields'][0], original=3), dict(valid['fields'][0], installed=3)):
            self.invalid(dict(valid, fields=[field] + valid['fields'][1:]), current)
        self.invalid(dict(valid, fields=valid['fields'] + [valid['fields'][0]]), current)
        for parent in (None, [1], ['unowned']):
            self.invalid(dict(valid, created_parents=[parent]), current)
        self.invalid(valid, '{}')
        self.invalid(valid, config.set_field(current, ('default_agent',), '"other"'))
        current, restored = owned('{"default_agent":"original","agents":{"plan":{"disabled":false}}}')
        config.validate_state(restored, current)

    def test_release_history_shapes_and_reconstruction(self):
        current, valid = owned()
        absent = current
        for path in config.RELEASABLE_PATHS:
            absent = config.set_field(absent, path, None)
        released = dict(valid, released_paths=[list(path) for path in config.RELEASABLE_PATHS],
                        pre_release_state=config.render_state(valid))
        config.validate_state(seal(released), absent)
        config.validate_state(seal(released), current)
        config.validate_state(valid, absent, allow_release=True)
        self.invalid(valid, current, released=True)
        for change in ({'released_paths': None}, {'released_paths': [['default_agent']]},
                       {'released_paths': []}, {'pre_release_state': None},
                       {'pre_release_state': '{broken'}, {'pre_release_state': '[]'},
                       {'pre_release_state': '{}'},
                       {'pre_release_state': json.dumps(dict(valid, released_paths=[]))},
                       {'pre_release_state': json.dumps(dict(valid, pre_release_state='x'))},
                       {'pre_release_state': json.dumps(dict(valid, fields=None))},
                       {'pre_release_state': json.dumps(dict(valid, fields=[None]))},
                       {'pre_release_state': json.dumps(dict(valid, fields=[{'path': []}]))},
                       {'pre_release_state': json.dumps(dict(valid, fields=[{'path': [1], 'installed': 'true'}]))},
                       {'pre_release_state': json.dumps(dict(valid, fields=[{'path': ['default_agent'], 'installed': None}]))}):
            self.invalid(dict(released, **change), absent)
        self.invalid(dict(valid, pre_release_state='x'), current)
        self.invalid(dict(valid, released_paths=[]), current)
        config.validate_state(seal(dict(released, pre_release_state=json.dumps(legacy()))), absent)

    def test_transactions_accept_valid_images_and_reject_malformed_images(self):
        valid = transaction()
        config.validate_transaction(valid)
        config.validate_transaction(transaction('restore'))
        for state in ({}, dict(valid, extra=1), dict(valid, version=True), dict(valid, version=3),
                      dict(valid, state_sha256='bad')):
            with self.assertRaises(config.ConfigError):
                config.validate_transaction(state)
        changes = (None, {}, dict(valid['pending_transaction'], phase='done'),
                   dict(valid['pending_transaction'], operation='unknown'))
        for value in changes:
            with self.assertRaises(config.ConfigError):
                config.validate_transaction(seal(dict(valid, pending_transaction=value)))
        for image in (None, {}, config.config_image('{}', True), config.config_image('{}', -1),
                      config.config_image('{}', 0o10000),
                      {'text': None, 'sha256': 'bad', 'mode': 0o600},
                      {'text': 3, 'sha256': 'bad', 'mode': 0o600},
                      dict(config.config_image('{}', 0o600), sha256='bad')):
            changed = dict(valid['pending_transaction'], before_config=image)
            with self.assertRaises(config.ConfigError):
                config.validate_transaction(seal(dict(valid, pending_transaction=changed)))
        for evidence in (3, '{broken', '[]', '{"pending_transaction":{}}'):
            changed = dict(valid['pending_transaction'], after_state=evidence)
            with self.assertRaises(config.ConfigError):
                config.validate_transaction(seal(dict(valid, pending_transaction=changed)))
        for changed in (dict(valid['pending_transaction'], after_config=config.config_image(None, 0o600)),
                        dict(valid['pending_transaction'], after_state=None),
                        dict(transaction('restore')['pending_transaction'], before_state=None),
                        dict(transaction('restore')['pending_transaction'], after_state=valid['pending_transaction']['after_state'])):
            with self.assertRaises(config.ConfigError):
                config.validate_transaction(seal(dict(valid, pending_transaction=changed)))
        absent = dict(valid['pending_transaction'], before_config=config.config_image(None, 0o600))
        config.validate_transaction(seal(dict(valid, pending_transaction=absent)))

    def test_restore_source_and_parent_cleanup(self):
        current, state = owned()
        state['restoration_source'] = {'original': '{}', 'original_exists': False, 'installed_sha256': config.digest(current)}
        self.assertIsNone(config.restored_document(current, state))
        state['restoration_source']['original_exists'] = True
        self.assertEqual(config.restored_document(current, state), '{}')
        self.assertEqual(config.semantic(config.restored_document(current + '\n// edit', state)), {})
        commented = config.set_field(current, ('agents', 'plan'), '{/* retain */"disabled":true}')
        self.assertIn('/* retain */', config.restored_document(commented, state))
        commented = config.set_field(current, ('agents', 'build'), '{// retain\n"disabled":true}')
        self.assertIn('// retain', config.restored_document(commented, state))
        nonempty = config.set_field(current, ('agents', 'plan', 'color'), '"red"')
        self.assertEqual(config.semantic(config.restored_document(nonempty, state)), {'agents': {'plan': {'color': 'red'}}})


class AdapterTests(unittest.TestCase):
    def test_read_write_atomic_and_directory_durability(self):
        with MemoryIO() as fs:
            fs.put(fs.path, '// bytes\r\n{}')
            self.assertEqual(config.read_document(fs.path), '// bytes\r\n{}')
            fs.put(fs.state, '{"version":1}')
            self.assertEqual(config.read_state(fs.state), {'version': 1})
            config.atomic_write(fs.path, '{"new":true}', 0o640)
            self.assertEqual(fs.text(fs.path), '{"new":true}')
            self.assertEqual(fs.stat(fs.path).st_mode, 0o640)
            config.unlink_durable(fs.path)
            self.assertNotIn(fs.path, fs.entries)
            for raw in (None, '{broken', 'null'):
                if raw is not None:
                    fs.put(fs.path, raw)
                with self.assertRaises(config.ConfigError):
                    config.read_state(fs.path)

    def test_atomic_errors_preserve_existing_and_remove_only_owned_temp(self):
        with MemoryIO() as fs:
            fs.put(fs.path, 'old')
            temp = fs.path.with_name('.opencode.jsonc.harness-tmp')
            fs.put(temp, 'unowned')
            with self.assertRaises(config.ConfigError):
                config.atomic_write(fs.path, 'new', 0o600)
            self.assertEqual(fs.text(temp), 'unowned')
            fs.unlink(temp)
            with patch.object(config.os, 'replace', side_effect=OSError('injected')):
                with self.assertRaises(OSError):
                    config.atomic_write(fs.path, 'new', 0o600)
            self.assertNotIn(temp, fs.entries)
            self.assertEqual(fs.text(fs.path), 'old')
            with patch.object(config.os, 'fsync', side_effect=[None, OSError('after replace')]):
                with self.assertRaises(OSError):
                    config.atomic_write(fs.path, 'new', 0o600)
            self.assertEqual(fs.text(fs.path), 'new')

    def test_lock_creation_cleanup_and_failures(self):
        with MemoryIO() as fs:
            lock = config.with_lock(fs.root)
            self.assertEqual(json.loads(fs.text(lock / 'owner.json')), {'pid': 123})
            with self.assertRaises(config.ConfigError):
                config.with_lock(fs.root)
            config.release_lock(lock)
            for failure in ('open', 'flush'):
                with patch.object(config.os, 'open' if failure == 'open' else 'fsync', side_effect=OSError('injected')):
                    with self.assertRaises(OSError):
                        config.with_lock(fs.root)
                self.assertNotIn(lock, fs.entries)

    def test_image_writes_equal_changed_and_absent(self):
        with MemoryIO() as fs:
            for writer, make in ((config.write_config_image, lambda text: config.config_image(text, 0o600)),
                                 (config.write_state_image, lambda text: text)):
                writer(fs.path, make(None))
                writer(fs.path, make('first'))
                writer(fs.path, make('first'))
                writer(fs.path, make('second'))
                self.assertEqual(fs.text(fs.path), 'second')
                writer(fs.path, make(None))
                self.assertNotIn(fs.path, fs.entries)

    def test_path_validation(self):
        with MemoryIO() as fs:
            with self.assertRaises(config.ConfigError):
                config.validate_paths(fs.path, fs.path)
            fs.put(fs.path, '{}', symlink=True)
            with self.assertRaises(config.ConfigError):
                config.validate_paths(fs.path, fs.state)
            fs.unlink(fs.path)
            temp = fs.state.with_name('.state.json.harness-tmp')
            fs.put(temp, 'old evidence')
            with self.assertRaises(config.RecoveryError):
                config.validate_paths(fs.path, fs.state)
            fs.unlink(temp)
            fs.put(fs.state, '[]')
            config.validate_paths(fs.path, fs.state)
            fs.put(fs.state, config.render_state(transaction()))
            with self.assertRaises(config.PendingTransaction):
                config.validate_paths(fs.path, fs.state)
            fs.unlink(fs.state)
            lock = config.with_lock(fs.root)
            with self.assertRaises(config.RecoveryError):
                config.validate_paths(fs.path, fs.state, preflight=True)
            config.release_lock(lock)

    def test_full_lifecycle_with_unrelated_drift_and_absent_original(self):
        with MemoryIO() as fs:
            self.assertEqual(config.check(fs.path, fs.state), 'preflight passed')
            self.assertEqual(config.check_restore(fs.path, fs.state), 'nothing to restore')
            self.assertEqual(config.restore(fs.path, fs.state), 'nothing to restore')
            self.assertEqual(config.apply(fs.path, fs.state), 'applied')
            self.assertEqual(config.apply(fs.path, fs.state), 'already applied')
            self.assertEqual(config.check_restore(fs.path, fs.state), 'restore preflight passed')
            self.assertEqual(config.restore(fs.path, fs.state), 'restored')
            self.assertNotIn(fs.path, fs.entries)
            fs.put(fs.path, '// original\n{"default_agent":"user"}')
            config.apply(fs.path, fs.state)
            fs.put(fs.path, fs.text(fs.path) + '\n// unrelated')
            config.apply(fs.path, fs.state, ['drawio'])
            config.apply(fs.path, fs.state)
            config.check(fs.path, fs.state, ['drawio'])
            config.restore(fs.path, fs.state)
            self.assertEqual(config.semantic(fs.text(fs.path)), {'default_agent': 'user'})
            self.assertIn('// unrelated', fs.text(fs.path))

    def test_missing_config_rejected_without_state_changes(self):
        with MemoryIO() as fs:
            fs.put(fs.state, json.dumps(legacy()))
            for action in (config.check, config.check_restore, config.apply, config.restore, config.recover):
                with self.subTest(action=action.__name__), self.assertRaises(config.ConfigError):
                    action(fs.path, fs.state)
            self.assertEqual(json.loads(fs.text(fs.state)), legacy())
            fs.unlink(fs.state)
            with self.assertRaises(config.ConfigError):
                config.release_absent_builtins(fs.path, fs.state)
            fs.put(fs.path, '{}')
            with self.assertRaises(config.ConfigError):
                config.release_absent_builtins(fs.path, fs.state)

    def test_restore_state_removed_before_lock_acquisition(self):
        with MemoryIO() as fs:
            current, state = owned()
            fs.put(fs.path, current)
            fs.put(fs.state, config.render_state(state))
            real_open = fs.os_open
            owner = fs.root / '.agent-harness-workflow-lock' / 'owner.json'

            def open_after_concurrent_removal(path, flags, mode=0o777):
                descriptor = real_open(path, flags, mode)
                if Path(path) == owner:
                    fs.unlink(fs.state)
                return descriptor

            with patch.object(config.os, 'open', side_effect=open_after_concurrent_removal):
                self.assertEqual(config.restore(fs.path, fs.state), 'nothing to restore')
            self.assertEqual(fs.text(fs.path), current)
            self.assertNotIn(fs.state, fs.entries)
            self.assertNotIn(owner.parent, fs.entries)

    def test_release_and_repeat_retains_later_customizations(self):
        with MemoryIO() as fs:
            old = legacy()
            current = config.managed_document(old['original'])
            for path in config.RELEASABLE_PATHS:
                current = config.set_field(current, path, None)
            fs.put(fs.path, current)
            fs.put(fs.state, json.dumps(old))
            self.assertIn('configuration unchanged', config.release_absent_builtins(fs.path, fs.state))
            self.assertEqual(fs.text(fs.path), current)
            self.assertIn('already released', config.release_absent_builtins(fs.path, fs.state))
            config.apply(fs.path, fs.state, ['drawio'])
            fs.put(fs.path, config.set_field(fs.text(fs.path), ('agents', 'plan'), '"custom"'))
            config.apply(fs.path, fs.state)
            config.restore(fs.path, fs.state)
            self.assertEqual(config.semantic(fs.text(fs.path))['agents']['plan'], 'custom')

    def test_release_write_failure_rolls_back_before_or_after_replace(self):
        for after in (False, True):
            with self.subTest(after=after), MemoryIO() as fs:
                old = legacy()
                current = config.managed_document('{}')
                for path in config.RELEASABLE_PATHS:
                    current = config.set_field(current, path, None)
                fs.put(fs.path, current)
                fs.put(fs.state, json.dumps(old))
                original = fs.text(fs.state)
                real = config.atomic_write
                failed = False

                def write(path, text, mode):
                    nonlocal failed
                    if not failed:
                        failed = True
                        if after:
                            real(path, text, mode)
                        raise OSError('injected')
                    real(path, text, mode)

                with patch.object(config, 'atomic_write', side_effect=write):
                    with self.assertRaises(OSError):
                        config.release_absent_builtins(fs.path, fs.state)
                self.assertEqual(fs.text(fs.state), original)

    def test_commit_ordinary_error_rolls_back_and_abrupt_stop_keeps_journal(self):
        class Stop(BaseException):
            pass

        for exception in (OSError('ordinary'), Stop()):
            with self.subTest(exception=type(exception).__name__), MemoryIO() as fs:
                fs.put(fs.path, '{}')
                real = config.atomic_write
                failed = False

                def write(path, text, mode):
                    nonlocal failed
                    real(path, text, mode)
                    if path == fs.path and not failed:
                        failed = True
                        raise exception

                with patch.object(config, 'atomic_write', side_effect=write):
                    with self.assertRaises(type(exception)):
                        config.apply(fs.path, fs.state)
                if isinstance(exception, OSError):
                    self.assertEqual(fs.text(fs.path), '{}')
                    self.assertNotIn(fs.state, fs.entries)
                else:
                    self.assertIn('pending_transaction', json.loads(fs.text(fs.state)))
                    self.assertIn('recovered pending apply', config.recover(fs.path, fs.state))
                    config.check(fs.path, fs.state)

    def test_recover_before_after_and_clean_states(self):
        for operation in ('apply', 'restore'):
            for image in ('before_config', 'after_config'):
                with self.subTest(operation=operation, image=image), MemoryIO() as fs:
                    envelope = transaction(operation)
                    fs.put(fs.path, envelope['pending_transaction'][image]['text'])
                    fs.put(fs.state, config.render_state(envelope))
                    self.assertIn('recovered pending', config.recover(fs.path, fs.state))
                    self.assertEqual(fs.text(fs.path), envelope['pending_transaction']['after_config']['text'])
                    self.assertEqual(config.recover(fs.path, fs.state), 'no pending configuration transaction')
        with MemoryIO() as fs:
            fs.entries.clear()
            self.assertEqual(config.recover(fs.path, fs.state), 'no pending configuration transaction')

    def test_recovery_lock_proof_and_unknown_owners(self):
        lock = MemoryIO.root / '.agent-harness-workflow-lock'
        owner = lock / 'owner.json'
        for text in ('[]', '{}', '{broken', '{"pid":true}', '{"pid":0}', '{"pid":123,"extra":1}'):
            with self.subTest(text=text), MemoryIO() as fs:
                fs.put(lock, directory=True)
                fs.put(owner, text)
                with self.assertRaises(config.RecoveryError):
                    config.recovery_lock(fs.root)
                self.assertIn(lock, fs.entries)
        with MemoryIO() as fs:
            fs.put(lock, directory=True, symlink=True)
            with self.assertRaises(config.RecoveryError):
                config.recovery_lock(fs.root)
            fs.entries[lock]['symlink'] = False
            with self.assertRaises(config.RecoveryError):
                config.recovery_lock(fs.root)
            fs.put(owner, '{"pid":123}', symlink=True)
            with self.assertRaises(config.RecoveryError):
                config.recovery_lock(fs.root)
            fs.entries[owner]['symlink'] = False
            with self.assertRaisesRegex(config.RecoveryError, 'still running'):
                config.recovery_lock(fs.root)
            with patch.object(config.os, 'kill', side_effect=PermissionError()):
                with self.assertRaisesRegex(config.RecoveryError, 'cannot be proved'):
                    config.recovery_lock(fs.root)
            with patch.object(config.fcntl, 'flock', side_effect=BlockingIOError()):
                with self.assertRaises(config.RecoveryError):
                    config.recovery_lock(fs.root)
            with patch.object(config.os, 'kill', side_effect=ProcessLookupError()):
                acquired = config.recovery_lock(fs.root)
            self.assertEqual(json.loads(fs.text(acquired / 'owner.json')), {'pid': 123})
            config.release_lock(acquired)

    def test_recovery_rejects_lock_changes_and_config_or_state_drift(self):
        with MemoryIO() as fs:
            lock = config.with_lock(fs.root)
            real_stat = fs.stat
            lock_stats = 0

            def changed(path):
                nonlocal lock_stats
                result = real_stat(path)
                if path == lock:
                    lock_stats += 1
                    if lock_stats > 1:
                        return SimpleNamespace(st_ino=result.st_ino + 1)
                return result

            with patch.object(Path, 'stat', changed), patch.object(config.os, 'kill', side_effect=ProcessLookupError()):
                with self.assertRaisesRegex(config.RecoveryError, 'lock changed'):
                    config.recovery_lock(fs.root)
            config.release_lock(lock)
            envelope = transaction()
            fs.put(fs.state, config.render_state(envelope))
            fs.put(fs.path, '{}\n// drift')
            with self.assertRaisesRegex(config.RecoveryError, 'differs'):
                config.recover(fs.path, fs.state)
            fs.put(fs.path, '{}')
            real_lock = config.recovery_lock

            def mutate_state(directory):
                acquired = real_lock(directory)
                fs.put(fs.state, '{}')
                return acquired

            with patch.object(config, 'recovery_lock', side_effect=mutate_state):
                with self.assertRaisesRegex(config.RecoveryError, 'state changed'):
                    config.recover(fs.path, fs.state)


class EntryPointTests(unittest.TestCase):
    def test_cli_actions_and_known_safe_failures(self):
        for action in ('check', 'apply', 'restore', 'check-restore', 'release-absent-builtins', 'recover'):
            for failure in (None, config.RecoveryError('pending transaction; run recover'), OSError('private-secret')):
                with self.subTest(action=action, failure=failure):
                    argv = ['helper', action, '--config', '/virtual/config', '--state', '/virtual/state']
                    function = action.replace('-', '_')
                    output, errors = io.StringIO(), io.StringIO()
                    with patch.object(config.sys, 'argv', argv), patch.object(config.sys, 'stdout', output), patch.object(config.sys, 'stderr', errors), patch.object(config, function, return_value='ok', side_effect=failure):
                        self.assertEqual(config.main(), 0 if failure is None else 1)
                    self.assertNotIn('private-secret', output.getvalue() + errors.getvalue())
        for action in ('release-absent-builtins', 'recover'):
            with patch.object(config.sys, 'argv', ['helper', action, '--config', '/virtual/config', '--state', '/virtual/state', '--drawio-enabled']), patch.object(config.sys, 'stderr', io.StringIO()):
                self.assertEqual(config.main(), 1)
        with patch.object(config.sys, 'argv', ['helper', 'apply', '--config', '/virtual/config', '--state', '/virtual/state', '--drawio-command', '["drawio"]', '--drawio-enabled']), patch.object(config.sys, 'stdout', io.StringIO()), patch.object(config, 'apply', return_value='applied') as apply:
            self.assertEqual(config.main(), 0)
            apply.assert_called_once_with(Path('/virtual/config'), Path('/virtual/state'), ['drawio'], True)

    def test_script_entry_point_uses_the_real_preflight_with_only_mocked_io(self):
        with MemoryIO(), patch.object(config.sys, 'argv', ['helper', 'check', '--config', '/virtual/opencode/config', '--state', '/virtual/opencode/state']), patch.object(config.sys, 'stdout', io.StringIO()):
            with self.assertRaises(SystemExit) as exit_status:
                runpy.run_path(str(HELPER), run_name='__main__')
            self.assertEqual(exit_status.exception.code, 0)


if __name__ == '__main__':
    unittest.main()
