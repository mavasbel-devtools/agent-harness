import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import manage_dependencies as dependencies


@unittest.skipUnless(os.environ.get("DEPENDENCIES_LIVE") == "1", "set DEPENDENCIES_LIVE=1 for public npm downloads")
class RealDependenciesTest(unittest.TestCase):
    def test_real_cli_skill_search_mcp_catalog_and_negative_file_request(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary).resolve()
            node, npm = dependencies.provisioning_prerequisites()
            target = work / "published/ui-ux-pro-max"
            stage, metadata = dependencies.stage_packages(work, target, node, npm)
            self.assertEqual(metadata["pins"]["ui-ux-pro-max-cli"], "2.15.0")
            generated = stage / "skill-source"
            guide = (generated / "SKILL.md").read_text()
            self.assertIn(str(target / "scripts/search.py"), guide)
            self.assertNotIn(dependencies.SCRIPT_PREFIX, guide)
            self.assertEqual(len(list((work / "home/.opencode/skills").iterdir())), 7)
            target.parent.mkdir()
            shutil.copytree(generated, target)
            env = os.environ.copy()
            env.update(PYTHONDONTWRITEBYTECODE="1", HOME=str(work / "home"), XDG_CACHE_HOME=str(work / "cache"))
            output = dependencies.run([sys.executable, str(target / "scripts/search.py"),
                                       "keyboard focus", "--domain", "ux"], cwd=work, env=env)
            self.assertIn("focus", output.lower())
            with self.assertRaises(dependencies.DependencyError):
                dependencies.run([sys.executable, str(target / "scripts/search.py"),
                                  "keyboard focus", "--domain", "not-a-domain"], cwd=work, env=env)
            sdk = stage / "node_modules/@modelcontextprotocol/sdk/dist/esm/client"
            document = work / "test.drawio"
            document.write_text('<mxfile><diagram id="first" name="First"><mxGraphModel><root>'
                                '<mxCell id="0"/><mxCell id="1" parent="0"/>'
                                '</root></mxGraphModel></diagram></mxfile>')
            script = work / "probe.mjs"
            script.write_text(
                "import { Client } from " + json.dumps((sdk / "index.js").as_uri()) + ";\n"
                "import { StdioClientTransport } from " + json.dumps((sdk / "stdio.js").as_uri()) + ";\n"
                "const client = new Client({name: 'harness-test', version: '1.0.0'});\n"
                "try {\n"
                " await client.connect(new StdioClientTransport({command: process.execPath, args: ["
                + json.dumps(str(stage / "node_modules/@drawio/mcp/src/index.js")) + "], stderr: 'pipe'}));\n"
                " const catalog = await client.listTools();\n"
                " const names = catalog.tools.map(tool => tool.name);\n"
                " for (const name of ['list_pages', 'get_page', 'set_page', 'search_shapes']) {\n"
                "  if (!names.includes(name)) throw new Error('missing required tool');\n }\n"
                " const good = await client.callTool({name: 'list_pages', arguments: {path: "
                + json.dumps(str(document)) + "}});\n"
                " if (good.isError || !good.content[0].text.includes('First')) throw new Error('bad page result');\n"
                " const bad = await client.callTool({name: 'list_pages', arguments: {path: "
                + json.dumps(str(work / "missing.drawio")) + "}});\n"
                " if (!bad.isError) throw new Error('missing negative result');\n"
                " console.log('catalog, page read, and missing-file negative passed');\n"
                "} finally { await client.close(); }\n")
            self.assertIn("negative passed", dependencies.run([node, str(script)], cwd=work, env=env, timeout=30))

    def test_real_offline_install_with_empty_cache_fails_without_publishing(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary).resolve()
            package_dir = work / "packages"
            package_dir.mkdir()
            for name in ("package.json", "package-lock.json"):
                shutil.copyfile(dependencies.SOURCE / name, package_dir / name)
            env = dependencies.sandbox_environment(work)
            with self.assertRaisesRegex(dependencies.DependencyError, "command failed"):
                dependencies.run([dependencies.executable("npm"), "ci", "--offline", "--ignore-scripts",
                                  "--no-audit", "--no-fund", "--cache=" + str(work / "empty-cache"),
                                  "--userconfig=" + str(work / "user.npmrc"),
                                  "--globalconfig=" + str(work / "global.npmrc")], cwd=package_dir, env=env)
            self.assertFalse((work / dependencies.ROOT_NAME).exists())
            self.assertFalse((work / "published").exists())


if __name__ == "__main__":
    unittest.main()
