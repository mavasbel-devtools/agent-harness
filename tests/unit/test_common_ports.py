# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The shared outbound ports declare the architecture tree's signatures."""

import inspect
import unittest

from tests.fakes.console import RecordingConsole
from tests.fakes.filesystem import FakeFileSystem
from tools.common import ports


def default(name: str) -> object:
    """Return a parameter's declared default value in FileSystem.mkdir."""
    parameter = inspect.signature(ports.FileSystem.mkdir).parameters[name]
    # Parameter.default is typed Any by typeshed; the value is only compared.
    return parameter.default  # type: ignore[misc]


def kinds(method: object) -> list[tuple[str, str]]:
    """Return each parameter's name and kind name."""
    # inspect.signature is typed for callables; every argument here is a method.
    parameters = inspect.signature(method).parameters  # type: ignore[arg-type]
    return [(name, value.kind.name) for name, value in parameters.items()]


class PortDeclarationTests(unittest.TestCase):
    """The value types and Protocol signatures are exactly as designed."""

    def test_value_types_keep_field_order(self) -> None:
        """FileStat and ProcessResult unpack in the designed order."""
        self.assertEqual(
            ports.FileStat._fields, ("mode", "device", "inode", "size", "mtime")
        )
        self.assertEqual(ports.ProcessResult._fields, ("returncode", "stdout"))
        self.assertEqual(ports.ProcessResult(3, b"out"), (3, b"out"))
        self.assertTrue(issubclass(ports.ProcessTimeout, Exception))

    def test_mkdir_defaults_match_pathlib(self) -> None:
        """The port's mkdir defaults are Path.mkdir's: 0o777, no parents."""
        self.assertEqual(default("mode"), 0o777)
        self.assertEqual(default("parents"), second=False)
        self.assertEqual(default("exist_ok"), second=False)

    def test_options_are_keyword_only(self) -> None:
        """Options after `*` must be passed by name, as the adapters expect."""
        expected = {
            ports.FileSystem.read_text: "encoding newline",
            ports.FileSystem.create_exclusive: "sync",
            ports.FileSystem.mkdir: "parents exist_ok",
            ports.FileSystem.walk: "strict",
            ports.FileSystem.copytree: "symlinks dirs_exist_ok",
            ports.ProcessRunner.run: "cwd env stdin capture discard timeout",
        }
        for method, names in expected.items():
            with self.subTest(method=method.__qualname__):
                found = kinds(method)
                keyword_only = [name for name, kind in found if kind == "KEYWORD_ONLY"]
                positional = [
                    name for name, kind in found if kind == "POSITIONAL_OR_KEYWORD"
                ]
                self.assertEqual(" ".join(keyword_only), names)
                self.assertEqual(positional[0], "self")

    def test_protocols_name_every_designed_method(self) -> None:
        """Each Protocol declares the methods of the architecture tree."""
        expected = {
            ports.FileSystem: {
                "lstat stat exists is_file is_dir is_symlink resolve read_bytes",
                "read_text write_text create_exclusive replace link symlink",
                "readlink unlink mkdir rmdir chmod fsync_directory walk rglob",
                "copyfile copytree rmtree make_temp_dir temporary_directory",
            },
            ports.ProcessRunner: {"run"},
            ports.Host: {
                "environ which python_version python_executable cache_tag",
                "bytecode_magic home cwd temp_dir",
            },
            ports.Console: {"out err"},
        }
        for port, groups in expected.items():
            with self.subTest(port=port.__name__):
                names = {name for group in groups for name in group.split()}
                declared = {name for name in dir(port) if not name.startswith("_")}
                self.assertEqual(declared, names)

    def test_fakes_satisfy_the_ports(self) -> None:
        """The test fakes are structural implementations of their ports."""
        filesystem: ports.FileSystem = FakeFileSystem()
        console: ports.Console = RecordingConsole()
        self.assertIsNotNone(filesystem)
        self.assertIsNotNone(console)


if __name__ == "__main__":
    unittest.main()
