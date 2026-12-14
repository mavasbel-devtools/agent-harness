# Non-code deliverable design

Define a verifiable document, process, configuration record, or other non-code outcome.

## Artifact trigger and reader

Select when the requested deliverable changes no application code. Name user purpose, audience and intended reader, output format/location, source authority, included content, and exclusions. Explicitly exclude application runtime behavior, deployment behavior, and executable configuration from this document-only scope. If any of them changes, select the relevant code/operations contracts instead of using this form to waive gates.

## Information architecture

List sections in reading order, the decision each supports, mandatory facts, authoritative sources, and ownership. Define terminology on first use. State formatting, accessibility, linking, redaction, and delivery constraints that matter to the reader.

## Completion contract

| Requested item | Deliverable location | Observable acceptance | Source evidence | Verifier |
|---|---|---|---|---|
| <item> | <absolute path/section> | <binary criterion> | <path/URL> | <role> |

## Revision and recovery

Explain how stale claims, broken references, rejected review comments, conflicting sources, and inaccessible output are corrected. Preserve prior user work; name what can be replaced and the source for recreating it.

Define reversal of publication: who may withdraw or replace the artifact, the prior approved version to restore, how receiving readers are notified, and how links or distributed copies are corrected. Verify the restored artifact against the same content/link/export gates; identify copies that cannot be recalled rather than promising complete reversal.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** diagram identifying reader, deliverable, source authorities, and receiving workflow. For a procedure, add a **flowchart** with decisions and failure exits. Apply AGENTS.md section 8.4 even though this is non-code work: main diagram, source/export, embeds, inventory, and gates are required.

## Publication gates

Bind the actual document/link/format validator and export inspection command, with absolute working directory, exact invocation, source definition path:line or installed tool evidence, and expected exit/output. Require exit 0, zero missing requested items, broken links, unverified factual claims, or private identifiers. If no validator exists, specify the planned check and block publication until it runs. Record the section 8.4 diagram commands/results. Tests, coverage, and mutation are exempt only because no code is changed; write that reason in the completed artifact.

## Negative requirements

Do not turn unknowns into facts, publish secrets, invent sources, or mark a blocked item delivered. Retain source provenance, unresolved questions/owners, review result, and final Diagrams table.
