# Contract test cases

Prove a provider still satisfies the assumptions of each named consumer without substituting an entire end-to-end test.

## Selection trigger

Select when separately released consumers and providers exchange messages, files or calls. Record consumer version, provider version, contract digest and the owner of both sides. Use transport-specific conformance templates for protocol details; this document owns compatibility decisions.

## Consumer/provider compatibility ledger

Illustrative event: ParcelReady contains parcelId as a nonempty string and pickupCode as a six-character string. Consumer LockerDisplay requires both and tolerates an added optional label.

| Provider candidate | Consumer expectation | Verification result required | Release decision |
|---|---|---|---|
| Existing event plus optional label | Required strings remain valid | Consumer fixture parses and renders code unchanged | Compatible |
| pickupCode renamed to code | pickupCode remains present | Contract verifier detects missing required field | Block provider release |
| pickupCode emitted as number | Leading zeros must survive | Fixture code 001237 remains exactly 001237 | Block numeric representation |
| Unsupported event revision | Explicit revision agreement | Consumer rejects safely; no collection action | Block unless negotiated |

## Required data, fixtures and oracles

Bind absolute event schema and consumer-expectation paths, their digests, supported version pairs and unknown-field policy. Supply provider-state setup for one ready parcel, a consumer-authored message fixture containing 001237, invalid field variants and an independent expected display value. Verify the actual candidate provider output against the consumer's stored expectations; a fake provider alone cannot prove provider compatibility. Keep provider-state setup separate from consumer assertions.

## Isolation and cleanup

Use a run-owned provider state and isolated consumer inbox. Acknowledge or discard owned test events using the approved policy, delete provider fixtures and check zero remaining messages and state records. Do not publish candidate contracts into a shared release registry during an unapproved test run.

## Required diagrams

Require `Sequence: parcel ready delivery` with provider, event outbound port/adapter, transport, consumer inbound adapter and consumer; show published event revision, consumer decode, valid display and invalid-message rejection without collection. Use exact architecture node names when bound. Apply AGENTS.md section 8.4 timestamped main and supplementary source/SVG naming in docs/design, one diagram per file, 15-box limit, zoom links and one embed per diagram. Finish with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The integration owner binds exact consumer verification and candidate-provider verification commands, version-pair selectors, absolute working directories, immutable contract inputs and report paths. They are **unbound** here. Pass means every supported pair passes, incompatible fixtures are detected by the verifier, no unsupported pair is silently accepted, evidence identifies both artifact digests, and cleanup count is zero; verification commands exit 0. Do not treat an expected incompatibility as an unexplained failing test run. Map tags to applicable test tiers.

Bind concrete section 8.4 commands: fresh SVG with source count 1, linked/embedded target checks exit 0 and box check `ok`. Missing consumer expectations or provider evidence blocks compatibility. Documentation authoring is exempt from runtime coverage/mutation; adopted implementation is not.
