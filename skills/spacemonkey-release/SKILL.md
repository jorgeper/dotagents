---
name: spacemonkey-release
description: Use when the person asks to cut or publish a version of a project ("cut an alpha", "cut a beta", "cut a stable release", "cut a release", "cut a candidate", "accept it", "ship 0.3.0", "publish it") or asks what is released ("what is released", "what's the latest version", "what is on main since the last release"). Not for landing an item on main (spacemonkey-done), and not for installing a version on a server (spacemonkey-deploy).
---

# Cutting a release

A release is a tag on `main`, pushed to GitHub. For a client app that is the end: the release's files are
what people download. For a server app the tag is then installed with `spacemonkey-deploy`.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for releasing or deploying
   (`cut-release`, `release` or `deploy` in `.claude/skills` or `.agents/skills`), follow that
   one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the Space Monkey skills and offer `spacemonkey-setup`. On a no, stop. A **More** row names a
   longer manual: read it before cutting.
3. **Be in the main checkout** (`git worktree list --porcelain | head -1`), on `main`. Never cut in an
   item's worktree: an item is landed first (`spacemonkey-done`).

## Rules

- **Only when asked, each time.** A yes for one cut is not a yes for the next.
- **The person names the channel.** "Cut a release" with no channel, where the project has several: ask
  which. Never pick it.
- **A cut pushes `main` and a tag to GitHub.** Before it, read what would leave (`git log origin/main..main`
  and `git diff origin/main..main`) for secrets and size, as the global rules say.
- **Never work around a refusal**, the project's script's or this skill's. Say what it said and what the
  choices are. A flag that skips a check is the person's to say, never yours to add.
- **Refuse** with changes not committed in the main checkout (they may be another session's: do not stash
  or commit them), or when `main` is behind `origin/main`.

## Channels and tags

Versions follow [semver](https://semver.org): `X.Y.Z`, with the channel as the pre-release part. The `v` is
only the tag's name. From the **Channels** row; without one, a client app has alpha, beta, stable and a
server app has candidate, release.

| Channel | Tag |
|---|---|
| alpha | `vX.Y.Z-alpha.N` |
| beta | `vX.Y.Z-beta.N` |
| candidate | `vX.Y.Z-rc.N` |
| stable, release | `vX.Y.Z` |

- **N** is one more than the newest tag of that channel for that `X.Y.Z`, starting at 1.
- **X.Y.Z** is the one in progress: the newest pre-release's, when no stable tag has it yet. After a stable
  release it is worked out from what is under `## Unreleased`, and said with the reason, for the person to
  confirm or change:

  | Under `## Unreleased` | Bump | After `1.4.2` | After `0.4.2` |
  |---|---|---|---|
  | only `### Fixed` | patch | `1.4.3` | `0.4.3` |
  | anything under `### Added` or `### Changed` | minor | `1.5.0` | `0.5.0` |
  | a line saying something people relied on was removed or works differently | major | `2.0.0` | `0.5.0`: before `1.0.0` a breaking change is a minor |

  `1.0.0` itself is cut only when the person names it. A pre-release whose `X.Y.Z` turns out too low (a
  breaking change lands during the alphas) starts again at `.1` under the higher one.

```sh
git fetch --tags origin
git tag --list 'v*'
```

Order them yourself, as semver does: `alpha` before `beta` before `rc` before the plain version, and the
last number as a number (`alpha.10` is after `alpha.2`). Git's own version sort puts `v0.2.0-alpha.1` after
`v0.2.0`, which is wrong.

## The project has its own command

When the **Release** row names a command (`bun scripts/release.ts candidate`), run that for what was asked
and report what it said. Skip "Cutting it yourself"; the rules above still hold.

## Cutting it yourself

When the **Release** row says `push the tag`, or there is none.

A cut is one of two things. Work out which, and say it:

| | When | What it makes |
|---|---|---|
| **A new cut** | there are lines under `## Unreleased` in `CHANGELOG.md` | one commit, and a tag on it |
| **A promotion** | nothing under `## Unreleased`, and the newest commit on `main` carries a tag of an earlier channel | a second tag on that same commit. No commit; the changelog and the version files are not touched |

Nothing under `## Unreleased` and no earlier-channel tag on that commit (`git tag --points-at main`): refuse.
There is nothing to release.

1. **Say the tag and which of the two it is, and wait for a yes** before anything is written.
2. **A new cut: check it.** The **Check before landing** row. A failure stops the release. A promotion runs
   nothing: that commit passed when it was first cut.
3. **A new cut: one commit**, `Release vX.Y.Z-alpha.N`:
   - In `CHANGELOG.md`, the lines under `## Unreleased` go under a new heading right below it,
     `## X.Y.Z-alpha.N - YYYY-MM-DD`, and `## Unreleased` is left empty.
   - The files of the **Version is kept in** row get `X.Y.Z` when they do not have it already. They hold
     `X.Y.Z` only, never the channel: the same commit may later be tagged as the beta or the stable release.
4. **Tag and push:**

   ```sh
   git tag vX.Y.Z-alpha.N
   git push origin main vX.Y.Z-alpha.N
   ```
5. **When the Release row names a workflow**, watch its run and check what it should leave:

   ```sh
   gh run list --limit 5 --json databaseId,headBranch,status,name    # the run for the tag; it may take 20 seconds to appear
   gh run watch --exit-status <id>
   gh release view vX.Y.Z-alpha.N --json url,isPrerelease,assets
   ```

   Every file the row lists must be on the release. Only then say it is released, with the link.
6. **When the run fails**, say what failed (`gh run view <id> --log-failed`) and the choices: fix it on
   `main` and cut the next number, or delete the tag and the release. Do neither unasked.

A stable release reached by promotion has no heading of its own in `CHANGELOG.md`: what it holds is the
sections of its alphas and betas. Say that in the report, with those versions.

## "What is released"

The newest tag of each channel with its date, and what is on `main` since the newest tag
(`git log --oneline <tag>..main`, and the lines under `## Unreleased`). Cut nothing.
