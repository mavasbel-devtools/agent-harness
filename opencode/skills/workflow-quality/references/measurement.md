# Exact measurement discipline

## Source inventory and reports

1. Freeze each tier's source inventory from the approved architecture tree, files never loaded included.
2. Keep the current source hashes, the tool, configuration and mutation-operator inventory, the producer's own status,
   the required, executed and skipped tests, and non-empty sanitized reports.
3. A successful report consumer cannot replace a failing producer.

## Coverage

For e2e, measured from the e2e run alone (unit coverage is reported, not gated):

- Line coverage: covered = executable and missing = 0 for every file; the total executable scope is above 0.
- Branch coverage: covered = opportunities and missing = 0 for every file. A file with no branches needs measured evidence of that.
- Never round a percentage or merge tiers.

## Mutation

1. The unit and component suites together are the killing tests; e2e has no mutation gate.
2. Mutation score = `(killed + timeout) / (killed + timeout + survived + no coverage)`.
3. The denominator is above 0; survived = 0 and no coverage = 0.
4. List every enabled operator and position with its outcome and the current source identity.
5. Invalid and worker-error outcomes are not kills and must be 0.
6. An equivalent mutant is excluded only by an inline `# pragma: no mutate` marker whose comment names the operator and proves equivalence at its source position with matching evidence; a bare claim of equivalence is not enough.

## The three protected measurements

1. E2e lines, e2e branches and the unit-plus-component mutation score.
2. Required tests execute, skipped = 0, and each measurement covers exactly its tier's scope.
3. Generic counters of equal expected and actual values cannot override these equations.
4. A non-code exemption needs evidence that the property is meaningless, never a denied credential.

## Scenario reconciliation

1. Reconcile the scenario tags with the suite, scenario, negative and gate inventories and the required test counts, independently of the test run.
2. Report every missing item as a failure.
3. Whether the source and mutant inventories are complete and the oracles correct still needs independent review and the whole gate.
