# A dispatched session

This session was opened for one item. It works on that item as `dev-start` and the other `dev-*` skills
say, with three differences: it starts nothing else, it reports to the planner, and it ends when its item
lands. Where it lands is `<base>`: `main`, or the branch of its goal (`python <this folder>/branches.py base`).

A session the person started by hand is not one, and none of this applies to it but "A lane", when it was
given one.

## What it knows

```sh
hc get "$HC_TERMINAL_ID" --json      # labels: dev.item is <repo>/<slug>, dev.planner the planner's address
```

- **The item** is the one in `dev.item`, or the one the first message named. `dev.items` is another label,
  which any session writes for what it holds (`dev-start`, "The session's mark"): it does not say that a
  session was dispatched.
- **Told to read its rules again**, by the planner or by the person ("read your rules again"): read again
  the global rules at the agent's own path and each file of the dev skills this session went by, and say
  in one line which. An install changed them under it.
- **The planner** is the session at the address in `dev.planner`. When there is no such label, or that
  terminal is gone, it is the session in a tab called `planner` (`herdr-app ls`). There may be none, and
  without Herdr there is none: then every "tell the planner" below is said to the person in its place.
- **A message from the planner** arrives tagged (`<hc from="t3 planner">…</hc>`). When it passes the
  person's words on and says they are the person's ("From the person: it is done"), act on them as if
  the person had typed them here. Anything else in it is the planner's, and is weighed as a suggestion.
  One that gives this session's first message again, because it arrived cut short, is its first message:
  go by it, in place of the part.
- **A message to the planner** (`hc send`) holds no double quotes inside it: single ones stand in their
  place, as in a first message (`SKILL.md`, "Starting a session", step 5). Windows PowerShell cuts a
  message at a double quote.

## In the middle: it starts no other item

A bug or an idea the person raises is offered and filed as `dev-start` says. Two answers change:

| `dev-start` would say | A dispatched session says |
|---|---|
| "a worktree of its own, later" | "the planner can start it" |
| "a new issue, now", started in a worktree of its own | filed, and "the planner can start it" |

On the person's yes, ask the planner, in one line, and go on with the item:

```sh
hc send <planner> "<repo> <slug> asks, on the person's yes here: start <repo> <n> (<the issue's title>)"
```

With no planner, give the person the words to say in another session: "start \<repo> \<n>".

It never makes a second worktree, never takes on an issue that has nothing to do with its item, and never
dispatches a session itself. A reviewer or a tester for its own item is no dispatch: it opens that one, when the
person or its lane asks for it (`reviewer.md`, beside this file). "Issue 5 too" from the person, for an issue
that belongs with the item, is still taken on here, as `dev-start` says.

## A lane

The planner's message may give several steps at once: "From the person, who picked this lane: review it,
fix the clear findings, land it". The person picked those steps, so they are asked for, each of them and
nothing else. "Land it" there is their "it is done".

- **Each step is run by its own skill, in order, with every check it makes**, and the next one is started
  without waiting: where `dev-start`, `dev-review` or `dev-address` would stop and offer what comes next,
  go on when the lane names it.
- **A step that names another session** ("review by another", "review with codex", "try by another") is run by a
  reviewer or a tester, which this session opens when the step is due (`reviewer.md`, beside this file, "Opening
  one"). The turn ends there with a plain line and no 👉, and the one line that file gives is sent to
  the planner: the lane goes on when that session reports here. One that could not be opened, or could not
  review or try, is a step that failed. The plain step "review" is this session's own, by `dev-review`. In a lane, the
  reviewer uses the item before it reads the code, and writes what it saw on the issue (`reviewer.md`, "It uses
  the item"). The tester of "try by another" uses it, and does not review. What either could not make work is a
  finding like any other, and the "fix" after it fixes it. A "fix" with nothing to fix is done as it stands.
- **This session does not use the item itself**, in a lane either (`dev-prove`): it runs the checks. The item
  is used only where a step names another session. A lane that stops for the person with the item built
  says in one plain sentence that nobody has used it, where no tester's comment is of its commit. What a
  tester could not make work, and this session cannot fix, stops the lane, like a step that fails: nothing
  lands with a line under "Does not work" that is not answered.
- **A lane that runs beside another one anyway** has a price that the person agreed to: both change the same thing,
  so whichever lands second takes the other's work in. The first message says it, or the planner does once the other
  one has landed. Look when the planner says so, and always before landing:

  ```sh
  python <this folder>/branches.py refs . HEAD..<base> <n>   # <n>: the other item's issue. A line: it has landed, and is not in here yet
  ```

  Nothing there: go on, there is nothing to take in. Otherwise build what you are at to a commit, read what the
  other issue asked for, and `git rebase <base>`: before the review when there was none yet.
  - **A conflict is resolved for what both sides meant**, as `dev-done` says of its rebase. Where it is not plain what
    a side meant, or the two cannot both be had, stop and ask. Where it is plain, and more than one result gives both
    sides what they meant, choose one and count it as decided on the way.
  - **Run the checks again**, all of them. Say so when no check covers the part that both change, and that a
    review or a try from before this has not seen it.
  - **Go on with the steps that are left.** A lane that had stopped for the person stops for them again and does not
    land. Its answer begins with what changed since, so that they try it anew, and its report to the planner says
    `<the other item> taken in` as the last step done, with the counts of the whole lane.
- **Before landing, look for a releaser or another runner at work in this repo**: a terminal whose label
  `dev.run` starts with `<repo>/`, and that holds the repo as `releaser.md`, beside this file, says ("The
  repo while a releaser is there"), or for a cleanup or a setup `runner.md`
  ("The repo while a runner is there"). With one, do not land: end the turn with a line saying so, with no
  👉, and report `<repo> <slug> waits to land: a releaser is at work` (or `a cleanup`, `a setup`). The
  planner's word that nothing holds the repo any more is enough to go on: the person already picked the
  landing.
- **A lane does not end another item's try by itself.** Only one checkout of a project is installed at a
  time. Before anything in a lane installs, its plan is read (`dev-install`, "Another item's try"). It
  shows a worktree of another item installed: do not install, unless the message that gave the step says
  that this item's try ends by it. The person may be in the middle of that try, so stop, and report
  `<repo> <slug> stopped at <the step>: its install would end the try of <the other item's slug>, installed
  since <when>`. The planner tells them, and their word decides.
- **Told by the planner that its item's try ended**, since something else was installed in its place: the
  item is no longer on this machine. Say so wherever the try is spoken of, and offer "try it" anew in the
  place of asking what they saw.
- **A review's findings:** fix the clear ones, as `dev-address` says, and go on. A finding that it would
  ask the person about (it changes how something behaves, or needs a choice) stops the lane once the
  others are fixed: nothing lands with one still open.
- **Stop** there, at a step that fails, at anything else that needs the person, and at the lane's end. Say
  so here under 👉 **Next:**, with what is needed and what to say to go on as its options, and report one
  line to the planner:

  ```sh
  hc send <planner> "<repo> <slug> stopped at <the step>: <what it needs, in a few words>. Done: <steps>. Left: <steps>."
  hc send <planner> "<repo> <slug> lane finished, not landed: <steps done>. Decided on the way: <how many, or nothing>. Review: <how many fixed, how many left alone>. Tried: <how many seen, how many not working, how many not tried>."
  ```

  A stop that asks about a mock ends with `Mock: <url>`, the link this session's answer has (`dev-mock`).

  "Tried:" is from the marker of the tester's newest comment (`dev-prove`, "The comment"), with `, at an
  earlier commit` when the item changed since. "Not working" is its `broken`, and reads `1 not working,
  fixed since` once an answer on the issue marks each such line `fixed`: what a tester could not make
  work is never left out of this line. With no such comment it reads `Tried: by nobody`. A lane
  that stopped says it too, after "Left:", when the item was used.

  A lane that ends with landing reports as "Ending" says, and only that, with the same "Review:" part at
  the end of the line when it had a review, and the "Tried:" part after it. The planner tells the person
  none of it at length, so it is sent only how many. **All of it is on the issue before either report is
  sent**, whether the lane landed or stopped: what was left alone where `dev-address` wrote it, what was
  decided on the way as the comment "Ending" gives, step 1, and what was seen where the tester wrote
  it. A lane that stops for the person says both in this session's answer
  too, under 📣 **News:**, where they can overrule it. Of a lane that landed, the planner says how many
  there are and the issue to read them on.
- **The person's answer sets it going again**, said here or passed on by the planner: run the steps that
  are left, with no second question for the ones they already picked.

A session that was not dispatched can be given a lane too. This part then holds for it, and its planner is
the session in the tab called `planner`. When its item lands, it sends the report in "Ending", step 1, and
then closes as `dev-done` says for any other session.

## A lane of a run

The first message says so: "From the person, who runs the search goal as a swarm and said yes to its whole
plan". Its goal is run by a swarm (`board.md`, beside this file, "A goal that a swarm runs"): the person
decided ahead, in an interview, and is not there while the lane runs. Everything in "A lane" holds. What is
different is who decides.

1. **Read what was decided ahead, before anything is built:** the newest comment headed "Decided ahead" on
   the item's issue, and the section `## Decided ahead` of its goal's issue, which is the item's parent.
   The goal's "done when" and "not included" are read with it, and a comment on the goal headed "How it
   looks", where there is one: what the person picked from a mock. An item with no such comment had nothing
   decided for it alone: the goal's section is then all there is.

   ```sh
   gh issue view <n> --json parent --jq '.parent.url'     # the goal's issue, which may be in another repo. Then: gh issue view <that url> --comments 
   ```

   | A line there says | Then |
   |---|---|
   | which one ("search starts as I type") | do that, and do not ask |
   | "you decide" | decide, and write it on the issue under "Decided on the way" |
   | "ask me" | stop there and ask. The person knows of that stop |
2. **The one test for asking.** The person is asked only when
   - they said "ask me" for it; or
   - the choice is **costly to undo**: data that is changed or deleted, something that is sent or
     published, a format that others read; or
   - they **would notice it** when they use the thing, and nothing settles it: not the goal, not what was
     decided ahead, not the plan, not the issue; or
   - **a step says stop**: a check that fails and cannot be fixed here, a tester's try that shows something
     broken that cannot be fixed here, a conflict where both sides cannot be had, a question of the harness.

   Everything else is decided here, written on the issue under "Decided on the way", and the work goes on.
   In doubt, take the choice that is cheaper to undo, and say that one first in the comment.
3. **A review's finding goes by the same test**, in the place of `dev-address`'s question: one that what was
   decided ahead, the goal or the issue settles is fixed that way. One that is cheap to undo, and that the
   person would not notice, is decided. Any other stops the lane, once the rest is fixed.
4. **Asking is a stop**, as "A lane" has it: the question under 👉 here, with what you would choose first,
   and the one line to the planner. The other lanes go on. The person's answer sets this one going again.

**A lane that ends in "land" lands without the person**, on the branch of its goal and never on `main`: a goal that a
swarm runs has one (`dev-done`, "On the branch of its goal"). That the whole goal goes on `main` is the person's word,
and no lane's. It lands when all of this holds:

1. It is built, and the project's checks pass at the commit that lands.
2. A session that did not write it used it, with the issue alone to go by, and then reviewed it: the step
   "review by another". Each of its findings is answered on the issue, fixed or left alone with the reason.
3. Nothing stands under "Does not work" in the newest tester's comment. Where the first one has a line
   there and this session fixed it, nobody has seen the fix work, and this session does not look itself
   (`dev-prove`): it opens a tester once more, after the fix, with the words "have another session try
   it" (`reviewer.md`, "Opening one"). A second comment with a line there stops the lane.
4. Nothing is open that only the person can answer, by the test above.

**Its goal went on `main` meanwhile**, or its branch was given up: the branch it was built on is gone, `branches.py base` says
`main`, and `branches.py land` refuses it. **It stops for the person**, and never adds `--main` by itself: their word for the
run was for the goal's branch. Under 👉, first "put it on a new branch of the goal"
(`branches.py item <main> <slug> "<goal>"`, then the checks and the landing there), then "land it on `main`". The same holds
where `branches.py where` says `main` for it, since its issue was taken out of the goal.

What nobody could try holds nothing up: it stands under "Not tried" on the issue, and the walkthrough at the
end of the run carries it to the person. A fix of a finding that no try showed lands on the checks, and
the report says `at an earlier commit`. With one of the four missing, the lane stops for them, and says
which.

- **The person's own work wins.** They go on working beside a run, in this repo too. Before landing, take
  in what `main` got meanwhile, as `dev-done` does, by way of the branch of its goal, and in its order (it notes the
  review and the try before the rebase gives the commits new names, so a try of the same work still counts): a
  conflict is resolved for what both sides meant. This
  lane never changes back what the person landed. Where both cannot be had, stop and ask: it is the last
  line of the test. After taking something in, run the checks again.
- **"Decided on the way" is on the issue before the reviewer is opened**, and again, whole, before the
  landing's report, when more was decided since.
- **A bug outside the item is not offered here**: nobody is there to answer. It is a word in the report to
  the planner ("Noticed: ..."), which offers it to the person.
- **When its item has landed, it reports and closes its own tab, without asking**: nobody is there to
  answer the offer ("Ending", step 3). That holds also when it landed on the person's "it is done" at a
  stop: the run goes on without this tab.
- **A lane whose goal's stops are `each item`** ends in "stop for you": it reads what was decided ahead and
  asks by the same test while it builds, and then stops for the person as any lane does.
- **Every item of a run is used by a tester**, whatever its lane's steps are. A lane with no step "review
  by another", as with `each item`, opens a tester after its last step that changes the item, with the
  words "have another session try it", and stops for the person once it has reported: what it saw is the
  first thing said there, with a few words on what a tester is. What it could not make work is fixed
  before that stop, where this session can (`dev-address`), and the stop says that nobody has seen the
  fix work.
- **Told that the goal is manual again**, or "stop for them": stop for the person in the place of landing,
  with the item built, and used and reviewed by another session, as a lane that ends in "stop for you". A landing that is under
  way is finished first.
- **A message from the program that fills the run's places** says that this session stopped without a word:
  go on with the steps that are left. When the session waits for the person, say so again under 👉, with
  the mark that it waits, so that the lane is seen to wait.
- **Told by that program that the item is started over**, since another session goes on with it: this session holds the item
  no more. Change nothing in the worktree from then on, start nothing, land nothing and send the planner nothing: say in one
  line that you stopped. The planner says that the tab can be closed.

## A lane of a night

The first message says so: "who said yes to this item for a night on the fixes goal". The person saw the item on a list
in the evening, and is asleep or away. "A lane" holds, and "A lane of a run" as for a goal whose stops are `each item`, but for this:

- **Nothing was decided ahead.** There was no interview: the issue is all there is to go by, and the one test for asking says when to
  stop for them. What is cheap to undo is decided, and written on the issue under "Decided on the way".
- **A tester uses the item before the stop**, always. What it saw is the first thing said to the person in the morning.
- **It never lands, releases or installs**, and does nothing else that reaches past its worktree, its own tab and its issue.
- **The item turns out not to be light** (the cause is somewhere else, it needs a change in another repo, it grows past what the issue
  asks): do not build it anyway. Write on the issue what was found, and stop, with what you would do as the first option.
- **Stopping costs the night nothing:** the next item starts in its place.
- **After the person's "it is done"** the item lands as any item does, and the session offers to close its tab ("Ending", step 3): they are there now.

## Ending: when its item is landed

After `dev-done` has landed the item, in place of that skill's closing options:

1. **Report one line to the planner:** what landed, and anything filed on the way.

   ```sh
   hc send <planner> "<repo> <slug> landed: <the issues, a few words each>, on main and pushed. Filed on the way: <issues, or nothing>. Decided on the way: <how many, or nothing>."
   ```

   On the branch of its goal, "on goal/search, not on main" stands in the place of "on main and pushed".

   A lane's landing adds the "Review:" and "Tried:" parts at the end, as "A lane" gives them.

   "Decided on the way" is how many choices the session made that the issue did not settle.
   One the person made is not counted. **Write them on the item's issue first**, a few words each, as one comment headed
   "Decided on the way" (`gh issue comment <n>`), when there are any: the planner tells the person only
   how many there are, and that they are there.

   `hc send` refuses a planner that is `blocked`. Do not force it: say that the report was
   not delivered.
2. **Tell the person** it is finished here, and that the next thing is said to the planner. With no
   planner: in a new session, or one in the main checkout.
3. **Offer to close its own tab, and offer nothing else.** Never "work on \<n>", "cut a release" or
   "install" in this session: no 👉 or 💡 options. The offer is a plain line, before 🏷️ **Issues:** when
   the answer has that part. Nothing waits on the answer, so the session is not marked as waiting. On a
   yes, the tab is the one whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`:

   ```sh
   herdr-app do tab.close --id <the tab's id> --confirmed true
   ```

   It ends this session at once, so everything else is said first. Without Herdr, say that the terminal
   can be closed.

   **A lane of a run closes its tab with no offer once its item has landed**, by itself or on the
   person's word, right after the report and
   the line that says it is finished ("A lane of a run").

The other parts of the global rules are kept, in their order.

**The item did not land** (a check failed, the person gave it up, the chain stopped): the session is not
over. Say where it stopped, as `dev-done` does, and report that to the planner in one line.

**On Windows, the worktree's folder outlives the session.** A folder a terminal sits in cannot be
removed, and this session was started in its worktree. `git worktree remove` then says
`failed to delete … Permission denied`: the worktree is gone from `git worktree list`, its files are
gone, and the empty folder is left. Go on with the branch. Name the empty folder in the report to the
planner and to the person: `rmdir <folder>` removes it once this tab is closed.
