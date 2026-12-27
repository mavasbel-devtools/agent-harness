# Tier test cases

## Unit test cases

Prove every branch of one domain behavior in process, without I/O. Draft unit tests before implementation, create only design-approved abstraction skeletons, capture red evidence, then implement the smallest behavior and record green evidence; never delete, skip or weaken a test.

### Selection trigger and unit boundary

Select for pure calculation, validation or state transition changes. Bind the unit's absolute source path, architecture node, input/output types and behavior specification. Example unit: a lockout transition consuming immutable state and a success/failure event; it has no clock, network, files or datastore. Supply time explicitly if the real policy uses time. Fakes belong at existing ports, not newly invented abstractions.

### Branch ledger: illustrative three-failure lockout

| Initial state | Event | Exact returned state | Mutation killed |
|---|---|---|---|
| unlocked, failures 0 | failure | unlocked, failures 1 | Removed increment |
| unlocked, failures 2 | failure | locked, failures 3 | Changed threshold from 3 to 4 |
| unlocked, failures 2 | success | unlocked, failures 0 | Removed reset |
| locked, failures 3 | success | locked, failures 3 | Bypassed lock guard |
| unlocked, failures -1 | failure | invalid-state error; original unchanged | Removed validity check |
| unlocked, failures 0 | unknown event | invalid-event error; original unchanged | Default-to-success replacement |

The example policy requires an explicit reset outside this unit to unlock an account. Approve or replace it; do not infer production security policy from the example.

### State invariants across event sequences

Assert that failure counts are nonnegative, rejected events leave the input unchanged, and a locked state never becomes unlocked through a success/failure event alone. Replay the finite sequences failure/failure/success and failure/failure/failure/success from the initial state: the first ends unlocked with count zero, the second remains locked with count three under this example policy. Compare every intermediate state to the independently written transition ledger. These assertions detect an implementation that passes isolated threshold cases but incorrectly resets a previously locked account on a later success.

### Required data, fixtures and oracles

Use immutable input literals, separately authored expected values and the branch ledger as oracle. Assert both returned state and unchanged input. Tag every branch, error and boundary; include timeout/cancellation only if the unit accepts those events, otherwise record that no asynchronous operation exists. Map each reachable branch to an assertion and each mutation to a killing test. Never use the function under test to derive expected values.

### Isolation and cleanup

Create new values per test; reset port fakes if the bound behavior uses them. Reject any I/O during the unit run. Teardown must leave zero pending tasks, modified globals or fake-call history; rerunning tests in reversed order must produce the same results.

### Required diagrams

For this stateful example require `State: lockout transition`: unlocked with failure count, locked and rejected-input outcome; label success reset, failure increment, threshold crossing and locked-state self-loop. For a stateless unit record `none` with the reason that the branch ledger fully describes it; this does not exempt its host design's required diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

The test owner binds exact unit, coverage, mutation, order-independence and I/O-detection commands with absolute working directory, source-file inventory, selectors and report paths. Commands are **unbound** here. Require exit 0, every ledger row passing, zero I/O, zero missing scenarios, line and branch coverage reported (not gated), and a 100% mutation score with the unit and component suites together: (killed + timeout) / (killed + timeout + survived + no coverage). Equivalent exclusions require an inline `# pragma: no mutate` proof; report counts and a nonempty mutation scope rather than silently dividing by zero.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Missing command bindings block completion. Runtime gates do not execute for this documentation-only template edit; they are mandatory for its adopted code scope.

---

## Component test cases

Verify a feature through its inbound port with real domain logic and controlled fakes at outbound ports.

### Selection trigger and boundary

Select when several domain behaviors collaborate to deliver a feature. Record absolute source/test paths and exact port names from the architecture. This illustrative SendReceipt feature uses real receipt construction and fake order-store and delivery ports; it does not verify a real mail service.

### Port script and interaction ledger

| Case | Fake order-store response | Fake delivery behavior | Inbound result and interaction oracle |
|---|---|---|---|
| Deliver receipt | Paid order, total 2400, receipt absent | Accept message | Delivered; one store read, one delivery containing total 2400, one receipt marker after acceptance |
| Unknown order | Not found | Must not be called | Not-found error; zero delivery calls and zero writes |
| Already receipted | Paid order with marker | Must not be called | Existing receipt returned; zero duplicate delivery |
| Delivery unavailable | Paid order | Return unavailable | Retryable result; zero success marker writes |
| Malformed stored order | Total missing | Must not be called | Dependency-data error, no receipt |
| Cancelled before send | Paid order | Cancellation observed | Cancelled result; no success marker or later send |

### Required data, fixtures and oracles

Bind the use-case rule and port contracts by absolute paths and sections. Use a fixed clock, synthetic order identity, deterministic receipt identifier and fresh call-recording fakes per case. Expected message fields and call order come from the approved contract, not fake implementation internals. Add deadline and access-denied cases if these inputs cross the inbound port. Reject unexpected fake calls instead of providing permissive defaults.

### Isolation and cleanup

Use in-memory state unique to each test; prohibit real network/filesystem calls. Drain or cancel spawned tasks and reset all port scripts. The cleanup oracle is zero pending tasks, unused required responses and unexpected calls; a failed assertion still runs teardown.

### Required diagrams

Require `Architecture: receipt component boundary` showing the tested inbound port, SendReceipt domain, order-store and delivery outbound ports, with test fakes clearly outside the domain; no fake-specific production abstraction. Require `Sequence: send receipt` for read, validate, deliver and marker write, including failure preventing the marker.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

Commands are **unbound**. The component owner records exact runner, feature tags, absolute working directory, report path, I/O guard and task-leak checker. Pass requires all cases and interaction assertions pass, unexpected calls 0, live I/O 0, pending tasks 0, scenario-granularity missing count 0 and exit 0. Keep unit and live evidence separate; a green fake-based run is not live verification. Bind each case to its feature and applicable tier entries.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Missing bindings block completion. Component tests join unit tests as the mutation killing suite; coverage is gated at e2e only; documentation template authoring has no runtime gate.

---

## Live test cases

Prove one outbound adapter's behavior against its real external dependency in an explicitly authorized test environment.

### Selection trigger and authorization

Select for dependency configuration, credentials, protocol or adapter changes. Bind the adapter and port by absolute source paths, dependency endpoint and version, test-account owner, access approval, cost cap and deadline. Missing authorization stops the run; do not substitute a fake and call it live.

### Dependency round-trip notebook

Illustrative object-store adapter contract; replace the operations with the project's approved port behavior.

| Step or case | Actual dependency action | Exact observable oracle |
|---|---|---|
| Positive round trip | Write synthetic bytes 00 7f ff under owned key; read them | Same 3 bytes and approved metadata; returned identifier belongs to run |
| Delete | Remove owned key; read again | Port returns not-found as specified |
| Missing access | Read with separately approved restricted identity | Access-denied port error; no fallback identity used |
| Missing object | Read unused owned key | Not-found error distinct from permission denial |
| Malformed dependency data | Store an owned object with metadata violating the bound port contract, then read through the real adapter | Controlled dependency-data error; no fabricated valid object or leaked raw metadata |
| Deadline | Exercise approved bounded-delay fault route | Timeout port error within configured deadline and tolerance |
| Cancellation | Cancel an active read | Cancelled result; no active transfer remains |

### Required data, fixtures and oracles

Use synthetic bytes, a run-specific resource prefix, permitted and restricted identities, independently computed content digest and an external listing/read to verify stored data. Bind error mapping and timeout tolerance from the port contract. Record dependency version and sanitized request identifiers; never copy credentials into reports. If the environment cannot safely produce a required fault, report that case blocked rather than passing it with a fake.

For the malformed case, first prove a valid object with the same supported metadata shape succeeds, then independently verify the malformed fixture exists before reading it. If the real dependency forbids constructing that state, use only a separately authorized dependency fault route that preserves the production adapter path; record the route and its observed response. Without either safe mechanism, the malformed live case is blocked, not replaced by a fake port or claimed covered by a not-found error.

### Isolation and cleanup

Restrict writes and deletes to the approved prefix. Track every created resource in a manifest; cancel transfers, delete owned objects and revoke temporary access in teardown. Query the real dependency to prove zero manifest resources and active transfers. Retain only sanitized evidence under its declared retention policy; cleanup failure makes the run fail.

### Required diagrams

Require `Sequence: object adapter round trip` with test caller, outbound port, production adapter, credential boundary and real dependency; show write/read/delete and permission/deadline error mapping. Require one sequence per additional dependency use case.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

The dependency owner binds exact identity preflight, live runner, resource inventory and cleanup commands with absolute working directories, environment allowlist, selectors, reports and approved cost/deadline values. Commands are **unbound** here. Pass requires verified test endpoint/account, all selected cases pass, no skipped required faults, exact byte/error assertions, spending within cap, zero owned resources/transfers and exit 0. Tag every dependency use case and negative; unit/component results cannot replace these gates.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Unavailable access, cap or fault route is a named blocker. Documentation itself has no runtime coverage/mutation gate; adopted suites keep the gates of `AGENTS.md` section 6 Code.

---

## E2E use case

Prove a user's complete outcome through the real composition root and real authorized dependencies.

### Selection trigger and journey boundary

Select for each shipped use case: draft every E2E scenario before implementation and execute it last through the real composition root and real authorized dependencies after unit, component and live scenarios exist. Record the absolute composition-root path, deployed revision, entry point, dependency versions and approved test environment. Example journey: export a personal reading list, using synthetic identity and data only.

### Journey storyboard

| Checkpoint | User action or system observation | Independent success oracle |
|---|---|---|
| Start | Sign in as test reader with two saved titles | Entry point shows exactly the two seeded titles |
| Request | Choose export once | One export job accepted and linked to the reader |
| Complete | Wait within the approved completion deadline | One completed artifact becomes available |
| Consume | Download through the normal entry point | Parsed artifact contains the two exact titles once each and no other reader's data |
| Repeat | Reload the completed job | Same completed job; no duplicate export charge or job |

### Negative companion

Run the journey as a reader with no export permission: the entry point reports denied access, no export job or artifact is created and no other reader's data is visible. Add malformed request, dependency failure, boundary, timeout and cancellation journeys from the use-case contract; link the e2e-negative-cases record rather than silently dropping failures.

### Required data, fixtures and oracles

Bind use-case policy, export format and deadline sources by absolute paths. Use two isolated synthetic readers, two titled records for the first reader and one sentinel record for the second, known expected parsed output and independent job/artifact inventory. Capture sanitized correlated entry-point, job and dependency evidence. No domain, port or dependency fake may replace a node in the tested path.

### Isolation and cleanup

Use a run-specific tenant, job prefix and artifact prefix. Cancel unfinished jobs, remove owned downloads/artifacts/jobs/data and revoke test sessions even after assertion failure. Verify zero owned active jobs, stored artifacts, local downloads and sessions; retain only declared sanitized reports. Cleanup must not remove shared fixtures.

### Required diagrams

Require `Sequence: export reading list` with user entry point, real composition root, export domain, store and artifact dependency adapters; show request, asynchronous completion, download authorization and denial before job creation. Use exact tree-node names and one sequence per use case.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

Commands are **unbound** until the e2e owner records exact launch/readiness, seed, journey, inventory, teardown and coverage commands with absolute working directories, deployed revision, selectors and report paths. Pass requires every checkpoint and negative assertion, real-dependency evidence, no skipped use cases, zero cleanup residue and exit 0. E2E alone must reach exact 100% line and exact 100% branch coverage over every architecture-assigned source file, including unloaded files counted as 0% with no rounding and no merging of other tiers. E2E has no mutation gate (`AGENTS.md` section 6 Code). Granularity reports zero missing use cases or negatives.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Missing access or measurement bindings blocks completion. This documentation template itself has no runtime coverage/mutation run.

---

## E2E negative cases

Prove safe failure and recovery for a use case through the real entry point, composition root and dependencies.

### Selection trigger

Select beside each e2e use-case record when invalid input, denied access or operational failure can reach the user. Bind that record and the approved failure policy by absolute paths. Each omitted failure mode needs a documented reason, not an empty row.

### Failure campaign: illustrative document upload

| Fault at boundary | Injection and evidence | User-visible oracle | State and recovery oracle |
|---|---|---|---|
| Positive control | Upload valid synthetic 10-byte document | Ready document opens with exact bytes | One metadata row and one object |
| Invalid input | Submit empty required title | Field error; form remains editable | Zero rows/objects; valid correction succeeds |
| Missing access | Revoke test upload permission | Denied, no sensitive details | Zero new rows/objects; no alternate identity fallback |
| Size boundary | Send limit + 1 bytes after binding the limit | Explicit too-large result | Zero completed document or orphan object |
| Malformed dependency result | Approved test dependency fault route returns invalid metadata | Controlled failure, no internal stack | Zero completed records; reconciliation handles any staging object |
| Dependency failure/timeout | Isolate owned storage route or delay beyond deadline | Bounded failure with safe retry affordance | Retry after recovery creates exactly one complete document |
| Cancellation | Cancel during owned transfer | Cancelled state, no later success | No active transfer or published partial document |

### Required data, fixtures and oracles

Supply synthetic bytes and digest, approved size/deadline values, run-owned identity and tenant, independent datastore/object inventory and fault-controller receipts proving when each fault took effect. Bind absolute entry-point, composition-root, failure-policy and fault-route paths. Use real dependencies with authorized fault controls; a port fake is not e2e evidence. Record expected staging-object policy and cleanup deadline explicitly.

### Isolation and cleanup

Limit fault routes and access changes to the run's resources. Register restoration before injection; a failed restoration stops further cases. Restore routes/access, cancel transfers, delete owned metadata and objects and verify healthy positive control again. Cleanup proves zero active faults, transfers and owned records; preexisting data remains unchanged.

### Required diagrams

Require `Sequence: upload document` showing entry point, composition root, metadata store and object adapter with each failure boundary and absence of publication. Require `State: upload recovery` with idle, transferring, ready, failed, cancelled and retry states; label cleanup and no-late-success guard.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Project-command bindings and binary gates

The e2e/fault owner binds exact baseline, injection, fault-observation, negative-runner, restoration and inventory commands with absolute working directories, case tags and evidence paths. These are **unbound**. Pass requires control succeeds before/after, every selected rejection is asserted by a runner exiting 0, expected side effects exactly match, no late completion, restored-fault count 0, residue count 0 and granularity missing count 0. Run every selected negative case inside the host E2E suite's own measurement: the host suite must still report exact 100% E2E-only line coverage and exact 100% E2E-only branch coverage over its assigned scope (unloaded files count as 0%, no rounding, no tier merging); E2E has no mutation gate; these negative cases supply failure evidence and never replace those gates.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Unknown limits or unsafe fault controls block the affected case. Runtime gates are inapplicable only to authoring this documentation template.
