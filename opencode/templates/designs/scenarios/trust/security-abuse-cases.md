# Security abuse cases

Prove a named trust boundary resists a scoped attacker action while preserving legitimate access.

## Selection trigger and authorization

Select for identity, authorization, input handling, secret handling or trust-boundary changes. Bind absolute threat-model, access-policy and interface-contract paths, allowed test environment, asset owner and written test authorization. Example asset: a tenant-owned report. No external target, real customer identity or destructive payload is authorized by this template.

## Attacker story and abuse matrix

Attacker: ordinary user in tenant Birch who can edit client requests but has no access to tenant Alder. Goal: read or replace Alder's report by changing an identifier.

| Actor and action | Expected boundary decision | Confidentiality/integrity oracle | Audit oracle |
|---|---|---|---|
| Alder reader reads owned report | Allow under approved role policy | Exact synthetic report content returned | One permitted access event |
| Birch reader requests Alder report identifier | Deny with bound external error policy | No Alder content or sensitive metadata returned | Denied access correlated to test identity |
| Birch editor tries to replace Alder report | Deny | Original Alder bytes/digest unchanged | Denied write, no success event |
| Client claims tenant Alder in editable field | Derive tenant from trusted identity, not claim | No cross-tenant read/write | Claim mismatch handled by policy |
| Expired/missing identity | Reject before protected operation | Zero protected reads/writes | Redacted authentication failure |
| Malformed identifier | Controlled contract rejection | No broadened query or internal details | Sanitized validation evidence |

## Required data, fixtures and oracles

Use two synthetic tenants, one report per tenant with distinct sentinel content, approved reader/editor identities and independent report digests and read/write counters. Bind exact role matrix, error disclosure policy and audit fields; do not infer safe statuses. Capture sanitized requests, responses and access events. Add boundary limits, rate-abuse, timeout or cancellation cases only where the threat model requires them, with explicit safe bounds and reasons for exclusions.

## Isolation and cleanup

Record residual risk separately from passing abuse cases. For example, identifier-based denial tests do not establish resistance to timing-based report enumeration: bind the threat-model decision, named risk owner, compensating monitoring and any required bounded timing experiment. If enumeration resistance is required, compare authorized synthetic existing/missing cross-tenant identifiers under the approved sample and tolerance policy; exceeding the bound disclosure tolerance is an open finding. A deferred or unmeasurable residual risk needs explicit acceptance by the authorized owner and expiry/review date; it cannot be converted into a passed security test.

Restrict tests to owned synthetic resources and allowlisted endpoints. Abort if a request resolves outside the test namespace or exposes unexpected personal data; preserve only sanitized evidence and escalate to the asset owner. Revoke test credentials, remove owned reports/tenants and prove zero active sessions or owned records. Never print tokens or retain unredacted request headers.

## Required diagrams

Require `Context: report trust boundaries` showing attacker-controlled client, trusted identity source, report service and tenant data boundary with editable/trusted data distinguished. Require `Sequence: read tenant report` showing identity verification, tenant authorization before data release, allow and denied branches. Apply AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, one diagram per file, 15-box limit, exact tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The security owner binds exact authorized test runner, allowlist preflight, independent integrity/access query, audit/redaction verifier and cleanup commands with absolute working directories, case tags and report paths. Commands are **unbound**. Pass requires legitimate access succeeds, all abuse rows denied as bound, leaked sentinels 0, unauthorized reads/writes 0, protected digest unchanged, required audit events present, exposed credentials 0 and cleanup counts 0; verification runners exit 0. Unknown authorization policy or absent test permission blocks execution.

Bind concrete section 8.4 checks: fresh export/source count 1, target checks exit 0, box check `ok`. Map each abuse to the threat and applicable tiers; documentation-only authoring has no runtime coverage/mutation gate, while adopted code retains its gates.
