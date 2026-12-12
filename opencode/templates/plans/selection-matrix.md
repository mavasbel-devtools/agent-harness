# Template selection matrix

## Selection trigger

Use this matrix before creating any project artifact. Select only templates whose evidence is present; record `none` and a reason for every excluded conditional template.

## Change evidence

| Evidence | Mandatory artifacts |
|---|---|
| <change evidence> | <templates> |

## Mandatory and conditional artifacts

| Template | Mandatory or condition | Destination | Owner |
|---|---|---|---|
| <template> | <rule> | <path> | <role> |

## Destination rules

State the project document tree, naming convention, and source-of-truth boundary.

## Selection completeness check

Compare selected artifacts with every capability, interface, data type, quality risk, and operational consequence.

## Required diagrams

Create the following diagrams when this template is selected: **plan: step dependencies, gates, and rollback branches**. Store each source and SVG export beside its destination document. A diagram that is not meaningful must be recorded as `none` with the reason and the reviewer.

## Traceability

| Source | Requirement | Owner | Review date |
|---|---|---|---|
| <source> | <fact> | <owner> | <date> |

## Completion gate

`<review>` must prove every trigger has a selected or explicitly excluded artifact.
