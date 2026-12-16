# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The real npm registry, UI/UX initializer and drawio MCP server, staged."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import cast

from tools.common.local_filesystem import LocalFileSystem
from tools.common.process_host import ProcessHost
from tools.common.subprocess_runner import SubprocessRunner
from tools.dependencies.model import ROOT_NAME, SCRIPT_PREFIX, DependencyError
from tools.dependencies.prerequisites import executable, provisioning_prerequisites, run
from tools.dependencies.provisioning import sandbox_environment, stage_packages

SOURCE = Path(__file__).resolve().parents[2] / "dependencies"
INITIALIZED_SKILLS = 7
LIVE = os.environ.get("DEPENDENCIES_LIVE") == "1"
# An MCP client run by node: the catalog, one page read and one missing file.
PROBE = (
    "import { Client } from CLIENT;\n"
    "import { StdioClientTransport } from STDIO;\n"
    "const client = new Client({name: 'harness-test', version: '1.0.0'});\n"
    "try {\n"
    " await client.connect(new StdioClientTransport(\n"
    "  {command: process.execPath, args: [SERVER], stderr: 'pipe'}));\n"
    " const catalog = await client.listTools();\n"
    " const names = catalog.tools.map(tool => tool.name);\n"
    " for (const name of\n"
    "    ['list_pages', 'get_page', 'set_page', 'search_shapes']) {\n"
    "  if (!names.includes(name)) throw new Error('missing required tool');\n"
    " }\n"
    " const good = await client.callTool(\n"
    "  {name: 'list_pages', arguments: {path: DOCUMENT}});\n"
    " if (good.isError || !good.content[0].text.includes('First'))\n"
    "  throw new Error('bad page result');\n"
    " const bad = await client.callTool(\n"
    "  {name: 'list_pages', arguments: {path: MISSING}});\n"
    " if (!bad.isError) throw new Error('missing negative result');\n"
    " console.log('catalog, page read, and missing-file negative passed');\n"
    "} finally { await client.close(); }\n"
)


class RealDependenciesTest(unittest.TestCase):
    """Staging against the real registry; nothing is published."""

    def setUp(self) -> None:
        """Use the real adapters; skip without DEPENDENCIES_LIVE=1."""
        if not LIVE:
            self.skipTest("set DEPENDENCIES_LIVE=1 for public npm downloads")
        self.fs = LocalFileSystem()
        self.runner = SubprocessRunner()
        self.host = ProcessHost()

    def test_real_cli_skill_search_mcp_catalog_and_negative_file_request(self) -> None:
        """Stage, search the skill, and list and call the drawio MCP tools.

        Scenario: live/npm-and-ui-cli/positive
        """
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary).resolve()
            node, npm = provisioning_prerequisites(self.runner, self.host, SOURCE)
            target = work / "published/ui-ux-pro-max"
            stage, metadata = stage_packages(
                self.fs, self.runner, self.host, work, target, node, npm, SOURCE
            )
            pins = cast("dict[str, str]", metadata["pins"])
            self.assertEqual(pins["ui-ux-pro-max-cli"], "2.15.0")
            generated = stage / "skill-source"
            guide = (generated / "SKILL.md").read_text()
            self.assertIn(str(target / "scripts/search.py"), guide)
            self.assertNotIn(SCRIPT_PREFIX, guide)
            self.assertEqual(
                len(list((work / "home/.opencode/skills").iterdir())),
                INITIALIZED_SKILLS,
            )
            target.parent.mkdir()
            shutil.copytree(generated, target)
            env = dict(os.environ)
            env.update(
                PYTHONDONTWRITEBYTECODE="1",
                HOME=str(work / "home"),
                XDG_CACHE_HOME=str(work / "cache"),
            )
            search = [
                sys.executable,
                str(target / "scripts/search.py"),
                "keyboard focus",
            ]
            output = run(self.runner, [*search, "--domain", "ux"], cwd=work, env=env)
            self.assertIn("focus", output.lower())
            with self.assertRaises(DependencyError):
                run(
                    self.runner,
                    [*search, "--domain", "not-a-domain"],
                    cwd=work,
                    env=env,
                )
            sdk = stage / "node_modules/@modelcontextprotocol/sdk/dist/esm/client"
            document = work / "test.drawio"
            document.write_text(
                '<mxfile><diagram id="first" name="First"><mxGraphModel><root>'
                '<mxCell id="0"/><mxCell id="1" parent="0"/>'
                "</root></mxGraphModel></diagram></mxfile>"
            )
            server = stage / "node_modules/@drawio/mcp/src/index.js"
            script = work / "probe.mjs"
            replacements = {
                "CLIENT": (sdk / "index.js").as_uri(),
                "STDIO": (sdk / "stdio.js").as_uri(),
                "SERVER": str(server),
                "DOCUMENT": str(document),
                "MISSING": str(work / "missing.drawio"),
            }
            text = PROBE
            for name, value in replacements.items():
                text = text.replace(name, json.dumps(value))
            script.write_text(text)
            probe = run(self.runner, [node, str(script)], cwd=work, env=env, timeout=30)
            self.assertIn("negative passed", probe)
        self.assertFalse(work.exists())

    def test_real_offline_install_with_empty_cache_fails_without_publishing(
        self,
    ) -> None:
        """An offline install with an empty cache fails and publishes nothing.

        Scenario: live/npm-and-ui-cli/negative
        """
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary).resolve()
            package_dir = work / "packages"
            package_dir.mkdir()
            for name in ("package.json", "package-lock.json"):
                shutil.copyfile(SOURCE / name, package_dir / name)
            env = sandbox_environment(self.fs, self.host, work)
            command = [
                executable(self.host, "npm"),
                "ci",
                "--offline",
                "--ignore-scripts",
                "--no-audit",
                "--no-fund",
                "--cache=" + str(work / "empty-cache"),
                "--userconfig=" + str(work / "user.npmrc"),
                "--globalconfig=" + str(work / "global.npmrc"),
            ]
            with self.assertRaisesRegex(DependencyError, "command failed"):
                run(self.runner, command, cwd=package_dir, env=env)
            self.assertFalse((work / ROOT_NAME).exists())
            self.assertFalse((work / "published").exists())
        self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
