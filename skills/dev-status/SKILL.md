---
name: dev-status
description: Use when the person asks where things stand in a repo, or in all of their repos, or what is left lying ("where am I", "where am I everywhere" and "what did I forget" for every repo, "what's in progress", "which worktrees are there", "is everything pushed", "what's unpushed", "clean up this repo"). Read-only unless they ask for a cleanup by name. Not for the list of issues (dev-issues), and not for whether the computer can be restarted (dev-restart).
---

# Where things stand

The person works on several items at once and forgets the last steps: a worktree left behind, a `main`
never pushed, an issue still open. This reads one repo, or every clone when asked ("Everywhere"), and says what is in progress, what is
left lying, and what could be done next. It changes nothing.

Start from git, in the checkout the session is in:

```sh
git worktree list --porcelain | head -1       # <main>, the main checkout
git -C <main> fetch --prune origin            # so "pushed" is true as of now
```

## What to read

| | How | Said when |
|---|---|---|
| **The clone** | `~/.config/dev/home` holds the folder the person's clones live in on this machine. Is `<main>` directly under it, and is the same repo also there? | `<main>` is somewhere else: first, before everything |
| **Goals' branches** | `python <the dev-dispatch skill's folder>/branches.py list <main>`: each goal that is kept apart from `main`, what it holds, what of `main` it misses, whether GitHub has it, and what is being built on it (`branch.md` of the `dev-goals` skill) | there is any |
| **In progress** | each `work/*` branch with a worktree: `git log --oneline <base>..<branch>`, with `<base>` from `branches.py base <its folder>` (`main`, or the branch of its goal), its issues (`branches.py refs <its folder>`), `git -C <its folder> status --short` | always |
| **Not committed** | `git -C <folder> status --short` in `<main>` and each worktree | there is any |
| **Not pushed** | `git rev-list --count origin/main..main`; and each local branch with commits that no remote branch has: `git log --oneline <branch> --not --remotes` | there is any |
| **Behind** | `git rev-list --count main..origin/main` | not 0 |
| **Landed, not removed** | worktrees and local `work/*` branches with nothing past their `<base>` (`git branch --merged <base>`). A `goal/*` branch is never one, also with nothing past `main` | there is any |
| **Worktree folders with no worktree** | folders under the **Worktrees** row's folder that `git worktree list` does not name | there is any |
| **Goals** | the open goals and how far each is (`dev-goals`, "The goals, and how far each is": one call). Of those, the ones that live in this repo or have an item in it. One that is later is only counted | there is any |
| **Issues left open** | open issues, but those labelled `built`, that commits on `main` name: `gh issue list --state open --json number,title`, then `branches.py refs <main> main <n>` | there is any |
| **Released** | the newest version tag and its date, and how many commits and lines under `## Unreleased` `main` has since | always |
| **Installed** | what the **Install** row's command says is installed. For a Space Monkey app (its `package.json` depends on `spacemonkey`), what `spacemonkey-install` says is running (`<app> about --json`, or `build` in `~/.<app>/install.json`) | the section has an **Install** row, or the repo is a Space Monkey app |

With no `~/.config/dev/home`, leave the first row out. Other repos are read only when asked: see
"Everywhere".

## What to say

Short, in this order, leaving out every part with nothing in it:

1. **A clone in an unusual place**, and where the usual one is.
2. **Goals**: one line per goal that is now or next, as `dev-goals` writes one, with its place first ("Now:
   **search** `pasta #12`: 2 of 5 done."), then which of its items is in progress here, by number. The later
   ones are one line that counts them ("2 more are later").
   A goal under which everything is done (`dev-goals` says when that is) says in that same line what to say:
   "say 'the search goal is reached' when it is". It is not said again under "Left lying".
   A goal with a branch says so in its line: "9 of 12 built, none on `main`", then what its branch misses of `main` and
   whether GitHub has it. Everything built: "say 'land the search goal'".
3. **In progress**: one line per item: its name, what its issues are in a few words, how many commits, and
   whether it has changes not committed. An item under a goal names it, by its short name.
4. **Left lying**: one line each, saying what it is and what would settle it ("`work/19-themes` is on
   `main` and its worktree is still there: say 'remove it'").
5. **Released and installed**: the newest version, what `main` has since, what is installed. Mark an
   installed worktree, or one with changes not committed: a try that was never ended.
6. **What could be done next**, in the form the global rules give.

Nothing left lying is said in one line: "Nothing is left lying."

## Everywhere ("where am I everywhere", "what did I forget")

"What did I forget" always means every clone, also when asked inside a repo.

Every clone directly under the folder named in `~/.config/dev/home`, read from git alone. Nothing is
fetched and nothing is changed, so "not pushed" is as of each clone's last fetch: say so once.

```sh
home="$(cat ~/.config/dev/home 2>/dev/null)"
if [ -d "$home" ]; then
  for d in "$home"/*/; do
    [ -e "$d.git" ] || continue
    [ "$(git -C "$d" rev-parse --git-dir 2>/dev/null)" = ".git" ] || continue    # a main checkout, not a worktree
    echo "== $(basename "$d")"
    git -C "$d" worktree list --porcelain | grep '^worktree ' | tail -n +2       # its open worktrees
    git -C "$d" log --oneline --branches --not --remotes | wc -l                 # commits on no remote, any branch
    git -C "$d" status --short | head -3                                         # changes not committed
  done
else
  echo "the clones folder is not known on this machine"
fi
```

For each open worktree, also `git -C <its folder> log --oneline <base>..HEAD` (one of a `goal/*` branch: `main..HEAD`, said as the goal's) and `status --short`, and the
state of its review when its commits name an issue (`dev-done`, step 2).

Say one line per repo that has something, and nothing for the others: the repo, each open item with what
it is in a few words, how many commits and whether it is reviewed, then what is not pushed or not
committed. When the loop says the clones folder is not known, say so and read only this repo.

Before the repos, the goals, as `dev-goals` answers "show me my goals": this one part is read from GitHub
(one call for all of them), and is left out when `gh` does not answer.

## A cleanup, when asked for

Each thing by name, on a yes for that thing, after showing what goes:

| Asked | Run |
|---|---|
| "remove it" of a landed worktree | `git -C <main> worktree remove <folder>`, then `git -C <main> push origin --delete <branch>` where GitHub has it, said with what goes, then `git -C <main> branch -d <branch>`: in the other order git refuses a branch that was rebased |
| "push it" of `main` | read what leaves for secrets and size, as the global rules say, then `git -C <main> push origin main` |
| "push the branch" | the same reading, then `git push origin <branch>` |
| "close it" of an issue | `gh issue close <n>` with a comment naming the commits on `main` |

**A runner** (its first message said so, or its terminal has the label `dev.run` for a cleanup) takes the
things its first message names as the yes, asks about more than this table does, and ends as `runner.md` in
the `dev-dispatch` skill's folder says.

A goal's branch and its worktree are never cleaned up: they go when the goal lands or is given up (`branch.md` of the
`dev-goals` skill). A worktree or branch with commits that are on no remote and not on its `<base>` is unfinished work: it is
finished with `dev-done` or given up there, never removed here. Force nothing.
