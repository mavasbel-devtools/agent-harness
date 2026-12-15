# Command-line interface contract

Define stable behavior for both interactive users and scripts.

## CLI change trigger

Select when command grammar, flags, environment, standard streams, or exit behavior changes. Name executable, verified version, supported platforms/shells, current help source, consumers, and excluded commands. Link implementation ports and CLI conformance scenarios.

## Invocation grammar

Record subcommands, positional ordering, flag aliases/types/repetition, required combinations, defaults, and precedence among arguments, environment, config, and built-in values. Define working-directory resolution, quoting boundaries, input encoding, and stdin use.

| Invocation/use case | Preconditions | stdout bytes/schema | stderr diagnostics | Exit code | Side effects |
|---|---|---|---|---|---|
| {literal example after binding} | {state} | {stable output} | {message} | {integer} | {effects} |

## Terminal and automation policy

Specify TTY versus non-TTY behavior, prompts, confirmation, machine-readable mode, color, progress, paging, secrets redaction, signal handling, and partial-output rules. State compatibility/deprecation policy and old-script fixture coverage.

## Required diagrams

Create a **flowchart** main diagram for argument/config precedence, validation, execution, output, and exit selection. Add a **sequence** per command use case for stdin, port effects, interruption, and cleanup.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Executable conformance gates

Bind the real executable path and project CLI test command from inspected build/test definitions. Record absolute working directory, exact command and literal arguments, definition path:line, fixture, expected exit, exact stream expectations, and effects. Require the positive, malformed argument, denied access, pipe, non-TTY, and interruption cases to match; test-runner exit 0 and zero fixture mismatches. Missing commands block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

## Negative requirements

Never prompt in a documented noninteractive mode, mix diagnostics into structured stdout, expose secret arguments, or report success after a failed effect. Cover unknown flags, missing stdin, broken pipe, invalid encoding, timeout, cancellation, and conflicting config. Retain version/help evidence, review verdict, unresolved verifiers, and final Diagrams table.
