# Closure control

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

## Integration control

Use after a green final gate to present merge or pull-request options. Only the main session integrates after the user's choice; do not assume the target branch is named `main`.

### Integration decision
| Method | Source branch | Target | Commit/PR | Approval | Rollback point |
|---|---|---|---|---|---|
| merge / PR | {branch} | {verified target ref} | {id} | {user choice source} | {commit/tag} |

### Pre-integration proof
Record clean worktree, final gate results, changed-path inventory, and no unrelated modifications.

### Post-integration proof
Run the whole gate on the target, verify installed artifacts where applicable, and record the exact target HEAD.

### Conflict and rollback handling
Record exact integration commands, protected/unrelated paths, before/after HEAD, installation/configuration changes and inverse commands. Conflict, dirty target, missing user choice or post-integration failure stops promotion. Main session resolves or aborts only the owned integration after authorization; do not reset foreign work. For an already shared commit, propose an explicit revert/recovery action and get authorization. Re-run the target Whole gate and source/installed/configuration checks after recovery; a PR is not a claim of merged target verification.

### Required diagrams

In a plan, the integration steps (source verification → user choice → merge or pull request → target gate, with rollback or hold) run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw the same path as a **flowchart**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
`{pre-integration-check}` → exit `0`, unrelated/ambiguous changes `0`, final gates green; `{choice-check}` → exit `0`, recorded user choice matches action. Run each target Whole-gate command with its recorded expected exit/output; `{target-identity-check}` → exit `0`, HEAD equals recorded target result. Record green/total; missing access or any new failure blocks closure.

---

## Residue control

Use before handoff/closure and after temporary tool or test work. Enumerate deliverables, scratch, caches, generated reports, configuration changes and worktree artifacts without deleting foreign work.

### Artifact ledger
| Absolute path | Origin | State | Retention reason | Cleanup proof |
|---|---|---|---|---|
| {path} | this session / foreign | retained / deleted | {reason} | `{command} → 0` |

### Owned deletion
1. Main deletes residue as `AGENTS.md` section 3.3 Scratch and residue states; the only exceptions for items that predate the work are in `coding-planner.md` "Residue steps".
2. Delete an owned path only after its recorded origin is verified; a marker alone does not prove ownership.
3. An item of unknown origin stays untouched and is reported with its `stat` output.
4. Every retained item has its absolute path and reason in the plan's Retained table.

### Classification gate
`{artifact-inventory-comparison}` → exit `0`, unclassified created/changed paths `0`; for each deletion `test ! -e {absolute path}` → exit `0`. Record concrete inventory command, outputs and green/total. Compare restored configuration and source/installed state where touched.

### Required diagrams

In a plan, the residue steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram: discovered → owned, foreign or unknown → retained or authorized deletion → verified, with the failure hold.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
Unknown origin, denied deletion, missing retained evidence or a leaked cache is a negative case and prevents clean closure. Recovery retains and reports the item rather than broadening deletion. Before irreversible deletion name backups and a restoration command if recovery is required; otherwise explicitly state that deletion is irreversible and obtain authorization. If restoration is used, prove restored contents match their recorded source; never claim a deleted artifact can be recovered without evidence.

---

## Session-close control

Use at completion or a blocked handover. Close only from the final verified state; unresolved gates remain explicitly blocked, not done.

### Final status
| Field | Value |
|---|---|
| Objective | {result} |
| Steps done / total | {n}/{n} |
| Final gate | {command and result} |
| Integration | {commit or none} |
| Open work | {explicit list} |

### Path inventory
List every created, changed, deleted, retained, and scratch path by absolute path.

### Handover
State the exact next action, blocking evidence, and responsible role.

### Closure requirements
Update the existing session record Status with phase, progress, current step, last gate, every changed path, open review rounds/whose turn, open questions and plan path. Include final gate result, Retained items and all open work. Link baseline, affected-step and final evidence rather than repeating their facts. Record integration as none when not authorized. Main session owns this record and the final gate.

### Required diagrams

In a plan, the session-close steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone handover document, draw a **flowchart**: completed or blocked → next owner → resumed or closed.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Gate
`{record-status-validator}` → exit `0`, missing/duplicate status fields `0`, inconsistent steps/paths `0`; `{git-and-residue-comparison}` → exit `0`, unclassified changes `0`; each final gate matches the delivery plan's binary expectation. Replace commands and record green/total. Negative cases are a stale final gate, missing retained item, open review hidden as approved or integration mismatch. On failure keep the record open/blocked and restore its last evidence-backed status; re-run affected checks before closure. This administrative rollback must not undo delivered code or user work.
