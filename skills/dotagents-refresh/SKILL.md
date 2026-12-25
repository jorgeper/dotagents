---
name: dotagents-refresh
description: Use when the person asks to update, refresh, reinstall or check their global agent setup on this machine ("refresh dotagents", "update my skills", "check my agents", "dotagents doctor", "is dotagents up to date", "what version of dotagents is installed"), or when a global skill or rule they say they changed is not the one this session has.
---

# Refreshing dotagents on this machine

dotagents is the person's global agent setup: one rules file and a folder of skills, kept in the repo
`jorgeper/dotagents`. Each machine has a clone of it, and **copies** of the rules and skills where each
agent looks. Nothing is linked, so a change reaches a machine only when it is copied again.

**A machine gets releases, not `main`.** A release is a tag `vX.Y.Z`. What is landed on `main` and not
released yet reaches no machine by a refresh.

This skill brings any machine up to date, from any folder, and checks it. In the clone itself, installing
`main` or a worktree, and rolling back, is the `dev-install` skill, from the **Install** row of the clone's
`AGENTS.md`: the same `install.sh`.

| | |
|---|---|
| The clone | the folder named in `~/.config/dotagents/source` |
| What this machine has | `~/.config/dotagents/install.json`: a release, `main` or a checkout, with its commit. A machine last installed by a release from before that file has only `~/.config/dotagents/version`, one line saying the same |
| What it had before | `~/.config/dotagents/previous.json`: what `install.sh --rollback` puts back |
| What was copied | `~/.config/dotagents/installed` |
| The copies | `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.copilot/copilot-instructions.md`, each skill under `~/.claude/skills` and `~/.agents/skills`, and the status line script, `statusline.py` in `~/.claude` and `~/.copilot`, with `statusline_resume.py` beside it in `~/.claude` |
| What was set | `~/.config/dotagents/settings`: the keys that turn the status line on, in `~/.claude/settings.json`, `~/.copilot/settings.json` and `~/.codex/config.toml` |

## On Windows

Use Git Bash, not whichever `bash` is first on PATH (it may be WSL). From PowerShell:

```powershell
$bash = Join-Path (Split-Path (Split-Path (Get-Command git.exe).Source)) 'bin\bash.exe'
$clone = & $bash -c 'cygpath -w -f ~/.config/dotagents/source'
```

Check that this is Git for Windows' `bin\bash.exe`; if Git is a shim, locate the real installation first.
The source file holds a Git Bash path, not a PowerShell path. With no source file, skip the second line.
For `bash <clone>/install.sh ...` below use `& $bash "$clone\install.sh" ...`.

## Refresh

1. **Find the clone:** read `~/.config/dotagents/source`. No such file: dotagents was never installed on this
   machine. Say so and follow "A machine that never had it".
2. **Learn of new releases:** `git -C <clone> fetch --tags origin`. A release is read from its tag and
   installed by its own copy of `install.sh`, so work in progress in the clone's folder is safe. When the
   clone is on `main` with nothing uncommitted and nothing unpushed, also `git -C <clone> pull --ff-only`, so
   the script that starts the install is a current one; otherwise leave the folder as it is.
3. **Install the newest release:** `bash <clone>/install.sh --release`, and report every line it printed.
   Run the script from the main checkout, not from a worktree.
   - "There is no release yet": say so. Install nothing else in its place unasked.
   - A release by name ("put v0.3.0 back"): `bash <clone>/install.sh --release v0.3.0`.
4. **Say** which release this machine has now and which it had before (what this machine has, read
   before step 3), what changed (the lines from step 3, and that release's section of `CHANGELOG.md`:
   `git -C <clone> show <tag>:CHANGELOG.md`), and that sessions already open keep the old rules until they
   are told to read them again, or are started again.
   - **The script names what changed under them**, in its last line ("Sessions that are open still go by
     what they read before. Changed under them: the rules, dev-dispatch. ..."), and in
     `~/.config/dotagents/reread`, a name on each line. No such line: nothing an open session read has
     changed.
   - **Tell the planner, where there is one**, in one line, and say to the person that you did. The planner
     is the terminal in `planner` of `~/.config/dev/board.json`, where that file is there and `hc` knows the
     terminal:

     ```sh
     hc send <planner> "dotagents was installed again on this machine. Changed under open sessions: <the names, as the script printed them>. Read again what you go by of these, before your next answer."
     ```

     It reads its own rules again, and passes the same on to a lane's session with the next thing it sends
     there. No other session is sent a line: a session that waits on the person would lose that mark.
   - **Say to the person** which kinds of session are open with the old rules, when you can see them (`hc
     list`), and the words that put one right: "read your rules again", said in its tab.
5. **Check the agents** below after a successful refresh or first install. Use the same tag as the install.

**This machine had a checkout or `main`, not a release** (`"source"` is `checkout` or `main`; the
version file says "the checkout ..."): someone was trying a change here. Say so before step 3, since a refresh replaces what was being tried with the release.

"Is it up to date" and "what version is installed": what this machine has, then
`git -C <clone> fetch --tags origin` and `bash <clone>/install.sh --release --check`. Change nothing.

## Check the agents

For "dotagents doctor" or "check my agents", read the clone and what this machine has, and run
`bash <clone>/install.sh --release <installed tag> --doctor`. For an installed checkout use its
`bash install.sh --doctor` instead, and for an installed `main`, `bash <clone>/install.sh --main --doctor`. Releases before v0.8.0 only support `--check`.

Report the copy differences and each CLI's result. A `note` line says what a refresh would settle (a
checkout in place of a release, a newer release) or names skills that did not come from dotagents: say
which agents lack each one, and ask whether it belongs in dotagents. Remove none of them. `skip` means not on PATH; `UNKNOWN` is not proof a
plugin is missing. If the plugin is disabled or installed but not visible, say so, do not reinstall it.
For **plugin missing**, offer once to install Matt Pocock's skills for the named agents. Only on a yes,
use the commands shown, skipping an already registered marketplace after checking its source. Stop on
an error. Run the doctor again and say to start new sessions. Never substitute a built-in reviewer.

## Trying a change before it is released

`bash install.sh` with no `--release`, run in a checkout (the main one, or an item's worktree), installs what
that checkout holds as it is now, committed or not. That is for the machine where dotagents is worked on.
`bash <clone>/install.sh --release` puts the newest release back, and `--rollback` what was installed
before the try.

## A copy that was edited on this machine

`install.sh` prints `EDITED` for a copy that is no longer what it installed, leaves it alone, and ends with
status 2. Someone, or an agent, changed a skill where it is installed and not in the clone. Never settle it
by yourself:

1. Show the difference: `diff -ru <clone>/skills/<name> ~/.claude/skills/<name>` (or the rules file).
2. Ask which is wanted:
   - **Keep the edit:** it becomes a piece of work on dotagents like any other: copy it into a worktree of
     the clone (the `dev-start` skill), so it can be landed and released. The copy stays as it is
     until a release holds the edit.
   - **Drop the edit:** `bash <clone>/install.sh --release --force`. It replaces every edited copy, so name each one it
     would replace before running it.

**An `EDITED` line that names a settings file** (`settings.json`, `config.toml`) is about one key in it,
named in the line: this machine has its own status line, or the file is one the script will not rewrite
(the line says why). Show the key as it is in the file, and ask:

- **Keep it:** nothing to do. The line comes back at every refresh, and that is expected.
- **Take dotagents':** `--force`, as above. A file the script will not rewrite stays as it is even then:
  the key is set by hand, to the value a fresh machine gets (README, "The status line").

## Changing a skill or a rule

Always in the clone, in a worktree (the `dev-start` skill), never in the copies: an edit to a copy
is lost at the next refresh, or blocks it. It reaches every machine once it is landed, released
(`dev-release`) and refreshed there.

## A machine that never had it

```sh
git clone https://github.com/jorgeper/dotagents ~/src/dotagents     # the repo is public: no sign-in needed
bash ~/src/dotagents/install.sh --release
```

On Windows, run both in Git Bash, which comes with Git for Windows. Files that were already where a copy
goes are reported as `EDITED` and left alone: show them to the person before anything replaces them.
