# Feature

Describe one user capability as observable business rules, independent of its implementation.

## Selection trigger

Select when a new or changed capability needs acceptance examples. Use a scenario outline instead when only input values vary. Replace this illustrative reservation policy with the approved product rules; it is not evidence about the adopting project.

## Feature narrative and rules

As a library member, reserve an available copy so it can be collected later.

| Rule | Observable promise | Source to bind |
|---|---|---|
| Reserve available stock | One reservation removes one copy from availability | Approved stock policy, absolute path and section |
| Preserve ownership | Only the requesting member can collect it | Approved membership policy, absolute path and section |
| Reject exhausted stock | No reservation or notification is created | Approved failure policy, absolute path and section |

The capability's outcome is a collectable reservation belonging to the requesting member. Its invariant is conservation of copies: available copies plus active reservations equals the starting reservable stock, and no copy belongs to two active reservations. Add a competing-member example for the last copy: exactly one member receives the reservation, the other receives unavailable, stock stays zero and only the successful member receives a notice. Check final ownership and conservation independently so two superficially successful responses cannot pass acceptance.

## Acceptance examples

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

## Required data, fixtures and oracles

Use synthetic member Rowan, title Atlas, a fixed clock, initial stock of one or zero, and an empty notification ledger. Assert reservation ownership, stock delta and exact notification count from independent before/after reads, not merely the success message. Add invalid member, denied borrowing, stock boundary, persistence failure, timeout and cancellation examples wherever this capability exposes them; record a reason for each inapplicable path.

## Isolation and cleanup

Give each example its own member/title namespace and reset clock and ledgers between examples. Remove only run-owned reservations, stock fixtures and notices. The cleanup binding must query that namespace and return zero remaining records, including after a failed assertion.

## Required diagrams

Require a sequence diagram titled `Sequence: reserve library copy`: member, reservation entry point, reservation domain, inventory port and notification port; show stock check, atomic reservation, notification after success, and unavailable return without notification. Use one sequence per additional use case, not one combined diagram. Follow section 8.4 of the adopting repository's AGENTS.md: timestamped source and SVG in docs/design, main source named for the document, other sources suffixed by kind and scope, one diagram per file, at most 15 boxes, unchanged tree-node names, zoom links and once-only embeds. End the completed document with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

Commands are **unbound**, not executable placeholders. Before execution, the project test owner records each exact command, absolute working directory, suite/tag selector, report path and expected exit status. Bind acceptance execution (all selected examples pass, exit 0), scenario granularity (zero missing cases/negatives/tier mappings, exit 0), and cleanup (zero owned records, exit 0). Record the source rule, test tag and each applicable unit/component/live/e2e test beside every example; the tier owners retain their coverage and mutation gates. A missing binding blocks completion.

Bind the diagram gate to the concrete section 8.4 commands: fresh SVG with embedded source count 1, every embed/zoom target exists with exit 0, and the drawio-design box check prints `ok`. Template authoring itself has no runtime coverage or mutation gate because it changes documentation only; the adopted feature does.
