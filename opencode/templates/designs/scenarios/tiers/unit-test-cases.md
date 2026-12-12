# Unit test cases

## Unit boundary

Name the pure unit, its inputs, outputs, collaborators replaced by fakes, and prohibited I/O.

## Examples

```gherkin
Scenario: <behavior>
  Given <minimal valid state>
  When <pure operation>
  Then <exact returned value or state transition>
```

## Branch ledger

| Branch or invariant | Input | Expected assertion | Mutation killed |
|---|---|---|---|
| <branch> | <input> | <assertion> | <mutant> |

## Required diagrams

No diagram by default. Create a state diagram when branch behavior is stateful; record why it is needed.

## Gates

Run the unit suite with line and branch coverage and mutation scope. Require every branch and valid mutant to be accounted for.

## Negative requirements

Specify invalid input, boundary input, cancelled operation where applicable, and every thrown/returned domain error.
