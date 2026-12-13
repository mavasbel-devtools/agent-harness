# Scenario-to-test traceability matrix

Expose missing test obligations before a test run can be called complete.

## Matrix selection and authoritative sets

Select when requirements/scenarios, architecture scope, suites, or platforms change. Bind the product leaves, use cases, scenario tag files, architecture source inventory, and test strategy. Record how each set is enumerated and its current counts; exclude nothing merely because no test exists.

## Coverage obligations

| Capability/use case | Scenario tag/name | Positive/negative kind | Required tiers | Suite/test path | Environment variant | Gate/result evidence |
|---|---|---|---|---|---|---|
| <exact capability> | <scenario identity> | <success/failure condition> | <unit/component/live/E2E> | <absolute path> | <variant> | <bound command/run> |

Expand negatives into actual cases, not a checkbox. Record invalid input, access, malformed response, dependency failure, boundary, timeout, and cancellation per covering tier. Explain genuinely inapplicable tier relationships with architecture evidence; do not waive AGENTS.md section 6 for code scope.

## Reconciliation rules

Define uniqueness of scenario identity, renamed/deleted scenario handling, orphan test detection, and precedence when source inventory differs from test reports. Generated checks consume scenario tags and fail on any missing suite, scenario, negative, or gate. Keep the matrix traceable to source rather than copying test outcomes manually.

Record every coverage gap with the missing requirement/tier/variant, affected use case, evidence, responsible owner, corrective suite, and closure gate. A missing or skipped test is an open gap, not an exclusion. Reconcile gap counts against the generated granularity report and fail the matrix gate until every required gap is closed and its test evidence exists.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram for requirement/scenario enumeration → tier expansion → suite mapping → report reconciliation → fail/pass. Show missing/orphan/duplicate branches. Apply AGENTS.md section 8.4 source/export, storage, embeds, inventory, and gates.

## Matrix integrity gate

Bind the actual tag-generated granularity/report check with absolute working directory, exact command, definition path:line, inputs, expected exit/output. Require exit 0, zero missing/duplicate/orphan mappings, zero absent negative/tier obligations, and reported counts equal enumerated source counts. Bind a deliberately removed scenario mapping fixture: its validator must fail nonzero, proving missing coverage is detected. Missing checks block execution until implemented. Record section 8.4 diagram gates.

## Negative requirements

No green matrix based only on executed files, collapsed negative families, stale test identities, or unchecked manual pass labels. Retain source counts, discrepancy decisions, unknown verifiers, review result, and final Diagrams table.
