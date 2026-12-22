# Review rounds control

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Use for the document, plan, design and code-review rounds with the user. The procedure and its single Plannotator command are skill `coding-planning` "Review rounds"; the stop rules are its "Review loop": at most three rounds per artifact, ending at the first clean pass (`AGENTS.md` section 11 Terms). Only the planner holds document rounds; main keeps the user questions and the approval.

Before the first round, read the installed dependency contract `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/managed/dependencies.md` and run its Plannotator readiness check. A missing binary, a missing skill or a missing flag blocks review; never invent an approval result.

## Review session
| Round | Artifact and version | Privacy flags | Reviewer | Finding counts | Result file | Decision |
|---|---|---|---|---|---|---|
| {n} | {absolute path and digest or commit} | {flags} | {role} | high {n}, medium {n}, low {n} | {absolute path, outside the artifact and outside `{scratch}`} | {approved, annotated or dismissed} |

1. Record a new absolute result path before each round. Its parent directory exists and the file does not.
2. List every result file in the plan's `Retained` table.
3. Copy the verdict from the result's `decision` field. Startup output or prose is never a verdict.
4. Review approval and the user's approval of the plan version are two separate pieces of evidence; record both.

## Finding closure
| Finding | Severity | Correction | Re-run gate | Result |
|---|---|---|---|---|
| {finding} | {high, medium or low} | {change} | {gate} | {result} |

## Required diagrams

In a plan, the review-round steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram: draft → annotated → corrected → approved, or dismissed, with the stops for an unchanged count and for the third round.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
Command `{review-result-validator}` → expected exit `0`, missing or stale result files `0`, high and medium findings `0`, last decision `approved`. Replace the placeholder with the concrete command before approval.

1. Negative cases: an absent or malformed decision, an annotated result, a dismissed result, stale gates and a finding count that does not fall. Each one fails the gate and prevents the approval binding.
2. A dismissed decision stops for the user's decision. Any other failure returns the corrections to the planner.
3. Recovery opens a new round only within the review loop, keeps the earlier result files and invalidates a stale authorization. A result file is never edited.
