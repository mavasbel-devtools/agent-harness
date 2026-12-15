# Workflow dependency contract

This file is the one authority for the workflow prerequisites. Verify each dependency before starting the workflow that needs it. A missing tool blocks that workflow. An asset-only installation is not a readiness check.

| Workflow | Required installation | Readiness evidence |
|---|---|---|
| Selection and phase work | The fourteen `workflow-*` skills under `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/` | `workflow-planning` and each selected skill load by exact ID |
| Plan, document or code review | **Plannotator CLI must be installed**; `plannotator` skill available | Version probe succeeds; `plannotator annotate --help` lists `--gate`, `--json`, `--require-approval` and `--result-file`; load the skill before review |
| UI/UX design | Initialized `ui-ux-pro-max` skill, scripts and data | Skill loads, a focused search runs, and its top result matches the required outcome; record the query, version and source |
| Diagram page access and specialist shapes | drawio MCP tool server | Connection succeeds; the page tools are available; use the declared file boundary |
| Diagram export and visual inspection | **draw.io Desktop CLI must be installed** | Version probe succeeds; the diagram gate of `AGENTS.md` section 8.4 Diagrams passes on real files |

Plannotator installation: [official instructions](https://github.com/backnotprop/plannotator#install). Desktop installation: [official releases](https://github.com/jgraph/drawio-desktop/releases). The harness checks these host prerequisites; it does not install or update them. Version and help probes must not open a review UI: set `PLANNOTATOR_UPDATE_CHECK=0` for them.

The harness provisions `ui-ux-pro-max-cli@2.15.0` and `@drawio/mcp@1.5.0` from its lockfile, without global npm installation. Only the initialized `ui-ux-pro-max` skill is published; the generated sibling skills are not installed. Existing matching skill files and existing MCP configuration are preserved. A new drawio configuration entry stays disabled until it is explicitly enabled.

## Runtime trust boundary

Skill loading and ownership follow `AGENTS.md` "Owners and skills". Copied assets and a passing `doctor` do not prove that a skill loads. No skill enables an MCP server or grants a permission.

The drawio package pin does not freeze every runtime resource. Upstream routing can download and evaluate JavaScript from the draw.io CDN; shape search can fetch mutable index and icon data. Do not describe the complete runtime as immutable or offline. Preserving an existing drawio entry preserves its existing trust policy. Enabling a newly created entry is an explicit operator decision; changing the upstream routing code is outside harness dependency provisioning.

## Failure handling

Keep the existing installation when ownership checks fail. Report the exact missing tool, incompatible capability, changed owned path or configuration conflict. Never overwrite an existing skill or MCP entry to make readiness pass. Resolve configuration ownership only with explicit user authorization, and keep the restoration evidence. Diagram and review results stay unverified until their real workflow gates pass.
