# Data model

## Scope and source of truth

Name the bounded context, authoritative store, readers, and writers.

## Entity dictionary

| Entity | Meaning | Primary key | Lifecycle owner |
|---|---|---|---|
| <entity> | <business fact> | <key> | <owner> |

## Attribute definitions

| Entity.attribute | Type | Nullability | Domain | Default | Classification |
|---|---|---|---|---|---|
| <attribute> | <type> | <yes/no> | <rule> | <value> | <public/internal/PII> |

## Relationships and cardinality

| From | Relationship | To | Cardinality | Delete/update rule |
|---|---|---|---|---|
| <entity> | <verb> | <entity> | <1:1/1:n/n:m> | <rule> |

## Integrity and normalization

State unique, check, foreign-key, transaction, and normalization constraints.

## Query and index obligations

| Query | Access path | Index | Consistency need | Limit |
|---|---|---|---|---|
| <query> | <path> | <index> | <level> | <bound> |

## Required diagrams

Create a data-model diagram showing entities, keys, cardinalities, and ownership. Export its SVG beside the document.
