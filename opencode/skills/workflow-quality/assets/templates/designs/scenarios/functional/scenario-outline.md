# Scenario outline

Express one invariant over a finite, justified set of inputs without hiding different behaviors in one outline.

## Selection trigger

Select when the same action and assertions apply to multiple partitions or boundaries. Split rows into separate scenarios when setup or control flow changes. The following free-delivery policy is illustrative and must be replaced or approved by the product owner.

## Parameterized example

Amounts are integer minor units. Example policy: nonnegative subtotal below 5000 costs 500 delivery; subtotal at least 5000 costs zero; negative subtotal is rejected.

```gherkin
Scenario Outline: Quote delivery at the threshold
  Given an empty quote ledger and subtotal <subtotal>
  When delivery is quoted
  Then the result is <result>
  And delivery charge is <charge>
  And persisted quote count is <quotes>

  Examples:
    | subtotal | result  | charge | quotes |
    | 0        | quoted  | 500    | 1      |
    | 4999     | quoted  | 500    | 1      |
    | 5000     | quoted  | 0      | 1      |
    | 5001     | quoted  | 0      | 1      |
    | -1       | invalid | absent | 0      |
```

## Required data, fixtures and oracles

Bind the policy source by absolute path and section, accepted numeric range, currency and rounding rule. Give each row a stable descriptive tag and a fresh ledger. Expected charges above are hand-calculated policy oracles; never compute expected results with the production quoting function. Add maximum-supported and malformed values only after the input contract defines them. Preserve explicit absence checks for rejected rows.

## Isolation and cleanup

Run each row independently, including when the runner changes row order. Key quotes by run and row; remove owned rows in teardown. Bind a read-only namespace check proving zero quote rows remain. A row must not inherit a successful quote from the preceding row.

## Required diagrams

Require a flowchart titled `Flowchart: delivery quote partitions`: input validity decision, negative rejection, threshold decision, paid delivery and free delivery, with edge conditions matching every row. Use only this one level of decision detail. Apply AGENTS.md section 8.4: timestamped main .drawio and .drawio.svg under docs/design, supplementary kind/scope names, one diagram per file, at most 15 boxes, exact tree names, working zoom links and one embed per diagram. Finish the adopted document with the Diagrams table (file, kind, title, parent, embed).

## Project-command bindings and binary gates

The project test owner must bind an exact outline-runner command, absolute working directory, row selectors, evidence report and cleanup command. They are **unbound** here; no placeholder is executable. Pass requires every example row executed once with its own tag, every assertion matched and exit 0; zero skipped or missing rows; and zero retained quote fixtures. Map each row to applicable test tiers and record reasons for excluded tiers and failure modes.

Bind section 8.4 diagram commands to concrete filenames: SVG newer than source and embedded source count 1; target-existence checks exit 0; drawio-design box check prints `ok`. Unknown policy or command bindings block adoption. Documentation-only template changes have no runtime coverage or mutation gate; adopted code keeps its required tier gates.
