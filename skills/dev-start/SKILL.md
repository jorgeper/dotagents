---
name: dev-start
description: Use when the person asks to start or go back to work on something in a repo ("let's work on issue 22", "work on issues 21 and 22", "fix issue 23", "start work on the themes page", "create a worktree called signin-cleanup", "go back to foo"), asks to take on another issue while already in a worktree ("issue 5 too"), or mentions a bug in passing while working on something else. Not for finishing an item (dev-done), not for what is in progress (dev-status), and not for giving an item a session of its own ("start 22" and "dispatch 22" are dev-dispatch).
---

# Starting work on an item

Several things are worked on at once, each by a session of its own. So each item gets a **worktree**: a
second checkout of the repo in a folder of its own, on a branch of its own. Nothing an item changes is seen
by another until it is finished with `dev-done`.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for starting work (`work-start` in
   `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`, in the checkout
   you are in. Every command below that is the project's own comes from a row of its table.
   - Not there, but in the main checkout's `AGENTS.md` and not committed: say so and offer to commit it.
   - Not there at all: say "this project is not set up for the dev skills yet" and offer `dev-setup`.
     On a no, stop.
3. **Know where you are.** Never from memory of an earlier step:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # the main checkout: always the first entry
   ```

   In what follows `<main>` is the main checkout's folder. The session is "in a worktree" when the two differ.
4. **Is this the clone the person works in?** `~/.config/dev/home` holds the folder their clones live in
   on this machine. When there is such a file and `<main>` is not directly under that folder, stop before
   making anything: say where this clone is, where clones normally are, and whether the same repo is also
   there (`<that folder>/<the repo's name>`). Work done in a second clone is work the person loses track
   of. Go on here only on their yes. With no such file, go on.

| | |
|---|---|
| The main checkout | `<main>`, on `main`. Items are started from it and finished into it. |
| An item's worktree | the **Worktrees** row, read from `<main>` when it starts with `../`. Without one: `<main>-work/<slug>`. Beside the repo and not inside it, so no test or search in one finds the other. |
| An item's branch | `work/<slug>` |
| `<base>` | what the item is built on and lands on: `main`, or the branch of its goal (`goal/search`), when that goal has one (`branch.md` of the `dev-goals` skill). `python <the dev-dispatch skill's folder>/branches.py base` prints it, in the item's worktree |
| `<slug>` | the issue's number and two or three words: `22-reverse-video`. Several issues: their numbers, then the words (`21-22-video-fixes`). A name the person gives is used as it is. With no issue and no name, the words alone. |

A worktree's name always says what it holds, never a random one: it is what `dev-status` shows.

## What was said, and what is done

An "item" is what one worktree holds: one issue, or several the person wants worked on together.

| The session is in | The person says | Done |
|---|---|---|
| the main checkout | "let's work on #22", "fix #22" | a worktree for #22 ("Starting") |
| the main checkout | "work on #21 and #22" | **one** worktree for all of them |
| the main checkout | "create a worktree called signin-cleanup" | a worktree with that name and no issue yet |
| the main checkout | a change with no issue named ("make the title bigger") | the question in "Starting", step 1, then a worktree |
| a worktree made for #22, with no commits yet | "work on #22", or a first message saying the worktree is already made | it is that item: read its issue ("Starting", step 1), then the command of step 3, which says what it is built on, and steps 4, 6 and 7. Nothing to make or move into |
| a worktree | "let's work on #5", "#5 too" | **here** ("Another issue, in this worktree"). No new worktree |
| a worktree | "work on #5 in its own worktree" | a new worktree for #5 |
| anywhere | "go back to foo" | the command of "Starting", step 3, which puts back a worktree that is gone and moves one whose goal got a branch since. Refused: say its words, and go on. Then into the worktree that holds it (steps 5 and 6) |

Work never starts in the main checkout, whatever the words were: a worktree is made first.

Issues in one worktree land and are released together. Say so once when an issue that has nothing to do with
the rest is added, and go on as asked.

**Another item is still open.** A session may hold several items, in one repo or across repos. When it
starts one while another it started is not landed, it says which, with its state, in one line ("the
themes page #19 is still open: reviewed, 2 findings open, not landed"), asks nothing, and goes on. From
then on each closing names what else is still open, as the global rules say (🚧). Two items that should move at the
same moment get a session each, in their own worktree folders.

**A dispatched session** was opened for one item by `dev-dispatch`. A session is one when its terminal has
the label `dev.item` (`hc get "$HC_TERMINAL_ID" --json`, where there is an `hc`), or when its first
message said it was dispatched. It starts no other item and makes no second worktree: read `dispatched.md`
in the `dev-dispatch` skill's folder before answering a bug or an idea the person raises, and when the
item lands.

## Starting

1. **Find the item.** A number is an issue: `gh issue view <n> --comments`, and read all of it; the decisions
   are in the comments. A name or a change with no number: look for an issue (`gh issue list --search`). When
   there is none, say so in a line of its own ("There is no issue for this."), give the title it would
   get, and ask once whether to file it (`dev-issues` files it). Filed, the worktree and its commits name
   it. On a no, the worktree is named for the change and has no issue: do not ask again for this item.
2. **Is it started already?** `git worktree list`, and for an issue whose number is in no worktree's name,
   `python <the dev-dispatch skill's folder>/branches.py refs <its folder>` for each worktree on a `work/*` branch: it prints the
   issues that its commits name. When a worktree holds
   it, go into that one (steps 5 and 6) and say where it stands. Never make a second one for the same issue.
   An issue with the label `built` is built already, and waits on the branch of its goal: say so, and ask what is
   still to be done.
3. **Make it, from `<base>`**, the local one (it may have commits that are not pushed, and the item must have them):

   ```sh
   python <the dev-dispatch skill's folder>/branches.py item <main> <slug>
   ```

   It reads from the issues the slug begins with whether their goal has a branch, makes the worktree from that
   or from `main`, and says which, and where the item lands. A line that begins "Also:" is said to the
   person when it says that something could not be done. **Refused:** say its words, and make nothing by hand
   around it. Where it only could not read GitHub, `--main` at its end makes the item from `main`, once the person
   said that its goal has no branch. For a worktree that is there it says what it is built on, and one that was
   made from `main` for a goal with a branch is moved there. One that is on the branch of another goal than its issue is under
   now stays, and that is said with the command that moves it: ask the person, once. So does one whose goal's branch is gone: where it
   goes is asked when it is done (`dev-done`, step 3). **Busy:** nothing was changed, and the same
   command is run again.

   Changes in the main checkout that are not committed are not carried over. When there are some
   (`git -C <main> status --short`), say so: they are probably another session's, and they stay there.
   When the agent's sandbox refuses to write there or in `.git` (Codex without approval does), ask for the
   approval; when there is no one to ask, stop and give the person the line to run. Never work in the main
   checkout instead.
4. **Make it usable:** the **After making a worktree** row, run in the worktree.
5. **Move into it.** What must be true from here on: every command runs in the worktree's folder, and every
   file read or edited is under it.
   - With a tool that moves the session (Claude Code: `EnterWorktree` with `path` set to the folder), use it.
   - Without one (Codex, Copilot CLI and others): give every command the folder (`git -C <folder> ...`,
     `cd <folder> && ...`) and use the full path for every file. Do not rely on an earlier `cd`.
   - Either way, print the line that starts a new session there, for the person who wants one:
     `cd <folder>`, then the agent. Claude Code is started with a worker's model and effort, which
     `python <the dev-dispatch skill's folder>/models.py argv worker <light, usual or hard>` gives, by what the
     issue says of how hard it is.
6. **Mark the session** with the item, as "The session's mark" says.
7. **Say** the folder, the branch, the commit of `<base>` it starts from, and where it lands when that is not `main`, and what each issue says is to be
   built. When the person has goals that are now and the item is under none of them, say so in a few words
   and go on (`dev-goals`, "Now, next and later"); not in a dispatched session, whose dispatcher said it.
   When the item is built, run the checks. This session does not use the item to prove it (`dev-prove`,
   "What the item's own session does"): say in one plain sentence that the checks pass and that nobody
   has used the item yet. Then end in the form the global rules give. The
   options: "have a session try it", "try it", "review it", "it is done", two of them at most, the likelier first.
   "Have a session try it" opens a tester: a session that did not build the item uses it, with its issue
   alone to go by, in a copy of its own where nothing the person uses is touched, and writes what it saw
   on the issue. It is the first option, and the one recommended, when the item changes what the person
   sees or does and nobody has used it, the person neither. It is not offered for a wording fix, a change only tests can see
   or light work, nor when a tester's comment of this commit is there. "Try it" is the person's own try
   on this machine, and never opens a tester. The other option is the next of "try it", "review it"
   and "it is done" that has not happened yet. Once the person tried the item or it was reviewed, one bundle may take
   the place of the step already done: "it is done and release <version>", or in a project with an
   **Install** row or a Space Monkey app "it is done, release <version> and install it" (`dev-done`, "A
   bundle of steps"). In a lane the person picked that names the next step, go on to that step in place of
   ending (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane").

## The session's mark

A session is often not in its item's worktree: one that cannot move stays in the main checkout, in a tab
called after the repo. So the session itself says what it holds, in the label `dev.items` on its terminal.
Jackrabbit's list and the planner read it. Without it they show the item as one nobody is on.

Only where there is an `hc` and `$HC_TERMINAL_ID` is set. Anywhere else, or when `hc` fails, go on without
it. Either way say nothing about it to the person.

```sh
hc get "$HC_TERMINAL_ID" --json                       # labels: dev.items, when it holds something already
hc label "$HC_TERMINAL_ID" dev.items=<repo>/<slug>    # replaces the whole value
python <the dev-dispatch skill's folder>/branches.py under <main> <n>     # the goal the issue is under, as pasta/12, or nothing
hc label "$HC_TERMINAL_ID" dev.goal=<what it printed>                     # only when it printed one and dev.goal is not there yet
```

- `<repo>` is the name of `<main>`'s folder, and `<slug>` the name of the worktree's folder.
- **It lists everything the session holds**, apart by commas with no spaces, the one it started on first:
  `dev.items=daemon/75-first-reply,daemon/80-quiet-hours`. The label is replaced and not added to, so
  write the ones already there too, each once. Leave out one whose worktree is gone.
- **Never write `dev.item`.** That label says a session was dispatched. A dispatched session has both.
- **`dev.goal` is the goal it works for**, by which the list puts it there: of several items, the goal of the first that has
  one. An issue under no goal, or one whose goal could not be read, gets no such label.
- `dev-done` takes the item off again.
- `dev.waits` is another label, for a session that ended with 👉, or a thinker that ended with a question.
  The global rules say when it is written and how; nothing takes it off.

## An issue in another repo ("work on tofu issue 12")

Said in a session that is in a different repo: a shared part the app needs, say. It is that repo's own
item, with its own issue, and nothing here ties the two together but the link between the issues.

1. Find that repo's clone: `<the folder in ~/.config/dev/home>/<its name>`. Not there: say so, and stop.
2. Read its `## How work is done here` section, and start the item there as in "Starting": its worktree,
   its branch, its checks, its changelog. Every command is given that folder; the session stays where it is.
3. The other repo's issue gets a line saying it waits on this one, when it does.
4. It is finished there with `dev-done`, and released only when the person asks. Then say what the first
   repo needs to take it in (move a pin, say), and go back to that item.

## Another issue, in this worktree

1. **Read it:** `gh issue view <n> --comments`, all of it.
2. **Is it started somewhere else?** As in "Starting", step 2. When another worktree holds it, say so and ask
   which one is meant.
3. **Does it land in the same place?** `python <the dev-dispatch skill's folder>/branches.py where <main> <n>` says
   where, by its goal, and `<base>` is where this worktree lands. When the two differ, it is not taken on here:
   say why, and that it gets a worktree of its own.
4. **Say** that it is taken on here, beside which issues, and what it says is to be built.
5. **Its commits name it** (`Refs #<n>`): that is how `dev-done` and `dev-status` know the worktree
   holds it.
6. **Mark the session** ("The session's mark") when it does not have this worktree yet. The mark names
   the worktree, so a second issue in it changes nothing.

## While working on it

- **Everything is changed in the worktree.** Never edit, stash, reset or commit in the main checkout, and
  never touch another item's worktree: another session may be working there.
- **Commit on the branch as the work goes**, without asking each time: a commit there reaches nobody until
  `dev-done`. Name the issue (`Refs #22`, never `Fixes` or `Closes`: those close the issue on GitHub by
  themselves). With several issues in the worktree, keep each commit to one of them where the work allows.
- **The branch is not pushed and nothing is tagged**, unless the person asks: `dev-done` pushes what it lands on `main`.
- **The changelog line goes in the same commit as the change**, under `## Unreleased` in `CHANGELOG.md`, in
  its group (`### Added`, `### Changed`, `### Fixed`): one or two plain sentences for the people who use the
  project, saying what they can now do or what no longer goes wrong. No file or function names. A change
  nobody using it could notice gets no line. Work that only corrects something still under `## Unreleased`
  changes that line. Never edit a released section.
- **Checking a change** is the **Check a change** row. **Trying it** is the **Try a change** row.
  Where that row installs the worktree on this machine, `dev-install` has the rules: the plan first.
  A Space Monkey app (its `package.json` depends on `spacemonkey`) is tried by installing the worktree:
  `spacemonkey-install` has the rules. Anything else is run on a port nothing listens on and in a
  throwaway folder of its own, the person is given what they need to look at it, and it is stopped and its
  folder removed when the try is over. Work in progress never goes where other people use the project.
- **Using it to prove it** is never this session's. It is a tester's, a session that did not build the
  item, when the person asks ("have a session try it") or a lane has it (`dev-prove`). It is not the
  person's try, above, and does not stand in for it.
- **A mock the person is to look at** is made and shown as `dev-mock` says.
- **A review before it lands** is `dev-review`, and `dev-address` for what it finds, each
  when the person asks.
- **`<base>` moved?** Leave it until `dev-done`, unless the item needs what landed: then `git rebase <base>`.

## A bug the person mentions in passing

It is not fixed on the spot without a word, and not let go either. In one short message:

- **Offer to file it as an issue**, with the title it would get, and file it on their yes, as `dev-issues`
  says. Look first for one that already says it (`gh issue list --search`), and name that one instead.
- **Say where you would work on it, and why**, as a recommendation:

  | The bug is... | Recommend |
  |---|---|
  | in the code this worktree is already changing, or keeps the person from trying it | here |
  | small, and in the same part of the project | here |
  | nothing to do with the item at hand | a worktree of its own, later |
  | reported when the item at hand is about to be landed | a worktree of its own |

- **Ask once per bug.** Their answer decides. Left for later, the issue is all that is done.

A bug that the worktree's own change caused, and that is not landed yet, is part of that item: fix it there,
with no new issue, and say so.

## An idea the person raises while an item is open

Something to add or change, said mid-work. It is not folded into the open item without a word, and not
filed without a word either. In one short message, say which you would do, and why:

| The idea is... | Recommend |
|---|---|
| a detail of what the open item is already building | add it to that issue, in this worktree |
| in the same files, and small | add it to that issue |
| something a person would notice as a separate change | a new issue |
| bigger and new, and fits none of their goals | the question `dev-goals` has for it ("Putting an issue under a goal"), in place of a new issue |
| in another repo | a new issue there |
| raised when the open item is about to be landed | a new issue, so the item still lands |

**Ask once per idea.** "Just add it" or "file it" from the person is the answer, with no question. Then:

- **Added:** write a comment on the open issue saying what was added, so the issue still says what the
  item holds. It lands with the item.
- **A new issue, for later:** file it as `dev-issues` says, say its number back, and go on with the open
  item.
- **A new issue, now:** file it and start it in a worktree of its own ("Starting"), saying which item is
  left open.

Lean toward a new issue whenever the idea could ship by itself. When the open item has already taken on
two additions, say so with the recommendation: an item that keeps growing does not land.
