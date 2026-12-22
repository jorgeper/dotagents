---
name: dev-status
description: Use when the person asks where things stand in a repo or what is left lying ("where am I", "what's in progress", "which worktrees are there", "what did I forget", "is everything pushed", "what's unpushed", "clean up this repo"). Read-only unless they ask for a cleanup by name. Not for the list of issues (dev-issues).
---

# Where things stand

The person works on several items at once and forgets the last steps: a worktree left behind, a `main`
never pushed, an issue still open. This reads one repo and says what is in progress, what is left lying,
and what could be done next. It changes nothing.

Start from git, in the checkout the session is in:

```sh
git worktree list --porcelain | head -1       # <main>, the main checkout
git -C <main> fetch --prune origin            # so "pushed" is true as of now
```

## What to read

| | How | Said when |
|---|---|---|
| **The clone** | `~/.config/dev/home` holds the folder the person's clones live in on this machine. Is `<main>` directly under it, and is the same repo also there? | `<main>` is somewhere else: first, before everything |
| **In progress** | each `work/*` branch with a worktree: `git log --oneline main..<branch>`, its issues (`grep -oE "Refs #[0-9]+"` over `git log --format=%B`), `git -C <its folder> status --short` | always |
| **Not committed** | `git -C <folder> status --short` in `<main>` and each worktree | there is any |
| **Not pushed** | `git rev-list --count origin/main..main`; and each local branch with commits that no remote branch has: `git log --oneline <branch> --not --remotes` | there is any |
| **Behind** | `git rev-list --count main..origin/main` | not 0 |
| **Landed, not removed** | worktrees and local branches with nothing past `main` (`git branch --merged main`) | there is any |
| **Worktree folders with no worktree** | folders under the **Worktrees** row's folder that `git worktree list` does not name | there is any |
| **Issues left open** | open issues that commits on `main` name: `gh issue list --state open --json number,title`, then `git log --oneline -E --grep "#<n>\b" main` | there is any |
| **Released** | the newest version tag and its date, and how many commits and lines under `## Unreleased` `main` has since | always |
| **Installed** | what `spacemonkey-install` says is running (`<app> about --json`, or `build` in `~/.<app>/install.json`) | the repo is a Space Monkey app: its `package.json` depends on `spacemonkey` |

With no `~/.config/dev/home`, leave the first row out. Other repos are read only when asked ("where am I
everywhere": each repo directly under that folder, one line each, only those with something left lying).

## What to say

Short, in this order, leaving out every part with nothing in it:

1. **A clone in an unusual place**, and where the usual one is.
2. **In progress**: one line per item: its name, what its issues are in a few words, how many commits, and
   whether it has changes not committed.
3. **Left lying**: one line each, saying what it is and what would settle it ("`work/19-themes` is on
   `main` and its worktree is still there: say 'remove it'").
4. **Released and installed**: the newest version, what `main` has since, what is installed.
5. **What could be done next**: up to three things, the one you would do first on top, each with what
   to say for it.

Nothing left lying is said in one line: "Nothing is left lying."

## A cleanup, when asked for

Each thing by name, on a yes for that thing, after showing what goes:

| Asked | Run |
|---|---|
| "remove it" of a landed worktree | `git -C <main> worktree remove <folder>`, then `git -C <main> branch -d <branch>` |
| "push it" of `main` | read what leaves for secrets and size, as the global rules say, then `git -C <main> push origin main` |
| "push the branch" | the same reading, then `git push origin <branch>` |
| "close it" of an issue | `gh issue close <n>` with a comment naming the commits on `main` |

A worktree or branch with commits that are on no remote and not on `main` is unfinished work: it is
finished with `dev-done` or given up there, never removed here. Force nothing.
