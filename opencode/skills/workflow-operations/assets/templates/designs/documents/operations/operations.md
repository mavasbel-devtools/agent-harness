# Service operations design

Make a service supportable throughout deployment, routine operation, degradation, and recovery.

## Operational trigger and service boundary

Select for a new service, deployment model, operational dependency, or changed support obligation. Name service/environment, accountable team, support hours, dependencies, critical journeys, observed current setup, and exclusions. Link detailed runbooks instead of embedding their commands here.

## Ownership and readiness

Define deployment/configuration/secrets ownership, readiness versus liveness, startup/shutdown order, capacity limits, dependency access, backups, restore objectives, and configuration drift detection. State who approves risky actions and who communicates customer impact.

## Signal-to-action mapping

| User objective | Indicator/query | Alert threshold/window | Severity/owner | Runbook | Recovery proof |
|---|---|---|---|---|---|
| <objective> | <verified source> | <bound> | <role> | <absolute path> | <signal> |

Separate symptoms from causes, actionable paging from dashboards, and sensitive telemetry from public status. Define log/trace correlation, retention, redaction, and evidence collection during dependency failures.

## Error budget policy

Bind each availability or reliability objective to its error budget: eligible events, allowed bad-event fraction, measurement window, exclusions approved by the owner, and authoritative query. Define burn-rate thresholds, escalation, rollout freeze, and recovery criteria; record who may authorize an exception and its expiry. Verify budget calculations with healthy, fast-burn, exhausted-budget, and missing-telemetry fixtures. Operational readiness requires the bound check to classify every fixture correctly and prevent a rollout while the declared freeze condition holds.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram of service, dependencies, operators, telemetry, and alert routes. Add a **flowchart** for detect → triage → mitigate → verify → escalate/close. Use a **state** diagram for deployment/health transitions when they affect readiness. Apply AGENTS.md section 8.4 storage, exports, embeds, inventory, and gates.

## Operational readiness gates

Bind actual readiness, alert-fire/recover, deployment rollback, restore, and drift checks to inspected project definitions. Record absolute working directory, exact command, definition path:line, safe environment, expected exit/output. Require exit 0, every critical symptom routed to an owned runbook, failed dependencies reflected in health, and rollback/restore within approved limits. Missing checks block readiness until implemented. Record section 8.4 diagram gates.

## Negative requirements

No green health while critical work is impossible, alert without an owner, secret-bearing logs, or unverified backup claim. Exercise denied dependency access, corrupt restore, unavailable telemetry, stale config, timeout, and interrupted shutdown. Retain drill evidence, open verifiers, review verdict, and final Diagrams table.
