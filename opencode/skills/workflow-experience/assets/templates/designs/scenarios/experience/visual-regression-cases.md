# Visual regression cases

Detect unintended rendering differences using controlled captures and explicitly approved baselines.

## Selection trigger

Select for CSS, typography, assets, component states or responsive layout changes. Bind absolute screen/component and design-token sources, baseline revision/digest and baseline approver. Example subject is an order summary card; a matching image does not prove interaction or accessibility correctness.

## Capture manifest

| Capture state | Fixture and readiness condition | Required visual oracle | Negative regression to detect |
|---|---|---|---|
| Populated, wide | Two products, fixed prices, fonts loaded | Totals and actions aligned; approved spacing | Shifted total or missing action |
| Populated, narrow | Same data at approved narrow width | No overlap or clipped price/action | Long product name covers total |
| Empty | Zero products, stable empty-state copy | Approved illustration and recovery control | Blank card without explanation |
| Loading | Controlled unresolved request | Defined placeholder dimensions | Layout jump or unintended spinner |
| Error | Controlled rejected request | Error text and retry visible | Error text cropped or missing |
| Localized/large text | Fixed long translated labels and bound text scaling | Legible, complete content under approved layout policy | Truncated required price or control |

## Required data, fixtures and oracles

Bind exact viewport dimensions, pixel ratio, browser/OS/rendering versions, theme, locale, timezone, font/asset digests and clock. Freeze randomness and animation according to the capture policy; wait for explicit state readiness rather than an arbitrary sleep. Supply immutable synthetic product data, approved baseline images, candidate images and difference artifacts. Define comparison algorithm, channel/pixel tolerances and maximum changed area before seeing the candidate. Masks need a justified region and must not hide required totals or controls.

## Comparison protocol

1. Render the unchanged baseline revision twice under the bound environment; comparisons must satisfy the stability threshold.
2. Capture candidate for every manifest row and compare without automatically updating baselines.
3. Positive control: identical fixture matches within approved tolerance.
4. Negative control: intentionally hide the total in an isolated fixture; comparison must reject it.
5. Approver classifies every difference as intended or regression; intentional differences require a separately approved baseline change and retained old digest.

## Isolation and cleanup

Use fresh profiles and run-owned output directories; do not overwrite the canonical baselines during testing. Stop browsers and pending requests, remove owned candidate scratch images after evidence retention and prove zero active browsers/tasks and unapproved baseline modifications. Retain only declared baseline/candidate/diff evidence with its environment manifest.

## Required diagrams

Require `Flowchart: visual baseline decision` showing readiness, capture, stability/comparison, regression rejection and separately approved baseline update. Include guards preventing auto-approval and masked-required-content acceptance. Screenshots remain evidence, not a new diagram kind. Apply AGENTS.md section 8.4 timestamped source/SVG pairs in docs/design, one diagram per file, 15-box limit, exact tree names, zoom links and once-only embeds; end with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The visual test owner binds exact capture, comparison, manifest-validation, baseline-integrity and cleanup commands with absolute working directories, capture selectors, tolerance configuration and evidence paths. These are **unbound**. Pass requires every capture present, stability and unchanged positive control within tolerance, intentional hidden-total negative rejected, zero unreviewed differences, zero unapproved baseline edits and cleanup counts 0; verifiers exit 0. Missing approved baselines, environment pins or tolerances blocks the visual result.

Bind concrete section 8.4 checks: fresh export/source count 1, target checks exit 0, box check `ok`. Documentation authoring itself has no runtime coverage/mutation gate; visual comparison does not replace adopted code's required test tiers.
