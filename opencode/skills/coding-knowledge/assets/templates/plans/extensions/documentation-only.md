# Documentation-only plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select when deliverables change documentation without runtime behavior. Record why code test, coverage and mutation gates are meaningless; executable examples and diagram validation remain applicable.

## Accuracy ledger

| Claim | Authoritative source | Changed document | Validation |
|---|---|---|---|

## Reader task and publication boundary
| Reader | Task to complete | Document/section (absolute) | Preserved guidance | Publication target/version | Reviewer |
|---|---|---|---|---|---|
| {audience} | {observable result} | {path/heading} | {unaffected tasks} | {target} | {owner} |

## Claim and source-version records
| Exact claim/location | Authoritative source/version | Retrieval date and captured digest | Verified command or source lines | Decision/correction |
|---|---|---|---|---|
| {instruction or factual claim} | {dated URL/absolute path} | {reference evidence} | {command/output or path:line} | {supported/rewrite/blocked} |

Keep fetched-source digests in reference evidence, not the plan's approval content. Link to an existing authority rather than creating a competing definition.

## Executable example cards
Complete one card for each runnable example, including its documented failure path.

| Example field | Completed value |
|---|---|
| Reader preconditions | {tool/source version, access and working directory} |
| Setup and isolated inputs | {commands; absolute scratch paths; cache settings} |
| Example command | {exact documented command} |
| Expected successful output | {exit code and exact output or explicit variable fields} |
| Failure stimulus | {e.g. missing input file} |
| Expected failure output | {nonzero exit/status and documented error; unchanged state} |
| Observed successful/failed runs | {absolute reports with versions} |
| Restoration | {owned fixture/configuration cleanup command and verification} |

## Accuracy failures and corrections
| Broken/stale instruction | Reader consequence | Evidence | Corrected authoritative section | Recheck command/result |
|---|---|---|---|---|
| {obsolete option or broken anchor} | {task failure} | {reproduction} | {path/heading} | {command → exit 0; failures 0} |

Bind source verification, editing, review and publication to delivery-plan Step contracts. Unavailable credentials block example validation; inspection alone is not a successful run.

## Documentation publication checks
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Accuracy and links | {claim/source and link checker} | exit 0; unsupported claims/broken links = 0 |
| Runnable examples | {isolated example commands} | exit 0; output equals documented result; environment restored |
| Scope preservation | {changed-path and generated-output comparison} | exit 0; runtime/source/configuration changes outside docs scope = 0 |

Save source digests in reference evidence (not a plan digest field), output paths and green/total.

## Required diagrams

The delivery plan requires its main **plan** diagram. Standalone design documents also require a **context** diagram showing audience, document and authoritative sources, with a **flowchart** for an actionable procedure if needed.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Published-version withdrawal
| Prior owned version | Affected publication/copies | Main-session reversal command | Reader correction notice | Restored link/example proof |
|---|---|---|---|---|
| {version/source} | {targets} | {command} | {owner/channel or none with reason} | {commands/results} |

Check stale version guidance, missing source, broken anchor and an example's failure output. Block publication on inaccurate or unverifiable instructions. Name the prior owned document version, main-session publication rollback command and link/example revalidation. Restore only the changed owned text or publication artifact; preserve unrelated documentation edits and report any already distributed copies requiring correction.
