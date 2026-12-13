# Table-driven cases

Make combinations of conditions and their outcomes reviewable as an executable decision table.

## Selection trigger

Select when several independent conditions determine one decision, especially configuration and operational routing. Use a scenario outline for a single parameterized action; use this form to expose rule precedence and missing combinations. Example policy below routes an owned test alert, not production paging.

## Decision table and precedence

Evaluate rows top to bottom; first match wins. An asterisk means either value, not missing data. Bind the approved alert-routing policy before adopting this example.

| Maintenance | Critical | Owner available | Expected route | Expected notification count |
|---|---|---|---|---|
| true | * | * | audit-only | 0 |
| false | true | true | primary-on-call | 1 |
| false | true | false | fallback-on-call | 1 |
| false | false | * | work-queue | 0 |
| missing | * | * | invalid-configuration | 0 |

## Case expansion and negative checks

The decision dimensions are maintenance, criticality and owner availability. Partition each into true/false for the valid domain; separately partition malformed inputs into absent, null and non-boolean values according to the configuration contract. Preserve the difference between a wildcard rule cell and an invalid dimension value. Independently enumerate the Cartesian product of the valid partitions and assert that the precedence evaluator chooses exactly one effective outcome per tuple. Each invalid partition must reject before any notification boundary is called, not fall through to a wildcard route.

Expand the first and fourth rows into all concrete boolean combinations; require exactly eight valid combinations, each with one winning row. Test the missing-maintenance row separately. Positive case: critical outside maintenance with an available owner sends exactly one primary notification. Negative cases: maintenance suppresses paging even when critical; unavailable owner never receives the page; malformed boolean values reject without notification.

For a genuine negative control, mutate the first rule's maintenance predicate from true to false in an isolated table fixture. The tuple maintenance=false, critical=true, owner-available=true must still expect primary-on-call with one notification, while the mutant incorrectly selects audit-only with zero notifications; the truth-table verifier must reject that mutant. Swapping the original maintenance and critical rows is not a valid negative control because their predicates are mutually exclusive and produces no changed outcome.

## Required data, fixtures and oracles

Bind absolute policy/configuration paths, rule revision and routing destinations. Supply a finite condition domain, independently authored expected routes, call-recording notification boundary and synthetic alert identities. State whether missing, null and false differ. Map every expanded case to a descriptive scenario tag and applicable tier; compare selected rule and exact recipient/count, not only a route label.

## Isolation and cleanup

Use a non-delivering test destination, never a real on-call channel. Reset configuration, queued alerts and notification captures per case. Stop consumers during teardown; cleanup proves zero queued alerts, active consumers and notification records in the run namespace. Restore original configuration and prove its digest unchanged.

## Required diagrams

Require `Flowchart: alert route precedence` showing maintenance guard first, validity rejection, criticality and owner-availability decisions with the four terminal routes. Edge predicates must match the table; no new rule may exist only in the diagram. Apply AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, main/supplementary names, one file per diagram, 15-box limit, exact tree names, zoom links and once-only embeds. End with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The rule owner binds exact table-expansion, evaluation, predicate-mutation-negative and cleanup commands with absolute working directory, input table, selectors and evidence report. Commands are **unbound**. Pass requires eight distinct valid combinations, zero uncovered or multiply selected outcomes, expected routes/counts for every case, the mutated maintenance predicate rejected with the discriminating tuple recorded, restored config digest equal and cleanup counts 0; verification runners exit 0. Missing policy or domain bindings blocks completion.

Bind section 8.4 concrete checks: fresh SVG with embedded source count 1, target checks exit 0 and box check `ok`. Template documentation has no runtime coverage/mutation gate; adopted rules retain applicable unit/e2e requirements.
