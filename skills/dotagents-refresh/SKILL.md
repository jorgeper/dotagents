---
name: dotagents-refresh
description: Use when the person asks to update, refresh, reinstall or check their global agent setup on this machine ("refresh dotagents", "update dotagents", "update my skills", "pull my latest skills", "is dotagents up to date", "what version of dotagents is installed"), or when a global skill or rule they say they changed is not the one this session has.
---

# Refreshing dotagents on this machine

dotagents is the person's global agent setup: one rules file and a folder of skills, kept in the repo
`jorgeper/dotagents`. Each machine has a clone of it, and **copies** of the rules and skills where each
agent looks. Nothing is linked, so a change reaches a machine only when it is pulled and copied again.

| | |
|---|---|
| The clone | the folder named in `~/.config/dotagents/source` |
| What was copied, and when it was last the same as the clone | `~/.config/dotagents/installed` |
| The copies | `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.copilot/copilot-instructions.md`, and each skill under `~/.claude/skills` and `~/.agents/skills` |

## Refresh

1. **Find the clone:** read `~/.config/dotagents/source`. No such file: dotagents was never installed on this
   machine. Say so and follow "A machine that never had it".
2. **Look before pulling:** `git -C <clone> status --short` and `git -C <clone> log --oneline origin/main..main`.
   Changes that are not committed, or commits that are not pushed, are the person's work in progress: say
   what is there. They do not stop a refresh; what is installed is whatever the clone holds.
3. **Pull:** `git -C <clone> pull --ff-only`. When it refuses, say what it said and stop: do not merge, rebase
   or reset there unasked.
4. **Copy:** `bash <clone>/install.sh`, and report every line it printed.
5. **Say** which commit is installed now, what changed (the lines from step 4, and
   `git -C <clone> log --oneline <before>..HEAD` for what the pull brought), and that sessions already open
   keep the old rules until they are started again.

"Is it up to date" and "what is installed": `git -C <clone> fetch`, then
`git -C <clone> log --oneline HEAD..origin/main` and `bash <clone>/install.sh --check`. Change nothing.

## A copy that was edited on this machine

`install.sh` prints `EDITED` for a copy that is no longer what it installed, leaves it alone, and ends with
status 2. Someone, or an agent, changed a skill where it is installed and not in the clone. Never settle it
by yourself:

1. Show the difference: `diff -ru <clone>/skills/<name> ~/.claude/skills/<name>` (or the rules file).
2. Ask which is wanted:
   - **Keep the edit:** copy it into the clone (`cp -R` over `<clone>/skills/<name>`), so it can be committed
     there, and run `bash <clone>/install.sh` again.
   - **Drop the edit:** `bash <clone>/install.sh --force`. It replaces every edited copy, so name each one it
     would replace before running it.

## Changing a skill or a rule

Always in the clone, never in the copies: an edit to a copy is lost at the next refresh, or blocks it. After
the edit, `bash <clone>/install.sh` puts it in place on this machine; committing and pushing are the
person's to ask for.

## A machine that never had it

```sh
git clone https://github.com/jorgeper/dotagents ~/src/dotagents     # needs a GitHub sign-in: the repo is private
bash ~/src/dotagents/install.sh
```

On Windows, run both in Git Bash, which comes with Git for Windows. Files that were already where a copy
goes are reported as `EDITED` and left alone: show them to the person before anything replaces them.
