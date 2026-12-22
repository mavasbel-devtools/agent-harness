# Privacy change plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select when personal-data collection, use, recipients, retention or subject rights change. Link the privacy/data-lifecycle authorities and named accountable reviewer; unknown legal authority blocks the processing change.

## Processing delta

| Data element | Purpose change | Legal basis | Recipient | Retention | Rights impact |
|---|---|---|---|---|---|

## Processing authorization register
| Processing operation/data class | Purpose and approved basis | Consent/notice version | Recipient/transfer restriction | Accountable reviewer/decision | Enablement prerequisite |
|---|---|---|---|---|---|
| {collection/use/disclosure} | {evidence, not inferred legal basis} | {version and effective date} | {recipient/region/contract} | {approval source} | {notice/consent/control check} |

Unknown authority holds processing. Never put real personal records or secrets in review reports or scratch fixtures.

## Subject-rights fulfillment bindings
| Right/request | Identity and scope verification | Authoritative stores/recipients | Response deadline | Expected export/access/change result | Denial/withdrawal scenario |
|---|---|---|---|---|---|
| {access/export/correction/withdrawal/deletion} | {subject isolation rule} | {absolute artifact/store refs} | {duration} | {exact contract} | {test and expected safe result} |

## Retention and deletion propagation
| Data location/recipient | Retention trigger and expiry | Deletion/tombstone command | Propagation acknowledgment | Backup/log restriction | Verification deadline/query |
|---|---|---|---|---|---|
| {primary/replica/cache/processor} | {event + duration} | {main-session authorized action} | {evidence} | {expiry/access rule} | {command → overdue/accessible records 0} |

Example to adapt: deletion at the primary store is incomplete when a recipient still serves a cached copy; record recipient acknowledgment and a read-denial check.

## Processing release and hold decisions
| Change | Writable absolute policy/code/notice paths | Approval evidence | Enabling step contract | Hold/disable command | Redacted operational evidence |
|---|---|---|---|---|---|
| {purpose/recipient/retention delta} | {paths} | {register row} | {title} | {main-session command} | {safe reports} |

## Privacy operational acceptance
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Processing authorization | {inventory/purpose/approval audit} | exit 0; unapproved elements/recipients = 0; accountable approval present |
| Rights fulfillment | {access/export/withdrawal/deletion scenarios} | exit 0; subject isolation violations = 0; exact required results returned |
| Retention and disclosure | {expiry/deletion/recipient/log scans} | exit 0; overdue retained records and unauthorized disclosures = 0 under approved policy |

Record safe report paths, observation window and gates green/total; an attestation without operational evidence does not prove deletion.

## Required diagrams

Use **context** showing subjects, processors/recipients and trust boundaries; **data model** identifying personal fields/retention associations; **sequence** per changed rights use case for verification, processing and failure. Main plan remains **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Rights failure and lawful recovery
| Failure stimulus | Required processing hold/denial | Escalation/notification owner | Recovery action/deadline | Verification |
|---|---|---|---|---|
| {revoked consent, cross-subject request or lost deletion acknowledgment} | {explicit safe state} | {owner} | {retry/disable/forward repair} | {rights and recipient checks} |

| Software rollback source | Disable/reversal command and authority | Erasure that must remain irreversible | Compatibility/rights recheck |
|---|---|---|---|
| {prior lawful configuration/artifact} | {main-session command} | {deleted data must not be resurrected} | {commands/results} |

Test revoked consent, unauthorized subject access, missed expiry, unavailable recipient and failed deletion propagation. Specify denied/held processing and retry/escalation with bounded retention. Name main-session disable-processing and compatible configuration/artifact reversal commands, then prove access/recipient/retention state. Deletion is irreversible: never restore erased personal data merely to roll back software; document lawful forward recovery and notification responsibilities.
