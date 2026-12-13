# Project README design

Help a new reader identify the project, run its supported path, and find its authoritative documents.

## README trigger and audience

Select for a new project entry page or changed setup/public usage. Name primary reader, product purpose, supported use, current repository/runtime evidence, output README destination, and exclusions. Keep this design in docs/design; the published README may live at the repository entry point named here.

## First successful result

Provide prerequisites with verified versions, dependency setup, required configuration using a tracked secret-free example, the actual run command, and the observable first success. Explain where credentials belong without printing them. State expected time/resources only from measurement.

## Reader navigation

Organize overview, quick start, configuration, usage, architecture links, test commands, troubleshooting, contribution, support, and license authority. Link one canonical command per unit/component/live/E2E tier and explain which need real dependencies. Reference detailed guides rather than duplicating their procedures.

## Maintenance map

| Claim/command | Authoritative source | Validation environment | Owner | Review trigger |
|---|---|---|---|---|
| <claim> | <absolute path:line/URL> | <version/platform> | <role> | <change> |

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram showing users, project boundary, key external dependencies, and entry points. Add a **flowchart** if first-run setup has meaningful decisions or recovery. Apply AGENTS.md section 8.4 source/export, design-directory storage, embeds, inventory, and gates; point the published README to the canonical diagram rather than duplicating it.

## Fresh-reader gates

Bind actual clean-environment setup/smoke, documentation-link, and command-consistency checks to inspected project definitions. Record absolute working directory, literal commands, definition path:line, environment, expected exit/output. Require exit 0, first result reproduced, every documented command available, one README command per test tier, and zero broken links. Missing checks block verified-setup claims until implemented. Record section 8.4 diagram gates.

## Negative requirements

No guessed install command, real credential, unsupported platform promise, or copied stale procedure. Document missing config, unavailable dependency, denied access, timeout, and failed setup recovery. Retain smoke evidence, unresolved verifiers, review verdict, and final Diagrams table.
