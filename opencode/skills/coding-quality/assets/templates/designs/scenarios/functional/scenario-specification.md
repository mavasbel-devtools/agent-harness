# Scenario specification

## Feature

Describe one user capability as observable business rules, independent of its implementation. This specification is authored before implementation; draft every applicable test with an independent oracle from it and record red evidence before behavior and green evidence after it. Never delete, skip or weaken a test.

### Selection trigger

Select when a new or changed capability needs acceptance examples. Use a scenario outline instead when only input values vary. Replace this illustrative reservation policy with the approved product rules; it is not evidence about the adopting project.

### Feature narrative and rules

As a library member, reserve an available copy so it can be collected later.

| Rule | Observable promise | Source to bind |
|---|---|---|
| Reserve available stock | One reservation removes one copy from availability | Approved stock policy, absolute path and section |
| Preserve ownership | Only the requesting member can collect it | Approved membership policy, absolute path and section |
| Reject exhausted stock | No reservation or notification is created | Approved failure policy, absolute path and section |

The capability's outcome is a collectable reservation belonging to the requesting member. Its invariant is conservation of copies: available copies plus active reservations equals the starting reservable stock, and no copy belongs to two active reservations. Add a competing-member example for the last copy: exactly one member receives the reservation, the other receives unavailable, stock stays zero and only the successful member receives a notice. Check final ownership and conservation independently so two superficially successful responses cannot pass acceptance.

### Acceptance examples

```gherkin
Feature: Reserve a library copy
  Scenario: Member reserves the last copy
    Given member Rowan may borrow and title Atlas has 1 available copy
    When Rowan reserves Atlas
    Then Rowan has exactly 1 pending reservation for Atlas
    And Atlas has 0 available copies
    And exactly 1 collection notice is scheduled for Rowan

  Scenario: No copy remains
    Given title Atlas has 0 available copies
    When Rowan reserves Atlas
    Then the result is unavailable
    And no reservation or collection notice is created
```

### Required data, fixtures and oracles

Use synthetic member Rowan, title Atlas, a fixed clock, initial stock of one or zero, and an empty notification ledger. Assert reservation ownership, stock delta and exact notification count from independent before/after reads, not merely the success message. Add invalid member, denied borrowing, stock boundary, persistence failure, timeout and cancellation examples wherever this capability exposes them; record a reason for each inapplicable path.

### Isolation and cleanup

Give each example its own member/title namespace and reset clock and ledgers between examples. Remove only run-owned reservations, stock fixtures and notices. The cleanup binding must query that namespace and return zero remaining records, including after a failed assertion.

### Required diagrams

Require a sequence diagram titled `Sequence: reserve library copy`: member, reservation entry point, reservation domain, inventory port and notification port; show stock check, atomic reservation, notification after success, and unavailable return without notification. Use one sequence per additional use case, not one combined diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

Commands are **unbound**, not executable placeholders. Before execution, the project test owner records each exact command, absolute working directory, suite/tag selector, report path and expected exit status. Bind acceptance execution (all selected examples pass, exit 0), scenario granularity (zero missing cases/negatives/tier mappings, exit 0), and cleanup (zero owned records, exit 0). Record the source rule, test tag and each applicable unit/component/live/e2e test beside every example; the tier owners retain their coverage and mutation gates. A missing binding blocks completion.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Template authoring itself has no runtime coverage or mutation gate because it changes documentation only; the adopted feature does.

---

## Scenario outline

Express one invariant over a finite, justified set of inputs without hiding different behaviors in one outline.

### Selection trigger

Select when the same action and assertions apply to multiple partitions or boundaries. Split rows into separate scenarios when setup or control flow changes. The following free-delivery policy is illustrative and must be replaced or approved by the product owner.

### Parameterized example

Amounts are integer minor units. Example policy: nonnegative subtotal below 5000 costs 500 delivery; subtotal at least 5000 costs zero; negative subtotal is rejected.

```gherkin
Scenario Outline: Quote delivery at the threshold
  Given an empty quote ledger and subtotal <subtotal>
  When delivery is quoted
  Then the result is <result>
  And delivery charge is <charge>
  And persisted quote count is <quotes>

  Examples:
    | subtotal | result  | charge | quotes |
    | 0        | quoted  | 500    | 1      |
    | 4999     | quoted  | 500    | 1      |
    | 5000     | quoted  | 0      | 1      |
    | 5001     | quoted  | 0      | 1      |
    | -1       | invalid | absent | 0      |
```

### Required data, fixtures and oracles

Bind the policy source by absolute path and section, accepted numeric range, currency and rounding rule. Give each row a stable descriptive tag and a fresh ledger. Expected charges above are hand-calculated policy oracles; never compute expected results with the production quoting function. Add maximum-supported and malformed values only after the input contract defines them. Preserve explicit absence checks for rejected rows.

### Isolation and cleanup

Run each row independently, including when the runner changes row order. Key quotes by run and row; remove owned rows in teardown. Bind a read-only namespace check proving zero quote rows remain. A row must not inherit a successful quote from the preceding row.

### Required diagrams

Require a flowchart titled `Flowchart: delivery quote partitions`: input validity decision, negative rejection, threshold decision, paid delivery and free delivery, with edge conditions matching every row. Use only this one level of decision detail.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

The project test owner must bind an exact outline-runner command, absolute working directory, row selectors, evidence report and cleanup command. They are **unbound** here; no placeholder is executable. Pass requires every example row executed once with its own tag, every assertion matched and exit 0; zero skipped or missing rows; and zero retained quote fixtures. Map each row to applicable test tiers and record reasons for excluded tiers and failure modes.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams on the concrete diagram files of the adopted document. Unknown policy or command bindings block adoption. Documentation-only template changes have no runtime coverage or mutation gate; adopted code keeps its required tier gates.

---

## Table-driven cases

Make combinations of conditions and their outcomes reviewable as an executable decision table.

### Selection trigger

Select when several independent conditions determine one decision, especially configuration and operational routing. Use a scenario outline for a single parameterized action; use this form to expose rule precedence and missing combinations. Example policy below routes an owned test alert, not production paging.

### Decision table and precedence

Evaluate rows top to bottom; first match wins. An asterisk means either value, not missing data. Bind the approved alert-routing policy before adopting this example.

| Maintenance | Critical | Owner available | Expected route | Expected notification count |
|---|---|---|---|---|
| true | * | * | audit-only | 0 |
| false | true | true | primary-on-call | 1 |
| false | true | false | fallback-on-call | 1 |
| false | false | * | work-queue | 0 |
| missing | * | * | invalid-configuration | 0 |

### Case expansion and negative checks

The decision dimensions are maintenance, criticality and owner availability. Partition each into true/false for the valid domain; separately partition malformed inputs into absent, null and non-boolean values according to the configuration contract. Preserve the difference between a wildcard rule cell and an invalid dimension value. Independently enumerate the Cartesian product of the valid partitions and assert that the precedence evaluator chooses exactly one effective outcome per tuple. Each invalid partition must reject before any notification boundary is called, not fall through to a wildcard route.

Expand the first and fourth rows into all concrete boolean combinations; require exactly eight valid combinations, each with one winning row. Test the missing-maintenance row separately. Positive case: critical outside maintenance with an available owner sends exactly one primary notification. Negative cases: maintenance suppresses paging even when critical; unavailable owner never receives the page; malformed boolean values reject without notification.

For a genuine negative control, mutate the first rule's maintenance predicate from true to false in an isolated table fixture. The tuple maintenance=false, critical=true, owner-available=true must still expect primary-on-call with one notification, while the mutant incorrectly selects audit-only with zero notifications; the truth-table verifier must reject that mutant. Swapping the original maintenance and critical rows is not a valid negative control because their predicates are mutually exclusive and produces no changed outcome.

### Required data, fixtures and oracles

Bind absolute policy/configuration paths, rule revision and routing destinations. Supply a finite condition domain, independently authored expected routes, call-recording notification boundary and synthetic alert identities. State whether missing, null and false differ. Map every expanded case to a descriptive scenario tag and applicable tier; compare selected rule and exact recipient/count, not only a route label.

### Isolation and cleanup

Use a non-delivering test destination, never a real on-call channel. Reset configuration, queued alerts and notification captures per case. Stop consumers during teardown; cleanup proves zero queued alerts, active consumers and notification records in the run namespace. Restore original configuration and prove its digest unchanged.

### Required diagrams

Require `Flowchart: alert route precedence` showing maintenance guard first, validity rejection, criticality and owner-availability decisions with the four terminal routes. Edge predicates must match the table; no new rule may exist only in the diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

The rule owner binds exact table-expansion, evaluation, predicate-mutation-negative and cleanup commands with absolute working directory, input table, selectors and evidence report. Commands are **unbound**. Pass requires eight distinct valid combinations, zero uncovered or multiply selected outcomes, expected routes/counts for every case, the mutated maintenance predicate rejected with the discriminating tuple recorded, restored config digest equal and cleanup counts 0; verification runners exit 0. Missing policy or domain bindings blocks completion.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Template documentation has no runtime coverage/mutation gate; adopted rules retain the gates of `AGENTS.md` section 6 Code.
