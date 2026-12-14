# E2E use case

Prove a user's complete outcome through the real composition root and real authorized dependencies.

## Selection trigger and journey boundary

Select for each shipped use case after its unit, component and live scenarios exist. Record the absolute composition-root path, deployed revision, entry point, dependency versions and approved test environment. Example journey: export a personal reading list, using synthetic identity and data only.

## Journey storyboard

| Checkpoint | User action or system observation | Independent success oracle |
|---|---|---|
| Start | Sign in as test reader with two saved titles | Entry point shows exactly the two seeded titles |
| Request | Choose export once | One export job accepted and linked to the reader |
| Complete | Wait within the approved completion deadline | One completed artifact becomes available |
| Consume | Download through the normal entry point | Parsed artifact contains the two exact titles once each and no other reader's data |
| Repeat | Reload the completed job | Same completed job; no duplicate export charge or job |

## Negative companion

Run the journey as a reader with no export permission: the entry point reports denied access, no export job or artifact is created and no other reader's data is visible. Add malformed request, dependency failure, boundary, timeout and cancellation journeys from the use-case contract; link the e2e-negative-cases record rather than silently dropping failures.

## Required data, fixtures and oracles

Bind use-case policy, export format and deadline sources by absolute paths. Use two isolated synthetic readers, two titled records for the first reader and one sentinel record for the second, known expected parsed output and independent job/artifact inventory. Capture sanitized correlated entry-point, job and dependency evidence. No domain, port or dependency fake may replace a node in the tested path.

## Isolation and cleanup

Use a run-specific tenant, job prefix and artifact prefix. Cancel unfinished jobs, remove owned downloads/artifacts/jobs/data and revoke test sessions even after assertion failure. Verify zero owned active jobs, stored artifacts, local downloads and sessions; retain only declared sanitized reports. Cleanup must not remove shared fixtures.

## Required diagrams

Require `Sequence: export reading list` with user entry point, real composition root, export domain, store and artifact dependency adapters; show request, asynchronous completion, download authorization and denial before job creation. Use exact tree-node names and one sequence per use case. Follow AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, main/supplementary names, 15-box limit, zoom links and once-only embeds. End with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

Commands are **unbound** until the e2e owner records exact launch/readiness, seed, journey, inventory, teardown, coverage and mutation commands with absolute working directories, deployed revision, selectors and report paths. Pass requires every checkpoint and negative assertion, real-dependency evidence, no skipped use cases, zero cleanup residue and exit 0. E2E alone must reach exact 100% line and exact 100% branch coverage over every architecture-assigned source file, including unloaded files counted as 0% with no rounding and no merging of other tiers, and an exact 100% E2E-only mutation score: (killed + timeout) / (killed + timeout + survived + no coverage), with inline proof for equivalent exclusions and a reported nonempty scope. Granularity reports zero missing use cases or negatives.

Bind concrete section 8.4 checks: fresh export/source count 1, target checks exit 0, box check `ok`. Missing access or measurement bindings blocks completion. This documentation template itself has no runtime coverage/mutation run.
