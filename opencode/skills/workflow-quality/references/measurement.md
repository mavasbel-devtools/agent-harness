# Exact measurement discipline

Freeze each tier's source inventory from the approved architecture, including unloaded files. Retain current source hashes, tool/config/operator inventory, direct producer status, required/executed/skipped tests and nonempty sanitized reports. A successful report consumer cannot replace a failing producer.

For unit and E2E independently, line coverage requires covered = executable and missing = 0 per file; total executable scope is positive. Branch coverage requires covered = opportunities and missing = 0 per file; genuine zero opportunities require measured explanation/provenance. Never round a percentage or merge tiers.

Mutation score is `(killed + timeout) / (killed + timeout + survived + no coverage)`. Require a positive denominator, survived = 0 and no coverage = 0. Enumerate every enabled operator/position with outcome and current source identity. Invalid and worker-error outcomes are not kills and must be zero. Equivalent exclusions need inline proof at the source position and matching evidence; an assertion that the mutant is equivalent is insufficient.

The six protected records are unit lines, unit branches, unit mutation, E2E lines, E2E branches and E2E mutation. Required tests execute, skipped = 0, and each record matches its exact tier scope. Generic equal expected/actual counters cannot override these equations. Non-code exemptions require meaningful-property evidence, not denied credentials.

Independently reconcile scenario tags to suite/scenario/negative/gate inventories and required test counts. Report missing items as failures. Completeness of undisclosed source/mutant positions and correctness of the oracle still require independent review and whole gates.
