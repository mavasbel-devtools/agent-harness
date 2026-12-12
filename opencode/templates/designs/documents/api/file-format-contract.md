# file-format-contract

## Template contract

- **Select when:** <condition>
- **Write to:** <absolute project-relative destination>
- **Owner:** <role or accountable decision maker>
- **Inputs:** <evidence, constraints, and dependencies>
- **Completion:** replace every angle-bracket field and attach the named evidence.

## Consumer contract

| Operation or command | Caller | Authorization | Request validation | Success response | Error response |
|---|---|---|---|---|---|
| <name> | <consumer> | <policy> | <rules> | <schema> | <stable error> |

## Compatibility and evolution

- **Versioning rule:** <rule>
- **Additive change:** <validation>
- **Deprecation:** <notice, migration, and removal gate>
- **Breaking change:** <approval and rollout>

## Reliability and security

| Concern | Requirement | Limit | Evidence |
|---|---|---|---|
| Authentication | <mechanism> | <boundary> | <test> |
| Authorization | <policy> | <boundary> | <test> |
| Rate or complexity | <limit> | <measurement> | <test> |
| Idempotency | <key or exemption> | <window> | <test> |
| Observability | <event/metric> | <privacy class> | <record> |

## Conformance scenarios

| Scenario | Valid input | Invalid input | Expected result | Tier |
|---|---|---|---|---|
| <operation> | <case> | <case> | <response> | <contract/live/e2e> |

## Exclusive authority: file-format-contract

Defines format grammar, encoding, canonicalization, validation, compatibility, and malformed-file recovery.

| Protocol concern | Rule | Conformance proof |
|---|---|---|
| <concern> | <normative requirement> | <fixture or test> |
