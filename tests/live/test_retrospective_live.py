# ruff: noqa: CPY001, PT009, S603
# No copyright-header policy exists (pyproject.toml, CPY001 note); PT009 asks
# for pytest idioms while this project writes unittest cases; S603 starts only
# this repository's own script and /usr/bin/stat with fixed argv.
"""The snapshot tool against the real OpenCode database, read-only.

Each case runs `python3 -B snapshot.py ...` as a child process and writes its
snapshot under the plan's `{scratch}/live/` directory. The source database is
never written, copied or checkpointed; its `stat -f '%z %m'` size and mtime
must be equal before and after the run.
"""

from __future__ import annotations

import os
import re
import sqlite3
import subprocess
import sys
import unittest
import uuid
from pathlib import Path
from typing import cast

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "opencode/skills/workflow-retrospective/scripts/snapshot.py"
LIVE = Path(
    "/private/var/folders/_m/jyv5nmsn4y305mjjcm_4fq240000gn/T/opencode/"
    "ses_d96dccc4effe3mqMtuAOzCRoFM/2026-12-16-21-35-harness-retrospective/live"
)
SOURCE = Path.home() / ".local/share/opencode/opencode.db"
SUMMARY = re.compile(r"^snapshot .*: [0-9]+ sessions, [0-9]+ messages, [0-9]+ parts$")


class RetrospectiveLiveTests(unittest.TestCase):
    """The real source: a one-day window and the missing-path refusal."""

    def setUp(self) -> None:
        """Prepare the scratch directory and the child environment."""
        LIVE.mkdir(parents=True, exist_ok=True)
        self.environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

    def output_path(self, label: str) -> Path:
        """Return one unique snapshot path under the scratch directory."""
        return LIVE / f"retrospective-live-{label}-{os.getpid()}-{uuid.uuid4().hex}.db"

    def remove_output(self, path: Path) -> None:
        """Delete one snapshot created by this test, if it exists."""
        path.unlink(missing_ok=True)

    def run_cli(
        self, source: Path, output: Path, *extra: str
    ) -> subprocess.CompletedProcess[str]:
        """Run the real script in a child process against `source`."""
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(SCRIPT),
                "--source",
                str(source),
                "--out",
                str(output),
                *extra,
            ],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
            cwd=LIVE,
            env=self.environment,
        )

    def source_stat(self) -> str:
        """Return the source database's `stat -f '%z %m'` line."""
        status = subprocess.run(
            ["/usr/bin/stat", "-f", "%z %m", str(SOURCE)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(status.returncode, 0, status.stderr)
        return status.stdout.strip()

    def meta(self, path: Path) -> dict[str, str]:
        """Return one written snapshot's `meta` table, read-only."""
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            cursor = connection.execute("select key, value from meta")
            rows = cast("list[tuple[object, object]]", cursor.fetchall())
        finally:
            connection.close()
        return {str(key): str(value) for key, value in rows}

    def test_real_source_one_day_window(self) -> None:
        """One day of the real source snapshots read-only without changing it.

        Scenario: live/opencode-db/positive
        """
        output = self.output_path("one-day")
        self.addCleanup(self.remove_output, output)
        before = self.source_stat()
        result = self.run_cli(SOURCE, output, "--days", "1")
        after = self.source_stat()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, after)
        lines = result.stdout.strip().splitlines()
        self.assertEqual(len(lines), 1, result.stdout)
        self.assertRegex(lines[0], SUMMARY)
        self.assertEqual(result.stderr, "")
        self.assertGreater(int(self.meta(output)["rows_session"]), 0)
        self.remove_output(output)
        self.assertFalse(output.exists())

    def test_real_source_missing_path_is_refused(self) -> None:
        """An absent source path exits 2 with one reason line and no output.

        Scenario: live/opencode-db/negative
        """
        absent = self.output_path("absent")
        output = self.output_path("negative")
        self.addCleanup(self.remove_output, output)
        self.remove_output(absent)
        result = self.run_cli(absent, output)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("snapshot: "), result.stderr)
        lines = result.stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, result.stderr)
        self.assertIn(str(absent), lines[0])
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
