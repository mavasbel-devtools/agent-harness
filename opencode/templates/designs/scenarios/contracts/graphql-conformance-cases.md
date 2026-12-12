# Graphql Conformance Cases

## Document and variable validation

Define `partial error` as a reproducible gate. State the command, expected output, failure owner, and recovery condition.

| Command | Expected result | Failure owner | Recovery condition |
|---|---|---|---|
| <command> | <binary result> | <role> | <condition> |

## Field authorization

Define `partial error` precisely, including its producer, consumer, invariants, validation, and compatibility rule.

| Element | Producer or owner | Consumer | Invariant | Validation |
|---|---|---|---|---|
| <name> | <owner> | <consumer> | <rule> | <gate> |

## Null and partial-error behavior

Define `partial error` with its trigger, affected boundary, safe response, owner, and verification.

| Trigger | Impact | Safe response | Owner | Verification |
|---|---|---|---|---|
| <event> | <impact> | <action> | <role> | <gate> |

## Complexity and deprecation

State `partial error` with evidence, a measurable acceptance condition, the owner, and the review trigger.

| Statement | Evidence | Acceptance condition | Owner | Review trigger |
|---|---|---|---|---|
| <fact> | <source> | <gate> | <role> | <event> |

## Required diagrams

Store each source and SVG export beside the completed artifact. State the diagram kind, its question, and the gate that proves the export and geometry are current. Record `none` with a reason when no diagram adds information.

## Traceability

| Source | Fact used | Review |
|---|---|---|
| <path or URL> | <fact> | <reviewer and date> |

## Completion gate

`<artifact-specific command or review>` proves this completed artifact has evidence for every selected field and no unresolved placeholder.
