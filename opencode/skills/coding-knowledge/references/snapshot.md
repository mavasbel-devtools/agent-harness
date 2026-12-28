# Snapshot method

Read a bounded window of the OpenCode session database into one private SQLite snapshot, then query that snapshot instead of the live database.

## Source

The source defaults to `${XDG_DATA_HOME:-$HOME/.local/share}/opencode/opencode.db`. Pass `--source` to read another path.

Open the source with `sqlite3` in read-only mode (`mode=ro`) and never create a second handle to it. A read-only connection cannot write, so the source database, its `-wal` and its `-shm` files stay unchanged; the script also refuses an output path that already exists.

## Tables never read

The script never reads `credential`, `env_secret` or `account`. It names its five source tables literally and rejects any other read.

## Redaction

Every text passes `redact` before storage. Home paths become `~`, and secret-looking values become `[redacted: {kind}]`. An oversized payload is stored as `[oversized]`, and a text that is only a secret keeps its placeholder, never the original.

## Window and order

The window covers sessions whose `time_updated` falls in `[start, end)`, where the window ends at `--now` (default the current UTC time) and starts `--days` before it. `--days` defaults to `7` and accepts a positive integer up to `7`. A fixed `--now` makes two runs identical.

Sessions are stored latest-first by `time_updated` descending, then session id descending. Messages are stored latest-first by sequence descending, then message id descending. Parts within one message stay in ordinal order so a message reads from start to end. The snapshot records `meta.order = latest-first`.

Pass `--session ID` to restrict the snapshot to one session. The session must still have `time_updated` inside the window; an empty id is refused with exit `2`.

## Invocation

    python3 -B snapshot.py --out PATH [--days N] [--now ISO8601] [--source PATH] [--session ID]

On success the command prints one line: `snapshot {path}: {sessions} sessions, {messages} messages, {parts} parts`, and exits `0`.

## Refusal

A refused window, a missing table or an unreadable source prints one line `snapshot: {reason}`, whose reason is a fixed code, and nothing on standard output, then exits `2`; any partial output is removed. The reason names the object path, never its contents.

## Attribution

Each tool path is recorded in `artifact_use` when it names one harness artifact:

| Kind | Path shape | Stored name |
|---|---|---|
| `rule` | `/opencode/AGENTS.md` | `AGENTS.md` |
| `profile` | `/agents/{profile}.md` | `{profile}` |
| `skill` | `/skills/coding-{skill}/SKILL.md` | `coding-{skill}` |
| `template` | `/skills/coding-{skill}/assets/templates/{relative}` | `{relative}` |
| `script` | `/skills/coding-{skill}/scripts/{relative}` | `coding-{skill}/scripts/{relative}` |
| `reference` | `/skills/coding-{skill}/references/{relative}` | `coding-{skill}/references/{relative}` |
| `managed` | `/opencode/managed/{relative}` | `managed/{relative}` |

An unrelated path records nothing.

## Reporting

A redacted or refused window is reported as such in the retrospective. Make no claim from it without saying what was hidden or refused.
