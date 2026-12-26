# The branch of a goal

A release is a tag on the tip of `main`, so half a goal on `main` is half a goal in the next release. A goal
can have a **branch of its own**, which stands in for `main` for its items: they are started from it and land
on it, one by one, and the whole goal goes on `main` at once, when the person says so.

| | |
|---|---|
| The branch | `goal/<the goal's short name>`, with a hyphen for each space: `goal/search`, `goal/pasta-fixes`. The same name in each repo the goal has an item in |
| Its worktree | `goal-<name>`, in the folder the **Worktrees** row names. Nobody works in it: it is to the goal's items what the main checkout is to the others |
| Where it is written that a goal has one | a line at the top of its issue, after `Run:`: `Branch: goal/search`. `Branch: none` says that the person was asked, and said no |
| What an item is built on | `<base>` in the `dev-*` skills: `main`, or the branch of its goal. Git has it, in the setting `branch.work/<slug>.dev-base`, which every worktree of the repo reads |
| An item that landed there | is **built**: its issue is open, with the label `built`. Its worktree is gone |

`branches.py`, in the `dev-dispatch` skill's folder, does what takes no judgment:

```sh
python <the dev-dispatch skill's folder>/branches.py base [<folder>]          # <base>, for the item in this folder
python <the dev-dispatch skill's folder>/branches.py item <main> <slug>       # an item's worktree, from what it is to be built on
python <the dev-dispatch skill's folder>/branches.py where <main> <issue> ...    # where an issue lands, by its goal
python <the dev-dispatch skill's folder>/branches.py take-in <main> ["<goal>"]  # main into each goal's branch, or into one
python <the dev-dispatch skill's folder>/branches.py list <main>              # each goal's branch, and what is built on it
python <the dev-dispatch skill's folder>/branches.py land <folder>            # put an item, or a whole goal, where it lands
python <the dev-dispatch skill's folder>/branches.py landed <folder>          # whether it is there, here and on GitHub
```

Any number of sessions may run these at the same moment: one waits for the other. **"Busy"** means that it waited for a
minute and a half, and changed nothing: the same command again. So nothing is merged by hand where one of them does it.

**Ask `base` each time, and never take `main` for granted**: a review, a landing or a count against the wrong
one takes in every other item of the goal.

## Which goals have one

- **A goal that a swarm runs: always.** Whoever writes `Run: swarm` writes the `Branch:` line with it. A goal
  with `Run: swarm` and no such line has one all the same.
- **A manual goal: the person is asked once**, when it is made (`stages.md`, stage 2). The answer is written together
  with `Run: manual`, so a question that was left open is asked again. One that is vague or was
  only noted is asked when it is worked out. An older one with no line has none, and nobody asks about it.
- **A fixes goal, and any other bucket: never.** It has no end, so its branch would never land. Nobody asks.
- **`Run: manual` written later does not take the branch away**: the items that are built are on it.
- **When part of a goal is useful by itself**, the session that plans it says so, and suggests that part as a
  goal of its own, which lands first (`plan.md`, "Working a goal out"). The person decides.

There is no branch for a release: a release stays a tag on `main`.

The branch itself is made by the first item that starts in a repo. **Another short name** for a goal that has
one means three more changes, together: the line, `git branch -m` in each repo, and `dev-base` for each item
that is being built on it. Two goals whose names give one branch ("C++" and "c#") cannot both have it: the second is
refused, and gets another short name.

## An item of such a goal

It is an item like any other, with a worktree and a session of its own, and several run at once. What is
different is only where it starts and where it lands:

- **Started** by `branches.py item`, which reads the goal from the issue, makes the goal's branch where it is
  not there, takes `main` into it, and writes down what the item is built on (`dev-start`, "Starting").
- **One that was started from `main` before the goal had a branch is moved there** by the same command. Whoever
  writes the line `Branch: goal/...` runs it, for each worktree in `git worktree list` that is named for an open issue
  of the goal. Where a session is at work in one, tell that session to run it in place of doing it under its hands. One
  that has changes that are not committed is refused: it is moved once they are. What nobody moved is found
  when it lands (`dev-done`, step 3).
- **One whose issue was moved to another goal** stays on the branch it was started from until it is moved:
  `branches.py item` says so, with the command, and `land` refuses it. `SKILL.md`, "An issue that is started or built", has
  the rule.
- **Read, reviewed, tried and compared** against `<base>`.
- **"It is done" lands it on the goal's branch** (`dev-done`): nothing goes on `main`, and its issue stays open,
  with the label `built`. The label is what says that an item is built. That a commit names an issue is not
  enough: it may be named by work that does not finish it.
- **An item that waits for a built one of the same goal waits no longer**: it is started from the branch that
  has it. An item of another goal, or of none, goes on waiting until the goal is on `main`.
- **A built item does not work after all:** take the label `built` off its issue, with a comment that says what
  is wrong. The fix is a new item, started from the goal's branch.

```sh
gh label create built -R <owner>/<repo> --color 5fd7a7 --description "Built, and on the branch of its goal. Not on main yet."   # fails where it is there: go on
gh issue edit <n> -R <owner>/<repo> --add-label built
```

## `main` comes in

The branch takes `main` in **each time something lands there**, so that conflicts come in small pieces: after
a landing and after a release (`dev-done`, `dev-release`), and again before an item starts or lands on the
branch. It is always a **merge**. A rebase would move the branch away from under the items that are being
built on it.

`branches.py take-in` does it where nothing has to be decided. Otherwise it takes everything back, says why
and ends with 1:

| It says | Who settles it |
|---|---|
| both changed some files | the next session that lands an item on that branch, in the goal's worktree, or the one that lands the goal. Not the session that landed something else on `main`: it says the line in its report, and goes on |
| a line of the goal would stand under a version that is released already | the same. Git moves such a line without a conflict: it puts what was added under `## Unreleased` into the version that `main` made of it. Put the goal's own lines back under `## Unreleased`, and leave the released sections as `main` has them |
| changes that are not committed, or a merge that is under way | whoever left them. They are never committed, ended or thrown away by another session |
| untracked files would be overwritten, with their names | the same as changes that are not committed: say the names, and whose they may be |
| its worktree is on no branch, or on another one | whoever left it so. `git -C <the goal's worktree> status` says what is under way. The other goals took `main` in all the same |
| here and on GitHub have parted | the person is told: each side has work the other has not |

By hand it is `git -C <the goal's worktree> merge --no-commit main`, each conflict resolved for what both sides
meant, the **Check before landing** row, and `git commit -m "Take main into goal/search"`. Where it is not plain
what a side meant, take it back (`git merge --abort`) and ask.

## On GitHub, when the person says so

**The branch is not pushed by itself**, as no branch is. Until then it is on this computer only: say so when
a goal has been at it for days, once. "Push the search goal's branch" is the yes for that branch, from
then on: read what leaves, for secrets and size, as the global rules say, then
`git push -u origin goal/search`. Once it is there each landing on it pushes it too, after the same reading. On another
computer the first item then starts from it.

## How far it is

A goal with a branch says both what is built and what is on `main`. Built is what is on its branch and what is on
`main` together:

```
- **swarm** `dotagents #67`: 9 of 12 built, none on `main`.
- **kit** `spacemonkey #40`: 7 of 7 built, 4 of them on `main`.
```

When everything under it is built, add what to say: "land the search goal".

## "Land the search goal"

The whole branch goes on `main`, as one merge, in each repo the goal touches. **It is asked for by
itself:** that an item is done, that all of them are, that a run ended or that a walkthrough saw every line
is no yes for it. It is a yes for pushing `main` in those repos, and for closing the issues that are built.
It is no yes for a release or an install: "land the search goal and release" names both (`dev-done`, "A
bundle of steps").

**Who does it:** the session that was asked, from the main checkouts. A planner opens a runner for it
(`runner.md` of the `dev-dispatch` skill, "The landing of a goal"). A dispatched session passes it on to its
planner.

**While a swarm runs the goal, the run is held first** (`board.py hold "search"`, which the planner does before it opens
the runner), unless everything of its plan is built: otherwise its next lane starts from a branch that is about to go.
Any other session that is asked passes the word on to the planner, where one runs the goal.

1. **What it holds.** Its items, from GitHub (`SKILL.md`, "The goals, and how far each is"), and each repo that
   has the branch, from `branches.py list <main>` in the clone of each repo it has an item in. An item that is
   labelled `built` in a repo with no such branch: read the comment from its landing. It names another goal's branch: the issue was moved here
   since, and goes on `main` with that goal. It names this one: stop, the branch is on another computer.
2. **Say what is not ready, and ask once**, when there is any of these. With none, go on without a question:
   - items under the goal that are labelled `built` and whose code is on another goal's branch (step 6 says how that is read):
     they do not go on `main` with this one, by name, with the goal they go with;
   - items that are not built, by name: they would come after, and this would be half a goal;
   - items that are being built on the branch now, from the same list: each has to be moved afterwards, to a new branch
     of the goal or to `main`, and none lands before that is said (step 7);
   - a line under "Does not work" in the newest walkthrough or in a try that nobody answered.
3. **Make every repo ready before any of them lands**, so that a repo that cannot land is found while nothing
   is on `main` yet. In each:
   - no releaser, no other runner and no landing is at work there (`releaser.md`, "The repo while a releaser
     is there"), and neither the goal's worktree nor the main checkout has anything that is not committed
     (`git status --short` in both). In the main checkout, what is in no file that the goal changes
     (`git diff --name-only main...goal/<name>`) is not in the way: it is another session's, and stays;
   - the main checkout is on `main`: `git -C <main> symbolic-ref --short HEAD` says so. On another branch, or on none, nothing
     is landed in any repo: say what it is on, and that `git -C <main> switch main` puts it back, on the person's word;
   - `branches.py up <main>`, which brings `main` up to what GitHub has;
   - `branches.py take-in <main> "<goal>"`, and what it could not take in settled as above;
   - in the goal's worktree: the **After making a worktree** row, where `main` came in, then the **Check before
     landing** row, whole;
   - the changelog: a line for each thing a person would notice, and none that says a thing an earlier item built
     and a later one took out;
   - what will leave, read whole: `git log origin/main..goal/<name>` and `git diff origin/main...goal/<name>`,
     for secrets and size, as the global rules say. This is the first time any of it leaves;
   - `git -C <main> push --dry-run origin main`: it finds a sign-in that is missing. It does **not** find that GitHub
     refuses what is pushed, so ask GitHub that too, and read the answers:

     ```sh
     gh api repos/<owner>/<repo> --jq .permissions.push                       # true
     gh api repos/<owner>/<repo>/rules/branches/main --jq '[.[].type]'        # []
     gh api repos/<owner>/<repo>/branches/main --jq .protected                # false
     ```

     `false` in the first fails here. A rule or a protection that keeps `main` from being pushed to (it asks for a
     pull request, say) fails here too, unless the person is let past it: say what it is, and ask. The second
     answers 403 for a private repo on a free plan, which has no such rules. What is left, a hook of the repo's own
     say, only shows when it is pushed: step 5 is for that.

   **One that fails stops all of it, with nothing landed anywhere.** Say which repo, and what it needs.
4. **Land them, one repo after another**, first the one that the others take something from. In each:

   ```sh
   python <the dev-dispatch skill's folder>/branches.py land <the goal's worktree> "The search goal: <what the person can now do, in a few words>"
   git -C <main> push origin main
   python <the dev-dispatch skill's folder>/branches.py landed <the goal's worktree>    # looks it up, here and on GitHub
   ```

   `land` refuses when `main` moved since step 3, so that `main` is always what was checked, and when the main checkout is
   not on `main`. Then, and when the push is refused because GitHub has more, that repo goes back to step 3. A merge that
   was not pushed is taken back with `git -C <main> reset --keep ORIG_HEAD`, right after it and only while it is
   the last commit. **Nothing is closed or removed in a repo before `landed` ends with 0 there.**
5. **A later repo fails after an earlier one landed.** What is on `main` stays there: it is pushed, and nothing
   is taken off `main`. Do not go on to a repo that needs the one that failed. The goal is then on `main` in one
   repo and on its branch in the other, and both are said so, with what the second one needs. **No release of
   either is cut or offered until both are in**, when they need each other. "Land the search goal", said again,
   goes on with the repo that is left.
6. **Close the issues, repo by repo, once that repo's `main` is pushed:** each open issue **in that repo** that has the
   label `built` **and whose code was on this branch**, and no other. The label does not say on which branch it is
   built, since an issue can be moved to another goal: the mark in the comment from its landing does (`dev-done`, step 8).

   ```sh
   gh issue view <n> -R <owner>/<repo> --json comments --jq '.comments[].body | capture("<!-- dev-done item=(?<item>[^ ]+) on=(?<on>[^ ]+) commit=(?<commit>[^ ]+) -->")'
   git -C <main> merge-base --is-ancestor <its commit> goal/search      # 0: it was on this branch
   ```

   The last one whose `item` is named for this issue counts (`14-search-box`, `14-15-box`): another item may only have named it. A
   comment from before there was a mark says it in its first words: "Built, and on `goal/search` in `<commit>`".

   Look at each item of the goal, and at each issue that the branch's commits name. One of another goal by now is closed too when
   its code was on this branch. One of this goal that was built on another branch stays open, with its label: name both in the report.

   ```sh
   gh issue close <n> -R <owner>/<repo> --comment "On main with the search goal, in <the merge commit, short>. What was built and how it was checked is in the comment from when it landed on goal/search."
   gh issue edit <n> -R <owner>/<repo> --remove-label built
   ```

   An issue that the commits name and that is not labelled `built` stays open: name it in the report.
7. **Remove the branch in that repo**, in this order: `git -C <main> worktree remove <the goal's worktree>`, then
   `git -C <main> push origin --delete goal/search` where it was on GitHub, then `git -C <main> branch -d goal/search`.
   While GitHub has the branch git compares the two, and not with `main`: it would refuse. Git refuses where something would be lost: find out what, and force nothing.

   **An item that was being built on it does not land by itself after this.** Its base is gone: `base` says `main` for
   it, and `land` refuses it until one of the two is said:
   - its goal goes on, on a new branch: `branches.py item <main> <slug> "search"` makes that and moves the item there;
   - it goes on `main` by itself: `land <its folder> --main`.

   Both are the person's to say, for that item. Going back to it, or opening its lane anew, moves nothing. A lane of a run stops
   for the person there, and never goes on `main` by itself (`dispatched.md` of the `dev-dispatch` skill, "A lane of a run").
   Tell the session of each such item.
8. **When no repo has the branch any more**, take the line `Branch:` off the goal's issue (`SKILL.md`, "How a goal is run",
   has the way to change a line). What is still open under it then starts as in any goal: for a swarm goal from a
   new branch.
9. **The other goals' branches take `main` in** (`branches.py take-in <main>`), in each repo.
10. **Report:** each repo with its merge commit, pushed or not; how many issues were closed, and which stay
    open; how far the goal is; what was checked. With nothing open under the goal any more, one line says so, with what
    the person says when it is reached ("the search goal is reached"). It is a line and no option to pick: that the
    goal is on `main` does not close it (`SKILL.md`, "Reached").

## Giving the goal up

"Drop the search goal's branch", "give the search goal up". `main` never had any of it.

**A run is ended first**, once the person said yes in step 2 and before anything goes: the planner takes the goal back
(`board.py back "search"`). Otherwise its next lane makes the branch again. Any other session asks the planner for that, and
waits for its answer.

1. **Show what is lost**, in each repo: `git log --oneline main..goal/search`, the items that are built, by name,
   and those that are being built on it, each with its commits and its changes that are not committed
   (`branches.py list <main>`). Say whether GitHub has the branch.
2. **Ask once**, naming the goal, the repos and the counts, and of each item that is being built on it whether it goes too
   or stays. Only on a yes, and **before the branch goes, no item is left on it**: otherwise that item holds the
   goal's commits, its base is `main` from then on, and "it is done" would put them there.
   - One that goes: as `dev-done` gives an item up. **Its session is told first**, and has stopped before anything is removed
     (`hc send <its terminal>`, or by the planner): "The search goal's branch is given up, and this item with it, on the person's
     word. Stop here: its worktree is removed next." Its answer names what it did not commit, and that is shown before it goes.
     With no session in its worktree there is nobody to tell.
   - One that stays: `git -C <its folder> rebase --onto main goal/search`, then
     `git -C <main> config --unset branch.work/<slug>.dev-base`, and its session is told. It does not go on `main` by
     itself, or has changes that are not committed: take it back (`git rebase --abort`), stop, and say so. The branch stays until
     that is settled.

   Then, once `branches.py list <main>` says that nothing is being built on it:

   ```sh
   git -C <main> worktree remove <the goal's worktree>      # refuses when there are changes: they were shown, or stop
   git -C <main> branch -D goal/search
   git -C <main> push origin --delete goal/search           # only where it was on GitHub
   ```
3. **On each issue that was built:** the label `built` off, and a comment that says what was given up and why. It
   stays open. The line `Branch:` comes off the goal's issue.
4. The goal itself stays open. Closing it is another word of the person's.

## Moving a goal that was built on one branch already

For a goal whose work was held back by building all of it in one worktree, on their word. In each repo:

1. **Its worktree has nothing uncommitted, and the session in it knows** and is through: from here on it holds
   no item, and nobody works in that folder.
2. `git -C <main> branch -m work/<slug> goal/<name>`. The worktree keeps its folder: the branch is what is
   looked for. Each item that was started from the old name:
   `git -C <main> config branch.work/<its slug>.dev-base goal/<name>`.
3. `Branch: goal/<name>` on the goal's issue.
4. **Each open issue that is finished on the branch gets the label `built`.** Read its comments: that a commit names
   it is not enough. **Each that gets it gets a comment too**, since the one that later closes it points there: "Built, and
   on `goal/<name>` in `<the commit, short>`: not on `main` yet.", with what was built and how it was checked, from
   its commits and its other comments. Say which got the label, and which did not and why.
5. What is left is started from the goal's branch, each in a worktree of its own.
