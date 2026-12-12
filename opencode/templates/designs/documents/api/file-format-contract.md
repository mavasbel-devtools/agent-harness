# File format contract

Specify a persistent or exchanged file format.

## Format grammar

| Element | Encoding | Cardinality | Validation | Compatibility |
|---|---|---|---|---|
| <element> | <charset> | <count> | <rule> | <version rule> |

## Corruption handling

Define checksum, partial-write behavior, malformed input diagnostics, and recovery.

## Traceability

| Source | Requirement or evidence | Owner | Review date |
|---|---|---|---|
| <source> | <fact> | <owner> | <date> |

## Completion gate

`<command or review>` must prove `<observable result>`; otherwise return to the owning artifact.
