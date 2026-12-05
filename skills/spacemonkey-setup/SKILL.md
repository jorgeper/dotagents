---
name: spacemonkey-setup
description: Use when the person asks to set a repo up for their way of working ("set this project up", "set up Space Monkey here", "make this project work like the others", "update this project's setup"), or when another Space Monkey skill (spacemonkey-start, spacemonkey-done, spacemonkey-release, spacemonkey-deploy) found no "How work is done here" section in the repo's AGENTS.md and the person agreed to add it.
---

# Setting a project up for the Space Monkey skills

The Space Monkey skills (`spacemonkey-start`, `spacemonkey-review`, `spacemonkey-address`, `spacemonkey-done`, `spacemonkey-issues`,
`spacemonkey-release`, `spacemonkey-deploy`) hold the process,
the same in every project. What is one project's own is in one section of its `AGENTS.md`, which they read.
This skill writes that section, and adds the few things the process needs.

Setting up is the one piece of work done in the main checkout, on `main`, and not in a worktree: every
worktree is made from the committed `main`, so the section reaches one only once it is committed there.

## 1. Read the repo

Read before asking anything, and fill in every row you can from what is there:

| Look at | For |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, the README, `RELEASE.md` | what is already said about checking, trying, releasing, deploying |
| `package.json`, `pyproject.toml`, `Cargo.toml`, `Package.swift`, `go.mod`, a `Makefile`, the lockfile | the install, typecheck, test, build and dev commands, and where the version is |
| `scripts/`, `bin/` | a release, update or try script of the project's own |
| `.github/workflows/` | what runs on a tag, and which files it puts on the release |
| `git tag --list 'v*' --sort=-v:refname`, `gh release list --limit 5` | how versions have been named so far |
| `git worktree list`, `.claude/skills`, `.agents/skills` | worktrees in use, and skills of the project's own |

**The project has skills of its own** for this (`work-start`, `work-done`, `deploy`, `issues`, `cut-release`):
say so and stop. Moving such a project is a piece of work the person asks for by name; the global skills
step aside there until then.

## 2. Ask only what cannot be seen

One question at a time, each with what you would pick and why:

- **Client app or server app?** A client app is released for people to download and has no deploy. A server
  app is installed somewhere. Usually plain from the repo: then say it, do not ask.
- **The channels**, when the default is wrong. A client app: alpha, beta, stable. A server app: candidate,
  release.
- **A server app: where a deploy goes**, and the commands to install the newest, install a tag, list and
  roll back, when no script or manual says.

## 3. The section

Under the heading `## How work is done here`, exactly these words, since the other skills look for them:

```markdown
## How work is done here

This project follows the `spacemonkey-*` skills (spacemonkey-start, spacemonkey-review, spacemonkey-address, spacemonkey-done, spacemonkey-issues, spacemonkey-release, spacemonkey-deploy).
They read this table. `spacemonkey-setup` wrote it; change a row by hand when it is wrong.

| | |
|---|---|
| Kind | client app |
| Worktrees | `../doc-work/<slug>` (beside the main checkout), on the branch `work/<slug>` |
| After making a worktree | `bun install --frozen-lockfile` |
| Check a change | `bun run typecheck`, then the nearest test file |
| Check before landing | `bun run typecheck`, then `bun test` |
| Try a change | `mac/build.sh`, then `open build/doc.app` |
| Channels | alpha, beta, stable |
| Version is kept in | the tag, `package.json` and `mac/Info.plist` |
| Release | push the tag; the `build` workflow makes the GitHub release with `doc.dmg` and `SHA256SUMS.txt` |
| Deploy | none |
```

| Row | What goes in it | Leave the row out when |
|---|---|---|
| Kind | `client app` or `server app` | never |
| Worktrees | the folder and the branch pattern: `../<the repo's folder>-work/<slug>`, beside the main checkout and written from it, so it is right on every machine | never |
| After making a worktree | what makes a fresh checkout usable (installing dependencies) | nothing is needed |
| Check a change | the quick check while working | it is the same as the next row |
| Check before landing | the whole check: typecheck, lint and the whole test suite | never: with none, write `none yet` |
| Try a change | how work in progress is run on this machine, and any port never to use | there is no way yet |
| Channels | the names a version may be cut under | never |
| Version is kept in | `the tag`, and each file that holds the number | never |
| Release | the project's own command, or `push the tag` and what must exist afterwards (the workflow's name, the release's files). With no script and no workflow: `push the tag`, and that nothing builds the release's files yet | never |
| Deploy | `none`, or the commands to install the newest, install a tag, list and roll back, and who each reaches | never |
| More | a longer manual (`RELEASE.md`) | there is none |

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
- **The label** the issues skill reads:

  ```sh
  gh label create "waits for confirmation" --description "Landed; waits for the person to try it" --color FBCA04
  ```

  It fails when the label is there already: that is fine.
- **`.gitignore`**: lines for secrets (`.env*`, key files), when missing, as the global rules say.

## 5. Ask to commit it

When the agent's sandbox keeps `.git` from being written (Codex without approval does), say so and give the
person the two lines to run themselves; the files stay as written.

On `main`, in the main checkout, only the files this skill wrote, after reading the diff as before any
commit: `Set the project up for the Space Monkey skills`. On a no, say that the other skills will not find the
section in a worktree until it is committed.

## 6. Say what was not done

- Nothing was pushed.
- The release workflow was not changed. When it writes the release's notes from something other than
  `CHANGELOG.md`, say so and offer that as a piece of work of its own.
- Each row you could not work out, and what you wrote there meanwhile.

## Run again ("update this project's setup")

Compare the section with the repo as it is now and with the rows above. Propose each change with the old and
the new text side by side. Never rewrite a row the person changed without showing the difference.
