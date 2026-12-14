# Privacy and personal-data assessment

Identify individual harms and prove personal-data processing stays within its authorized purpose.

## Processing trigger and accountability

Select for personal-data collection, inference, sharing, retention, location, or rights changes. Name accountable owner/controller, subject groups, processing purpose, processors, verified locations, and excluded processing. Legal basis and deadlines require the designated privacy/legal owner's confirmation, not an agent's guess.

## Personal-data inventory

| Element including inferred data | Source | Necessary purpose | Confirmed legal basis | Recipients/location | Retention/deletion reference |
|---|---|---|---|---|---|
| <element> | <origin> | <why needed> | <evidence and verifier> | <parties/regions> | <lifecycle section> |

## Rights and consent mechanics

For access, correction, export, objection, withdrawal, and deletion, define request route, proportionate identity check, owner-confirmed deadline, propagation to copies/processors, exceptions/holds, and evidence of completion. Explain notice, consent/version records where applicable, and the effect of purpose changes.

## Harm assessment

Record risk event, harm to individuals, likelihood/severity evidence, minimization/control, residual risk, accountable owner, and approval/escalation decision. Link security controls without substituting security for privacy.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of personal-data collection, transformation, stores, processors, recipients, and deletion paths; label purposes and location boundaries. Add a **state** diagram for consent/rights processing when applicable. Store all diagram sources/exports in the design directory and follow AGENTS.md section 8.4 embeds, inventory, and gates.

## Privacy proof gates

Bind data-minimization, redaction, rights, and deletion-propagation checks to real project commands. Record absolute working directory, exact command, definition path:line, synthetic fixtures, expected exit/output. Require exit 0, zero unauthorized disclosures, excluded fields absent, and every rights request within the confirmed deadline. Missing checks or legal confirmation block approval. Record section 8.4 diagram commands/results.

## Negative requirements

No real personal data in fixtures, silent secondary use, indefinite default retention, or identity check that reveals another subject's records. Exercise forged requests, withdrawal race, unreachable processor, hold conflict, timeout, and partial deletion. Retain redacted provenance, open verifiers, review verdict, and final Diagrams table.
