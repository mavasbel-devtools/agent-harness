# Workflow dependency contract

Verify these dependencies before starting the workflow that needs them. Missing tools block that workflow; asset-only installation is not a readiness check.

| Workflow | Required installation | Readiness evidence |
|---|---|---|
| Selection and phase work | The fourteen `workflow-*` skills under `{config}/skills/` | `workflow-planning` and each selected skill load by exact ID |
| Plan, document or code review | **Plannotator CLI must be installed**; `plannotator` skill available | Version probe succeeds; `annotate --help` includes `--gate`, `--json`, `--result-file`; load the skill before review |
| UI/UX design | Initialized `ui-ux-pro-max` skill, scripts and data | Skill loads, focused search executes, actual top result matches the required outcome; record query/version/source provenance |
| Diagram page access and specialist shapes | drawio MCP tool server | Connection succeeds; required page tools are available; use the declared file boundary |
| Diagram export and visual inspection | **draw.io Desktop CLI must be installed** | Version probe succeeds; actual source/export, link, box and PNG inspection gates pass |

Plannotator installation: [official instructions](https://github.com/backnotprop/plannotator#install). Desktop installation: [official releases](https://github.com/jgraph/drawio-desktop/releases). The harness checks these host prerequisites; it does not install or update them. Version/help probes must not open a review UI. Set `PLANNOTATOR_UPDATE_CHECK=0` for readiness probes.

The harness provisions `ui-ux-pro-max-cli@2.15.0` and `@drawio/mcp@1.5.0` from its lockfile, without global npm installation. Only the initialized `ui-ux-pro-max` skill is published; generated siblings are not installed. Existing matching skill files and existing MCP configuration are preserved. New drawio configuration is disabled until explicitly enabled.

## Runtime trust boundary

Each template lives once, under its owning skill's `skills/{id}/assets/templates/`. Reading a skill file does not replace loading the skill; a denied or missing skill blocks its work. Copying assets and a passing `doctor` do not prove that a skill loads. No skill enables an MCP server or grants a permission.

The drawio package pin does not freeze every runtime resource. Upstream routing can download and evaluate JavaScript from the draw.io CDN; shape search can fetch mutable index/icon data. Do not describe the complete runtime as immutable or offline. Preserving an existing drawio entry preserves its existing trust policy. Enabling a newly created entry is an explicit operator decision; changing upstream routing implementation is outside harness dependency provisioning.

## Failure handling

Keep the existing installation when ownership checks fail. Report the exact missing tool, incompatible capability, changed owned path, or configuration conflict. Do not overwrite an existing skill or MCP entry to make readiness pass. Resolve configuration ownership only with explicit user authorization; retain restoration evidence. Diagram and review results remain unverified until their actual workflow gates pass.
