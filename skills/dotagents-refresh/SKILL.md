---
name: dotagents-refresh
description: Use when the person asks to update, refresh, reinstall or check their global agent setup on this machine ("refresh dotagents", "update dotagents", "update my skills", "pull my latest skills", "is dotagents up to date", "what version of dotagents is installed"), or when a global skill or rule they say they changed is not the one this session has.
---

# Refreshing dotagents on this machine

dotagents is the person's global agent setup: one rules file and a folder of skills, kept in the repo
`jorgeper/dotagents`. Each machine has a clone of it, and **copies** of the rules and skills where each
agent looks. Nothing is linked, so a change reaches a machine only when it is copied again.

**A machine gets releases, not `main`.** A release is a tag `vX.Y.Z`. What is landed on `main` and not
released yet reaches no machine by a refresh.

| | |
|---|---|
| The clone | the folder named in `~/.config/dotagents/source` |
| What this machine has | `~/.config/dotagents/version`: a release, or a checkout and its commit |
| What was copied | `~/.config/dotagents/installed` |
| The copies | `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.copilot/copilot-instructions.md`, and each skill under `~/.claude/skills` and `~/.agents/skills` |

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
4. **Say** which release this machine has now and which it had before (`~/.config/dotagents/version`, read
   before step 3), what changed (the lines from step 3, and that release's section of `CHANGELOG.md`:
   `git -C <clone> show <tag>:CHANGELOG.md`), and that sessions already open keep the old rules until they
   are started again.

**This machine had a checkout, not a release** (the version file says "the checkout ..."): someone was
trying a change here. Say so before step 3, since a refresh replaces what was being tried with the release.

"Is it up to date" and "what version is installed": the version file, then `git -C <clone> fetch --tags origin`
and `bash <clone>/install.sh --release --check`. Change nothing.

## Trying a change before it is released

`bash install.sh` with no `--release`, run in a checkout (the main one, or an item's worktree), installs what
that checkout holds as it is now, committed or not. That is for the machine where dotagents is worked on.
`bash <clone>/install.sh --release` puts the newest release back.

## A copy that was edited on this machine

`install.sh` prints `EDITED` for a copy that is no longer what it installed, leaves it alone, and ends with
status 2. Someone, or an agent, changed a skill where it is installed and not in the clone. Never settle it
by yourself:

1. Show the difference: `diff -ru <clone>/skills/<name> ~/.claude/skills/<name>` (or the rules file).
2. Ask which is wanted:
   - **Keep the edit:** it becomes a piece of work on dotagents like any other: copy it into a worktree of
     the clone (the `spacemonkey-start` skill), so it can be landed and released. The copy stays as it is
     until a release holds the edit.
   - **Drop the edit:** `bash <clone>/install.sh --release --force`. It replaces every edited copy, so name each one it
     would replace before running it.

## Changing a skill or a rule

Always in the clone, in a worktree (the `spacemonkey-start` skill), never in the copies: an edit to a copy
is lost at the next refresh, or blocks it. It reaches every machine once it is landed, released
(`spacemonkey-release`) and refreshed there.

## A machine that never had it

```sh
git clone https://github.com/jorgeper/dotagents ~/src/dotagents     # needs a GitHub sign-in: the repo is private
bash ~/src/dotagents/install.sh --release
```

On Windows, run both in Git Bash, which comes with Git for Windows. Files that were already where a copy
goes are reported as `EDITED` and left alone: show them to the person before anything replaces them.
