# non-code-design

## Template contract

- **Select when:** <condition>
- **Write to:** <absolute project-relative destination>
- **Owner:** <role or accountable decision maker>
- **Inputs:** <evidence, constraints, and dependencies>
- **Completion:** replace every angle-bracket field and attach the named evidence.

## Problem and outcome

- **Problem:** <observable problem>
- **Outcome:** <measurable outcome and acceptance boundary>
- **Out of scope:** <excluded work>

## Constraints and assumptions

| Constraint or assumption | Evidence | Owner | Consequence if false |
|---|---|---|---|
| <item> | <source> | <owner> | <handling> |

## Design

### Responsibilities and interfaces

| Element | Responsibility | Input | Output | Failure behavior |
|---|---|---|---|---|
| <element> | <one purpose> | <validated input> | <result> | <safe failure> |

### Data, state, and dependencies

| Item | Source of truth | Lifetime | Access rule | Failure mode |
|---|---|---|---|---|
| <item> | <owner> | <state transition> | <authorization> | <recovery> |

## Acceptance scenarios

| Scenario | Given | When | Then | Negative path | Evidence |
|---|---|---|---|---|---|
| <name> | <state> | <action> | <observable result> | <failure> | <test or record> |

## Verification and rollback

- **Gate:** <command and expected result>
- **Rollback:** <reversible action and ownership>
- **Open decisions:** <link to ADR or none>

## Exclusive authority: non-code-design

Defines outcomes for a change with no runtime source modification, including process, ownership, and proof.

| Artifact | Owner | Change | Validation | Reversal |\n|---|---|---|---|---|\n| <artifact> | <owner> | <change> | <proof> | <action> |
