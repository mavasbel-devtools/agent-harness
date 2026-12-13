# Operator runbook

Guide an authorized operator from a specific symptom to verified recovery with explicit stop points.

## Invocation and access

Select for a repeatable production/support procedure or alert response. Name symptom/alert, affected service/environment, severity, operator role/access, on-call/escalation route, safe maintenance window, and situations where this runbook must not be used. Verify command availability and versions before binding them.

## Diagnose before acting

List read-only checks in order. For each record absolute working directory/environment, exact command, expected healthy/unhealthy output, evidence destination, and decision branch. Include how to distinguish the look-alike failure that requires another runbook.

## Mitigation procedure

| Step/outcome | Preconditions/authorization | Exact bound command | Expected exit/output | Stop condition | Undo/compensation |
|---|---|---|---|---|---|
| <action> | <checks/role> | <literal command after binding> | <binary result> | <signal> | <safe recovery> |

Bind commands from inspected scripts or verified tools; cite definition path:line or fetched documentation. Missing commands block use, not a prompt to invent an executable. Define irreversible steps, required user approval, retry maximum, evidence redaction, and handover if a step fails.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of symptom checks, diagnosis branches, mitigation, stop/escalation, undo, and recovery verification. Add a **sequence** per operator use case spanning operator, control plane, service, and verification. Apply AGENTS.md section 8.4 source/export, storage, embeds, inventory, and gates.

## Drill and closure gates

Bind an actual nonproduction drill and recovery-check command with absolute working directory, definition path:line, exact invocation, expected exit/output. Require exit 0, symptom cleared, user journey restored, data invariant preserved, and owned drill resources absent. Record observed duration, operator, evidence, and section 8.4 diagram command/results. A procedure not safely rehearsed remains unverified.

## Negative requirements

Never continue after a stop condition, repeat an irreversible action, expose credentials, or call alert silence recovery. Drill missing access, wrong environment, unexpected output, failed undo, timeout, and cancellation. Retain incident references, unresolved verifiers, review verdict, and final Diagrams table.
