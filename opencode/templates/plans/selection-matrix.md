# Template selection matrix

Select only templates whose trigger is true. The delivery plan and applicable scenario templates are mandatory for every implementation change.

| Trigger | Required templates | Destination | Completion evidence |
|---|---|---|---|
| Any implementation change | `delivery-plan`, `product-tree`, `architecture-tree`, tier scenarios, baseline, integration, residue | `docs/` | approved scope and green gates |
| HTTP, event, CLI, file, or GraphQL API | `interface-contract` plus matching API and conformance templates | `docs/design/` | parsed contract and conformance scenarios |
| Persistent data or migration | `data-model`, `data-lifecycle`, migration and integrity cases | `docs/design/` | state transitions and rollback proof |
| UI change | `ui-ux-design`, screen/component specs, accessibility and interaction cases | `docs/design/` | accessibility and visual evidence |
| Security or privacy impact | security/privacy document plus abuse cases | `docs/design/` | threat and data-handling evidence |
| Release or incident | operations/runbook/release or incident/root-cause template | `docs/` | operational rehearsal or incident record |
