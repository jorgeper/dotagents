---
name: dev-release
description: Use when the person asks to cut or publish a version of a project ("cut a release", "release it", "ship 0.3.0", "publish it") or asks what is released ("what is released", "what's the latest version", "what is on main since the last release"). Not for landing an item on main (dev-done), and not for installing a version (dev-install).
---

# Cutting a release

A release is a version, and holds what is on `main`: nothing of a goal that is on a branch of its own
(`branch.md` of the `dev-goals` skill), which is said when one is asked for. It is one commit on `main`, tagged `vX.Y.Z`, pushed, with a GitHub release whose notes
are that version's section of `CHANGELOG.md`. There is one kind of release: no alpha, beta or candidate.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for releasing (`cut-release` or
   `release` in `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the dev skills and offer `dev-setup`. On a no, stop. A **More** row names a
   longer manual: read it before cutting.
3. **Be in the main checkout** (`git worktree list --porcelain | head -1`), on `main`. An item in a
   worktree is landed first (`dev-done`).

## Rules

- **Only when asked, each time.** A yes for one release is not a yes for the next. A bundle the person
  picked that named this release is the ask. The version is still said, with the reason, before anything
  is written: when it is the one the bundle named, go on without waiting; when it is another, wait for a
  yes (`dev-done`, "A bundle of steps").
- **A release pushes `main` and a tag to GitHub.** Before it, read what would leave
  (`git log origin/main..main` and `git diff origin/main..main`) for secrets and size, as the global rules
  say.
- **A refusal is reported, not worked around**: the project's script's or this skill's. Say what it said
  and what the choices are. A flag that skips a check is the person's to say.
- **Refuse** with changes not committed in the main checkout (they may be another session's: leave them),
  when `main` is behind `origin/main`, or when nothing is under `## Unreleased`: there is nothing to
  release.

## The version

`X.Y.Z`, as [semver](https://semver.org) has it. The `v` is only the tag's name.

```sh
git fetch --tags origin
git tag --list 'v*' --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -1    # the newest release
```

Tags with a suffix (`-rc.1`, `-alpha.2`) are from before there was one kind of release: they are not
counted. The next version is worked out from what is under `## Unreleased`, and said with the reason, for
the person to confirm or change:

| Under `## Unreleased` | Bump | After `1.4.2` | After `0.4.2` |
|---|---|---|---|
| only `### Fixed` | patch | `1.4.3` | `0.4.3` |
| anything under `### Added` or `### Changed` | minor | `1.5.0` | `0.5.0` |
| a line saying something people relied on was removed or works differently | major | `2.0.0` | `0.5.0`: before `1.0.0` a breaking change is a minor |

With no release yet, the first is the version the project's files already hold, or `0.1.0`. `1.0.0` is cut
only when the person names it.

## The project has its own command

When the **Release** row names a command, bring the packages up to date ("The main checkout's packages"),
then run that command and report what it said. Skip "Cutting it", but for its step 5; the rules above still
hold.

## The main checkout's packages

Work happens in worktrees, each with packages of its own. So nobody installs them again in the main
checkout when an item that moves a dependency lands, and the release's checks then fail on errors that
have nothing to do with the release.

Before the checks or the project's own command, when the table has an **After making a worktree** row,
run it in the main checkout.

- **Read the row first.** An install that may rewrite the lockfile (a plain `bun install` or
  `npm install`, where `bun install --frozen-lockfile` or `npm ci` is meant) is not run: the release
  stops. Say that the row needs the form that installs what the lockfile says, and never pick that form
  yourself in its place.
- **It worked:** say nothing about it, and go on.
- **It failed, or it left something behind** (`git status --short` shows a file, where it showed none
  before: the lockfile most likely): the release stops. Say what the command said or which files those
  are, and leave them as they are.
- **No such row:** the project needs nothing installed. Go on.

## Cutting it

1. **Say the version and why, and wait for a yes** before anything is written.
2. **Check it:** bring the packages up to date first ("The main checkout's packages"), then the **Check
   before landing** row. A failure stops the release.
3. **One commit**, `Release vX.Y.Z`:
   - In `CHANGELOG.md`, the lines under `## Unreleased` go under a new heading right below it,
     `## X.Y.Z - YYYY-MM-DD`, and `## Unreleased` is left empty.
   - The files of the **Version is kept in** row get `X.Y.Z`.
4. **Tag, push, and make the GitHub release**, with that section of `CHANGELOG.md`, without its heading,
   as the notes:

   ```sh
   git tag vX.Y.Z
   git push origin main vX.Y.Z
   gh release create vX.Y.Z --title "<the project> X.Y.Z" --notes-file <the section>
   ```

   When the **Release** row says a workflow makes the release, leave `gh release create` to it: watch its
   run (`gh run watch --exit-status <id>`) and check that every file the row lists is on the release.
5. **Each goal's branch takes the release in:** `python <the dev-dispatch skill's folder>/branches.py take-in <main>`. A
   line of it that says it could not goes in the report, and stops nothing (`branch.md` of the `dev-goals` skill).
6. **Check it is there:** `gh release view vX.Y.Z --json url,tagName`. Only then say it is released, with
   the link. Then `plan.md` of the `dev-goals` skill, "Ticking a box".
7. **When a step after the tag fails**, say what failed and the choices: fix it on `main` and cut the next
   version, or delete the tag and the release. Do neither unasked.

**A releaser** (its first message said so, or its terminal has the label `dev.run`) ends as `releaser.md` in
the `dev-dispatch` skill's folder says, and offers none of these options.

Any other session ends in the form the global rules give. The options: in a project with an **Install** row, or a Space
Monkey app (its `package.json` depends on `spacemonkey`), "install the release" (`dev-install`); and
"work on <n>" or "file an issue for …" to go on with something else. Install nothing unasked.

## "What is released"

The newest release with its date, and what is on `main` since (`git log --oneline <tag>..main`, and the
lines under `## Unreleased`). Cut nothing.
