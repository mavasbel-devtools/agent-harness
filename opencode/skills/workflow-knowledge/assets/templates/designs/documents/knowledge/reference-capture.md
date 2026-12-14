# Verifiable reference capture

Preserve the exact source used for a claim so another reader can check its identity and limits.

## Capture trigger and identity

Select when fetched documentation or measured facts inform a project decision. Name originating question, consumer document/section, source URL or absolute measurement path, publisher/owner, retrieval date/timezone, relevant version, access method, and exclusions. Publish reference captures under docs/reference; this form defines their required evidence.

## Captured material and checksum

Record absolute raw capture path, media type/encoding, retrieval status, SHA-256, and any normalized/extracted derivative path. Keep raw and derivative hashes separate. Store each expected digest in a separate checksum sidecar outside the bytes it hashes; never put a file's own digest inside that file. Note omitted ranges, redirects, pagination, access limits, and transformation method; do not describe an excerpt as a complete source.

## Claim extraction

| Claim used | Exact excerpt or measurement | Source location | Version/applicability | Consumer section |
|---|---|---|---|---|
| <fact> | <verbatim/measurement> | <line/page/query> | <scope> | <destination> |

## Freshness and replacement

Name source owner, refresh trigger, expiry condition, superseding capture, and affected claims if the source changes. Preserve historical evidence rather than silently replacing the bytes behind an old checksum. Redact secrets/personal identifiers before sharing; document redaction without retaining private values in public output.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of source → raw capture → hash → extraction → consumer claim, with retrieval, integrity, and applicability failure exits. Apply AGENTS.md section 8.4 design-directory diagram storage, source/export, embeds, inventory, and gates even when the capture lives in docs/reference.

## Integrity gates

For the completed capture, bind the actual absolute capture path and separate sidecar path. Generate the sidecar with `shasum -a 256` applied to the capture, recording its creation command and expected digest. Hash generation alone is not an integrity gate: bind the exact comparison command `shasum -a 256 -c` with the real sidecar path as its argument. Require exit 0 and an `OK` result for every named capture; digest mismatch, missing capture, or malformed sidecar must fail nonzero. Bind any project excerpt/link validator to an inspected definition, recording absolute working directory, exact command, definition path:line, and expected exit/output. Require zero mismatched hashes, unsourced claims, or missing extraction ranges. Missing checks block verified-capture claims until present. Record section 8.4 diagram gates.

## Negative requirements

Reject changed bytes, truncated retrieval, wrong version, unsupported excerpt interpretation, and inaccessible sources presented as read. In owned scratch, create a copy and its checksum sidecar, verify the unchanged copy passes comparison, then alter only the copy while preserving the expected sidecar. Require the comparison to report failure and exit nonzero; record both commands, outputs, and statuses. Never regenerate the expected sidecar after tampering or modify the authoritative capture for this control. Retain retrieval evidence, unresolved verifiers, review result, and final Diagrams table.
