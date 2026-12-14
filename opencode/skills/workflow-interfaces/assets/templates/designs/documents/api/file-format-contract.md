# File-format compatibility contract

Make readers and writers agree on bytes, meaning, and safe evolution.

## Format selection

Select for an imported, exported, persisted, or exchanged file whose grammar changes. Identify consumers/producers, authoritative grammar/schema path, format version, existing fixtures, and excluded encodings or extensions.

## Byte and record layout

Define magic/version markers, character encoding, byte order if relevant, line endings, delimiters/escaping, whitespace, field order, required fields, null/empty distinction, size limits, and canonical serialization.

| Record/field | Syntax/type | Semantic constraint | Default/absence | Reader error |
|---|---|---|---|---|
| <element> | <grammar> | <domain> | <meaning> | <location/code> |

## Read/write transactions

State parser resource bounds, streaming rules, atomic write/replace strategy, permissions, checksums, interrupted-write recovery, and ownership of temporary files. Define unknown-field handling, forward/backward compatibility, and unsupported-version response; link migration when existing files need conversion.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram for detect → parse → validate → use/write → commit, with corruption and unsupported-version exits. Add a **data model** diagram of record relationships when references span records. Apply AGENTS.md section 8.4 storage, exports, embeds, inventory, and gates.

## Corpus gates

Bind actual parser/schema validation and round-trip fixture commands: absolute working directory, exact command, definition path:line, valid/invalid corpus, expected exit/output. Require test-runner exit 0, all valid files accepted, all invalid files rejected with defined location/code, and semantic round trips equal; canonical bytes must match where promised. Missing tools block execution until their named checks exist. Record section 8.4 diagram commands/results.

## Negative requirements

Reject truncation, duplicate keys, invalid encoding, oversized records, cyclic references where forbidden, checksum mismatch, and unsupported versions. Do not overwrite a valid file on failed validation, execute embedded content, or follow untrusted paths without policy. Retain fixture provenance, review result, unknown verifiers, and final Diagrams table.
