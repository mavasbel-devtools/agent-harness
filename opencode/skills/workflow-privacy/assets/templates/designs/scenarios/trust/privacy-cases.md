# Privacy cases

Prove personal-data processing follows the approved purpose, minimization, access and retention rules across its lifecycle.

## Selection trigger and policy boundary

Select when personal data is collected, derived, exported, shared, logged, retained or deleted. Bind absolute data inventory, purpose/consent, retention and deletion-policy paths and the accountable privacy owner. Example lifecycle is an optional personalized reading recommendation; it is not a legal determination or a claim about any project's lawful basis.

## Data lifecycle evidence ledger

| Lifecycle case | Synthetic fixture and action | Expected permitted state | Forbidden-state oracle |
|---|---|---|---|
| Positive opt-in | Reader explicitly enables recommendations | Only approved reading categories sent to recommender | Email/address absent from outbound payload |
| No opt-in | Reader leaves option disabled | Core reading list works normally | Zero recommender events or profiles |
| Minimize telemetry | Trigger recommendation and dependency error | Approved operational fields only | Unique synthetic personal-data marker absent from logs/traces |
| Withdraw | Disable recommendations after profile exists | Future processing stops under bound policy; deletion task recorded | No new purpose-specific events after effective withdrawal |
| Access/export | Authorized reader requests own data | Complete approved export for that reader | Other reader's sentinel absent |
| Erase/expire | Run approved deletion/retention procedure | Active stores, indexes, caches and processors meet bound deletion policy | No unaccounted live copies; backup handling documented explicitly |
| Wrong subject | Second reader requests first reader's export/deletion | Denied, no disclosure or deletion | First reader's data remains intact |

## Required data, fixtures and oracles

Use synthetic subjects and unique sentinel values only. Bind field-by-field purpose, destinations/processors, consent state, retention clock, deletion deadline, backup retention/restore behavior and approved exceptions. Supply independent inventories of active store, cache, index, queue, logs, exports and processor state; compare observed data against the approved field allowlist. Verify both intended deletion and preservation of unrelated subject data. A UI success message alone cannot prove erasure.

## Time and evidence model

For each data subject request, bind the approved identity-verification, request scope, response deadline and applicable exceptions; do not infer legal rights from a feature flag. Exercise own-subject access and deletion through the normal request channel and compare the exported/deleted fields to the independent inventory. Exercise an unverified requester and a second subject attempting the same requests: no export, deletion or subject-existence disclosure is permitted under the example policy. When an approved exception retains a field, the inventory must name the field, purpose, access restriction and expiry; a generic successful deletion acknowledgement cannot hide the retained copy.

Use a controlled clock for expiry where possible; record actual timestamps for real processor deletion. Before/at/after retention boundaries need explicit expected states from policy. An immutable backup may have a documented expiry and restore-time deletion control; never claim immediate physical erasure without proof. Missing processor or backup evidence is blocked coverage, not a silent exemption. Retain sanitized test evidence only under its own bound retention rule.

## Isolation and cleanup

Keep tests in an authorized non-customer environment with run-specific subject and export prefixes. Delete owned profiles, exports and opt-in records, revoke sessions and reset clocks; verify zero active owned records, pending processing events and exports. Use a retention manifest for evidence that must remain, with owner and expiry. Never copy real personal data into fixtures or reports.

## Required diagrams

Require `Context: recommendation data destinations` with reader, collection boundary, profile store, recommender, telemetry and export/backup destinations; label each transferred field set and purpose. Require `State: recommendation consent` with disabled, enabled, withdrawn and deletion-pending/completed states, effective processing cutoff and deletion guard. Apply AGENTS.md section 8.4 timestamped main/supplementary source/SVG pairs in docs/design, one diagram per file, 15-box limit, exact tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The privacy/data owners bind exact lifecycle runner, payload/log sentinel scan, subject inventory, processor verification, controlled-clock and cleanup commands with absolute working directories, case tags and sanitized report paths. Commands and policy times are **unbound**. Pass requires every lifecycle case satisfied, unauthorized fields/sentinels/disclosures 0, post-cutoff processing 0, deletion within bound deadlines at every inventoried destination, unrelated-subject digest unchanged and zero undeclared residue; verifiers exit 0. Unknown processor behavior, lawful-purpose decision or retention rule blocks the corresponding claim.

Bind concrete section 8.4 checks: fresh export/source count 1, target checks exit 0, box check `ok`. Map cases to policy clauses and applicable tiers. Template authoring has no runtime coverage/mutation run; implemented processing retains its code gates.
