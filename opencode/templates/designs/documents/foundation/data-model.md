# Data model

Define the system’s facts, identity, relations, and integrity rules.

## Entities

| Entity | Identifier | Attributes | Relationships | Integrity constraint |
|---|---|---|---|---|
| <entity> | <key> | <fields> | <links> | <rule> |

## Ownership

Identify the source of truth and allowed writers for every fact.

## Traceability

| Source | Requirement or evidence | Owner | Review date |
|---|---|---|---|
| <source> | <fact> | <owner> | <date> |

## Completion gate

`<command or review>` must prove `<observable result>`; otherwise return to the owning artifact.
