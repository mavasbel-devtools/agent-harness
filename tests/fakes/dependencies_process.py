# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Scripted ProcessRunner and Host ports for the dependency tests.

The runner answers each call with the next scripted response: a result, an
exception to raise, or a callable that receives the recorded call. A call with
no scripted response fails the test.
"""

from __future__ import annotations

import io
import marshal
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, Union, cast

from tools.common.ports import ProcessResult

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence


class Call(NamedTuple):
    """The arguments of one ProcessRunner.run call."""

    argv: list[str]
    cwd: Path | None
    env: dict[str, str] | None
    stdin: bytes | None
    capture: bool
    discard: bool
    timeout: float | None


Response = Union[ProcessResult, BaseException, "Callable[[Call], ProcessResult]"]


def captured(argv: list[str], cwd: Path, env: dict[str, str], timeout: float) -> Call:
    """Return the Call of a captured child run without input."""
    return Call(argv, cwd, env, None, capture=True, discard=False, timeout=timeout)


def ok(stdout: bytes = b"") -> ProcessResult:
    """Return a successful result with the given output."""
    return ProcessResult(0, stdout)


def bytecode_parser(call: Call) -> ProcessResult:
    """Answer like the isolated bytecode parser.

    Exit 0 when the trailing code object equals the leading one and nothing
    follows it; exit 1 otherwise.
    """
    payload = call.stdin or b""
    size = int.from_bytes(payload[:4], "little")
    stream = io.BytesIO(payload[4 + size :])
    try:
        # S302: the payload is test-owned bytecode, never untrusted input.
        expected = cast("object", marshal.loads(payload[4 : 4 + size]))  # noqa: S302
        same_code = expected == cast("object", marshal.load(stream))  # noqa: S302
    except (EOFError, ValueError, TypeError):
        same_code = False
    return ProcessResult(int(not same_code or bool(stream.read(1))), b"")


class FakeProcessRunner:
    """Records each call and answers with the next scripted response."""

    def __init__(self, *responses: Response) -> None:
        """Script the responses in call order."""
        self.responses: list[Response] = list(responses)
        self.calls: list[Call] = []

    def script(self, *responses: Response) -> None:
        """Append responses for later calls."""
        self.responses.extend(responses)

    def run(  # noqa: PLR0913 - the port mirrors subprocess.run's options
        self,
        argv: Sequence[str],
        *,
        cwd: Path | None,
        env: Mapping[str, str] | None,
        stdin: bytes | None,
        capture: bool,
        discard: bool,
        timeout: float | None,
    ) -> ProcessResult:
        """Record the call and return or raise the next scripted response."""
        call = Call(
            list(argv),
            cwd,
            None if env is None else dict(env),
            stdin,
            capture,
            discard,
            timeout,
        )
        self.calls.append(call)
        if not self.responses:
            raise AssertionError("FakeProcessRunner: unscripted call " + str(call.argv))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        if isinstance(response, ProcessResult):
            return response
        return response(call)


class FakeHost:
    """Fixed interpreter and environment facts; which() reads a table."""

    def __init__(  # noqa: PLR0913 - one argument per scripted fact
        self,
        *,
        environ: Mapping[str, str] | None = None,
        executables: Mapping[str, str] | None = None,
        version: tuple[int, int, int] = (3, 9, 6),
        home: Path = Path("/home"),
        cwd: Path = Path("/cwd"),
        temp: Path = Path("/temporary"),
    ) -> None:
        """Script the facts; executables maps a name to its PATH result."""
        self.environment = dict(environ or {})
        self.executables = dict(executables or {})
        self.version = version
        self.home_path = home
        self.cwd_path = cwd
        self.temp_path = temp
        self.executable = "/python/bin/python3"
        self.tag = "cpython-39"
        self.magic = b"\x61\x0d\x0d\x0a"
        self.lookups: list[str] = []

    def environ(self) -> Mapping[str, str]:
        """Return the scripted environment."""
        return self.environment

    def which(self, name: str) -> str | None:
        """Return the scripted path of the executable, or None."""
        self.lookups.append(name)
        return self.executables.get(name)

    def python_version(self) -> tuple[int, int, int]:
        """Return the scripted interpreter version."""
        return self.version

    def python_executable(self) -> str:
        """Return the scripted interpreter path."""
        return self.executable

    def cache_tag(self) -> str:
        """Return the scripted bytecode cache tag."""
        return self.tag

    def bytecode_magic(self) -> bytes:
        """Return the scripted bytecode magic number."""
        return self.magic

    def home(self) -> Path:
        """Return the scripted home directory."""
        return self.home_path

    def cwd(self) -> Path:
        """Return the scripted working directory."""
        return self.cwd_path

    def temp_dir(self) -> Path:
        """Return the scripted temporary directory."""
        return self.temp_path
