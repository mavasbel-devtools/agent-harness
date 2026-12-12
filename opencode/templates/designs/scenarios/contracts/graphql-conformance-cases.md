# Graphql Conformance Cases

## Example

```gherkin
Given <precondition>
When <action>
Then <observable outcome>
```

## Test data

| Fixture | Setup | Isolation | Cleanup proof |
|---|---|---|---|
| <fixture> | <setup> | <boundary> | <command> |

## Negative example

```gherkin
Given <invalid/boundary/failure state>
When <action>
Then <safe failure>
```

## Required diagrams

Create the diagram types named by this artifact’s selected case; store source and SVG export beside the document. Record `none` with reason only when no diagram conveys additional information.

## Traceability

| Source | Fact used | Review |
|---|---|---|
| <path or URL> | <fact> | <reviewer> |

## Completion gate

`<artifact-specific command or review>` proves the record is complete.
