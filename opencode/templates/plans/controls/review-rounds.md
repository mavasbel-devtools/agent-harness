# Review rounds control

Use for document, plan, design and code-review back-and-forth with the user. Load `plannotator`; only the planner holds document rounds, and the main session retains questions and approval.

Before opening a round, verify the installed **Workflow dependency contract** at `{config}/managed/dependencies.md`: Plannotator must be installed and its help must advertise the required gate/result flags. Missing binary, missing skill or incompatible capability blocks review; never invent an approval result.

## Review session
| Round | Artifact | Privacy flags | Reviewer | Finding counts | Decision file |
|---|---|---|---|---|---|
| <n> | <path> | <flags> | <role> | H:<n> M:<n> L:<n> | <path> |

## Round procedure and stopping rule
Create `{scratch}/review/` first. Open each round using `PLANNOTATOR_SHARE=disabled NO_ANON_PING=1 plannotator annotate {file} --gate --json --result-file {scratch}/review/{name}-{round}.json`. Record absolute artifact/result paths and a verdict line ending in `approved`, `annotated`, or `dismissed` from the result's `decision` field.

A clean pass has zero high and medium findings and all runnable gates green, with an approved Plannotator decision when rounds close. Run at most three rounds per artifact. Repeat only while high-or-medium findings fall; stop at the first clean pass or unchanged count. There is no requirement for two consecutive clean rounds in the current planner. Review approval and the plan's version-bound user authorization are distinct evidence requirements, not two clean reviews; record both in the delivery plan.

## Finding closure
| Finding | Correction | Re-run gate | Result |
|---|---|---|---|
| <finding> | <change> | <gate> | <result> |

## Required diagram
Use a **state** diagram of draft → annotated/corrected → approved or dismissed/blocked, including unchanged-count and three-round stops. Source/SVG belong in `docs/design/`; follow AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
`<review-result-validator>` → exit `0`, missing/stale results `0`, high/medium findings `0`, closing decision `approved`. Complete the command before approval. Negative cases: absent/malformed decision, annotated result, dismissed result, stale gates and non-improving findings all prevent approval binding. On dismissed, stop for the user's decision; on other failure return corrections to the planner. Recovery reopens the affected artifact under a new round only within the stopping rule, preserves prior evidence and invalidates stale authorization; never silently change a decision file.
