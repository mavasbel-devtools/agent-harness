# Migration cases

Prove a version transition preserves data and has a tested recovery boundary before any production cutover.

## Selection trigger

Select for schema, file-format or stored-data version changes. Record source version, target version, compatibility window, irreversible point and data owner. This example splits a legacy address into structured fields; its policy requires approval before use.

## Rehearsal manifest

| Stage | Fixture or action | Positive oracle | Negative/recovery oracle |
|---|---|---|---|
| Snapshot | Three synthetic addresses: ordinary, empty, ambiguous | Source count 3 and recorded content digest | Unreadable backup stops before writes |
| Expand | Add target fields without removing legacy field | Old reader still reads all three originals | Old reader failure blocks backfill |
| Backfill | Parse ordinary; preserve empty; quarantine ambiguous | 1 converted, 1 empty, 1 quarantined; totals reconcile to 3 | Ambiguous value is retained verbatim, never guessed |
| Resume | Interrupt after first checkpoint, then restart | Same final rows and checksums as uninterrupted run | Replay creates zero duplicate rows |
| Cutover | Switch reader only after quarantine resolved | Approved target-reader results match expected records | Unresolved quarantine prevents cutover |
| Recovery | Restore snapshot before destructive contraction | Source digest and count match snapshot exactly | After contraction, use approved restore path, not an assumed reverse migration |

## Baseline, forward and rollback comparison

Before migration, retain a baseline manifest containing source version, schema digest, row counts, content digest and old-reader outputs for every fixture. After forward migration, compare against independently authored target records: every source identifier accounted for exactly once, with converted/empty/quarantined totals reconciling to the baseline count. Include a malformed source record and a partial checkpoint so a forward run cannot quietly discard unconvertible data.

Rehearse rollback before contraction by restoring the legacy reader and the approved reversible schema/data state; compare its outputs, counts and digest to the baseline. After contraction, rollback means the explicitly approved snapshot restore procedure, including reconciliation of writes made after the snapshot. If those writes cannot be recovered within the approved loss objective, rollback fails and cutover is blocked. Run the forward transition again from the recovered baseline to prove recovery leaves a usable starting state, not merely matching metadata.

## Required data, fixtures and oracles

Bind the approved transformation specification, old/new schema and reader versions by absolute paths. Supply immutable source fixtures, expected target records, malformed/oversized encodings if allowed by the source, a snapshot digest, checkpoint manifest and independent reconciliation query. Record backup restore time against the approved recovery objective; the objective is unbound until the data owner supplies it.

## Isolation and cleanup

Rehearse only in a disposable, access-isolated copy using synthetic data. Fence writers at the documented cutover step and restore the original traffic setting during teardown. Delete run-owned copies and backups only after evidence retention is approved; query zero remaining rehearsal resources and prove normal writer configuration restored. Never delete a preexisting backup.

## Required diagrams

Require `State: address migration` with legacy, expanded, backfilling, quarantined, ready, cutover and contracted states; label checkpoints, cutover guard and restore-only boundary. Require `Data model: address versions` showing old/new fields, identifier preservation and quarantine linkage. Apply AGENTS.md section 8.4: timestamped source/SVG pairs in docs/design, main document basename and supplementary kind/scope names, one diagram per file, at most 15 boxes, unchanged tree names, zoom links and once-only embeds. Finish with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The migration owner must bind exact backup/restore, migration/resume, old/new reader verification, reconciliation and cleanup commands, absolute working directories and evidence locations. These are **unbound**, not shell instructions. Pass requires zero unexplained row differences, zero duplicates or lost originals, matching restored digest, compatible readers during the window, unresolved quarantine blocking cutover, recovery within the approved objective, and zero owned residue; verification commands exit 0. A negative test passes only when its expected rejection is asserted by a successful test runner.

Bind section 8.4 export freshness/source-count command (count 1), target checks (exit 0) and box check (`ok`). Unknown loss policy, recovery objective or bindings block execution. Documentation template authoring has no runtime coverage/mutation gate; adopted migration code keeps applicable tier gates and scenario tags.
