# CLI or file contract

## Command-line interface contract

Define stable behavior for both interactive users and scripts.

### CLI change trigger

Select when command grammar, flags, environment, standard streams, or exit behavior changes. Name executable, verified version, supported platforms/shells, current help source, consumers, and excluded commands. Link implementation ports and CLI conformance scenarios.

### Invocation grammar

Record subcommands, positional ordering, flag aliases/types/repetition, required combinations, defaults, and precedence among arguments, environment, config, and built-in values. Define working-directory resolution, quoting boundaries, input encoding, and stdin use.

| Invocation/use case | Preconditions | stdout bytes/schema | stderr diagnostics | Exit code | Side effects |
|---|---|---|---|---|---|
| {literal example after binding} | {state} | {stable output} | {message} | {integer} | {effects} |

### Terminal and automation policy

Specify TTY versus non-TTY behavior, prompts, confirmation, machine-readable mode, color, progress, paging, secrets redaction, signal handling, and partial-output rules. State compatibility/deprecation policy and old-script fixture coverage.

### Required diagrams

Create a **flowchart** main diagram for argument/config precedence, validation, execution, output, and exit selection. Add a **sequence** per command use case for stdin, port effects, interruption, and cleanup.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Executable conformance gates

Bind the real executable path and project CLI test command from inspected build/test definitions. Record absolute working directory, exact command and literal arguments, definition path:line, fixture, expected exit, exact stream expectations, and effects. Require the positive, malformed argument, denied access, pipe, non-TTY, and interruption cases to match; test-runner exit 0 and zero fixture mismatches. Missing commands block execution until implemented. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Never prompt in a documented noninteractive mode, mix diagnostics into structured stdout, expose secret arguments, or report success after a failed effect. Cover unknown flags, missing stdin, broken pipe, invalid encoding, timeout, cancellation, and conflicting config. Retain version/help evidence, review verdict, unresolved verifiers, and final Diagrams table.

---

## File-format compatibility contract

Make readers and writers agree on bytes, meaning, and safe evolution.

### Format selection

Select for an imported, exported, persisted, or exchanged file whose grammar changes. Identify consumers/producers, authoritative grammar/schema path, format version, existing fixtures, and excluded encodings or extensions.

### Byte and record layout

Define magic/version markers, character encoding, byte order if relevant, line endings, delimiters/escaping, whitespace, field order, required fields, null/empty distinction, size limits, and canonical serialization.

| Record/field | Syntax/type | Semantic constraint | Default/absence | Reader error |
|---|---|---|---|---|
| {element} | {grammar} | {domain} | {meaning} | {location/code} |

### Read/write transactions

State parser resource bounds, streaming rules, atomic write/replace strategy, permissions, checksums, interrupted-write recovery, and ownership of temporary files. Define unknown-field handling, forward/backward compatibility, and unsupported-version response; link migration when existing files need conversion.

### Required diagrams

Create a **flowchart** main diagram for detect → parse → validate → use/write → commit, with corruption and unsupported-version exits. Add a **data model** diagram of record relationships when references span records.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

### Corpus gates

Bind actual parser/schema validation and round-trip fixture commands: absolute working directory, exact command, definition path:line, valid/invalid corpus, expected exit/output. Require test-runner exit 0, all valid files accepted, all invalid files rejected with defined location/code, and semantic round trips equal; canonical bytes must match where promised. Missing tools block execution until their named checks exist. Record the diagram gate results (`AGENTS.md` section 8.4 Diagrams).

### Negative requirements

Reject truncation, duplicate keys, invalid encoding, oversized records, cyclic references where forbidden, checksum mismatch, and unsupported versions. Do not overwrite a valid file on failed validation, execute embedded content, or follow untrusted paths without policy. Retain fixture provenance, review result, unknown verifiers, and final Diagrams table.
