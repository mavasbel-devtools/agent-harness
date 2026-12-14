# Decision-focused research record

Answer a bounded question with evidence that separates fact, inference, and remaining uncertainty.

## Research trigger and question

Select when a design decision needs information not yet verified. State decision to support, research questions, decision maker, scope/date range, evaluation criteria, time/cost/access limits, and excluded topics. Name the design or plan that will consume the result.

## Method and source selection

Record search queries, repositories/data sources, inclusion/exclusion criteria, primary versus secondary evidence, versions/dates, and checks for contradictory claims. Fetch library/platform facts through the required documentation workflow. Preserve captured sources with URL/date/SHA-256 under docs/reference per repository rules.

## Findings and alternatives

| Question | Claim | Known/inferred/unknown | Evidence and method | Counterevidence/limitation | Decision consequence |
|---|---|---|---|---|---|
| <question> | <answer> | <status/basis> | <path/URL> | <limitation> | <effect> |

Compare alternatives against the same criteria. State what evidence would change the recommendation, who verifies unanswered points, and when source age or system changes require refresh. Keep recommendations distinct from adopted decisions.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **context** main diagram of the research question, candidate systems, stakeholders, and evidence boundaries. Add a **flowchart** for the selection/elimination method where it affects conclusions. Apply AGENTS.md section 8.4 design-directory source/export, embeds, inventory, and gates; the completed research record may be published in docs/research.

## Evidence integrity gates

Bind actual citation/link/hash and experiment-reproduction checks from inspected project definitions. Record absolute working directory, exact command, definition path:line, corpus/fixtures, expected exit/output. Require exit 0, every factual claim traceable, captured hashes matching, and reproduced experiments within declared limits. Missing checks block verified-conclusion claims until implemented. Record section 8.4 diagram gates.

## Negative requirements

Do not invent results, equate no evidence with evidence of absence, conceal contradictory sources, or generalize beyond the sample/version. Include failed queries, unavailable sources, access denial, and disconfirming experiment results. Retain limitations, open verifiers, review verdict, and final Diagrams table.
