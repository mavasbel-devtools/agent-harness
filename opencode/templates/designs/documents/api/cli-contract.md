# CLI contract

Specify a stable command-line interface for humans and scripts.

## Command grammar

| Command | Arguments and flags | Stdout | Stderr | Exit status |
|---|---|---|---|---|
| <command> | <grammar> | <machine/human output> | <diagnostic> | <code> |

## Shell behavior

Define quoting, stdin, TTY/non-TTY behavior, environment variables, config precedence, and completion.

## Traceability

| Source | Requirement or evidence | Owner | Review date |
|---|---|---|---|
| <source> | <fact> | <owner> | <date> |

## Completion gate

`<command or review>` must prove `<observable result>`; otherwise return to the owning artifact.
