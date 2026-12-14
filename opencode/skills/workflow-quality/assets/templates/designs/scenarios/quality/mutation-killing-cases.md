# Mutation-killing cases

Turn surviving code mutations into precise assertions, distinguishing valid survivors from proved equivalent changes.

## Selection trigger and scope

Select when a unit or e2e mutation report has survivors or no-coverage mutations, or a changed behavior needs a killing test. Bind absolute report/source/test paths, source revision, mutation-tool configuration and architecture-assigned file inventory. Example policy: a voucher is valid strictly before its expiry, never at expiry.

## Mutation investigation ledger

| Original behavior | Mutated behavior | Minimal discriminating input | Required oracle | Classification |
|---|---|---|---|---|
| now is before expiry | now is before or equal to expiry | now equals expiry | Expired; discount 0 | Threshold survivor requires test |
| Invalid voucher returns rejection | Always return valid | Revoked voucher, otherwise valid | Rejected; no redemption write | Removed-guard survivor requires test |
| Redemption stored once | Storage call omitted | Valid unused voucher | Exactly one persisted redemption | Side-effect survivor requires independent read |
| Failure leaves voucher unused | Mark used on failure | Dependency write fails | No consumed voucher and controlled error | Error-path survivor requires negative test |

These are illustrative mutations, not measured findings. Replace rows with actual report entries, absolute file/line, operator and stable test tag. Add a positive control just before expiry that remains valid, proving the new test does not reject all vouchers.

## Required data, fixtures and oracles

Supply fixed times before/at/after expiry, synthetic valid/revoked vouchers, fresh redemption state and an independently authored policy oracle. Run the original program first: a killing test must pass against it and fail against the intended mutant for the expected reason. A broken harness or unrelated test failure is not evidence of a meaningful kill. Record tool-classified timeouts separately and bind their budget.

## Equivalence review

For a claimed equivalent mutation, provide a proof over all allowed inputs and the exact inline ignore location beside that proof. Reviewer approval and the excluded operator/location must appear in evidence. Difficulty reaching a branch, flaky timing or an unimplemented assertion is not equivalence. Unloaded assigned files count as uncovered, not excluded.

## Isolation and cleanup

Run mutations in an isolated copy, one tier at a time; never leave mutated production files in the working tree. Reset fixtures/tasks between mutants and compare the source-tree digest to its pre-run value. Remove owned mutation workdirs by explicit paths and prove absence, retaining only the declared reports. Cleanup requires zero pending mutation workers, fixture records and undeclared workdirs, with the original source digest restored.

## Required diagrams

Require `Flowchart: mutation adjudication` showing original-suite pass, classify survivor/no coverage/timeout, derive discriminating input, original-pass/mutant-fail check, equivalent-proof review and remeasurement. This is a flowchart, not an invented mutation diagram kind. Apply AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, one diagram per file, 15-box limit, exact tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The test owner binds exact original-suite, targeted-mutant, full-unit and full-e2e mutation commands with absolute working directories, file inventories, test selectors and machine-readable reports. Commands are **unbound**. Require original tests pass, every ledger mutation has a verified kill or approved inline equivalence proof, surviving count 0 and no-coverage count 0 after exclusions. Measure each tier alone: score = (killed + timeout) / (killed + timeout + survived + no coverage), require 100%, report all counts and nonempty scope. Require unit and e2e line/branch coverage 100% over their complete assigned inventories, source digest unchanged, cleanup proved and verification commands exit 0. Missing instrumentation or commands blocks the score claim.

Bind section 8.4 diagram checks: fresh SVG/source count 1, target checks exit 0, box check `ok`. Authoring this documentation does not itself execute mutation tests; adopted code must meet the gates above.
