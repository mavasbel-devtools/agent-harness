# User-facing release notes

Tell consumers what changed, whether they must act, and how to recover from known problems.

## Release trigger and identity

Select for a shipped version or externally communicated deployment. Record product/version, release date, baseline and target revisions, audience, availability/rollout status, release owner, evidence sources, and excluded unreleased work.

## Changes by user consequence

Separate added capabilities, corrected behavior, compatibility/deprecation changes, security advisories safe to disclose, and operational changes. For each state affected audience, observable difference, action required, source issue/commit/design, and verified delivery status. Avoid internal refactors unless they affect consumers.

## Upgrade and compatibility

Specify supported source versions, prerequisites, exact verified upgrade documentation, data/config conversion, mixed-version limitations, downtime, rollback boundary, and irreversible effects. Link the migration/runbook authority instead of maintaining duplicate procedures.

## Known limitations and help

List reproducible known issues, affected scope, safe workaround, owner/tracking link, and support route. State how users verify their installed/active version and successful upgrade. Keep unknown availability explicitly unknown with its verifier.

## Required diagrams

Create a **state** main diagram of supported version/rollout transitions, compatibility guards, rollback, and unsupported/irreversible paths. Add a **context** diagram if a release changes consumer-facing boundaries.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Publication gates

Bind actual release-manifest/version reconciliation, link validation, and upgrade-smoke commands to inspected definitions. Record absolute working directory, exact invocation, definition path:line, version fixtures, expected exit/output. Require exit 0, every published claim present in the target release, all action links valid, and supported upgrade/rollback smoke cases passing. Missing commands block publication until implemented; never invent an upgrade command. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

No unreleased claim, secret/private identifier, undocumented breaking change, or security detail that enables unresolved exploitation. Include unsupported upgrade, failed migration, denied update access, timeout, and interrupted rollout guidance. Retain source evidence, open verifiers, review verdict, and final Diagrams table.
