# Skill and artifact selection

Use at intake and whenever scope changes.
Each row of the map pairs a kind of change with one skill and one template.
When the evidence shows that change, load the row's skill and complete the template.
Several kinds of change usually apply together; take every matching row.
This table is the only selection authority.

## Selection requirements

1. Record each selected row, its evidence and the absolute destination path of every resulting artifact in the delivery plan.
2. Code scope always adds the product tree and architecture tree rows of "Any code change". Non-code scope adds the non-code design instead and loads `coding-knowledge` for it.
3. Template paths are relative to the row's skill folder, for example `coding-foundation/assets/templates/...`.
4. Rule `required` means the template is needed. Rule `at least one of: {group}` means at least one row of that group, for that evidence, is needed.
5. Every skill uses `coding-diagrams` for the diagrams its templates require. Each template's own "Required diagrams" section is the authority for its diagrams.
6. Complete all selected decisions, evidence, positive and negative scenarios and binary gates before builder handoff.

## Always

| Skill | Artifacts |
|---|---|
| `coding-planning` | `assets/templates/plans/delivery-plan.md` |
| `coding-planning` | `assets/templates/plans/selection-matrix.md` |
| `coding-planning` | `assets/templates/plans/controls/baseline.md` |
| `coding-planning` | `assets/templates/plans/controls/review-rounds.md` |
| `coding-planning` | `assets/templates/plans/controls/residue.md` |
| `coding-planning` | `assets/templates/plans/controls/session-close.md` |

## Evidence-to-artifact map

| Observed change evidence | Skill | Required artifact or scenario | Rule |
|---|---|---|---|
| Any code change | `coding-foundation` | `assets/templates/designs/documents/foundation/product-tree.md` | required |
| Any code change | `coding-foundation` | `assets/templates/designs/documents/foundation/architecture-tree.md` | required |
| Any code change | `coding-foundation` | `assets/templates/designs/documents/foundation/code-change.md` | required |
| Any code change | `coding-foundation` | `assets/templates/designs/documents/foundation/component-design.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/documents/foundation/quality-scenarios.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/documents/quality/test-strategy.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/documents/quality/test-matrix.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/documents/quality/e2e-test-design.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/documents/quality/mutation-testing.md` | required |
| Any code change | `coding-planning` | `assets/templates/plans/controls/worktree.md` | required |
| Any code change | `coding-planning` | `assets/templates/plans/controls/test-and-quality-gates.md` | required |
| Any code change | `coding-planning` | `assets/templates/plans/controls/e2e-gate.md` | required |
| Any code change | `coding-planning` | `assets/templates/plans/controls/mutation-gate.md` | required |
| Any code change | `coding-planning` | `assets/templates/plans/controls/integration.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/tiers/unit-test-cases.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/tiers/component-test-cases.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/tiers/live-test-cases.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/tiers/e2e-use-case.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/tiers/e2e-negative-cases.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/quality/mutation-killing-cases.md` | required |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/functional/feature.md` | at least one of: specification |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/functional/scenario-outline.md` | at least one of: specification |
| Any code change | `coding-quality` | `assets/templates/designs/scenarios/operations/table-driven-cases.md` | at least one of: specification |
| New or changed user capability | `coding-foundation` | `assets/templates/designs/documents/foundation/product-tree.md` | required |
| New or changed user capability | `coding-planning` | `assets/templates/plans/extensions/feature-delivery.md` | required |
| New or changed user capability | `coding-quality` | `assets/templates/designs/scenarios/tiers/e2e-use-case.md` | required |
| New or changed user capability | `coding-quality` | `assets/templates/designs/scenarios/tiers/e2e-negative-cases.md` | required |
| New or changed user capability | `coding-quality` | `assets/templates/designs/scenarios/functional/feature.md` | at least one of: specification |
| New or changed user capability | `coding-quality` | `assets/templates/designs/scenarios/functional/scenario-outline.md` | at least one of: specification |
| New or changed user capability | `coding-quality` | `assets/templates/designs/scenarios/operations/table-driven-cases.md` | at least one of: specification |
| Change to an approved plan | `coding-planning` | `assets/templates/plans/controls/plan-change.md` | required |
| Exposure or rollout change | `coding-planning` | `assets/templates/plans/controls/rollout-and-rollback.md` | required |
| External HTTP API | `coding-interfaces` | `assets/templates/designs/documents/api/http-api.openapi.yaml` | required |
| External HTTP API | `coding-interfaces` | `assets/templates/plans/extensions/api-change.md` | required |
| External HTTP API | `coding-interfaces` | `assets/templates/designs/scenarios/contracts/api-conformance-cases.md` | required |
| External HTTP API | `coding-interfaces` | `assets/templates/designs/scenarios/contracts/contract-test-cases.md` | required |
| Event message | `coding-interfaces` | `assets/templates/designs/documents/api/event-api.asyncapi.yaml` | required |
| Event message | `coding-interfaces` | `assets/templates/plans/extensions/api-change.md` | required |
| Event message | `coding-interfaces` | `assets/templates/designs/scenarios/contracts/contract-test-cases.md` | required |
| GraphQL schema | `coding-interfaces` | `assets/templates/designs/documents/api/graphql-contract.md` | required |
| GraphQL schema | `coding-interfaces` | `assets/templates/designs/documents/api/graphql-schema.graphql` | required |
| GraphQL schema | `coding-interfaces` | `assets/templates/plans/extensions/api-change.md` | required |
| GraphQL schema | `coding-interfaces` | `assets/templates/designs/scenarios/contracts/graphql-conformance-cases.md` | required |
| CLI or file interface | `coding-interfaces` | `assets/templates/designs/documents/api/cli-contract.md` | at least one of: CLI or file contract |
| CLI or file interface | `coding-interfaces` | `assets/templates/designs/documents/api/file-format-contract.md` | at least one of: CLI or file contract |
| CLI or file interface | `coding-interfaces` | `assets/templates/plans/extensions/api-change.md` | required |
| CLI or file interface | `coding-interfaces` | `assets/templates/designs/scenarios/contracts/contract-test-cases.md` | required |
| Internal port | `coding-interfaces` | `assets/templates/designs/documents/foundation/interface-contract.md` | required |
| Internal port | `coding-interfaces` | `assets/templates/designs/scenarios/contracts/contract-test-cases.md` | required |
| Data persistence | `coding-data` | `assets/templates/designs/documents/foundation/data-model.md` | required |
| Data persistence | `coding-data` | `assets/templates/designs/scenarios/data/data-integrity-cases.md` | required |
| Invariants or reconciliation without a database | `coding-data` | `assets/templates/designs/scenarios/data/data-integrity-cases.md` | required |
| Data retention or deletion | `coding-data` | `assets/templates/designs/documents/foundation/data-lifecycle.md` | required |
| Data retention or deletion | `coding-data` | `assets/templates/designs/scenarios/data/data-integrity-cases.md` | required |
| Existing data transition | `coding-data` | `assets/templates/designs/documents/governance/migration.md` | required |
| Existing data transition | `coding-data` | `assets/templates/plans/extensions/data-migration.md` | required |
| Existing data transition | `coding-data` | `assets/templates/designs/scenarios/data/migration-cases.md` | required |
| Existing data transition | `coding-data` | `assets/templates/designs/scenarios/data/data-integrity-cases.md` | required |
| Security boundary or remediation | `coding-security` | `assets/templates/designs/documents/governance/security.md` | required |
| Security boundary or remediation | `coding-security` | `assets/templates/plans/extensions/security-remediation.md` | required |
| Security boundary or remediation | `coding-security` | `assets/templates/designs/scenarios/trust/security-abuse-cases.md` | required |
| Personal data | `coding-privacy` | `assets/templates/designs/documents/governance/privacy.md` | required |
| Personal data | `coding-privacy` | `assets/templates/plans/extensions/privacy-change.md` | required |
| Personal data | `coding-data` | `assets/templates/designs/documents/foundation/data-lifecycle.md` | required |
| Personal data | `coding-privacy` | `assets/templates/designs/scenarios/trust/privacy-cases.md` | required |
| UI interaction | `coding-experience` | `assets/templates/designs/documents/experience/ui-ux-design.md` | required |
| UI interaction | `coding-experience` | `assets/templates/designs/documents/experience/design-system.md` | required |
| UI interaction | `coding-experience` | `assets/templates/designs/documents/experience/accessibility.md` | required |
| UI interaction | `coding-experience` | `assets/templates/plans/extensions/ui-ux-delivery.md` | required |
| UI interaction | `coding-experience` | `assets/templates/designs/documents/experience/screen-spec.md` | at least one of: screen or component |
| UI interaction | `coding-experience` | `assets/templates/designs/documents/experience/component-spec.md` | at least one of: screen or component |
| UI interaction | `coding-experience` | `assets/templates/designs/scenarios/experience/ui-interaction-cases.md` | required |
| UI interaction | `coding-experience` | `assets/templates/designs/scenarios/experience/accessibility-cases.md` | required |
| UI interaction | `coding-experience` | `assets/templates/designs/scenarios/experience/visual-regression-cases.md` | required |
| Reusable UI component | `coding-experience` | `assets/templates/designs/documents/experience/component-spec.md` | required |
| Reusable UI component | `coding-experience` | `assets/templates/designs/scenarios/experience/ui-interaction-cases.md` | required |
| Reusable UI component | `coding-experience` | `assets/templates/designs/scenarios/experience/accessibility-cases.md` | required |
| Interface copy | `coding-experience` | `assets/templates/designs/documents/experience/content-design.md` | required |
| Interface copy | `coding-experience` | `assets/templates/designs/scenarios/experience/accessibility-cases.md` | required |
| Visual change | `coding-experience` | `assets/templates/designs/documents/experience/screen-spec.md` | at least one of: screen or component |
| Visual change | `coding-experience` | `assets/templates/designs/documents/experience/component-spec.md` | at least one of: screen or component |
| Visual change | `coding-experience` | `assets/templates/designs/scenarios/experience/visual-regression-cases.md` | required |
| Design tokens | `coding-experience` | `assets/templates/designs/documents/experience/design-system.md` | required |
| Design tokens | `coding-experience` | `assets/templates/designs/scenarios/experience/visual-regression-cases.md` | required |
| Reliability | `coding-reliability` | `assets/templates/designs/documents/quality/resilience.md` | required |
| Reliability | `coding-reliability` | `assets/templates/plans/extensions/resilience-change.md` | required |
| Reliability | `coding-reliability` | `assets/templates/designs/scenarios/quality/resilience-cases.md` | required |
| Performance | `coding-reliability` | `assets/templates/designs/documents/quality/performance.md` | required |
| Performance | `coding-reliability` | `assets/templates/plans/extensions/performance-change.md` | required |
| Performance | `coding-reliability` | `assets/templates/designs/scenarios/quality/performance-cases.md` | required |
| Production procedure | `coding-operations` | `assets/templates/designs/documents/operations/operations.md` | required |
| Production procedure | `coding-operations` | `assets/templates/designs/documents/operations/operator-runbook.md` | required |
| Production procedure | `coding-operations` | `assets/templates/plans/extensions/release-deployment.md` | required |
| Production procedure | `coding-operations` | `assets/templates/designs/scenarios/operations/incident-drill-cases.md` | required |
| Release | `coding-operations` | `assets/templates/plans/extensions/release-deployment.md` | required |
| Release | `coding-operations` | `assets/templates/designs/documents/operations/release-notes.md` | required |
| Release | `coding-planning` | `assets/templates/plans/controls/rollout-and-rollback.md` | required |
| Release | `coding-operations` | `assets/templates/designs/scenarios/operations/incident-drill-cases.md` | required |
| Incident | `coding-operations` | `assets/templates/designs/documents/operations/incident-postmortem.md` | required |
| Incident | `coding-operations` | `assets/templates/plans/extensions/incident-remediation.md` | required |
| Incident | `coding-operations` | `assets/templates/designs/scenarios/operations/incident-drill-cases.md` | required |
| Defect root cause | `coding-operations` | `assets/templates/designs/documents/operations/issue-root-cause.md` | required |
| Dependency version change | `coding-upgrades` | `assets/templates/plans/extensions/dependency-upgrade.md` | required |
| Capability retirement | `coding-upgrades` | `assets/templates/plans/extensions/deprecation-removal.md` | required |
| Hypothesis or feasibility | `coding-knowledge` | `assets/templates/designs/documents/knowledge/research.md` | required |
| Hypothesis or feasibility | `coding-knowledge` | `assets/templates/plans/extensions/research-prototype.md` | required |
| Architecture decision | `coding-decisions` | `assets/templates/designs/documents/governance/adr.md` | required |
| Proposal needing review | `coding-decisions` | `assets/templates/designs/documents/governance/rfc.md` | required |
| Documentation-only change | `coding-knowledge` | `assets/templates/designs/documents/foundation/non-code-design.md` | required |
| Documentation-only change | `coding-knowledge` | `assets/templates/plans/extensions/documentation-only.md` | required |
| README, user guide or contributing guide | `coding-knowledge` | `assets/templates/designs/documents/knowledge/readme.md` | at least one of: reader document |
| README, user guide or contributing guide | `coding-knowledge` | `assets/templates/designs/documents/knowledge/user-guide.md` | at least one of: reader document |
| README, user guide or contributing guide | `coding-knowledge` | `assets/templates/designs/documents/knowledge/contributing.md` | at least one of: reader document |
| Captured external reference | `coding-knowledge` | `assets/templates/designs/documents/knowledge/reference-capture.md` | required |
| Session record | `coding-knowledge` | `assets/templates/designs/documents/knowledge/session-record.md` | required |
| Harness retrospective | `coding-retrospective` | `assets/templates/designs/documents/knowledge/retrospective-report.md` | required |

Load `ui-ux-pro-max` for UI work, `plannotator` for review rounds and `coding-diagrams` for diagrams. Unknown applicability blocks selection until it is resolved with evidence.

## Exclusion register

| Candidate artifact | Exclusion reason | Evidence | Reviewer |
|---|---|---|---|
| {template path} | {why it is not applicable} | {fact} | {role} |

## Selection gate

| Check | Completed command | Expected result |
|---|---|---|
| Selection audit | {command checking observed-change rows against the source and destination inventory} | exit 0; unmapped changes = 0; missing required artifacts = 0 |
| Destination audit | {command checking files and required fields} | exit 0; missing evidence, scenarios or gates = 0 |

Replace command placeholders with executable project commands before approval.
A missing required source, unknown applicability or exclusion without evidence fails handoff.
Reopen selection on a scope change and re-review affected artifacts.
If the proposed scope is withdrawn, roll back to the previous verified selection and preserve unrelated work.

## Required diagrams

The delivery plan owns the main **plan** diagram and the final Diagrams table; this control needs no diagram of its own.
If it is published as a standalone design document, add a **flowchart** of evidence → selection → exclusion → handoff, with its own Diagrams table and gates (AGENTS section 8.4 Diagrams).
