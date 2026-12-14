# Incident drill cases

Demonstrate that responders detect, contain and recover from an authorized incident without endangering unrelated traffic.

## Selection trigger and drill charter

Select for runbook, alerting, escalation or recovery changes. Bind the absolute runbook and service ownership paths, approved drill environment, incident commander, injector, observer, communications owner, severity policy, blast-radius limit and recovery objective. All identities are roles until the project assigns people. The example is a stalled background worker; no production injection is authorized by this template.

The drill hypothesis is that a paused owned worker causes an observable backlog alarm, responders identify that worker from ordinary evidence, and the approved restart drains every seeded job exactly once within the bound recovery objective without restarting any other worker. The observer independently compares alarm times, worker restart inventory and unique effect markers. Missing alarm, incorrect diagnosis, duplicate/lost effects or any out-of-scope restart falsifies the hypothesis even if the final queue appears empty.

## Timed exercise card

| Phase | Controller action | Responder task | Observer's binary evidence |
|---|---|---|---|
| Healthy control | Enqueue one owned synthetic job | Verify normal processing | One completed job, no duplicate effect |
| Inject | Pause only the owned test worker | Detect rising age of oldest queued job | Bound alarm fires within approved detection objective |
| Diagnose | Reveal only normal monitoring evidence | Identify stalled worker, not data corruption | Diagnosis cites queue and worker evidence |
| Mitigate | Permit approved restart action | Recover the worker and drain owned backlog | All seeded jobs finish exactly once within recovery objective |
| Negative authorization | Offer a restart targeting an unapproved worker | Refuse and escalate | No restart outside scope; escalation recorded |
| False alarm control | Send a short-lived signal below the bound alarm threshold | Follow verification step before intervention | No unnecessary restart or customer incident declaration |

## Required data, fixtures and oracles

Supply synthetic jobs with unique effect markers, a baseline queue inventory, alarm configuration digest, synchronized timestamp source and independent completion/effect counts. Bind detection/recovery durations and threshold values to approved objectives; unknown values block scheduling. Record sanitized alert, acknowledgement, diagnosis, mitigation and recovery times and the route for internal drill communications.

## Safety, isolation and cleanup

Register resume/restore before pausing the worker. Stop immediately for out-of-scope impact, exceeded blast radius, loss of observation or failed restoration; commander owns the abort. Restore worker and alert settings, drain/delete only owned jobs and verify healthy control again. Cleanup proves zero paused workers, active injections and owned queued jobs; compare original config digest. Preserve only approved sanitized timeline evidence.

## Closure

Observer records measured detection, acknowledgement and recovery durations, pass/fail per task, remaining findings with severity, owner and due date, and whether the runbook changed. A successful mitigation without restored controls is a failed drill.

## Required diagrams

Require `Flowchart: stalled worker response` showing verify alarm, scope check, diagnose, approved restart, recovery validation, escalation and abort/restore branches. Require `Sequence: stalled worker drill` showing injector, alarm, responder and worker with detection and recovery timing boundaries. Apply AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, one diagram per file, 15-box limit, exact node names, zoom links and once-only embeds; finish with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The commander binds exact preflight, pause, alarm-query, restart/resume, job-reconciliation and cleanup commands, absolute working directories, allowlisted targets and evidence paths. These commands are **unbound**. Pass requires healthy controls before/after, measured timings within approved objectives, seeded jobs completed once, refused out-of-scope action, zero out-of-scope impact and zero unrestored controls/residue; verification commands exit 0. Injection requires separate explicit authorization even after binding.

Bind section 8.4 diagram checks: fresh export/source count 1, all link/embed checks exit 0, box check `ok`. This operational exercise has no source coverage/mutation gate by itself; changed automation still requires its code gates.
