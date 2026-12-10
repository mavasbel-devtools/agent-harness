---
name: obsidian-docs
description: Load before preparing a docs/ Obsidian vault or holding review rounds on a design document or plan (AGENTS.md 8.1, plan.md "Review rounds") - Commentator 0.2.7 and Vault Nickname 1.1.12 setup, naming the vault after its repository, registering it with or without obs, handover, take-back with the text-loss check, and closing.
---

# Obsidian docs vault and review rounds

The rules are in AGENTS.md 8.1 and 8.5 and in plan.md "Review rounds". This skill gives the procedure.

## Vault ready (once per vault)

`{docs}` is defined in AGENTS.md 8.1.

1. **Plugins.** Install each missing plugin into `{docs}/.obsidian/plugins/{id}/`. Its `manifest.json` is missing when it is not installed:

   | id | Release | Files |
   |---|---|---|
   | `commentator` | `https://github.com/Fevol/obsidian-criticmarkup/releases/download/0.2.7/` | `main.js styles.css manifest.json` |
   | `vault-nickname` | `https://github.com/rscopic/obsidian-vault-nickname/releases/download/1.1.12/` | `main.js manifest.json` |

   If a `manifest.json` exists with another version, ask the user before replacing that plugin's files with the pinned release.

   Download command: `mkdir -p "{docs}/.obsidian/plugins/{id}" && for f in {files}; do curl -fsSL -o "{docs}/.obsidian/plugins/{id}/$f" "{release}$f" || exit 1; done`.
2. **Enable them.** Create `{docs}/.obsidian/community-plugins.json` as `["commentator","vault-nickname"]` when it is absent. Ask the user before changing an existing one.
3. **Gate:**
   - `grep -c '"version": "0.2.7"'` on Commentator's `manifest.json` → `1`;
   - `grep -c '"version": "1.1.12"'` on Vault Nickname's `manifest.json` → `1`;
   - `test -s` on every downloaded `main.js` and on `styles.css` → `0`.
4. **Register and open** (macOS; on Linux use `xdg-open` instead of `open` and `${XDG_CONFIG_HOME:-$HOME/.config}/obsidian/obsidian.json`).
   - **With `obs`.** `obs` is a zsh function in `~/.zprofile`, so the agent's shell does not see it. Run `zsh -lc 'obs "{docs}"'`. It prints `obs: opened {docs}`; anything else is a failure.
   - **Without `obs`.** Use this when `zsh -lc 'type obs' | grep -c '^obs is a shell function'` does not print `1`, when `obs` fails, or when Obsidian knows no vault yet (then `obs` itself says so). Run `open "obsidian://choose-vault"` and ask the user, once, to choose *Open folder as vault* on `{docs}`.
   - **Proof:** `grep -cF '"{docs}"' "$HOME/Library/Application Support/obsidian/obsidian.json"` → `1`.
5. **Name it after the repository.** Obsidian names a vault after its folder, so every vault would show as `docs`.
   - Vault Nickname uses the parent folder's name, which is the repository name, as the default nickname. Nothing more is needed.
   - Never use Obsidian's own *Rename vault*: it also renames the folder (Obsidian help, "Manage vaults"), and `docs/` must stay `docs/`.
   - To change the nickname, ask the user to right-click the vault in the vault switcher and choose the Vault Nickname entry, or to use the plugin's settings.
6. **The user's part.** Ask the user to turn off Restricted mode and enable both plugins. Turning off Restricted mode is always left to the user.
   - **Proof:** the window title and the vault switcher show the repository name. The user confirms this in the chat.

## Hand over (the agent's turn ends)

1. Check that the reviewers of plan.md "Loops" stopped there (a clean pass, or the open findings recorded and named to the user), and that every agent change is a signed mark.
2. Save the agent copy as `{scratch}/review/{name}-rNN-agent.md`. `NN` is the two-digit round number; the first handover is `r00-agent`.
3. Open the document in Obsidian yourself; the user clicks nothing, because OpenCode's terminal app does not open `obsidian://` links. `{absolute path}` is the document's absolute path and `{relative path}` its path inside `{docs}`. These are macOS commands; on Linux use `xdg-open` and `${XDG_CONFIG_HOME:-$HOME/.config}/obsidian/obsidian.json`.
   - Find the vault id `{id}`, the key Obsidian gives each vault (vault names are not unique: every vault here is named `docs`): `python3 -c 'import json,sys;print(*[k for k,v in json.load(open(sys.argv[1]))["vaults"].items() if v["path"]==sys.argv[2]])' "$HOME/Library/Application Support/obsidian/obsidian.json" "{docs}"`. If it prints nothing, register the vault ("Vault ready", step 4) and look again.
   - Run `test -e "{absolute path}"; echo $?`. Anything but `0`: stop and report the wrong path.
   - Run `open "obsidian://open?path=$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "{absolute path}")"`. It starts Obsidian if needed.
   - Check with the Obsidian CLI (`obsidian`, shipped with Obsidian) that the document is the active file: `obsidian vault={id} file | awk -F'\t' '$1=="path"{print $2}'` must print `{relative path}`. Repeat it once a second until it prints `{relative path}`, for at most 10 seconds; any other output in between, empty or an error, means try again. The CLI prints errors such as `Vault not found.` with exit status 0, so check the text, never only the exit status. If it has not printed `{relative path}` after 10 seconds: stop and report the last output.
   - Give the absolute path in the chat.
4. Write in the session record that it is the user's turn.

## Take back (the user ended the turn in the chat)

1. Save the user copy as `{scratch}/review/{name}-rNN-user.md`.
2. Run `diff -u` on the last agent copy and the user copy. List every mark and every unmarked edit.
3. **Text-loss check.** Commentator is beta and may lose text. Every agent mark in the last agent copy must still be there, or the user answered it.
   - If one vanished, ask the user.
   - If the user says they did not remove it, restore the agent copy and re-apply the user's marks.
4. Answer every mark, then hand over again.

## Close

See plan.md "Review rounds": only the user closes.
