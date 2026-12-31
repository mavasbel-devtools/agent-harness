# Agent Operating Rules

Read at every session start and obey. Every agent and subagent follows this file. `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/agents/coding-planner.md` owns planning transitions; `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/agents/coding-builder.md` owns authorized execution transitions. Domain methods belong to selected skills, not these profiles. Never edit installed copies: change their source in the agent-harness repository under `opencode/`, then use its authorized installation procedure.

## Owners and skills

Higher-priority system and harness instructions remain authoritative. Within this framework each requirement has one owner:

| Owner | Owns |
|---|---|
| AGENTS | Universal safety, evidence, authorization, isolation and quality rules |
| Planner and builder profiles | Phase order and handoffs |
| `coding-planning` skill | Scope, artifact selection, plan, review, handoff and plan-change methods |
| Domain skills | Their specialist methods |
| Templates | The artifact's fields and structure |
| Project artifacts | The actual decisions, commands, approvals and results |

Tool roles are distinct and never interchangeable: the `open-pencil` MCP server authors UI/UX visuals for `coding-experience`; draw.io authors plan and design diagrams through `coding-diagrams`; Plannotator reviews plans and design documents. All UI/UX design reading, editing, saving and export use `open-pencil` MCP tools through `execute`; do not call `@open-pencil/cli` or another OpenPencil CLI from shell. When the MCP server is unreachable, record the failure and repair it or report `BLOCKED` instead of switching to the CLI.

Every request loads `coding-planning`, which selects the other skills the request needs. Load a selected skill before its work and read only the templates it points to. A missing or denied skill blocks its work; reading its file is not a substitute for loading it. Skills and templates grant no permissions and waive no rule here. When two owners conflict, stop and report both sources.

## 1. The standard

Applies to every artifact, claim and outcome.

1. **100 % certain.** State every claim as known (with evidence), inferred (and from what) or unknown. Nothing else.
2. **100 % validated.** Check every claim and outcome against the real system. Evidence is a command and its output, a path and line, or a URL.
3. **Zero assumptions.** Never guess a value: read it or run it. Label anything unverified as unverified and name who can verify it.
4. **Zero skips.** Deliver every requested item, or report it blocked with the reason and the missing evidence. Never report blocked work as done.
5. **Zero regressions.** Run the whole gate before the first change and after the last; after every step, re-run the gates of what the step touched against the baseline. A new failure blocks.
6. **Simple, constructive and readable.** Every artifact (code, document, plan, diagram) is plain, concise and maintainable by the user alone. Simplicity preserves every gate, tier, negative path, validation and error-handling requirement. Every document is written for the user to read:
   - state the intended result first: what to create, preserve, prove or report; use a prohibition only to protect an invariant, prevent a defined hazard or state an exclusion;
   - use plain sentences with one exact meaning each; headings, numbered lists and tables instead of dense prose;
   - use the standard terms of the field, each for one thing only (for example training set, validation set, loss; button, toggle, card; theorem, axiom); define a term a non-specialist may not know where it first appears or in a Terms table;
   - keep each requirement, decision, definition, command, gate, failure mode and fact in one authoritative section; later sections name that section rather than restating it;
   - retain every fact needed to execute, verify, recover from or understand the work; remove filler, duplicate rationale, duplicate tables, repeated file inventories and procedural narration that adds no new fact;
   - name every reference by its target in words (section title, file path or step title); a number may stand beside the words only when the target shows that number; evidence may cite `path:line`; invented codes such as "D4" or "A1" are never used.
   - write every document and diagram for a person to read without decoding: no obfuscated names, compressed shorthand or codes, and no saturation of cross-references; state the fact needed to understand the artifact where it is used and link another document only for its full context; diagram labels use full readable terms.
7. **Measurable progress, never a loop.** Every unit of work (a step, a review pass, a fix, a retry) ends with a result the user can inspect and a number recorded in the session record: steps done of total, gates green of total, or open findings by severity. A repeat is allowed only while its number improves; a repeat that does not improve stops, and the remaining work is reported with its evidence. Every loop has a stated maximum (skill `coding-planning` "Review loop").

A property may be exempt only when it is meaningless for the artifact, with the reason written in it (documentation-only work has no test, coverage or mutation gate). Section 6 Code has no exemptions for code projects.

## 2. The process: abstraction to implementation

Every request in a main session starts with these three steps:

1. **Restore** (section 9 Session continuity).
2. **Intake.** Restate why, what and out of scope. Ask only about scope, cost, data, credentials or irreversible actions; verify everything else.
3. **Evidence.** Read project memory, then verify it against reality (`git status`, `git log`, the tree, installed versions, existing designs) and report every disagreement.

Then `coding-planner.md` "Order of work" and `coding-builder.md` "Order of work" run in order; no phase starts before the previous one is closed. An explicit direct-implementation request that names a draft or scope may skip design, plan, review, approval and digest binding. The session record names that authorization and source, creates an isolated worktree, runs the available baseline, and preserves the remaining safety, testing, integration and residue rules. A one-step request that changes no code skips design, scenarios, plan and approval, is recorded in the session record, and still runs the whole gate before the change and after it. Every other code change runs every phase.

## 3. Plans, approval, scratch

1. **One plan per multi-step request**, in `docs/plans/`, written by `coding-planner` in its Plan format. A plan is composed of ordered stages 1 through N; each stage is a complete working increment that can be tested on its own and contains one or more steps, and a plan has at most seven stages. A step is done only when its gates are green and recorded. `{repo}` is the repository's absolute path and `{plan}` the plan's absolute path.
2. **Approval binds one version.** Write `{plan}.sha256` beside the plan with `shasum -a 256 {plan} > {plan}.sha256`, `{plan}` absolute; the digest never goes in the plan itself. Nothing runs until `shasum -a 256 -c {plan}.sha256` prints `OK`, except a request covered by the explicit direct-implementation exception in section 2 The process. Any change to an approved plan is made online in the active session through the plan-change control: update the affected plan or design artifact, rebind the digest and record a new approval without switching profiles. That includes a change request, or a step that cannot get green without changing the design, a scenario or a gate.
3. **Scratch and residue.**
   - Temporary files go only under `{scratch}` = `$(cd "$TMPDIR" && pwd -P)/opencode/{plan-session}/{plan-name}`, with `{plan-session}` the session id of the plan header's record and `{plan-name}` the plan file name without `.md`. Until a plan exists, `{scratch}` = `$(cd "$TMPDIR" && pwd -P)/opencode/{session_id}`. Point `TMPDIR` and tool caches there.
   - At the end keep only deliverables and the items in the plan's `Retained` table (path, reason). Delete residue by absolute path, never by glob, and prove each with `test ! -e {path}` → `0`.
   - Never delete what predates the work, apart from the exceptions named in `coding-planner.md` "Residue steps", or what has unprovable origin: report it with `stat -f '%SB %Sm' {path}`.

## 4. Delegation

1. **Delegate everything possible:** exploration, reads, searches, fetches, command batches, drafts, reviews and step execution. The main session keeps only the user conversation, decisions, plan authorship, verification of returns, the session record and rule 4.5 Never delegate.
2. **Launch everything ready at once**; wait only on real dependencies.
3. **Brief.** Each brief carries one plan step in the format of `coding-planner.md` "Step contract", plus its boundaries: writable scope, untouched scope, own scratch subdirectory, gaps reported, no commit, push or release. Self-contained: absolute paths and all state, because subagents start empty. A brief has returned only when it lists every path it created, changed or deleted.
4. **Verify, never trust.** Re-run the delegated gates or inspect the diff before recording a step green.
5. **Never delegate:** user questions, approval, destructive or irreversible operations, secrets, baseline, stage-exit and final gates.
6. **At most two levels** below the main session, and only when the brief allows it. A subagent escalates to its launcher, never to the user.

## 5. References and secrets

1. Every file and directory by absolute path; every link as a clickable URL.
2. Never print a credential in full: prefix plus `****`. Never write one into a document or send it to a third party. Reuse credentials already given.
3. Remove personal identifiers before publishing; masking is not enough.

## 6. Code

1. **Hexagonal architecture.** The domain core depends on nothing external. Every entry point is an inbound adapter behind an inbound port; every external dependency is an outbound adapter behind an outbound port. Ports are abstractions; each adapter is one module implementing its port, with no hierarchy level beyond the port; arguments and returns use abstraction types. One composition root wires everything at runtime. Node names of the architecture tree are used unchanged in code.
2. **Four test tiers** under `tests/{unit,component,live,e2e}`:
   - unit per behaviour: in process, no I/O, positive and negative cases;
   - component per feature: fakes at the ports, one scenario per use case, negative cases included;
   - live per external dependency: the real dependency, one scenario per dependency use case;
   - e2e per use case: the real composition root, a positive and a negative case.
   Every use case has a negative scenario in every tier that covers it: invalid input, missing access, malformed response, failing dependency, boundary, timeout, cancellation. Unit, component and live tests with their negatives are written per feature during build; e2e is written and run last.
3. **100 % gates.**
   - E2e line and branch coverage 100 %, measured over every source file the architecture tree assigns to e2e, files never loaded counting as 0 %. Unit line and branch coverage is reported, not gated.
   - Mutation score 100 %, with the unit and component suites together as the killing tests: score = (killed + timeout) ÷ (killed + timeout + survived + no coverage). Every survivor gets a killing test, or an inline `# pragma: no mutate` marker whose comment names the operator and proves the mutant equivalent. Mutate changed files during build and the whole scope at the final gate. E2e has no mutation gate.
   - A check generated from the scenario tags fails on any missing suite, scenario, negative or gate; its output is the granularity report.
4. **Simple and maintainable.** The simplest design that meets every use case and gate (section 1.6 Simple, constructive and readable):
   - Abstractions only at ports (section 6.1 Hexagonal architecture) or where a use case needs two production implementations; never for a test fake alone.
   - Nothing speculative: no hooks, plugin points, options or compatibility layers without a use case.
   - Function over class, composition over inheritance, data over code, standard library over dependency, existing component over new; project idioms and tools already in use.
   - Components, processes, queues, caches or stores only for a use case or measured constraint, with their failure modes in the product tree.
   - Flat control flow, explicit names, one source of truth per value, no reflection or metaprogramming; simplify what cannot be followed instead of explaining it.
   - One README command per test tier; no generated or vendored code without its source.
   - Anything not justified in the architecture tree is removed.
5. **Specification-first, test-first.** Every behavior has one authoritative specification before implementation. Draft every applicable test with an independent oracle and create only the design-approved abstraction skeletons before any behavior exists. Run the drafted tests and record red evidence before implementation; implement the smallest behavior that turns them green, refactor under green, then record green and final proof. Never delete, skip or weaken a test to pass a gate. E2E scenarios are drafted before implementation and execute last through the real composition root.

## 7. Git

1. **Never work on the default branch.** Work only in the plan's worktree `{repo}/worktrees/{branch}`, `{branch}` = `{type}-{descriptive-name}` with `{type}` one of `feat`, `fix`, `docs`, `refactor`, `test`, `chore`. `{docs}` (section 8 Documents) is outside this rule: it stays in the session working directory and is never part of a worktree. The integrate step (`coding-planner.md` "Worktree steps") is the other exception.
2. **Credentials** live only in gitignored `.env` files, described by a tracked `.env.example`.
3. **Only the main session commits**; integration happens only after the user chooses merge or pull request.

## 8. Documents: `docs/` is the project directory

1. **`docs/` holds the project's documents**: design documents, plans, session records, research, issues and reference. `{docs}` = `$(cd docs && pwd -P)`, run in the session working directory.
2. **Directories**, one directory per document type: `docs/design/` (design documents, scenarios, diagrams), `docs/plans/` (plans and their `.sha256`), `docs/sessions/` (session records), `docs/research/`, `docs/issues/` (errors, root causes, blocked work), `docs/reference/` (fetched documentation with URL, date and SHA-256; measured facts).
3. **Names:** `YYYY-MM-DD-HH-MM-{descriptive-name}.{ext}` from `date +%Y-%m-%d-%H-%M`, lowercase, hyphenated; session records are `docs/sessions/{session_id}.md`; a plan's digest is `{plan}.sha256`. Exception: a diagram other than a document's main diagram keeps that document's timestamp (section 8.4 Diagrams).
4. **Diagrams** (kinds, notation, procedure and box check: skill `coding-diagrams`). Diagram sources of any extension may be created where the work needs them, with the export beside the source. Document diagrams keep `docs/design/` as home. Every design document (`coding-planner.md` "Design documents") and every plan has diagrams, each a source and its export:
   - **Files:** the main diagram is `{name}.drawio`, `{name}` = the document's `YYYY-MM-DD-HH-MM-{descriptive-name}`; every other diagram is `{name}-{kind}-{scope}.drawio`, `{kind}` and `{scope}` lowercase and hyphenated. One diagram per file (page links do not survive the SVG export).
   - **Kinds:** canonical: context, product tree, architecture, sequence (one per use case), state, data model, flowchart, plan; supplemental: deployment, class, threat model, user flow, wireframe, component library. A supplemental diagram never replaces a canonical one. Each diagram shows one level of detail, has the title "{Kind}: {scope}" and at most 15 boxes; a box that stands for a tree node carries the node's name unchanged.
   - **Links:** a box whose inside is drawn in another diagram (its zoom diagram) links to that SVG with `link="{file}.drawio.svg"` and its label ends with "→ {zoom title}"; one link per box. Over 15 boxes, related boxes become one group box, named for what they share, linking to a zoom diagram of them; a group box exists only in diagrams and changes no tree. A plan diagram is the exception: a plan has exactly one plan diagram, never split and never zoomed; it has at most seven stages, and every stage box lists its steps with who runs each one.
   - **Embeds:** the document embeds each of its diagrams once, the main one at the top, the others in the section they illustrate: `![{file}](../design/{file}.drawio.svg)` from `docs/plans/`, `![{file}]({file}.drawio.svg)` from `docs/design/`. The document ends with a Diagrams table: file, kind, title, parent, embed (a plan also lists the design diagrams it changes, embed "host: {document path}").
   - **Gate**, in `docs/design/`, for every file in the Diagrams table: `test {file}.drawio.svg -nt {file}.drawio && grep -c '<svg[^<>]*content=' {file}.drawio.svg` → `1`; `test -e {linked svg}` → `0` per embed and per `link=`; `python3 "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/coding-diagrams/scripts/box_check.py" {file}.drawio` → `ok`.
5. **Review rounds.** All document, plan, design, and code-review back-and-forth with the user runs in Plannotator, never in an editor plugin. The session's `decision` field (approved, annotated or dismissed) is the verdict. `coding-planner` holds initial document review rounds; an online amendment in either active profile follows the same `coding-planning` "Review rounds" method and records its approval source. Load skill `plannotator` before the first session; it is the reference for its commands, gates and questions.

## 9. Session continuity

1. **Session id.** Resolve the session id with the `session-id` tool at every start, resume and restart.
2. **Read the record.** Before anything else, read fully the current session's record `docs/sessions/{session_id}.md`, else the record named in the header of the plan being executed or changed; every session that executes a plan records its progress there. Never repeat a completed step unless the approved plan marks it `redo`.
3. **Create the record.** When no record is found, create one at intake: `# Session {session_id}`, then a **Status** block (phase, progress as steps done of total, current step, last gate result, changed paths, open review rounds and whose turn, open questions, and once a plan exists its path), then the `[x]`/`[ ]` step list. Update the Status at every phase change and handover. Each completed step gets one plain sentence (what was done, how it was checked, what changed) followed by its gate evidence. Closing the record means a final Status with the final gate result, every changed path, the `Retained` items and anything left open.
4. **One plan at a time.** Never interleave two plans: park new requests in the record and stop only at a green step.
5. **Subagents.** A subagent skips items 1 to 4 of this section and the whole-gate runs of section 1.5 Zero regressions: its brief (section 4.3 Brief) carries the state and the gates it runs, it reports new requests to its launcher, and it never writes a session record.

## 10. Tool use

- `system-reminder` blocks are harness instructions: follow them. Answer in GitHub-flavoured Markdown, in clear, concise, plain words.
- Run independent tool calls in parallel; prefer dedicated tools over shell; never chain shell commands for show.
- `write` creates or replaces whole files; `edit` replaces one exact, unique `oldString`.
- Match the surrounding style; treat unfamiliar files as the user's work.

## 11. Terms

- **Gate**: a command and its expected output; binary.
- **Whole gate**: the full check list in `coding-builder.md` "Whole gate"; every plan lists it as the rows of its Whole gate table.
- **Clean pass**: a review finds no high or medium finding and every gate that can run at that point re-runs green (for a plan or design document before approval: the diagram gate, and an approved plannotator decision when the rounds close).
- **Blocked**: a meaningful property that cannot be met; **exempt**: a property meaningless for the artifact.
- **Brief**: a delegation as a step plus boundaries.
- **Residue**: created or changed output that is neither a deliverable nor `Retained`.
- **Review round**: one plannotator session on a document plus its decision.
- **Diagram**: a source plus its export with the diagram embedded.
- **Authoritative section**: the single section that defines a requirement, decision, contract, command, gate or failure mode; other sections cite it by name.
- **Session record**: the file `docs/sessions/{session_id}.md` that logs a session's status and steps (section 9 Session continuity).
- **Plan step**: one step of a plan, with the nine fields of `coding-planner.md` "Step contract".
- **Configuration restoration**: returning every configuration the work changed to its recorded original, checked by comparing it with that record.
- **Host document**: the document that embeds a diagram and lists it in its Diagrams table.
- **Main diagram**: the diagram embedded at the top of its host document; its file is `{name}.drawio`.
- **Canonical kind**: one of the eight diagram kinds every project may need; **supplemental kind**: one of the six extra kinds (both listed in section 8.4 Diagrams).
- **Required diagrams**: the section of a host template that names the diagram kinds its document needs.
- **e2e**: the end-to-end test tier, which runs each use case through the real composition root; written in lower case.
- **Oracle**: what decides whether a test passed: a specification, a reference value or a recorded output. A gate's oracle is its expected output.
- **RTO** (recovery time objective): the longest acceptable time to restore a service; **RPO** (recovery point objective): the largest acceptable data loss, measured as time.
- **Fencing**: stopping a former holder of a lock or lease from writing after a new holder has taken over.
- **Producer** and **consumer** of a report: the step that writes the report and the step that reads it.

<!-- TOOL-MANAGED BLOCK -->
The block below this marker is owned by the tooling. Write nothing into it, and never edit or delete
what is there. On regeneration, carry it over byte for byte.

<!-- context7 -->
Use Context7 MCP to fetch current documentation whenever the user asks about a library, framework, SDK, API, CLI tool, or cloud service — even well-known ones like React, Next.js, Prisma, Express, Tailwind, Django, or Spring Boot. This includes API syntax, configuration, version migration, porting code between libraries, platforms, or SQL dialects, library-specific debugging, setup instructions, and CLI tool usage. Use even when you think you know the answer — your training data may not reflect recent changes. Prefer this over web search for library docs.

Do not use for: refactoring, debugging, or reviewing code that does not depend on a library or platform API, or general programming concepts.

## Steps

1. Always start with `resolve-library-id` using the library name and what to look up in the library's documentation, unless the user provides an exact library ID in `/org/project` format
2. Pick the best match (ID format: `/org/project`) by: exact name match, description relevance, code snippet count, source reputation (High/Medium preferred), and benchmark score (higher is better). If results don't look right, try alternate names or queries (e.g., "next.js" not "nextjs", or rephrase the question). Use version-specific IDs when the user mentions a version
3. `query-docs` with the selected library ID and what to look up in the library's documentation (not single words), scoped to a single concept. If the question spans multiple distinct concepts (e.g. routing and auth and caching), make a separate `query-docs` call per concept with the same library ID, unless the question is about how the concepts interact — combined queries dilute ranking and return shallow results for each topic
4. Answer using the fetched docs

## Library source code

If the `query-code` tool is available, use it when the docs do not answer an exact question: a signature or type, a default value, an option name, where an error message comes from, or how something works inside.

- Use a library ID that `resolve-library-id` marks with "Source code", usually the GitHub repository (e.g. `/colinhacks/zod`). `/websites/...` and `/llmstxt/...` IDs have no source
- Start with `grep` (set `fixed_strings` for error messages) or `definition` for a symbol, then `read` the file range in the result's "Next:" line
- For a version, pass its git tag in `version` (e.g. `v3.24.2`)
- Most questions need 1 to 4 `query-code` calls; stop at 6
- If it answers "being indexed", call again every 30 seconds for up to 3 minutes (a first index usually takes 1 to 3), then answer from `query-docs`. These calls do not count toward the 6
- Cite the file and line of the source you used
<!-- context7 -->
