# Code change design

Bound a source change and make regressions explicit.

## Changed surface

| Path | Change | Preserved behavior | Test |
|---|---|---|---|
| <path> | <edit> | <invariant> | <gate> |

## Compatibility

Describe callers, stored data, configuration, and rollout compatibility.

## Traceability

| Source | Requirement or evidence | Owner | Review date |
|---|---|---|---|
| <source> | <fact> | <owner> | <date> |

## Completion gate

`<command or review>` must prove `<observable result>`; otherwise return to the owning artifact.
