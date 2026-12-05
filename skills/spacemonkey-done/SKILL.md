---
name: spacemonkey-done
description: Use when the person says an item worked on in a worktree is finished or is to be given up ("foo is done", "we're done with issue 22", "land this", "finish this item", "drop foo", "throw that worktree away"), or confirms that landed work is good ("issue 21 works", "close issue 21"). Not for starting an item (spacemonkey-start), and not for pushing, releasing or deploying (spacemonkey-release, spacemonkey-deploy).
---

# Finishing an item

An item started with `spacemonkey-start` lives in a worktree on the branch `work/<slug>`. Finishing it puts its
commits on the local `main`, in the main checkout, and removes the worktree.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for finishing work (`work-done` in
   `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the Space Monkey skills and offer `spacemonkey-setup`. On a no, stop.
3. **Know where you are**, from git and not from memory:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # <main>, the main checkout: always the first entry
   ```

## Rules

- **Only when the person says so**, for that item. "Looks good" about a change is not "it is done".
- **Nothing is pushed, tagged, released or installed here.** Done means: on the local `main`. The rest is
  asked for separately, each time (`spacemonkey-release`, `spacemonkey-deploy`).
- **The issue stays open.** It gets a comment, and the person closes it by confirming.
- **Never touch what is not this item's**: changes in the main checkout that are not committed, and other
  worktrees, are another session's. Do not stash, reset or commit them. When they are in the way, stop and
  say.
- **Nothing is thrown away without being shown first.**

## Done

Which item: the worktree the session is in, or the one named. With several and none named, ask.

Done is said of the worktree: everything in it lands together. Which issues it holds is read from its
commits, not its name:

```sh
git log --format=%B main..work/<slug> | grep -oE "Refs #[0-9]+" | sort -u
```

When the person names one issue of several, say which others would land with it and ask whether all of it
is done. Landing one alone means splitting its commits out, and only when they ask for that.

1. **Nothing left lying.** `git status --short` in the worktree. Changes not committed: show them, and
   commit them as part of the item or ask.
2. **Take in what landed on `main` since:** `git rebase main` in the worktree. A conflict under
   `## Unreleased` in `CHANGELOG.md` is two items adding lines at the same place: keep both. Any other
   conflict is resolved for what both sides meant; when that is not plain, stop and ask.
3. **Check it, after the rebase:** the **Check before landing** row. Something that fails is fixed first, or
   said and left to the person. It is never landed quietly.
4. **Check the item against the project's rules:** a changelog line when a person would notice the change,
   and every other section of the project's `AGENTS.md` that applies to what was built.
5. **Put it on `main`**, as the same commits, in order, with no merge commit:

   ```sh
   git -C <main> merge --ff-only work/<slug>
   ```

   Git refuses when a file the item changed has changes in the main checkout that are not committed. Then
   stop, say which files, and leave both as they are.
6. **Comment on each issue the commits name**: what was built for it, how it was checked, what was left out
   on purpose, and its own commits. Ask the person to confirm it works. Close none. Mark each one:

   ```sh
   gh issue edit <n> --add-label "waits for confirmation"
   ```
7. **Stop what the item started**: servers and anything else run for a try, and their throwaway folders.
8. **Remove the worktree and the branch.** Leave it first (Claude Code: `ExitWorktree` with `keep`, when the
   session came in with `EnterWorktree`; any other agent: run what follows from `<main>`):

   ```sh
   git -C <main> worktree remove <the worktree's folder>
   git -C <main> branch -d work/<slug>
   ```

   Both refuse when something would be lost. Never force them here: find out what is left. A session that
   was started inside the worktree's folder has no folder after this: say so, and that the next thing is
   said in a session in `<main>`.
9. **Report**: the commits now on `main`, what was checked and what it showed, that nothing was pushed, and
   which other items are still in progress. Say that people get it only once a release is cut. Do not cut
   one unasked.
10. **Remind the person of what waits for their confirmation**, last, so it is what they read. Every open
    issue with the label, not only this item's:

    ```sh
    gh issue list --state open --label "waits for confirmation" --json number,title,updatedAt
    ```

    List them, oldest first, each with its number, its title and since when it waits, and ask which are
    confirmed.

## The person confirms, or says it does not work

- **Confirmed** ("#21 works"): `gh issue close <n>` with a comment that they confirmed it. Only the issues
  they name, in that conversation. No answer closes nothing.
- **Does not work yet**: `gh issue edit <n> --remove-label "waits for confirmation"`, and a comment saying
  what is wrong.

## Giving an item up ("drop foo")

1. Show what would be lost: `git log --oneline main..work/<slug>` and `git -C <its folder> status --short`.
2. Ask once, naming the item and how many commits and changed files go. Only on a yes:

   ```sh
   git -C <main> worktree remove --force <the worktree's folder>
   git -C <main> branch -D work/<slug>
   ```
3. Stop what it started, and say in the issue that the work was given up and why. The issue stays open.
