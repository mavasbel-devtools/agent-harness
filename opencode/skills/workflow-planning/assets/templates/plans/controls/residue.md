# Residue control

Use before handoff/closure and after temporary tool or test work. Enumerate deliverables, scratch, caches, generated reports, configuration changes and worktree artifacts without deleting foreign work.

## Artifact ledger
| Absolute path | Origin | State | Retention reason | Cleanup proof |
|---|---|---|---|---|
| <path> | this session / foreign | retained / deleted | <reason> | `<command> → 0` |

## Owned deletion
The main session deletes only explicit absolute owned paths after verifying recorded origin; a marker alone is not proof of ownership. Never use a broad glob. Follow AGENTS section 3 and the planner's Residue steps for the specific session-file/draft-plan exceptions. Record `stat -f '%SB %Sm' <path>` for pre-existing/uncertain-origin items and leave them untouched. Every retained item needs a path and reason in the plan's Retained table.

## Classification gate
`<artifact-inventory-comparison>` → exit `0`, unclassified created/changed paths `0`; for each deletion `test ! -e <absolute path>` → exit `0`. Record concrete inventory command, outputs and green/total. Compare restored configuration and source/installed state where touched.

## Required diagram
Create a **state** diagram: discovered → owned/foreign/unknown → retained or authorized deletion → verified, with failure/hold. Source/SVG live in `docs/design/`; use AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
Unknown origin, denied deletion, missing retained evidence or a leaked cache is a negative case and prevents clean closure. Recovery retains and reports the item rather than broadening deletion. Before irreversible deletion name backups and a restoration command if recovery is required; otherwise explicitly state that deletion is irreversible and obtain authorization. If restoration is used, prove restored contents match their recorded source; never claim a deleted artifact can be recovered without evidence.
