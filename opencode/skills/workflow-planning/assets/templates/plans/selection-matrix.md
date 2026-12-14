# Skill and artifact selection

Use at intake and whenever scope changes. Each row is a kind of change. When the evidence shows that change, load the row's skill and complete its artifacts. Several rows usually apply together; take all of them. This table is the only selection authority.

## Selection requirements
Record each selected row, its evidence and the absolute destination path of every resulting artifact in the delivery plan. Code scope always adds product tree and architecture tree; non-code scope adds non-code design instead. Every skill uses `workflow-diagrams` for the diagrams its templates require. Each template's own "Required diagrams" section is the authority for its diagrams. Complete all selected decisions, evidence, positive and negative scenarios and binary gates before builder handoff.

## Always

| Skill | Artifacts |
|---|---|
| `workflow-planning` | delivery plan, this selection, baseline, review rounds, residue and session-close controls |

## Evidence-to-artifact map

| Observed change evidence | Skill | Required artifacts | Required scenarios |
|---|---|---|---|
| Any code change | `workflow-foundation`, `workflow-quality` | product tree, architecture tree, code change, component design, quality scenarios, test strategy, test matrix, E2E test design, mutation testing; worktree, test-and-quality, E2E, mutation and integration controls | unit, component, live, E2E use case, E2E negatives, mutation-killing; at least one of feature, scenario outline or table cases |
| New or changed user capability | `workflow-foundation`, `workflow-quality` | product tree, feature delivery | E2E use case, E2E negatives; at least one of feature, scenario outline or table cases |
| Change to an approved plan | `workflow-planning` | plan-change control | — |
| Exposure or rollout change | `workflow-planning` | rollout-and-rollback control | — |
| External HTTP API | `workflow-interfaces` | HTTP OpenAPI, API change | API conformance, contract cases |
| Event message | `workflow-interfaces` | AsyncAPI, API change | contract cases |
| GraphQL schema | `workflow-interfaces` | GraphQL contract and schema, API change | GraphQL conformance |
| CLI or file interface | `workflow-interfaces` | CLI contract or file-format contract (at least one), API change | contract cases |
| Internal port | `workflow-interfaces` | interface contract | contract cases |
| Data persistence | `workflow-data` | data model | data integrity |
| Invariants or reconciliation without a database | `workflow-data` | — | data integrity |
| Data retention or deletion | `workflow-data` | data lifecycle | data integrity |
| Existing data transition | `workflow-data` | migration, data migration | migration, data integrity |
| Security boundary or remediation | `workflow-security` | security, security remediation | security abuse |
| Personal data | `workflow-privacy`, `workflow-data` | privacy, privacy change, data lifecycle | privacy cases |
| UI interaction | `workflow-experience` | UI/UX, design system, accessibility, UI/UX delivery; screen or component spec (at least one) | UI interaction, accessibility, visual regression |
| Reusable UI component | `workflow-experience` | component spec | UI interaction, accessibility |
| Interface copy | `workflow-experience` | content design | accessibility |
| Visual change | `workflow-experience` | screen or component spec (at least one) | visual regression |
| Design tokens | `workflow-experience` | design system | visual regression |
| Reliability | `workflow-reliability` | resilience, resilience change | resilience cases |
| Performance | `workflow-reliability` | performance, performance change | performance cases |
| Production procedure | `workflow-operations` | operations, operator runbook, release deployment | incident drill |
| Release | `workflow-operations` | release deployment, release notes, rollout-and-rollback control | incident drill |
| Incident | `workflow-operations` | incident postmortem, incident remediation | incident drill |
| Defect root cause | `workflow-operations` | issue root cause | — |
| Dependency version change | `workflow-evolution` | dependency upgrade | — |
| Capability retirement | `workflow-evolution` | deprecation removal | — |
| Hypothesis or feasibility | `workflow-knowledge` | research, research prototype | — |
| Architecture decision | `workflow-decisions` | ADR | — |
| Proposal needing review | `workflow-decisions` | RFC | — |
| Documentation-only change | `workflow-knowledge` | non-code design, documentation-only | — |
| README, user guide, contributing guide | `workflow-knowledge` | the matching document | — |
| Captured external reference | `workflow-knowledge` | reference capture | — |
| Session record | `workflow-knowledge` | session record | — |

Load `ui-ux-pro-max` for UI work, `plannotator` for review rounds and `drawio-design` for diagrams. Each artifact name resolves to the template of the same name under its skill's `assets/templates/`. Unknown applicability blocks selection until it is resolved with evidence.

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
The delivery plan owns the main **plan** diagram and final Diagrams table; this control needs no separate duplicate diagram. If published as a standalone design document, add a **flowchart** of evidence → selection → exclusion → handoff and its own Diagrams table and gates (AGENTS section 8.4).
