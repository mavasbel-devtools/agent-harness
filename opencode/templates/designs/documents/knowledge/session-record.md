# Session continuity record

Preserve enough verified state for another session to resume without repeating completed work.

## Record selection and identity

Select at intake when no current record exists, or update the existing record on resume/handover. The completed file is docs/sessions/{session_id}.md with heading `Session {session_id}`. Resolve the active ID with the session-id tool. Subagents do not create or update session records; their launcher records their returns. Follow AGENTS.md section 9 rather than creating a second competing history.

## Status

Record phase, progress as steps done of total, current step, last gate result, every changed absolute path, open review rounds and whose turn, open questions, and plan path once it exists. At handover state the next allowed action and dependencies; park a new request without interleaving plans.

## Step ledger

Use `[x]`/`[ ]` steps. Each completed step gets one sentence saying what was done, how it was checked, and what changed, followed by literal command, absolute working directory, expected and observed exit/output, and evidence path. Record baseline failures separately from new failures. Never repeat a done step unless the approved plan marks it redo.

## Decisions and boundaries

Record request/intake scope, approval source, bound plan/digest, review result paths/verdicts, delegated writable boundaries/returns, pending questions with verifiers, blockers, and authorization for irreversible actions. Keep facts in their authoritative design/plan and link them here.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **state** main diagram of session phase transitions, approval guards, blocked/parked states, and closure. Store it in docs/design and reference it from the record; AGENTS.md section 8.4 governs filenames, exports, embeds, inventory, and gates. Do not misplace diagrams in docs/sessions.

## Continuity and closure gates

Bind the actual session-record consistency and residue checks to inspected project definitions: absolute working directory, exact command, definition path:line, expected exit/output. Require exit 0, ledger/status counts equal, all completed gates evidenced, changed paths complete, and no unaccounted owned residue. Record section 8.4 diagram commands/results. If no checker exists, name the planned check and block validated-closure claims until implemented.

## Final status and negative requirements

Close with final gate result, every changed path, retained items with reasons, and anything still open. No credential values, unverified completion, erased blocker, foreign-file deletion, or repeated plan execution. Include failed gate, interrupted tool call, dismissed review, missing access, and handover recovery. Finish with the Diagrams table and review/evidence references.
