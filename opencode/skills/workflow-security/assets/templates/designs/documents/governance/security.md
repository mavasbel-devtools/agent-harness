# Security threat model

Connect credible attack paths to explicit controls and reproducible verification.

## Threat-model trigger and boundary

Select for changed assets, entry points, identities, privileges, dependencies, or trust boundaries. Name system scope, actors, attacker capabilities, deployment evidence, assumptions still awaiting verification, and excluded systems.

## Assets and authority

| Asset | Owner | Confidentiality/integrity/availability need | Authorized actors | Trust boundary |
|---|---|---|---|---|
| {asset} | {owner} | {impact and evidence} | {least privilege} | {crossing} |

## Attack paths and controls

| Threat | Preconditions/capability | Entry-to-asset path | Prevent/detect/respond control | Residual risk | Verification scenario |
|---|---|---|---|---|---|
| {threat} | {attacker power} | {steps} | {owned mechanism} | {remaining harm} | {path/name} |

Specify authentication, object/action authorization, input/response validation, secret storage/rotation/redaction, audit integrity, dependency trust, resource limits, and incident escalation. Name control owner and failure behavior; justify any accepted residual risk with its decider.

## Required diagrams

Create a **context** main diagram for the threat model: actors, assets, entry points, labeled data flows, trust boundaries, and control locations. Add a **sequence** per security-sensitive use case showing checks before effects and denied paths.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Abuse-case gates

Bind authorization, malformed-input, secret-scan, and relevant attack-path tests to inspected project commands. Record absolute working directory, exact command, definition path:line, isolated fixtures, and expected exit/output. Require exit 0, every identified path controlled or explicitly risk-approved, zero secret findings, and denied attempts producing no unauthorized effects. Missing checks block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Test absent/expired identity, privilege escalation, cross-tenant access, replay, injection, oversized input, dependency compromise response, timeout, and cancellation. Never place credentials or private attack evidence in public artifacts. Retain sanitized sources, verifier-owned gaps, review verdict, and final Diagrams table.
