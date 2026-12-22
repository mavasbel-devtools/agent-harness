# Reader document

## Project README design

Help a new reader identify the project, run its supported path, and find its authoritative documents.

### README trigger and audience

Select for a new project entry page or changed setup/public usage. Name primary reader, product purpose, supported use, current repository/runtime evidence, output README destination, and exclusions. Keep this design in docs/design; the published README may live at the repository entry point named here.

### First successful result

Provide prerequisites with verified versions, dependency setup, required configuration using a tracked secret-free example, the actual run command, and the observable first success. Explain where credentials belong without printing them. State expected time/resources only from measurement.

### Reader navigation

Organize overview, quick start, configuration, usage, architecture links, test commands, troubleshooting, contribution, support, and license authority. Link one canonical command per unit/component/live/E2E tier and explain which need real dependencies. Reference detailed guides rather than duplicating their procedures.

### Maintenance map

| Claim/command | Authoritative source | Validation environment | Owner | Review trigger |
|---|---|---|---|---|
| {claim} | {absolute path:line/URL} | {version/platform} | {role} | {change} |

### Required diagrams

Create a **context** main diagram showing users, project boundary, key external dependencies, and entry points. Add a **flowchart** if first-run setup has meaningful decisions or recovery.

The published README links to the diagram in `docs/design/` instead of copying it.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Fresh-reader gates

Bind actual clean-environment setup/smoke, documentation-link, and command-consistency checks to inspected project definitions. Record absolute working directory, literal commands, definition path:line, environment, expected exit/output. Require exit 0, first result reproduced, every documented command available, one README command per test tier, and zero broken links. Missing checks block verified-setup claims until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No guessed install command, real credential, unsupported platform promise, or copied stale procedure. Document missing config, unavailable dependency, denied access, timeout, and failed setup recovery. Retain smoke evidence, unresolved verifiers, review verdict, and final Diagrams table.

---

## Task-oriented user guide design

Enable a user to complete a supported task and recover when its expected result does not occur.

### Guide selection and task

Select when users need a new or changed task procedure. Name audience/prior knowledge, goal, supported product versions/platforms, prerequisites/access, journey authority, guide destination, and out-of-scope tasks. Keep product behavior in its contract; this guide explains how to use it.

### Task walkthrough

For each task, provide starting state, safe sample input, exact action, visible expected result, and next step. Introduce terms where used, show one complete worked example, and distinguish mandatory actions from options. Verify screenshots and UI labels against the actual version.

### Recovery paths

| Observable problem | Safe diagnostic step | User recovery | When to stop | Support evidence to collect |
|---|---|---|---|---|
| {symptom} | {action} | {steps} | {condition} | {redacted evidence} |

Explain cancellation, undo limits, data retention, permission requests, and irreversible confirmation before the relevant action. Provide accessible alternatives for interactions and text equivalents for screenshots.

### Required diagrams

Create a **flowchart** main diagram of the task from prerequisites through decisions, success, cancellation, and recovery. Add a **state** diagram when users must understand persisted statuses.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Walkthrough validation gates

Bind actual task-smoke/E2E and guide-link/example checks to inspected project definitions. Record absolute working directory, exact command, definition path:line, supported environment, example fixtures, expected exit/output. Require exit 0, worked example reproduces the stated result, recovery cases pass, and all links/screenshots match the declared version. Missing checks block validated-guide claims until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No unsupported feature promise, secret/personal data in examples, inaccessible image-only instruction, or instruction to repeat a destructive action. Exercise invalid input, missing access, unavailable dependency, timeout, and cancellation. Retain tester observations, open verifiers, review verdict, and final Diagrams table.

---

## Contribution workflow design

Let a contributor prepare, verify, and submit a bounded change without bypassing project safeguards.

### Contributor trigger and scope

Select for a new repository contribution policy or changed development/review process. Name contributor audience, supported host/runtime evidence, repository policy authorities, publishing destination, maintainers, and exclusions. Repository AGENTS.md remains authoritative for agent behavior.

### Local development path

Describe verified prerequisites, clone/worktree setup, safe configuration, dependency installation, local execution, and test data. State default-branch protection and where changes belong. Reference tracked secret-free configuration examples and the source of every documented command.

### Change proposal and review

Define issue intake, design/approval when required, branch naming, scope boundaries, code/document style, scenario updates, commit conventions if actually present, reviewer selection, and merge authority. Explain how contributors report unrelated baseline failures rather than hiding them.

### Required proof by change type

Map code, contracts, data, UI, docs, and operational changes to the relevant formatter/static checks, four tiers, granularity, coverage, mutation, diagram, and publication checks. Name one README command per tier. Explain how live credentials/access are obtained through approved routes without values in artifacts.

### Required diagrams

Create a **flowchart** main diagram for intake → isolated change → local gates → review → approval → integration, including failed-check and rejected-review branches. Add a **context** diagram for contributor/reviewer/CI permissions when distinct.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Contributor-path gates

Bind actual development bootstrap, documented-command consistency, policy/link, and validation commands from inspected definitions. Record absolute working directory, exact invocation, definition path:line, supported environment, expected exit/output. Require exit 0, fresh contributor setup succeeds, no missing command/tier, and policy agrees with source authorities. Missing tools block verified-workflow claims until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

No force-reset instructions that discard user work, secret commit, unapproved release, or waived red baseline. Cover missing permission, failed bootstrap, failing test, conflicting change, timeout, and interrupted cleanup. Retain rehearsal evidence, verifier-owned gaps, review verdict, and final Diagrams table.
