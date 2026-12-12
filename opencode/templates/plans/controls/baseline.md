# Baseline

## Starting-state inventory

List `scope` completely and assign an owner, evidence, decision, and review date.

| Item | Requirement or relationship | Evidence | Owner | Decision |
|---|---|---|---|---|
| <item> | <fact> | <source> | <owner> | <accept/change> |

## Whole-gate command

Define `scope` as a reproducible gate. State the command, expected output, failure owner, and recovery condition.

| Command | Expected result | Failure owner | Recovery condition |
|---|---|---|---|
| <command> | <binary result> | <role> | <condition> |

## Unchanged-state proof

Define `scope` as a reproducible gate. State the command, expected output, failure owner, and recovery condition.

| Command | Expected result | Failure owner | Recovery condition |
|---|---|---|---|
| <command> | <binary result> | <role> | <condition> |

## Baseline failure stop

Define `scope` with its trigger, affected boundary, safe response, owner, and verification.

| Trigger | Impact | Safe response | Owner | Verification |
|---|---|---|---|---|
| <event> | <impact> | <action> | <role> | <gate> |

## Required diagrams

Store each source and SVG export beside the completed artifact. State the diagram kind, its question, and the gate that proves the export and geometry are current. Record `none` with a reason when no diagram adds information.

## Traceability

| Source | Fact used | Review |
|---|---|---|
| <path or URL> | <fact> | <reviewer and date> |

## Completion gate

`<artifact-specific command or review>` proves this completed artifact has evidence for every selected field and no unresolved placeholder.
