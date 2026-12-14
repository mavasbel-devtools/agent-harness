# Contribution workflow design

Let a contributor prepare, verify, and submit a bounded change without bypassing project safeguards.

## Contributor trigger and scope

Select for a new repository contribution policy or changed development/review process. Name contributor audience, supported host/runtime evidence, repository policy authorities, publishing destination, maintainers, and exclusions. Repository AGENTS.md remains authoritative for agent behavior.

## Local development path

Describe verified prerequisites, clone/worktree setup, safe configuration, dependency installation, local execution, and test data. State default-branch protection and where changes belong. Reference tracked secret-free configuration examples and the source of every documented command.

## Change proposal and review

Define issue intake, design/approval when required, branch naming, scope boundaries, code/document style, scenario updates, commit conventions if actually present, reviewer selection, and merge authority. Explain how contributors report unrelated baseline failures rather than hiding them.

## Required proof by change type

Map code, contracts, data, UI, docs, and operational changes to the relevant formatter/static checks, four tiers, granularity, coverage, mutation, diagram, and publication checks. Name one README command per tier. Explain how live credentials/access are obtained through approved routes without values in artifacts.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram for intake → isolated change → local gates → review → approval → integration, including failed-check and rejected-review branches. Add a **context** diagram for contributor/reviewer/CI permissions when distinct. Apply AGENTS.md section 8.4 storage/export, embeds, inventory, and gates.

## Contributor-path gates

Bind actual development bootstrap, documented-command consistency, policy/link, and validation commands from inspected definitions. Record absolute working directory, exact invocation, definition path:line, supported environment, expected exit/output. Require exit 0, fresh contributor setup succeeds, no missing command/tier, and policy agrees with source authorities. Missing tools block verified-workflow claims until implemented. Record section 8.4 diagram gates.

## Negative requirements

No force-reset instructions that discard user work, secret commit, unapproved release, or waived red baseline. Cover missing permission, failed bootstrap, failing test, conflicting change, timeout, and interrupted cleanup. Retain rehearsal evidence, verifier-owned gaps, review verdict, and final Diagrams table.
