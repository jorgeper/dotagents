---
name: dev-setup
description: Use when the person asks to set a repo up for their way of working ("set this project up", "make this project work like the others", "update this project's setup"), or when another dev skill (dev-start, dev-done, dev-release) found no "How work is done here" section in the repo's AGENTS.md and the person agreed to add it.
---

# Setting a project up for the dev skills

The dev skills (`dev-start`, `dev-review`, `dev-address`, `dev-prove`, `dev-done`, `dev-issues`, `dev-status`,
`dev-release`, `dev-install`) hold the process, the same in every project. What is one project's own is in one section of its `AGENTS.md`, which they read.
This skill writes that section, and adds the few things the process needs.

Setting up is the one piece of work done in the main checkout, on `main`, and not in a worktree: every
worktree is made from the committed `main`, so the section reaches one only once it is committed there.

## 1. Read the repo

Read before asking anything, and fill in every row you can from what is there:

| Look at | For |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, the README, `RELEASE.md` | what is already said about checking, trying, releasing, installing, and whether the project can be run with a home or a data folder of its own |
| `package.json`, `pyproject.toml`, `Cargo.toml`, `Package.swift`, `go.mod`, a `Makefile`, the lockfile | the install, typecheck, test, build and dev commands, and where the version is |
| `scripts/`, `bin/`, an `install.sh` | a release, install or try script of the project's own, and what the install one takes (`--help`, its first lines) |
| `.github/workflows/` | what runs on a tag, and which files it puts on the release |
| `git tag --list 'v*' --sort=-v:refname`, `gh release list --limit 5` | what has been released so far |
| `git worktree list`, `.claude/skills`, `.agents/skills` | worktrees in use, and skills of the project's own |

**A Space Monkey app** (its `package.json` depends on `spacemonkey`) gets its section from the kit: a new app has it, written by `spacemonkey new`. For one from before, take the section a new app has and put the app's name in; write nothing by looking.

**The project has skills of its own** for this (`work-start`, `work-done`, `deploy`, `issues`, `cut-release`):
say so and stop. Moving such a project is a piece of work the person asks for by name; the global skills
step aside there until then.

## 2. Ask only what cannot be seen

One question at a time, each with what you would pick and why:

- **How the project is installed on a machine**, when it is and no script or manual says: the command
  for a release, for `main` and for a worktree, for its plan, for what is installed, and to roll back.

## 3. The section

Under the heading `## How work is done here`, exactly these words, since the other skills look for them:

```markdown
## How work is done here

This project follows the `dev-*` skills (dev-start, dev-dispatch, dev-review, dev-address, dev-prove, dev-done, dev-issues, dev-status, dev-release, dev-install).
They read this table. `dev-setup` wrote it; change a row by hand when it is wrong.

| | |
|---|---|
| Worktrees | `../doc-work/<slug>` (beside the main checkout), on the branch `work/<slug>` |
| After making a worktree | `bun install --frozen-lockfile` |
| Check a change | `bun run typecheck`, then the nearest test file |
| Check before landing | `bun run typecheck`, then `bun test` |
| Try a change | `mac/build.sh`, then `open build/doc.app` |
| Prove a change | `DOC_HOME="$(mktemp -d)" bun run web --port <a free one>`, then the page at `/` with a document open |
| Install | `bash install.sh --release` for the newest release, `--release <version>` for one, `--main` for `main`, no flag for the checkout it is run in. `--plan` with any of them shows what would change and changes nothing. `--installed` says what is installed. `--rollback` puts back what was installed before the last install |
| Version is kept in | the tag, `package.json` and `mac/Info.plist` |
| Release | push the tag; the `build` workflow makes the GitHub release with `doc.dmg` and `SHA256SUMS.txt` |
```

| Row | What goes in it | Leave the row out when |
|---|---|---|
| Worktrees | the folder and the branch pattern: `../<the repo's folder>-work/<slug>`, beside the main checkout and written from it, so it is right on every machine | never |
| After making a worktree | what makes a fresh checkout usable (installing dependencies), in the form that installs what the lockfile says and never rewrites it (`bun install --frozen-lockfile`, `npm ci`) | nothing is needed |
| Check a change | the quick check while working | it is the same as the next row |
| Check before landing | the whole check: typecheck, lint and the whole test suite | never: with none, write `none yet` |
| Try a change | how work in progress is run on this machine, and any port never to use | there is no way yet |
| Prove a change | how an agent uses work in progress with nobody there, where nothing the person uses is touched: the command, with a throwaway home or data folder and a free port, and what to look at afterwards (the page, the output, a picture). `dev-prove` reads it. Where the project cannot be run apart and the person said that they look themselves: what an agent can still run (the checks, a build), what stands in the way, and the sentence "The rest is for the person's eyes.", exactly so, which the planner and a goal's guide read. Once it was tried (step 5), and never before, its last words are `Tried on <the day>.` | the **Try a change** row already is that: it installs nothing on this machine and needs no person, and no goal of the project is meant for a swarm, whose checklist reads this row. Or there is no way yet |
| Install | the project's install command: how it is asked for a release, `main` and the checkout, for a plan, for what is installed, and to roll back. `dev-install` has the four things the command must do ("What the Install row holds"); one it lacks is said in the row. For a Space Monkey app, `the spacemonkey-install skill` | the project is not installed on a machine, or has no command for it yet |
| Version is kept in | `the tag`, and each file that holds the number | never |
| Release | the project's own command, or `push the tag` and what must exist afterwards (the workflow's name, the release's files). With no script and no workflow: `push the tag`, and that nothing builds the release's files yet | never |
| More | a longer manual (`RELEASE.md`) | there is none |

The **After making a worktree** row is run again later: in the main checkout before a release's checks,
and in a worktree that lands after `main` moved. So what it holds must be safe to run twice.

A row holds a sentence where a command is not enough. Rules no row can say stay as ordinary sections of the
project's `AGENTS.md`.

## 4. Show it, then write

Show the section and the list of everything else that would be added, and write on a yes:

- **`AGENTS.md`**: the section, at the end. When there is no `AGENTS.md`, make one with a title
  (`# Working on <the project>`) and a line saying what the project is and where the README is.
- **`CLAUDE.md`**, when there is none: a file with the one line `@AGENTS.md`, which makes Claude Code read
  `AGENTS.md`. Not a link: links break on Windows. When `CLAUDE.md` is a real file with rules in it, or a
  link to `AGENTS.md` already, leave it and say so.
- **`CHANGELOG.md`**, when there is none:

  ```markdown
  # Changelog

  What changed for the people who use <the project>, newest first.

  ## Unreleased
  ```
- **`.gitignore`**: lines for secrets (`.env*`, key files), when missing, as the global rules say.

## 5. Try the Prove a change row once

The row says that an agent can use the project without touching what the person uses. Until it was run,
that is a claim, and a swarm runs no goal on a claim: a goal's checklist (`dev-goals`, "How a goal is run")
holds only for a row that says when it was tried. So it is tried once, when it is written, and again when
it was changed. With no such row, nothing is tried.

1. **Read it before it is run.** A row that starts the project with no home or data folder of its own, or
   on a port the person uses, is not run: say what is missing, and stop here.
2. **Look at the person's own first:** the data folder and the port the project has when they run it (the
   README, the **Try a change** and **Install** rows, what the code takes when nothing is said). Write down
   the newest file in that folder with its time, and what listens on that port.
3. **Run what the row says, from a copy**, and never from the main checkout, where a build leaves files:
   `git clone -q --no-hardlinks <main> <scratch folder>/<repo>-try`, then the **After making a worktree**
   row there. With a throwaway home or data folder, and a port nothing listens on. Look at what the row
   says to look at.
4. **Look at the person's own again:** no file of their folder is newer than the start of the try, and
   their port has what it had.
5. **Stop what was started**, and remove the copy and the throwaway folders.

| The try | Then |
|---|---|
| held: it ran, what the row names was there, and nothing of the person's changed | the row's last words become `Tried on <today, as 2026-03-09>.`, written exactly so: the planner's script and jackrabbit read them |
| did not run, or did not show what the row names | the row stays without those words. Say what happened, and what the row would have to say |
| changed something of the person's | say that first: each file of theirs that was written or changed, by name. Remove and put back nothing of it: that is theirs to decide. The row's last words become `Not safe: <what it touched>.`, written exactly so and committed as a try's line is: no session runs such a row (`dev-prove`), and it is not tried again as it is |

Whoever changes what the row runs takes `Tried on ...` or `Not safe: ...` off it, and it is tried again.

**Asked for the try alone** ("try once how pasta says a change is proven"): this step and nothing else of
the skill. Nothing is shown first, and the one line is committed as step 6 says, with the message `The way
a change is proven was tried`.

## 6. Ask to commit it

When the agent's sandbox keeps `.git` from being written (Codex without approval does), say so and give the
person the two lines to run themselves; the files stay as written.

On `main`, in the main checkout, only the files this skill wrote, after reading the diff as before any
commit: `Set the project up for the dev skills`. On a no, say that the other skills will not find the
section in a worktree until it is committed.

## 7. Say what was not done

- Nothing was pushed.
- The release workflow was not changed. When it writes the release's notes from something other than
  `CHANGELOG.md`, say so and offer that as a piece of work of its own.
- Each row you could not work out, and what you wrote there meanwhile.
- A **Prove a change** row that does not say it was tried, and why: no swarm runs a goal there until it
  does.

**A runner** (its first message said so, or its terminal has the label `dev.run` for a setup) says this in its
report, and stops and ends as `runner.md` in the `dev-dispatch` skill's folder says.

## Run again ("update this project's setup")

Compare the section with the repo as it is now and with the rows above. Propose each change with the old and
the new text side by side. Never rewrite a row the person changed without showing the difference. A
**Prove a change** row that does not say it was tried is tried (step 5).
