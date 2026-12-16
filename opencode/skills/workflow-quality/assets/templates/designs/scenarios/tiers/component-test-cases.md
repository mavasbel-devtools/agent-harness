# Component test cases

Verify a feature through its inbound port with real domain logic and controlled fakes at outbound ports.

## Selection trigger and boundary

Select when several domain behaviors collaborate to deliver a feature. Record absolute source/test paths and exact port names from the architecture. This illustrative SendReceipt feature uses real receipt construction and fake order-store and delivery ports; it does not verify a real mail service.

## Port script and interaction ledger

| Case | Fake order-store response | Fake delivery behavior | Inbound result and interaction oracle |
|---|---|---|---|
| Deliver receipt | Paid order, total 2400, receipt absent | Accept message | Delivered; one store read, one delivery containing total 2400, one receipt marker after acceptance |
| Unknown order | Not found | Must not be called | Not-found error; zero delivery calls and zero writes |
| Already receipted | Paid order with marker | Must not be called | Existing receipt returned; zero duplicate delivery |
| Delivery unavailable | Paid order | Return unavailable | Retryable result; zero success marker writes |
| Malformed stored order | Total missing | Must not be called | Dependency-data error, no receipt |
| Cancelled before send | Paid order | Cancellation observed | Cancelled result; no success marker or later send |

## Required data, fixtures and oracles

Bind the use-case rule and port contracts by absolute paths and sections. Use a fixed clock, synthetic order identity, deterministic receipt identifier and fresh call-recording fakes per case. Expected message fields and call order come from the approved contract, not fake implementation internals. Add deadline and access-denied cases if these inputs cross the inbound port. Reject unexpected fake calls instead of providing permissive defaults.

## Isolation and cleanup

Use in-memory state unique to each test; prohibit real network/filesystem calls. Drain or cancel spawned tasks and reset all port scripts. The cleanup oracle is zero pending tasks, unused required responses and unexpected calls; a failed assertion still runs teardown.

## Required diagrams

Require `Architecture: receipt component boundary` showing the tested inbound port, SendReceipt domain, order-store and delivery outbound ports, with test fakes clearly outside the domain; no fake-specific production abstraction. Require `Sequence: send receipt` for read, validate, deliver and marker write, including failure preventing the marker.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Project-command bindings and binary gates

Commands are **unbound**. The component owner records exact runner, feature tags, absolute working directory, report path, I/O guard and task-leak checker. Pass requires all cases and interaction assertions pass, unexpected calls 0, live I/O 0, pending tasks 0, scenario-granularity missing count 0 and exit 0. Keep unit and live evidence separate; a green fake-based run is not live verification. Bind each case to its feature and applicable tier entries.

Run the diagram gate of `AGENTS.md` section 8.4 Diagrams for every selected diagram. Missing bindings block completion. Component tests join unit tests as the mutation killing suite; coverage is gated at e2e only; documentation template authoring has no runtime gate.
