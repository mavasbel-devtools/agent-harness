# Exact measurement discipline

## Source inventory and reports

1. Freeze each tier's source inventory from the approved architecture tree, files never loaded included.
2. Keep the current source hashes, the tool, configuration and mutation-operator inventory, the producer's own status,
   the required, executed and skipped tests, and non-empty sanitized reports.
3. A successful report consumer cannot replace a failing producer.

## Coverage

For unit and for e2e, each on its own:

- Line coverage: covered = executable and missing = 0 for every file; the total executable scope is above 0.
- Branch coverage: covered = opportunities and missing = 0 for every file. A file with no branches needs measured evidence of that.
- Never round a percentage or merge tiers.

## Mutation

1. Mutation score = `(killed + timeout) / (killed + timeout + survived + no coverage)`.
2. The denominator is above 0; survived = 0 and no coverage = 0.
3. List every enabled operator and position with its outcome and the current source identity.
4. Invalid and worker-error outcomes are not kills and must be 0.
5. An equivalent mutant is excluded only by an inline proof at its source position with matching evidence; a bare claim of equivalence is not enough.

## The six protected measurements

1. Unit lines, unit branches, unit mutation, e2e lines, e2e branches and e2e mutation.
2. Required tests execute, skipped = 0, and each measurement covers exactly its tier's scope.
3. Generic counters of equal expected and actual values cannot override these equations.
4. A non-code exemption needs evidence that the property is meaningless, never a denied credential.

## Scenario reconciliation

1. Reconcile the scenario tags with the suite, scenario, negative and gate inventories and the required test counts, independently of the test run.
2. Report every missing item as a failure.
3. Whether the source and mutant inventories are complete and the oracles correct still needs independent review and the whole gate.
