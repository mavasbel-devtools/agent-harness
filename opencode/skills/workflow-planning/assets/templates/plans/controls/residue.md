# Residue control

Use before handoff/closure and after temporary tool or test work. Enumerate deliverables, scratch, caches, generated reports, configuration changes and worktree artifacts without deleting foreign work.

## Artifact ledger
| Absolute path | Origin | State | Retention reason | Cleanup proof |
|---|---|---|---|---|
| {path} | this session / foreign | retained / deleted | {reason} | `{command} → 0` |

## Owned deletion
1. Main deletes residue as `AGENTS.md` section 3.3 Scratch and residue states; the only exceptions for items that predate the work are in `workflow-planner.md` "Residue steps".
2. Delete an owned path only after its recorded origin is verified; a marker alone does not prove ownership.
3. An item of unknown origin stays untouched and is reported with its `stat` output.
4. Every retained item has its absolute path and reason in the plan's Retained table.

## Classification gate
`{artifact-inventory-comparison}` → exit `0`, unclassified created/changed paths `0`; for each deletion `test ! -e {absolute path}` → exit `0`. Record concrete inventory command, outputs and green/total. Compare restored configuration and source/installed state where touched.

## Required diagrams

In a plan, this control adds the stage **residue** to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram: discovered → owned, foreign or unknown → retained or authorized deletion → verified, with the failure hold.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
Unknown origin, denied deletion, missing retained evidence or a leaked cache is a negative case and prevents clean closure. Recovery retains and reports the item rather than broadening deletion. Before irreversible deletion name backups and a restoration command if recovery is required; otherwise explicitly state that deletion is irreversible and obtain authorization. If restoration is used, prove restored contents match their recorded source; never claim a deleted artifact can be recovered without evidence.
