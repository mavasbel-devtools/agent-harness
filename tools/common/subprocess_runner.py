# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The ProcessRunner port over subprocess.run."""

import subprocess
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

from tools.common.ports import ProcessResult, ProcessTimeout

if TYPE_CHECKING:
    from pathlib import Path


class SubprocessRunner:
    """Child processes started by subprocess.run(check=False) without a shell."""

    def run(  # noqa: PLR0913 - the port mirrors subprocess.run's options
        self,
        argv: Sequence[str],
        *,
        cwd: "Path | None",
        env: "Mapping[str, str] | None",
        stdin: "bytes | None",
        capture: bool,
        discard: bool,
        timeout: "float | None",
    ) -> ProcessResult:
        """Run argv; capture keeps stdout, discard drops both streams."""
        if capture:
            stdout, stderr = subprocess.PIPE, subprocess.PIPE
        elif discard:
            stdout, stderr = subprocess.DEVNULL, subprocess.DEVNULL
        else:
            stdout, stderr = None, None
        try:
            result = subprocess.run(  # noqa: S603 - argv lists come from the tools
                list(argv),
                cwd=cwd,
                env=env,
                input=stdin,
                stdout=stdout,
                stderr=stderr,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise ProcessTimeout(str(error)) from error
        return ProcessResult(result.returncode, result.stdout or b"")
