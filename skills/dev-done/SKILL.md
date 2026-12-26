---
name: dev-done
description: Use when the person says an item worked on in a worktree is finished or is to be given up ("foo is done", "we're done with issue 22", "land this", "drop foo", "throw that worktree away"), says that a whole goal goes on `main` or that its branch is given up ("land the search goal", "drop the search goal's branch"), or says that landed work does not work after all ("issue 21 is still broken", "reopen 21"). Done lands the item, pushes `main`, closes its issues and removes the worktree; an item of a goal with a branch lands on that branch. Not for starting an item (dev-start), and not for releasing or installing (dev-release, dev-install).
---

# Finishing an item

An item started with `dev-start` lives in a worktree on the branch `work/<slug>`. One thing said ("22 is
done", "land 22", "complete 22") runs the whole chain: its commits go on `main`, `main` is pushed, its
issues are closed, and the worktree and branch are removed. The person forgets the later steps when they
are separate, so none of them is left for a second ask.

**An item of a goal that has a branch of its own** lands on that branch, and not on `main`. The chain is the
same, and "On the branch of its goal", below, says what each step does then. **"Land the search goal"** and
giving such a branch up are `branch.md` of the `dev-goals` skill, and nothing below.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for finishing work (`work-done` in
   `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the dev skills and offer `dev-setup`. On a no, stop.
3. **Know where you are**, from git and not from memory:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # <main>, the main checkout: always the first entry
   python <the dev-dispatch skill's folder>/branches.py base <the item's folder>    # <base>: main, or the branch of its goal
   ```

## Rules

- **Only when the person says so**, for that item. "Looks good" about a change is not "it is done".
- **Saying done is the yes for landing and for pushing `main`.** It is not a yes for a release or an
  install: those are asked for separately, each time (`dev-release`, `dev-install`). A bundle
  the person picked names each of them: see "A bundle of steps". "Land it, do not push" lands it
  in step 7 and ends there: nothing is pushed, its issue stays open and its worktree stays. "Push it" goes on.
- **The chain stops where something fails**, and says where: what is done, what is not, and what to say to
  go on. A step after the failed one is never run. Said again, done goes on from where it stopped.
- **Done closes the issue.** It is closed by this skill, with a comment, once its commits are pushed, and
  never by a commit's words (`Refs`, not `Fixes` or `Closes`).
- **Only this item's things are touched.** Changes in the main checkout that are not committed, and other
  worktrees, are another session's: leave them as they are. When they are in the way, stop and say.
- **Nothing is thrown away without being shown first.**

## Done

Which item: the worktree the session is in, or the one named. With several and none named, ask.

Done is said of the worktree: everything in it lands together. Which issues it holds is read from its
commits, not its name:

```sh
python <the dev-dispatch skill's folder>/branches.py refs <main> <base>..work/<slug>
```

It prints each issue on a line, `#14`, and one that is filed in another repo as `someone/kiln#3`. Every number of a
line like "Refs #14, #15" is there: go by this, and by no search of your own.

When the person names one issue of several, say which others would land with it and ask whether all of it
is done. Landing one alone means splitting its commits out, and only when they ask for that.

1. **Nothing left lying.** `git status --short` in the worktree. Changes not committed: show them, and
   commit them as part of the item or ask.
2. **Note the review**, for the report, before the rebase gives the commits new names. For each issue the
   commits name:

   ```sh
   gh issue view <n> --json comments --jq '.comments[].body' | grep -oE '<!-- (dev|spacemonkey)-(review|address|prove-other) [^>]*-->'
   ```

   One of: never reviewed; reviewed, with how many findings are still `open` in the last answer to the
   last review; reviewed and fully answered. This is said in the report and asks nothing: a review is
   never required.

   **And the try**, from the last `<!-- dev-prove-other commit=… seen=… not=… broken=… -->` on any of
   those issues: a tester writes it on one of them (`dev-prove`), and it counts for the whole item. With
   `git rev-parse HEAD` in the worktree, one of: used by nobody; used by a tester, with how many things
   were seen and how many could not be tried; nothing in it to use (`seen=0 not=0`); used at another
   commit than the one that lands, when the marker's commit is not `HEAD`. A `broken` that is not 0 is
   said first in the report, unless the last answer leaves none of those lines `open`: the answer to
   that try (`<!-- dev-address try=<its commit> …`), or, where a review of the same commit has them as
   its first findings, the answer to that review (`review=<its commit>`). Where the person tried the
   item themselves in this conversation, "used by nobody" reads "tried by the person, and by no session". This is said in one line and asks nothing too: landing does not wait for a try,
   and an item that nobody has used lands on the person's word like any other. The session that built
   the item never counts as having used it.

   **A lane of a run that lands by itself** is the one case where these hold the landing up: nobody said "it
   is done" for this item, so it lands only when it was used and reviewed by a session that did not build
   it, with each finding answered, nothing stands under "Does not work" in the newest try, and
   nothing is open that only the person can answer (`dispatched.md`, "A lane of a run"). With one missing,
   stop for the person and say which.
3. **Look where it lands, before anything is merged:**

   ```sh
   python <the dev-dispatch skill's folder>/branches.py where <the worktree's folder>      # the same as <base>, and it ends with 0
   ```

   It reads the goal that the item's issue is under now, and what the main checkout is on. With anything else than 0 nothing
   is merged, closed or removed until what it says is settled:

   | It says | Then |
   |---|---|
   | the main checkout is not on `main` | stop. Say what it is on, and that `git -C <main> switch main` puts it back: it is the person's to say, since someone may be looking at something there |
   | by its goal it lands on `goal/search`, and it is built on something else | the item was started before its goal had a branch, or its issue was moved. Run the command it gives, which moves the item there, say so, and go on from here with that as `<base>` |
   | by its goal it lands on `main`, and it is built on the branch of a goal | ask once whether it goes on `main`: the person may not know that it would. On a yes, the command it gives |
   | what it was built on is not there any more | its goal is on `main` already, or was given up. Show the commits it names, and ask once: on a new branch of the goal, or on `main` by itself. It gives the command for each. With `--main`, step 7 is `land <folder> --main`. A commit there that is not this item's is taken out first: `main` must not get what was given up. **A lane of a run stops here** (`dispatched.md`, "A lane of a run") |
   | gh could not read its goal | where it lands is said by the person, or known from this conversation: `land <folder> "<goal>"`, or `--main`, in step 7 |

   **Then take in what GitHub and `main` have.** `python <the dev-dispatch skill's folder>/branches.py up <main>`
   brings the local `main` up. When it says that the two have parted: stop and say. Then `git rebase main` in
   the worktree. A conflict under `## Unreleased` in `CHANGELOG.md` is two items adding lines at the same
   place: keep both. Any other conflict is resolved for what both sides meant; when it is not plain what a
   side meant, stop and ask.
4. **Check it, after the rebase:** the **Check before landing** row. When the rebase took in commits from
   `main`, run the **After making a worktree** row in the worktree first, when there is one: the
   worktree's packages are from before those commits, and one of them may have moved a dependency. It is
   run as `dev-release` says ("The main checkout's packages"), with the worktree in the main checkout's
   place: nothing is said when it worked, and a row that may rewrite the lockfile, a failure, or a file
   left behind stops the chain, with the files left as they are. A check that fails stops the chain too:
   fix it and check again, or say what failed and leave the item as it is.
5. **Check the item against the project's rules:** a changelog line when a person would notice the change,
   and every other section of the project's `AGENTS.md` that applies to what was built.
6. **Read what will leave**, before anything is on `main`: `git log origin/main..HEAD` and
   `git diff origin/main..HEAD` in the worktree, for secrets and size, as the global rules say. That is
   this item and every commit already on the local `main` that was never pushed: name those, since they
   go with it. Anything sensitive stops the chain here, with nothing landed.

   **Then ask what the item ran on**, for the comment in step 8. This is the last moment for it: every commit is
   made, and none is on `main` yet.

   ```sh
   python <the dev-dispatch skill's folder>/ran.py <the worktree's folder> <level> [<level> ...]
   ```

   A level for each issue the commits name: `light`, `usual` or `hard` as the issue says (`dev-issues`, "How
   hard it is", has the command), and `unsaid` for one that does not say. It prints one line, which says what the
   sessions that made the commits ran on. **When it prints none, it is not known:** the comment has no such line,
   nothing is said of it, and the chain goes on. Never write one yourself, from what you believe you run on or were
   opened with.
7. **Put it on `main`, and push**, as the same commits, in order, with no merge commit:

   ```sh
   python <the dev-dispatch skill's folder>/branches.py land <the worktree's folder>
   git -C <main> push origin main
   python <the dev-dispatch skill's folder>/branches.py landed <the worktree's folder>    # looks it up, here and on GitHub
   ```

   **Never the merge by hand:** `land` waits for the others that land, start an item or take `main` in at the same
   moment, and looks once more at what step 3 looked at. What it refuses, it says with what to do:

   | It says | Then |
   |---|---|
   | something else landed there meanwhile | back to step 3 |
   | anything that step 3 has in its table | it changed since: what that table says |
   | a file is in the way | it has changes in the main checkout that are not committed: stop, say which files, and leave both as they are |
   | Busy | nothing was changed: the same command again |
   | gh could not read its goal | `land <folder> "<goal>"`, or `--main`, only where it is known from this conversation or the person says it |

   A refused push stops the chain with the item on the local `main` only: say so, and what refused it. A `main`
   with no upstream is landed and not pushed: say so and go on.

   **Go on only when `landed` ends with 0.** With anything else no issue is closed and nothing is removed: say what
   it said. After "land it, do not push" it says that `main` has the item here and that it is not pushed: that is what was
   asked for, and the chain ends there.

   **Then each goal's branch of this repo takes `main` in**: `python <the dev-dispatch skill's
   folder>/branches.py take-in <main>`. One that could not is left as it was: put its line in the report and go on.
   It is settled by the next item that lands there (`branch.md` of the `dev-goals` skill, "`main` comes in").
8. **Close each issue the commits name**, with a comment: what was built for it, how it was checked,
   whether a tester used it (the try line from step 2), what was left out on purpose, and its own
   commits. The line on what it ran on, from step 6, is a paragraph of its own in it, word for word, on each of
   the issues. It is never a comment by itself.

   ```sh
   gh issue close <n> --comment "<the comment>"
   ```

   **The comment's last line is a mark**, also on an issue that stays open: `<!-- dev-done item=<slug> on=<base> commit=<the commit, short> -->`.
   A swarm's program reads it to know that the item landed, once the worktree is gone. `<slug>` is the name of the worktree that landed, also
   on an issue that its commits only name: that issue's own item did not land by it. It is written for a landing and for nothing else.

   An issue that this item plainly does not finish (the person said so, or the issue asks for more than
   was built) gets the comment and stays open: say which, and what is left. An issue in another repo is
   named with its repo (`Refs owner/repo#5`). It gets the comment there (`-R owner/repo`), and is closed only when the
   person says this item finishes it.

   **An issue under a goal** moves that goal on. `gh issue view <n> --json parent` gives its parent's
   url, when it has one, and nothing that says whether that is a goal. So read the parent:

   ```sh
   gh issue view <the parent's url> --json labels,body,subIssuesSummary,parent
   ```

   With the label `goal`, say the goal in one line of the closing answer, under 📣, as `dev-goals`
   writes one ("**search** `pasta #12`: 3 of 5 done."). When all of its items
   are now closed, run the call in `dev-goals`, "The goals, and how far each is", which also shows what is
   open below an item. With everything done, as that part says it, add what to say: "the search goal is
   reached". With something open below, say that in its place. The goal itself is never closed here: that
   is the person's word (`dev-goals`, "Reached").

   Without the label, and with a parent of its own that has it (`gh issue view <that one's url> --json
   labels,body`), the issue is under a goal's item, where the goal does not count it. Say so in a line
   under 📣, with what to say to have it moved straight under the goal (`dev-goals`, "Putting an issue under
   a goal").
9. **Stop what the item started**: servers and anything else run for a try, and their throwaway folders.
   When this worktree is what is installed on this machine (the **Install** row's command says what
   is; for a Space Monkey app, `spacemonkey-install`), say so and offer to put `main` there: the
   worktree is about to go.
10. **Remove the worktree and the branch.** Leave it first (Claude Code: `ExitWorktree` with `keep`, when
    the session came in with `EnterWorktree`; any other agent: run what follows from `<main>`):

    ```sh
    git -C <main> worktree remove <the worktree's folder>
    git -C <main> push origin --delete work/<slug>    # only when the branch was ever pushed
    git -C <main> branch -d work/<slug>
    ```

    In this order: while GitHub has the branch, git compares the two and not with `main`, and refuses an item that
    was rebased. The first and the last refuse when something would be lost: find out what is left, and force nothing. A
    session that was started inside the worktree's folder has no folder after this: say so, and that the
    next thing is said in a session in `<main>`. On Windows such a session cannot remove the folder it
    sits in: the first command says `failed to delete … Permission denied`, with the worktree gone from
    `git worktree list` and the folder left empty. Nothing is lost: go on, and say that
    `rmdir <the folder>` removes it once the session's terminal is closed.

    Then take the item off the session's mark ("Taking the mark off").
11. **Report**, short:
    - the commits now on `main` and that they are pushed (or why not), and any earlier commits that went
      with them;
    - the issues closed, and any left open;
    - what was checked and what it showed, and the review line and the try line from step 2;
    - what else is in progress (`git worktree list`).

    **A dispatched session ends here, and offers none of the options below.** A session is one when its
    terminal has the label `dev.item` (`hc get "$HC_TERMINAL_ID" --json`, where there is an `hc`), or
    when its first message said it was dispatched. It closes as `dispatched.md` in the `dev-dispatch`
    skill's folder says ("Ending"): a line to the planner, a line to the person, and an offer to close
    its own tab.

    Any other session ends in the form the global rules give, which is 💡 once nothing waits on the
    person. One that was given a lane by the planner
    first reports the landing to it (`dispatched.md`, "A lane").
    Never pick an option for them, and cut no release unasked. The options:
    - work on something else: "work on <n>" for an open issue, or "file an issue for …";
    - release it: how many changes `main` now holds since the newest release
      (`git describe --tags --abbrev=0`, then the lines under `## Unreleased`), and "cut a release".
      People get the change only once a release is cut;
    - where this machine still has the worktree's install: "install main";
    - one bundle in place of the least likely of these, when the person tried the item or it was reviewed, in a
      project with an **Install** row or a Space Monkey app: "cut <version> and install it".

## On the branch of its goal

`<base>` is `goal/search`, say. Nothing goes on `main`, and no issue is closed: "it is done" is no yes for either.
The branch's own worktree (`<goal folder>`: `git worktree list` names it) stands where the main checkout stands
in the steps above. What is different:

| Step | Then |
|---|---|
| 3 | the same look, and `branches.py up <main>`. Where that refuses since the main checkout is not on `main`, the local `main` stays as it is: go on, and say so in the report. Then `branches.py take-in <main> "search"`. **What it could not take in is settled here**, before the item lands: `branch.md`, "`main` comes in". Then `git rebase goal/search` in the item's worktree |
| 4, 5 | the same. The checks run on the item together with all that the branch has |
| 6 | when the branch is on GitHub (`git -C <main> rev-parse -q --verify origin/goal/search`), what will leave is `origin/goal/search..HEAD`. When it is not, nothing of the code leaves: only the comment is read before it is sent. `ran.py` is run the same way |
| 7 | the same `land` and `landed`: they know where it lands. Pushed in between (`git -C <goal folder> push origin goal/search`) only when the branch is on GitHub already. What it refuses: the tables in steps 3 and 7 |
| 8 | each issue that this item finishes gets the comment, whose first words are "Built, and on `goal/search` in `<commit, short>`: not on `main` yet.", and the label `built` (`branch.md`, "An item of such a goal", has the commands), one of another repo too. **It stays open.** One that is not finished gets the comment and no label. The mark is the comment's last line here too, with the goal's branch in it: the landing of the goal goes by it. The goal is said as one with a branch: "**search** `pasta #12`: 3 of 5 built, none on `main`." With everything built: "land the search goal" is what they could say, and not that it is reached |
| 10 | the branch is removed from the goal's folder, since git compares it with what is checked out there: `git -C <goal folder> branch -d work/<slug>` |
| 11 | the report says "on `goal/search`, not on `main`", pushed or on this computer only. No option releases, installs or bundles either: the item is on no `main`. In their place: the goal's next item, "land the search goal" once everything is built |

## Taking the mark off

`dev-start` wrote what this session holds in the label `dev.items` on its terminal. Once the worktree is
gone, landed or given up, its `<repo>/<slug>` comes out. Only where there is an `hc` and `$HC_TERMINAL_ID`
is set. Anywhere else, or when `hc` fails, go on without it. Either way say nothing about it.

```sh
hc get "$HC_TERMINAL_ID" --json                       # labels: dev.items, what it holds
hc label "$HC_TERMINAL_ID" dev.items=<the others>     # the ones that are left, apart by commas
python <the dev-dispatch skill's folder>/branches.py under <main> <n>    # the goal of each that is left, in turn, until one has one
hc label "$HC_TERMINAL_ID" dev.goal=<what it printed>                    # it may have been the goal of the item that landed. None has one: dev.goal=
hc label "$HC_TERMINAL_ID" dev.items= dev.goal=       # when none is left: removes the labels. A dispatched session keeps dev.goal
```

- **Leave `dev.item` alone.** It is how a dispatched session knows, after landing, how to end.
- Only this session's own mark. When another session holds the item, its mark names a worktree that is
  gone, and those who read it skip it.
- A chain that stopped before the worktree was removed keeps the mark: the session still holds the item.

## A bundle of steps

An option that runs several steps the person usually asks for one after another: "it is done and release",
"it is done, release and install", "cut 0.3.0 and install it". The skill that writes the list of options
offers it; this is what holds for all of them. A lane the person picked from the planner's board
(`board.md` in the `dev-dispatch` skill's folder) is a bundle too: everything here holds for it but the
first point of "Offering one". In a lane, a review that comes before the release counts as reviewed.

**Offering one**

- At most one in a list. It counts as one of the two options, and the first of its steps is always
  offered alone beside it.
- It names every step, in order, and the version a release would get.
- One that releases is offered only for an item that the person tried or that was reviewed. A
  tester having used it (`dev-prove`) is neither. Otherwise leave it out.
- Never in a bundle: a roll back, an install whose plan shows the data's tables would change, a first
  install, giving an item up, or anything else that asks its own question.

**Running one the person picked**

- Each step is run by its own skill, in order, with every check that skill makes. A step the option did
  not name is not run.
- **Before a release is cut, say the version and why, as `dev-release` does.** When it is the version the
  option named, go on without waiting. When it is another one, because `main` moved since, stop and ask.
- **An install's plan is still read first.** When it shows something the option could not have known (the
  data's tables would change, nothing is installed yet), stop there.
- **Stop at the first step that fails or needs the person.** Say which steps are done, which are not, and
  what to say to go on. Never run a later step.
- **After landing, the worktree is gone.** A session that was started inside it runs the later steps in
  the main checkout by path (`git -C <main> ...`, `cd <main> && ...`), and says that its own folder no
  longer exists.

## It does not work after all

The person says so of an issue that was closed ("#21 is still broken"): `gh issue reopen <n>` with a comment
saying what is wrong. The fix is a new item (`dev-start`); nothing is taken off `main`.

Of an issue that is open with the label `built`: take the label off (`gh issue edit <n> --remove-label built`), with the
same comment. The fix starts from the branch of its goal, and nothing is taken off that.

## Giving an item up ("drop foo")

1. Show what would be lost: `git log --oneline <base>..work/<slug>` and `git -C <its folder> status --short`.
2. Ask once, naming the item and how many commits and changed files go. Only on a yes:

   ```sh
   git -C <main> worktree remove --force <the worktree's folder>
   git -C <main> branch -D work/<slug>
   ```
3. Take the item off the session's mark ("Taking the mark off").
4. Stop what it started, and say in the issue that the work was given up and why. The issue stays open.
