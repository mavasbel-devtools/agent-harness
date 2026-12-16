# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Pinned source metadata, quiet child runs, and host prerequisite probes."""

from __future__ import annotations

import hashlib
import unittest
from pathlib import Path

from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tests.fakes.dependencies_json import dumps
from tests.fakes.dependencies_process import (
    FakeHost,
    FakeProcessRunner,
    captured,
    ok,
)
from tools.common.ports import ProcessResult, ProcessTimeout
from tools.dependencies import prerequisites
from tools.dependencies.model import DependencyError, Document

SOURCE = Path("/repo/dependencies")
PINS = {"@drawio/mcp": "1.5.0", "ui-ux-pro-max-cli": "2.15.0"}
TOOLS = {name: "/bin/" + name for name in ("node", "npm", "drawio", "plannotator")}
FLAGS = "--gate --json --result-file"
MISSING = {"ok": False, "reason": "not on PATH; installation is required"}
FAILED = {"ok": False, "reason": "version/help capability check failed"}


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


Lock = dict[str, dict[str, dict[str, object]]]


def documents() -> tuple[Document, Lock]:
    """Return a package document and a lockfile agreeing with the pins."""
    package: Document = {"dependencies": dict(PINS)}
    lock: Lock = {
        "packages": {
            "": {"dependencies": dict(PINS)},
            "node_modules/@drawio/mcp": {"version": "1.5.0", "integrity": "sha512-a"},
            "node_modules/ui-ux-pro-max-cli": {
                "version": "2.15.0",
                "integrity": "sha512-b",
            },
        }
    }
    return package, lock


class MetadataTest(unittest.TestCase):
    """The package source must hold exactly the two locked pins."""

    def setUp(self) -> None:
        """Create an empty filesystem."""
        self.fs = DependencyFileSystem()

    def source(self, package: object, lock: object) -> None:
        """Write the package and lock documents."""
        self.fs.add_file(SOURCE / "package.json", dumps(package).encode())
        self.fs.add_file(SOURCE / "package-lock.json", dumps(lock).encode())

    def metadata(self) -> Document:
        """Read the metadata."""
        return prerequisites.source_metadata(self.fs, SOURCE)

    def test_metadata_records_exact_pins_hashes_and_upstream(self) -> None:
        """Pins, the two file digests and the upstream URLs are recorded."""
        self.source(*documents())
        digests = {
            name: hashlib.sha256(self.fs.data(SOURCE / name)).hexdigest()
            for name in ("package.json", "package-lock.json")
        }
        same(
            self,
            self.metadata(),
            {
                "pins": PINS,
                "sha256": digests,
                "upstream": {
                    "ui-ux-pro-max-cli": "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill",
                    "@drawio/mcp": "https://github.com/jgraph/drawio-mcp",
                },
            },
        )
        same(self, self.fs.encodings, [(None, None), (None, None)])

    def test_metadata_rejects_unknown_package_range_lock_drift_and_integrity_loss(
        self,
    ) -> None:
        """Extra, missing or ranged pins, lock drift and lost integrity fail."""
        pins = "^dependency source must contain the two exact version pins$"
        for change in (
            {"extra": "1.0.0"},
            {"@drawio/mcp": "^1.5.0"},
            {"@drawio/mcp": "1.5"},
            {"@drawio/mcp": "1.5.0-beta"},
        ):
            package, lock = documents()
            package["dependencies"] = dict(PINS, **change)
            self.source(package, lock)
            with (
                self.subTest(change=change),
                self.assertRaisesRegex(DependencyError, pins),
            ):
                self.metadata()
        package, lock = documents()
        package["dependencies"] = {"@drawio/mcp": "1.5.0"}
        self.source(package, lock)
        with self.assertRaisesRegex(DependencyError, pins):
            self.metadata()
        package, lock = documents()
        lock["packages"][""] = {"dependencies": {}}
        self.source(package, lock)
        with self.assertRaisesRegex(
            DependencyError, "^dependency source and lockfile disagree$"
        ):
            self.metadata()
        integrity = "^lockfile is missing a pinned package integrity$"
        for name in ("node_modules/@drawio/mcp", "node_modules/ui-ux-pro-max-cli"):
            for entry in (
                {"version": "1.0.0", "integrity": "x"},
                {"version": "x"},
                {"integrity": ""},
            ):
                package, lock = documents()
                lock["packages"][name].update(entry)
                self.source(package, lock)
                with (
                    self.subTest(name=name, entry=entry),
                    self.assertRaisesRegex(DependencyError, integrity),
                ):
                    self.metadata()

    def test_missing_keys_raise_key_error(self) -> None:
        """A document without the expected keys raises KeyError."""
        self.source({}, documents()[1])
        with self.assertRaises(KeyError):
            self.metadata()


class RunTest(unittest.TestCase):
    """Child processes run quietly; their output never reaches an error."""

    def setUp(self) -> None:
        """Create an empty runner."""
        self.runner = FakeProcessRunner()

    def run_child(self, **options: float) -> str:
        """Run node with the fixture."""
        return prerequisites.run(
            self.runner, ["node"], cwd=Path("/cwd"), env={"A": "1"}, **options
        )

    def test_subprocess_success_and_start_failure(self) -> None:
        """Output is decoded with universal newlines; a start failure is clear."""
        self.runner.script(ok(b"v26.13.1"), ok(b"a\r\nb\rc\n"))
        self.assertEqual(self.run_child(), "v26.13.1")
        same(
            self,
            self.runner.calls,
            [captured(["node"], Path("/cwd"), {"A": "1"}, 180)],
        )
        self.assertEqual(self.run_child(timeout=7), "a\nb\nc\n")
        self.assertEqual(self.runner.calls[1].timeout, 7)
        with self.assertRaises(TypeError):
            prerequisites.run(self.runner, ["node"], Path("/cwd"), {})  # type: ignore[misc]
        self.runner.script(OSError("private data"))
        with self.assertRaisesRegex(
            DependencyError, "^dependency executable could not be started$"
        ) as raised:
            self.run_child()
        self.assertNotIn("private", str(raised.exception))

    def test_subprocess_failures_do_not_disclose_output(self) -> None:
        """A failing child's output is never part of the error."""
        self.runner.script(ProcessResult(1, b"secret-token"), ProcessResult(-9, b""))
        for _ in range(2):
            with self.assertRaisesRegex(
                DependencyError,
                "^dependency command failed; no command output was disclosed$",
            ):
                self.run_child()

    def test_output_is_decoded_before_the_exit_status_is_checked(self) -> None:
        """Undecodable output fails decoding even when the child failed."""
        self.runner.script(ProcessResult(1, b"\xff"))
        with self.assertRaises(UnicodeDecodeError):
            self.run_child()

    def test_timeout_and_missing_executable_are_clear_errors(self) -> None:
        """A timeout and a missing executable have fixed messages.

        Scenario: dependency-provisioning/provision/unit/negative
        """
        self.runner.script(ProcessTimeout("npm"))
        with self.assertRaisesRegex(
            DependencyError,
            "^dependency command timed out; no command output was disclosed$",
        ):
            self.run_child()
        host = FakeHost(executables={"node": "/bin/node"})
        self.assertEqual(prerequisites.executable(host, "node"), "/bin/node")
        with self.assertRaisesRegex(
            DependencyError, "^npm is required; install it using your preferred method$"
        ):
            prerequisites.executable(host, "npm")


class PrerequisiteTest(unittest.TestCase):
    """Python 3.9 and Node.js 20 are required to provision."""

    def setUp(self) -> None:
        """Create a host with node and npm."""
        self.runner = FakeProcessRunner()
        self.host = FakeHost(environ={"PATH": "/bin"}, executables=TOOLS)

    def check(self) -> tuple[str, str]:
        """Check the prerequisites."""
        return prerequisites.provisioning_prerequisites(self.runner, self.host, SOURCE)

    def test_prerequisites_success_old_python_and_malformed_node(self) -> None:
        """Accept Python 3.9.0 and Node 20.0.0; reject older or malformed."""
        self.runner.script(ok(b" v20.0.0\n"))
        self.host.version = (3, 9, 0)
        same(self, self.check(), ("/bin/node", "/bin/npm"))
        same(
            self,
            self.runner.calls,
            [captured(["/bin/node", "--version"], SOURCE, {"PATH": "/bin"}, 15)],
        )
        self.host.version = (3, 8, 99)
        self.host.lookups.clear()
        with self.assertRaisesRegex(
            DependencyError, "^Python 3.9 or newer is required$"
        ):
            self.check()
        same(self, self.host.lookups, [])
        self.host.version = (3, 12, 1)
        self.runner.script(ok(b"v20.0.0"))
        same(self, self.check(), ("/bin/node", "/bin/npm"))
        self.host.version = (3, 9, 6)
        node = "^Node.js 20 or newer is required by the locked dependency graph$"
        for output in (b"unknown", b"v20.1", b"20.1.0", b"v20.1.0 extra"):
            self.runner.script(ok(output))
            with (
                self.subTest(output=output),
                self.assertRaisesRegex(DependencyError, node),
            ):
                self.check()

    def test_node_18_is_rejected_for_locked_node_20_dependency(self) -> None:
        """Node.js 18 and 19 are too old for the locked graph.

        Scenario: dependency-provisioning/provision/unit/negative
        """
        for output in (b"v18.20.0\n", b"v19.9.9\n"):
            self.runner.script(ok(output))
            with (
                self.subTest(output=output),
                self.assertRaisesRegex(DependencyError, "Node.js 20"),
            ):
                self.check()
        self.runner.script(ok(b"v100.0.0"))
        same(self, self.check(), ("/bin/node", "/bin/npm"))


class DoctorTest(unittest.TestCase):
    """The doctor probes versions and plannotator's flags only."""

    def setUp(self) -> None:
        """Create a host with every tool."""
        self.runner = FakeProcessRunner()
        self.host = FakeHost(environ={"PATH": "/bin"}, executables=TOOLS)

    def doctor(
        self, *responses: ProcessResult | BaseException
    ) -> dict[str, dict[str, object]]:
        """Run the doctor with scripted answers."""
        self.runner.script(*responses)
        report = prerequisites.doctor(self.runner, self.host)
        same(self, self.runner.responses, [])
        return report

    def test_doctor_only_probes_version_and_help_and_disables_updates(self) -> None:
        """Every probe is a version or help call with update checks disabled.

        Scenario: dependency-provisioning/doctor/unit/positive
        """
        report = self.doctor(
            ok(b"v26.13.1\n"),
            ok(b"10.9.2"),
            ok(b"drawio 29.0.1-beta.2 build"),
            ok(b"0.1.0"),
            ok(FLAGS.encode()),
        )
        same(
            self,
            report,
            {
                "node": {"ok": True, "version": "26.13.1"},
                "npm": {"ok": True, "version": "10.9.2"},
                "drawio": {"ok": True, "version": "29.0.1-beta.2"},
                "plannotator": {"ok": True, "version": "0.1.0"},
                "python": {"ok": True, "version": "3.9.6"},
            },
        )
        env = {
            "PATH": "/bin",
            "PLANNOTATOR_UPDATE_CHECK": "0",
            "DRAWIO_DISABLE_UPDATE": "true",
        }
        same(
            self,
            self.runner.calls,
            [
                captured(["/bin/node", "--version"], Path("/cwd"), env, 15),
                captured(["/bin/npm", "--version"], Path("/cwd"), env, 15),
                captured(["/bin/drawio", "--version"], Path("/cwd"), env, 15),
                captured(["/bin/plannotator", "--version"], Path("/cwd"), env, 15),
                captured(
                    ["/bin/plannotator", "annotate", "--help"], Path("/cwd"), env, 15
                ),
            ],
        )
        same(self, dict(self.host.environment), {"PATH": "/bin"})

    def test_doctor_rejects_missing_plannotator_capability(self) -> None:
        """Help without every flag fails; a tool missing from PATH is reported.

        Scenario: dependency-provisioning/doctor/unit/negative
        """
        for flags in ("--json --result-file", "--gate --result-file", "--gate --json"):
            with self.subTest(flags=flags):
                report = self.doctor(
                    ok(b"v20.0.0"),
                    ok(b"1.0.0"),
                    ok(b"1.0.0"),
                    ok(b"1.0.0"),
                    ok(flags.encode()),
                )
                same(self, report["plannotator"], {"ok": False, "version": "1.0.0"})
                same(self, report["node"], {"ok": True, "version": "20.0.0"})
        del self.host.executables["drawio"]
        report = self.doctor(
            ok(b"v20.0.0"), ok(b"1.0.0"), ok(b"1.0.0"), ok(FLAGS.encode())
        )
        same(self, report["drawio"], MISSING)

    def test_doctor_unknown_versions_old_node_and_failing_probe(self) -> None:
        """No version token, Node 19 and failing probes are not ok.

        Scenario: dependency-provisioning/doctor/unit/negative
        """
        report = self.doctor(
            ok(b"unknown"), ok(b"unknown"), ok(b"0.9"), ok(b"none"), ok(FLAGS.encode())
        )
        same(self, report["node"], {"ok": False, "version": "unknown"})
        same(self, report["npm"], {"ok": False, "version": "unknown"})
        same(self, report["plannotator"], {"ok": False, "version": "unknown"})
        report = self.doctor(
            ok(b"v19.9.9"),
            ok(b"0.0.0"),
            ok(b"1.0.0"),
            ok(b"1.0.0"),
            ProcessResult(1, b""),
        )
        same(self, report["node"], {"ok": False, "version": "19.9.9"})
        same(self, report["npm"], {"ok": True, "version": "0.0.0"})
        same(self, report["plannotator"], FAILED)
        report = self.doctor(
            OSError("private"),
            ok(b"1.0.0"),
            ProcessTimeout("drawio"),
            ok(b"1.0.0"),
            ok(FLAGS.encode()),
        )
        same(self, report["node"], FAILED)
        same(self, report["drawio"], FAILED)
        self.host.version = (3, 8, 18)
        same(
            self,
            self.doctor(*[ok(b"v20.0.0")] * 4, ok(FLAGS.encode()))["python"],
            {"ok": False, "version": "3.8.18"},
        )
        self.host.version = (3, 12, 0)
        same(
            self,
            self.doctor(*[ok(b"v20.0.0")] * 4, ok(FLAGS.encode()))["python"],
            {"ok": True, "version": "3.12.0"},
        )
        self.host.version = (3, 9, 0)
        same(
            self,
            self.doctor(*[ok(b"v20.0.0")] * 4, ok(FLAGS.encode()))["python"],
            {"ok": True, "version": "3.9.0"},
        )

    def test_undecodable_probe_output_propagates(self) -> None:
        """Only DependencyError is turned into a failed probe."""
        self.runner.script(ok(b"\xff"))
        with self.assertRaises(UnicodeDecodeError):
            prerequisites.doctor(self.runner, self.host)


if __name__ == "__main__":
    unittest.main()
