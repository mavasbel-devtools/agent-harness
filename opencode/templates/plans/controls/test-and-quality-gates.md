# Test and quality gates

## Purpose

Prove each selected use case, including its negative behavior, before integration.

## Required evidence

| Tier | Scope | Positive and negative scenarios | Gate |
|---|---|---|---|
| Unit | deterministic domain behavior | every branch | <command> |
| Component | use case with ports faked | dependency failure | <command> |
| Live | real external dependency | authorization, malformed response, timeout | <command> |
| E2E | composition root | invalid input, cancellation, cleanup | <command> |

## Coverage and mutation

- Unit and E2E line and branch coverage: 100 percent over assigned files.
- Unit and E2E mutation score: 100 percent, with each survivor killed or proven equivalent inline.
- Scenario tags generate a report that fails for missing tier, scenario, negative case, or gate.

## Exclusive authority: test-and-quality-gates

This control protects the **test-and-quality-gates** lifecycle invariant and must be cited by the delivery plan rather than copied into another control.
