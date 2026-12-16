# Unit test cases

Prove every branch of one domain behavior in process, without I/O.

## Selection trigger and unit boundary

Select for pure calculation, validation or state transition changes. Bind the unit's absolute source path, architecture node, input/output types and behavior specification. Example unit: a lockout transition consuming immutable state and a success/failure event; it has no clock, network, files or datastore. Supply time explicitly if the real policy uses time. Fakes belong at existing ports, not newly invented abstractions.

## Branch ledger: illustrative three-failure lockout

| Initial state | Event | Exact returned state | Mutation killed |
|---|---|---|---|
| unlocked, failures 0 | failure | unlocked, failures 1 | Removed increment |
| unlocked, failures 2 | failure | locked, failures 3 | Changed threshold from 3 to 4 |
| unlocked, failures 2 | success | unlocked, failures 0 | Removed reset |
| locked, failures 3 | success | locked, failures 3 | Bypassed lock guard |
| unlocked, failures -1 | failure | invalid-state error; original unchanged | Removed validity check |
| unlocked, failures 0 | unknown event | invalid-event error; original unchanged | Default-to-success replacement |

The example policy requires an explicit reset outside this unit to unlock an account. Approve or replace it; do not infer production security policy from the example.

## State invariants across event sequences

Assert that failure counts are nonnegative, rejected events leave the input unchanged, and a locked state never becomes unlocked through a success/failure event alone. Replay the finite sequences failure/failure/success and failure/failure/failure/success from the initial state: the first ends unlocked with count zero, the second remains locked with count three under this example policy. Compare every intermediate state to the independently written transition ledger. These assertions detect an implementation that passes isolated threshold cases but incorrectly resets a previously locked account on a later success.

## Required data, fixtures and oracles

Use immutable input literals, separately authored expected values and the branch ledger as oracle. Assert both returned state and unchanged input. Tag every branch, error and boundary; include timeout/cancellation only if the unit accepts those events, otherwise record that no asynchronous operation exists. Map each reachable branch to an assertion and each mutation to a killing test. Never use the function under test to derive expected values.

## Isolation and cleanup

Create new values per test; reset port fakes if the bound behavior uses them. Reject any I/O during the unit run. Teardown must leave zero pending tasks, modified globals or fake-call history; rerunning tests in reversed order must produce the same results.

## Required diagrams

For this stateful example require `State: lockout transition`: unlocked with failure count, locked and rejected-input outcome; label success reset, failure increment, threshold crossing and locked-state self-loop. For a stateless unit record `none` with the reason that the branch ledger fully describes it; this does not exempt its host design's required diagram.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Project-command bindings and binary gates

The test owner binds exact unit, coverage, mutation, order-independence and I/O-detection commands with absolute working directory, source-file inventory, selectors and report paths. Commands are **unbound** here. Require exit 0, every ledger row passing, zero I/O, zero missing scenarios, line and branch coverage reported (not gated), and a 100% mutation score with the unit and component suites together: (killed + timeout) / (killed + timeout + survived + no coverage). Equivalent exclusions require an inline `# pragma: no mutate` proof; report counts and a nonempty mutation scope rather than silently dividing by zero.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Missing command bindings block completion. Runtime gates do not execute for this documentation-only template edit; they are mandatory for its adopted code scope.
