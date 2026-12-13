# Template selection matrix

Use at intake and whenever scope changes to select the smallest complete artifact set. Record observed evidence, not guessed applicability. This is a selection control, not a second delivery plan.

## Selection requirements
Record absolute template-source and project-destination paths in the delivery plan. Product and architecture trees are required for code scope; choose non-code design for non-code scope. Complete all selected decisions, evidence, positive/negative scenarios and binary gates before builder handoff. Select the delivery plan and baseline, worktree, review, quality, integration, residue and session-close controls when their triggers apply. Add plan-change, E2E, mutation and rollout controls for those boundaries; controls may be completed as named sections of the single plan.

## Evidence-to-artifact map
| Observed change evidence | Required artifact | Conditional artifact | Required scenario | Required diagram |
|---|---|---|---|---|
| New/changed user capability | product tree, feature delivery | UI/UX | E2E use case | product tree, sequence |
| External HTTP API | HTTP OpenAPI | API conformance | contract/API cases | context, sequence |
| Event message | AsyncAPI | resilience | contract cases | context, sequence |
| Data persistence/change | data model | data lifecycle, migration | integrity/migration | data model/state |
| Security boundary | security, security remediation | privacy | abuse cases | context (trust boundaries), sequence (abuse path) |
| Personal data | privacy, privacy change | data lifecycle, security | privacy cases | context (recipients), data model (personal fields) |
| UI interaction | UI/UX, design-system, screen/component, accessibility, UI/UX delivery | content | interaction/accessibility, visual regression | flowchart (user tasks), state (screen states) |
| Reliability/performance | resilience/performance | operations | fault/load cases | flowchart/context |
| Production procedure | operations/runbook, release deployment | incident remediation | incident drill | flowchart (operator decisions), state (rollout) |
| GraphQL schema | GraphQL contract, API change | data model | GraphQL conformance | context, sequence |
| CLI/file interface | CLI/file-format contract, API change | migration | contract cases | context, sequence |
| Dependency version change | dependency upgrade | security remediation | compatibility and old-version recovery | architecture (consumers/ports/adapters) |
| Existing data transition | migration, data migration | privacy | migration and integrity cases | state, data model |
| Capability retirement | deprecation removal | API change, migration | old-consumer rejection and restoration | flowchart (consumer cutover) |
| Hypothesis or feasibility | research, research prototype | performance | repeatability and failed hypothesis | flowchart (experiment) |
| Documentation-only change | non-code design, documentation-only | user guide/reference capture | example and stale-source cases | context (document readers/sources) |

Load `ui-ux-pro-max` for UI work and record the relevant guidance in the experience artifacts. Protocol templates are selected by the actual boundary, not by a preference for HTTP. Resolve each artifact name to its real source under `templates/designs/` or `templates/plans/`; an absent source is a blocked selection.

## Exclusion register
| Candidate artifact | Exclusion reason | Evidence | Reviewer |
|---|---|---|---|
| <template> | <not applicable> | <fact> | <role> |

## Selection gate
| Check | Completed command | Expected result |
|---|---|---|
| Selection audit | <command checking observed-change rows against source/destination inventory> | exit 0; unmapped changes = 0; missing required artifacts = 0 |
| Destination audit | <command checking files and required fields> | exit 0; missing evidence/scenarios/gates = 0 |

Replace command placeholders with executable project commands before approval. A missing required source, unknown applicability or exclusion without evidence fails handoff. Reopen selection on a scope change and re-review affected artifacts; rollback to the previous verified selection if the proposed scope is withdrawn, preserving unrelated work.

## Diagram contract
The map specifies exact permitted kinds and intended content. All document diagrams use `docs/design/` and AGENTS section 8.4 naming, maximum 15 boxes, zoom links, SVG embeds and binary export/link/box gates. The delivery plan owns the main **plan** diagram and final Diagrams table; this control needs no separate duplicate diagram. If published as a standalone design document, add a **flowchart** of evidence → selection → exclusion → handoff and its own Diagrams table and gates.
