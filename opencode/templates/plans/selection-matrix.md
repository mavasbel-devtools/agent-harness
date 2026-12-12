# Template selection matrix

Select only templates whose trigger is true. Every implementation change selects the delivery plan, applicable foundation design, and applicable positive/negative scenarios.

| Change evidence | Select | Required outcome |
|---|---|---|
| New or changed user capability | product tree, architecture tree, component/code design, functional and tier scenarios | behavior, module ownership, and all applicable test tiers |
| Persistent information or migration | data model, lifecycle, migration extension, integrity/migration scenarios | identity, integrity, retention, cutover, rollback |
| HTTP API | `http-api.openapi.yaml`, interface contract, API conformance cases, API-change extension | machine-readable contract, errors, security, compatibility |
| Event API | `event-api.asyncapi.yaml`, interface contract, API conformance cases | channel, producer/consumer, message schema, ordering/idempotency |
| GraphQL API | schema, GraphQL contract, GraphQL conformance cases | field policy, nullability, complexity, evolution |
| CLI or file format | matching contract and contract cases | grammar/schema, diagnostics, compatibility, malformed input behavior |
| UI work | UI/UX, design system, screen/component, accessibility, content, interaction/visual cases | user flows, semantic UI, WCAG evidence |
| Security or privacy effect | security/privacy design and trust cases | threats/data processing, mitigations, residual risk |
| Performance or resilience effect | performance/resilience design and quality cases | workload/fault model and measured threshold |
| Release, operations, or incident | operations/runbook/release or incident/root-cause templates | SLO/alert/runbook or learning/action record |
| Architectural decision | ADR; RFC when consensus is required | alternatives, rationale, consequences, confirmation |

## Traceability

| Source | Requirement or evidence | Owner | Review date |
|---|---|---|---|
| <source> | <fact> | <owner> | <date> |

## Completion gate

`<review>` must prove every selected trigger has its required outcome.
