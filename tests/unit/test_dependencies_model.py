# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The names, document types and error type of dependency provisioning."""

import unittest

from tools.dependencies import model


class ModelTests(unittest.TestCase):
    """The constants keep the names installed trees already use."""

    def test_names_are_the_installed_names(self) -> None:
        """Every on-disk name is the literal used by earlier installations."""
        self.assertEqual(
            (
                model.ROOT_NAME,
                model.STATE_NAME,
                model.PUBLICATION_NAME,
                model.STAGE_NAME,
                model.STAGE_PREFIX,
                model.SKILL_NAME,
                model.SCRIPT_PREFIX,
            ),
            (
                ".agent-harness-dependencies",
                "manifest.json",
                ".agent-harness-publication.json",
                ".agent-harness-stage.json",
                ".agent-harness-stage-",
                "ui-ux-pro-max",
                "~/.opencode/skills/ui-ux-pro-max",
            ),
        )

    def test_sha_is_the_sha256_hex_digest(self) -> None:
        """The digest is SHA-256 in lowercase hex."""
        self.assertEqual(
            model.sha(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_error_is_an_exception_carrying_its_message(self) -> None:
        """DependencyError is an Exception whose text is the message."""
        error = model.DependencyError("reason")
        self.assertIsInstance(error, Exception)
        self.assertEqual(str(error), "reason")


if __name__ == "__main__":
    unittest.main()
