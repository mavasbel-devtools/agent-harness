# Data model

Define persisted facts and the constraints that keep them correct.

## Persistence trigger and authority

Select for new or changed persisted structures, relationships, queries, or consistency rules. Name bounded context, authoritative store, readers/writers, ownership, existing schema evidence, and exclusions. Link lifecycle, privacy, and migration designs when their triggers apply.

## Entity dictionary

| Entity | Business meaning | Primary key | Lifecycle owner |
|---|---|---|---|
| <entity> | <fact> | <key and generation> | <owner> |

## Attribute domains

| Entity.attribute | Type/unit | Nullability | Domain/check | Default and source | Classification |
|---|---|---|---|---|---|
| <field> | <type/unit> | <rule> | <range/format> | <value or no default> | <data class> |

## Relationships and transactions

Record source/target keys, minimum/maximum cardinality, uniqueness, foreign-key enforcement, update/delete rules, normalization decisions, and transaction boundaries. Explain concurrent-write conflict detection and the consistency required by each invariant.

## Query obligations

| Query/use case | Access path/index | Dataset scale evidence | Ordering/pagination | Consistency | Bound |
|---|---|---|---|---|---|
| <query> | <index or justified scan> | <measurement> | <stable rule> | <level> | <limit> |

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **data model** diagram with entities, keys, cardinalities, and ownership. Add a **state** diagram when persisted status constrains updates. Use AGENTS.md section 8.4 for source/export, naming, embeds, links, inventory, and gates.

## Integrity gates

Bind schema validation, integrity fixtures, concurrent-write tests, and query-plan checks to real project commands; record absolute working directory, exact command, definition path:line, dataset, and expected exit/output. Require exit 0, zero violated constraints, and query bounds met on the declared dataset. Missing commands block execution until implemented. Run and record section 8.4 diagram gates.

## Negative requirements

Reject duplicate keys, orphan references, invalid nulls/domains, lost updates, oversized values, unauthorized writers, and partial transaction effects. Do not treat application-only validation as store enforcement without evidence. Retain schema/query evidence, unresolved owners, review verdict, and the final Diagrams table.
