---
name: spacemonkey-done
description: Use when the person says an item worked on in a worktree is finished or is to be given up ("foo is done", "we're done with issue 22", "land this", "finish this item", "drop foo", "throw that worktree away"), or says that landed work does not work after all ("issue 21 is still broken", "reopen 21"). Not for starting an item (spacemonkey-start), and not for pushing, releasing or deploying (spacemonkey-release, spacemonkey-deploy).
---

# Finishing an item

An item started with `spacemonkey-start` lives in a worktree on the branch `work/<slug>`. Finishing it puts its
commits on the local `main`, in the main checkout, closes its issues and removes the worktree: one thing to
say ("22 is done", "land 22", "complete 22"), and all three happen.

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
- **Done closes the issue.** The person saying the item is done is the confirmation: there is no second
  step of trying it and confirming. It is closed by this skill, with a comment, once its commits are on
  `main`, and never by a commit's words (`Refs`, not `Fixes` or `Closes`).
- **Never touch what is not this item's**: changes in the main checkout that are not committed, and other
  worktrees, are another session's. Do not stash, reset or commit them. When they are in the way, stop and
  say.
- **Nothing is thrown away without being shown first.**
- **A review is never required.** An item that was not reviewed, or has findings still open, lands when the
  person says so, once they have been told.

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
2. **Was it reviewed?** Before the rebase, which gives the commits new names. For each issue the commits
   name, read the markers `spacemonkey-review` and `spacemonkey-address` leave as the first line of their
   comments:

   ```sh
   gh issue view <n> --json comments --jq '.comments[].body' | grep -oE '<!-- spacemonkey-(review|address) [^>]*-->'
   ```

   Take the last `spacemonkey-review` marker (`commit=` is the commit it reviewed, `findings=` how many it
   found) and the last `spacemonkey-address` marker whose `review=` is that commit (it gives each finding as
   `fixed`, `left` or `open`).

   | Found | Say, in a line or two | Then |
   |---|---|---|
   | no review | the item was never reviewed | ask |
   | a review with findings, and no answer to it | how many findings, none addressed | ask |
   | an answer with findings still `open` | which ones, each in a few words | ask |
   | every finding `fixed` or `left`, and commits after the reviewed one (`git log --oneline <commit>..HEAD`) | everything was answered; how many commits came after the review | go on |
   | every finding `fixed` or `left`, or none found, and no commit since | nothing | go on |

   "Ask" is once: land it as it is, or review or address it first (`spacemonkey-review`,
   `spacemonkey-address`)? Their answer decides; this never keeps an item from landing. When the reviewed
   commit is no longer in the branch (`git merge-base --is-ancestor <commit> HEAD` fails: it was rebased
   since), say that it was reviewed before a rebase and what the markers say, and go on. When the commits
   name no issue, there is nowhere a review would be: say that it cannot be told, and go on.
3. **Take in what landed on `main` since:** `git rebase main` in the worktree. A conflict under
   `## Unreleased` in `CHANGELOG.md` is two items adding lines at the same place: keep both. Any other
   conflict is resolved for what both sides meant; when that is not plain, stop and ask.
4. **Check it, after the rebase:** the **Check before landing** row. Something that fails is fixed first, or
   said and left to the person. It is never landed quietly.
5. **Check the item against the project's rules:** a changelog line when a person would notice the change,
   and every other section of the project's `AGENTS.md` that applies to what was built.
6. **Put it on `main`**, as the same commits, in order, with no merge commit:

   ```sh
   git -C <main> merge --ff-only work/<slug>
   ```

   Git refuses when a file the item changed has changes in the main checkout that are not committed. Then
   stop, say which files, and leave both as they are.
7. **Close each issue the commits name**, with a comment: what was built for it, how it was checked, what was
   left out on purpose, and its own commits.

   ```sh
   gh issue close <n> --comment "<the comment>"
   ```

   Only once step 6 put the commits on `main`: when it refused, nothing is closed. An issue that this item
   plainly does not finish (the person said so, or the issue asks for more than was built) gets the comment
   and stays open: say which, and what is left.
8. **Stop what the item started**: servers and anything else run for a try, and their throwaway folders.
9. **Remove the worktree and the branch.** Leave it first (Claude Code: `ExitWorktree` with `keep`, when the
   session came in with `EnterWorktree`; any other agent: run what follows from `<main>`):

   ```sh
   git -C <main> worktree remove <the worktree's folder>
   git -C <main> branch -d work/<slug>
   ```

   Both refuse when something would be lost. Never force them here: find out what is left. A session that
   was started inside the worktree's folder has no folder after this: say so, and that the next thing is
   said in a session in `<main>`.
10. **Report**: the commits now on `main`, the issues closed and any left open, what was checked and what it
   showed, and which other items are still in progress. Say that people get it only once a release is cut.
   Do not cut one unasked.
11. **Remind the person to push `main` upstream** (to GitHub), last, so it is what they read: they forget. Count what GitHub does
    not have yet, without fetching:

    ```sh
    git -C <main> rev-list --count main@{upstream}..main    # commits on the local main that are not pushed
    git -C <main> rev-list --count main..main@{upstream}    # commits GitHub has that the local main does not
    ```

    One line: "`main` has 3 commits that are not pushed. Say 'push' and I will push them." Name it when the
    second count is not 0: a push would be refused until `main` has them. Never push unasked: the reminder is
    all this step does. A `main` with no upstream (the first command fails) gets no reminder.

## It does not work after all

The person says so of an issue that was closed ("#21 is still broken"): `gh issue reopen <n>` with a comment
saying what is wrong. The fix is a new item (`spacemonkey-start`); nothing is taken off `main`.

An issue from before done closed issues may still be open with the label "waits for confirmation". When the
person says it works, or to close it: `gh issue close <n>` with a comment that they confirmed it.

## Giving an item up ("drop foo")

1. Show what would be lost: `git log --oneline main..work/<slug>` and `git -C <its folder> status --short`.
2. Ask once, naming the item and how many commits and changed files go. Only on a yes:

   ```sh
   git -C <main> worktree remove --force <the worktree's folder>
   git -C <main> branch -D work/<slug>
   ```
3. Stop what it started, and say in the issue that the work was given up and why. The issue stays open.
