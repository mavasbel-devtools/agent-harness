# e2e use case

## Scenario identity

- **Feature:** <feature>
- **Use case:** <use case>
- **Dependencies:** <ports or external systems>
- **Tier:** <unit/component/live/e2e>

## Positive path

Given <initial state>
When <action>
Then <observable outcome>

## Negative path

Given <invalid, unavailable, boundary, timeout, or cancellation state>
When <action>
Then <safe failure and evidence>

## Gate

<command> → <expected binary result>

## Exclusive scenario purpose: e2e-use-case

Use this scenario template to prove the specific **e2e-use-case** risk class. Record the fixture, oracle, isolation boundary, and cleanup evidence.
