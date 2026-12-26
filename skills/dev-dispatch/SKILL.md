---
name: dev-dispatch
description: Use when the person asks for an item to get a session of its own ("start gargoyle 5"), tells a session it is the planner ("you are the planner"), asks the planner about the sessions ("what is waiting on me", "tell daemon 385 it is done"), picks from its board of lanes ("go", "three at once", "crank lane 2 up") or has a swarm run a goal ("run the search goal", "walk me through the search goal", "run the fixes goal tonight"), asks for a review by another session ("review it with codex"), asks for a session to think with and no issue ("brainstorm jackrabbit", "you are a thinker"), or says or asks what agents run on ("releasers are always Sonnet", "what runs on what"). Also for a session whose message says it is in a lane, or is a releaser, runner, reviewer, tester, thinker or walkthrough, for a release, install, cleanup or setup asked of the planner, and for a dispatched session, when dev-start or dev-done sends it here. Not for work in the session that was asked ("work on 22" is dev-start).
---

# A session for each item

One item is one worktree and one session. A session that takes the next thing as well fills its context,
and nothing says which session holds which item. So an item is **dispatched**: its worktree is made, and a
new session is opened in it with the issue as its first message. The session that was asked goes on with
what it was doing.

Where an item stands is in its issue, its branch and the terminal app, never in a session's memory. Any
session, the planner included, can be closed and replaced with nothing lost. A dispatched session does not
depend on the one that started it.

| This session | Read |
|---|---|
| was asked to start an item's session | "Starting a session", below |
| is the planner, or was told to be | `planner.md`, beside this file, then "Starting a session" when it starts one |
| is the planner, and shows its plan, or was told "go", a lane's number, "three at once", "run it anyway", or what a lane is to run on ("crank lane 2 up", "lane 2 on Fable") | `board.md`, beside this file |
| is the planner, and was told to have a swarm run a goal, to hold one or to take it back ("run the search goal", "hold search", "take search back"), or a goal runs | `planner.md`, "A goal that a swarm runs", and the part of `board.md` with the same name |
| is the planner, and was asked for a night on a fixes goal ("run the fixes goal tonight", "five bugs tonight"), or one is on | `planner.md`, "A night on a fixes goal", and the part of `board.md` with the same name |
| is the planner, and a release or an install is due | `releaser.md`, beside this file, "Opening one" |
| is the planner, and a cleanup or a setup of a repo is due | `runner.md`, beside this file, "Opening one" |
| was told it is a runner, or its terminal has the label `dev.run` for a cleanup or a setup (`<repo>/cleanup`, `<repo>/setup`) | `runner.md`, beside this file, from "What every runner does", and nothing below |
| was told it is a releaser, or its terminal has the label `dev.run` for anything else | `releaser.md`, beside this file, from "What the releaser does", and nothing below |
| was asked for a session to think with, with no issue named ("brainstorm jackrabbit") | `thinker.md`, beside this file, "Opening one" |
| was told it is a thinker, or its terminal has the label `dev.think` | `thinker.md`, beside this file, from "What a thinker does", and nothing below |
| was asked for a review or a try by a session that did not write the item ("review it with codex", "have another session review it", "have a session try it") | `reviewer.md`, beside this file, "Opening one" |
| was told it is a reviewer or a tester, or its terminal has the label `dev.review` or `dev.try` | `reviewer.md`, beside this file, from "What a reviewer does", and nothing below |
| was asked for the walkthrough of a goal ("walk me through the search goal") | `walkthrough.md`, beside this file, "Opening one" |
| was told it is the walkthrough of a goal, or its terminal has the label `dev.walk` | `walkthrough.md`, beside this file, from "What a walkthrough does", and nothing below |
| was asked to make a goal, to plan one, to interview the person on one or to get one ready for a swarm, or for a goal's guide again ("make a goal: ...", "plan the away goal", "interview me on the search goal", "turn search into a swarm", "open the search goal's guide", "where does the search goal stand") | `guide.md`, beside this file, "Opening one": a goal's guide leads the person through the goal's stages |
| was told it is a goal's guide, or its terminal has the labels `dev.think` and `dev.goal` | `guide.md`, beside this file, from "What a guide is", then `stages.md` of the `dev-goals` skill |
| was told what a kind of agent runs on, or was asked ("releasers are always Sonnet", "workers are picked for me", "light work runs on Haiku", "what runs on what") | `models.md`, beside this file |
| was dispatched (`dev-start` and `dev-done` say how it knows), or was given a lane | `dispatched.md`, beside this file, and nothing below. A lane of a goal that a swarm runs (its first message says so, or its terminal has the label `dev.swarm`) has a part of its own there, "A lane of a run" |

**A new kind of session** gets its rows here, and a label from its start that says what the top line of
its row in jackrabbit's list needs: what it does, and of which repo (`dev.run=jackrabbit/cleanup`). What is
only known later, as a release's version may be, it writes there itself once it is known. Its tab gets a name of
its own in "What a tab is called", and one that works for a goal has the goal's label ("The label of the goal").

## Starting a session

"Start gargoyle 5" names a repo and an issue; "start 5" means the repo this session is in, and to a
planner with a board the lane 5 on it (`board.md`, "A lane's name is a number"). A harness may
be named ("with codex").

1. **Find the repo's main checkout.** A named repo is `<the folder in ~/.config/dev/home>/<its name>`; not
   there: say so, and stop. Read the `## How work is done here` section of its `AGENTS.md` for the
   **Worktrees** row. Without the section: say "this project is not set up for the dev skills yet", and
   stop. Every command below is given that folder (`git -C <main> ...`): this session stays where it is.
2. **Read the issue's title and how hard it is, and no more**, with the command in `dev-issues`, "How hard it
   is": a lane of the board has that already. The new session reads the rest. A closed issue: say so, and ask before going on.
3. **Is it started already?** An issue with the label `built` is built, and waits on the branch of its goal: say so, and
   start nothing. Otherwise `git -C <main> worktree list`, and for an issue in no worktree's name the
   check in `dev-start` ("Starting", step 2).
   - A worktree holds it and a session is in it (step 5 says how sessions are read): start nothing. Say
     which tab has it and what its status is.
   - A worktree holds it, and a tab of it is a plain shell that a restart left (`python <the dev-restart skill's
     folder>/after.py --all` names it, with the line to type): open no second one. Its conversation is opened again there,
     as `planner.md`, "After a restart", says.
   - A worktree holds it and no session is in it: go to step 5 with the "go back" message.
4. **Make the worktree**, as `dev-start` names it (`<slug>` is the issue's number and two or three words),
   from the local `main`, or from the branch of its goal when that has one (`branch.md` of the `dev-goals` skill).
   The script reads which, from the issues the slug begins with, and says it:

   ```sh
   python <this folder>/branches.py item <main> <slug>
   ```

   Refused: say its words, and open nothing. A line that begins "Also:" and says that something could not be done is
   said to the person.

   The project's **After making a worktree** row is left to the new session.
5. **Open the session in the worktree's folder**, with Herdr when its window is open (`herdr-app ls`
   answers), and by hand otherwise ("Without Herdr").

   | The harness | `argv` |
   |---|---|
   | Claude Code | what `python <this folder>/models.py argv <kind>` prints, for a lane of the planner's board `python <this folder>/board.py argv <lane>` |
   | Codex | `["codex","--no-daemon"]` |
   | Copilot CLI | `["copilot"]` |

   The one the person named; with none named, the one this session runs in.

   **Every session in Claude Code is given its model and its effort**, in every repo, whatever this
   machine's default is: a `/model` typed in one session would otherwise be the next one's. Which they
   are is in one file, which the person sets (`models.md`, beside this file). It is read for each session
   that is opened, never remembered, and no other text counts.
   - **`<kind>`** is `worker` for an item's session, `thinker`, `reviewer`, also for a tester, or `releaser`, also for any
     other runner. A worker's has how hard its issue says the work is after it: `argv worker light`. The hardest
     of several, and nothing for one that does not say: that is usual work. It counts only while the workers are picked.
   - **A model or an effort the person names** is for that session only, and is added. A model named alone brings its
     own effort, not the kind's (`models.md`): "start 5 with opus"
     is `argv worker --model opus`, "start 5 at extra high" is `argv worker --effort xhigh`, "brainstorm
     jackrabbit on Fable" is `argv thinker --model fable`. "Crank it up" is the same model with one step more
     effort: "start 5, cranked up" is `argv worker --up`. Where that does nothing, on Fable say, the list is
     printed all the same, and why stands beside it: tell the person. With an effort they named there is no
     `--up`. For a lane it is said to the board first
     (`board.md`, "What a lane runs on"). After "with" or "on", the name of a harness is a
     harness, and anything else is a model. A Claude model means Claude Code, also when this session runs
     in another harness.
   - **A worker is told that the person said so**, as the last sentence of its first message, in exactly these
     words: `The person cranked this session up.` when it was opened one step higher, and `The person named what
     this session runs on.` when they named a model or an effort, also when they said both. A lane has it when its row
     says "cranked up by you" or "you said so". The issue then says why, once the item lands (`ran.py` reads it).
     In no other case is there such a sentence, and never one for another harness.
   - **Refused:** it prints no list, and says why. Open nothing, and tell the person.
   - It is Claude Code's only. Codex and Copilot CLI get no model and no effort from here: when one is
     named for them, say that it was not passed on.
   - A reviewer or a tester (`reviewer.md`, beside this file) runs on the harness the person named for it, or the one
     its item's session runs in when they named none.

   `herdr-app ls` lists the spaces, their tabs, and each tab's terminals with their status. A session is
   "in" a worktree when its terminal's labels name it (`hc get <t> --json`: `dev.item`, or the list in
   `dev.items`), or when its terminal's folder
   (`foreground.cwd`) is under it. A terminal with the label `dev.review` or `dev.try`
   is a reviewer or a tester (`reviewer.md`, beside this file): it sits in an item's worktree and
   is not that item's session. The new tab goes in the repo's space: the one
   called after the repo, on this computer. The tab is called `Build “the search box”, pasta #14`
   ("What a tab is called", below), and `--focus false` keeps the screen where it was:

   ```sh
   herdr-app do tab.new --name '<its name>' --space <the space's id> --folder <folder> --argv '<argv>' --task "<first message>" --focus false
   # with no space called after the repo, one is made:
   herdr-app do space.new --name <repo> --folder <folder> --tab '<its name>' --argv '<argv>' --task "<first message>" --machine "" --focus false
   ```

   The first message, for a new item:

   > Work on issue #\<n>, as the dev-start skill says. Its worktree is already made and this session is in
   > it: \<folder>, on the branch work/\<slug>. It is new: run this repo's 'After making a worktree' step if
   > it has one.

   With the item on the branch of its goal, one sentence more, right after that:

   > It is built on goal/search, the branch of its goal, and not on main: read, review and land it
   > against that branch, as branch.md of the dev-goals skill says.

   For a worktree that had no session ("go back"), with the same sentence where it holds. Run the command of step 4 for it
   first: its goal may have got a branch since it was started, and the item is then moved there. Refused, the session is opened
   all the same, and told why:

   > Go back to \<slug>, as the dev-start skill says: this session is in its worktree, \<folder>. Its issue
   > is #\<n>. Read where it stands and say so. Change nothing yet.

   For an item in a lane the person picked, the lane's steps are added to either message (`board.md`,
   "Running a lane"), and "Change nothing yet." is left out of the second. Whatever is added, the sentence that the
   person said what it runs on, when there is one, comes last.

   **No first message holds a double quote**, on any machine. On Windows the session is started through
   Windows PowerShell 5.1, which cuts a message at each one: the session gets the part before the first,
   and works from that. What would stand in double quotes, a name or the person's words, stands in single
   ones ('it is done'), and a double quote inside their words becomes a single one. Single quotes and
   apostrophes arrive whole. A message does not end in a backslash either: it arrives as a double quote.
6. **Mark it as dispatched.** The command printed the new terminal's address. Put the item on it, the goal it is
   under when it is under one ("The label of the goal", below), and the
   planner's address when there is a planner: this session when it is the planner, else the session in a
   tab called `planner`.

   ```sh
   hc label <terminal> dev.item=<repo>/<slug> dev.goal=<the goal's repo>/<its number> dev.planner=<the planner's address>
   ```
7. **Check that it really started**, once, a few seconds later: `hc get <terminal> --json` for its status,
   and `hc read <terminal> --lines 0` for its screen. A reply from `herdr-app` means a terminal was made,
   not that the harness is working.
   - `working`: it started.
   - `blocked`, or a question on its screen ("Trust this folder?", a sign-in): the first message was not
     read yet. Say which tab waits, and what it asks. The answer is the person's: send no key.
   - Its program has ended: say so, with the last lines of its screen.
8. **Check that it got its first message whole.** In the JSON of step 7, `foreground.argv` is what the
   harness was started with: the program, its own arguments, then the first message as it arrived.
   - One entry, the same as what was sent: it is whole.
   - Shorter, or spread over several entries: it was cut, and the session works from a part. Send it whole
     at once, with single quotes where it held double ones, and tell the person, also when the send is
     refused:

     ```sh
     hc send <terminal> "The first message of this session arrived cut short. Whole, it reads: <the first message>"
     ```
   - No message in it (the harness is not yet the program in front, or is started another way): it cannot
     be told. Say nothing.
9. **Say** one or two lines: the item with its issue number, the tab and the space it is in, the harness
   with its model and effort and why, in the words of a lane's row ("Sonnet medium, light"; `board.md`, "What a lane
   runs on"), whether it started, and, in a few words, that it is outside the goals that
   are now when it is (`dev-goals`, "Now, next and later"). Then go on with what this session was doing. The item is the new
   session's from here: do not read its issue, and do not work on it.

Several items asked for at once ("start jackrabbit 5 and 7") are a session each, unless the person says
they go together: then one worktree, as `dev-start` has it, and one session.

## What a tab is called

The person reads a tab's name in the tab strip and in jackrabbit's list. So it says in plain words what is done
there, and that comes first, since a tab with little room is cut at its end.

| The agent | Its tab |
|---|---|
| of an item | `Build “the search box”, pasta #14` |
| a reviewer, a tester | `Review “the search box”, pasta #14`, `Try “the search box”, pasta #14` |
| the walkthrough | `Walk through the “search” goal, pasta #12` |
| a goal's guide | `Guide to the “search” goal, pasta #12`. Not filed yet: `Guide to a new goal: “find an old paste”` |
| a thinker | `Think about “the error in the panel”`. About a goal: `Think about the “search” goal, pasta #12`. With nothing said yet: `Think with me` |
| a runner | `Put the “search” goal on main, pasta #12`, `Drop the branch of the “search” goal, pasta #12`, `Clean up pasta`, `Set up pasta` |
| a releaser | `Release pasta 0.34.0`, or `Release pasta` until its version is known. `Install pasta 0.34.0`, `Install the newest release of pasta`, `Install pasta from main`, `Roll pasta back` |
| the planner | `planner` |

- **The words in quotes** are the item's title in a few words, 40 letters at most, or the goal's short name. Of several issues: `pasta #14,
  #15`. An item with no issue has its repo there: `Build “the search box”, pasta`.
- **The quotes are the typographic ones, “ and ”, and the whole name stands in single quotes** in a command, in every shell. Windows
  PowerShell loses plain double quotes on the way to a program, and takes the typographic ones for plain ones where the name
  stands in double quotes. An apostrophe in the words is left out, or written twice in PowerShell.
- **No agent is ever found by its tab's name**, the planner excepted: the person may rename a tab, and the words may change. What a
  terminal is, is in its labels. An answer names a tab by the name it has, to say where to go.

## The label of the goal

**Every agent that works for a goal says so in `dev.goal=<repo>/<the number of the goal's issue>`** (`dev.goal=pasta/12`), from the moment
its tab is opened: an item's, a reviewer, a tester, a walkthrough, a guide, a thinker that is attached, and a runner or a releaser
that was opened for a goal. Jackrabbit's list puts it under its goal by that.

- **An item's goal** is the one its issue is under. One command says it as the label has it, or nothing for an item under none:

  ```sh
  python <this folder>/branches.py under <main> <n>     # pasta/12. Several issues: all of their numbers
  ```

  When it cannot be read, open the agent without the label, and try once more after step 8.
- **It does not say what the agent is.** A guide, or a thinker that is attached, has `dev.think` *and* `dev.goal`. A terminal with
  `dev.goal` alone, or beside another label, is none.
- **When the item moves to another goal, the label moves with it**, on each agent of that item (`dev-goals`, "Putting an issue under a goal").

## Without Herdr

No `herdr-app`, or no window open. Make the worktree as above, then print the two lines that open the
session, for the person to run in a terminal of their own:

```sh
cd <folder>
<harness> "<first message> You were dispatched: when the item lands, end as the dev-dispatch skill says."
```

`<harness>` is `claude` with the model and the effort that "Starting a session", step 5, gives it,
written as a command (`claude --model … --effort …`). Another harness is its name alone,
`codex` or `copilot`. Nothing can be checked from here: say so.

## What jackrabbit still reads here

"+ Start" in jackrabbit takes a model and an effort from the two lists below, until it reads the file. They
are what the file starts with, and do not follow it. No agent goes by them.

| An item's session | |
|---|---|
| Claude Code | `["claude","--model","claude-opus-5-6","--effort","medium"]` |

A thinker: `["claude","--model","claude-opus-5-6","--effort","high"]`

## Left for later

- Sessions on another machine. Everything here is this computer's.
