# The planner's board

The planner ends an answer with a **board of lanes**, in place of the two options of the global rules.
Lanes run at the same time. The steps in a lane run one after another. Only the planner has a board, and
only with Herdr: without it no session can be told its steps or report back, so the two options stay.

> 💡 **You could start:**
> **A. Street** `street #12`, the upload page: review again → fix the clear findings → land
> **B. App installs from main, one at a time:** Gargoyle → Pasta → Street (once A lands)
> **C. Kit** `spacemonkey #31`, the port bug: start → review → fix the clear findings → stop for you
> I recommend A and B: they finish round 1. "Go" runs those two.
>
> ℹ️ **Nothing needed from you.** Nothing is running.

That is a fresh board. Later, with all three picked, the same board is shown as it stands, and
what is offered new comes after it:

> 📋 **Board:**
> **A. Street** `street #12`, the upload page: stopped at the fixes, needs you
> **B. App installs from main:** Gargoyle and Pasta done, Street waits for A
> **C. Kit** `spacemonkey #31`, the port bug: running, at the review
>
> 💡 **You could also start:**
> **D. Tofu** `tofu #8`, the shell bug: start → review → fix the clear findings → stop for you
> I recommend D: nothing else touches Tofu. "Go" runs D only.
>
> 👉 **Needs you:** A is stopped at the fixes, and B waits for it: one finding is yours to decide. Say
> "A, fix it" or "A, leave it".

The last part says whether the person is needed, and the order of the parts is fixed (`planner.md`, "The
parts of an answer"). The lanes that run are a report, under 📋. The lanes under 💡 are an offer: nothing
waits for a pick.

## Offering one

Read what is true first: the board already running (below), the sessions, and git.

- **With a board running, show it first**, under 📋 **Board:** every lane that has not ended, with its
  state: running and the step it is at, waiting for which lane, or stopped and at what, with "needs you"
  when it waits on the person. The lanes offered new come after them,
  under the next letters and under 💡 **You could also start:** (💡 **You could start:** with no board
  running). With nothing new to offer, show the running lanes alone.
- **At most five lanes**, the ones that have not ended included, and about three recommended, with why in a few words.
  Each session uses the weekly limit and brings its own questions. One lane is a board too.
- **Lanes have letters**, so a bare number keeps its meaning. A lane added while others run takes the next
  letter: a letter is not used twice on one board.
- **Every step is named**, with what it acts on, and the version a release would get. "Land" is shown when
  the lane lands the item. A lane with an item it does not land ends in "stop for you".
- **What must not run together is in one lane**, or waits and says so ("once A lands"): installs that
  depend on each other, two items that change the same files, and a release or an install of `main` of a
  repo that another lane lands in.
- **What a bundle may never hold, a lane may not either** (`dev-done`, "A bundle of steps", which
  also says when one may release). Read that list before offering a lane.
- Sessions waiting on the person, and what a stopped lane needs, are said after the board, under 👉, and
  nowhere else.
  A lane that ended in "stop for you" is one of them: its item is not landed, and its session waits for
  the person's word.

## Picking

| Said | Run |
|---|---|
| "go" | the recommended lanes, of the new ones only |
| "go all" | every new lane |
| "A and C" | those lanes |
| "C, and land it too" | C, made longer |
| "B, stop after Gargoyle" | B, made shorter |

- **The pick is the person's word for every step the lane shows, and for no other.** "Land" in a picked
  lane is their "it is done" for that item. A release or an install runs only when the lane names it.
- **A lane that was picked is not picked again.** "Go" never starts one over, and is no answer to what a
  stopped one needs.
- They mean the board last shown. When the planner asked something else since, and "go" could be the
  answer to that, ask which.
- **Say each lane back** in one line, as it will run, and start. Ask nothing, unless a change they made is
  not plain or adds a step a lane may not hold.
- **"Start jackrabbit 7", said while a board runs**, is a new lane under the next letter, picked as it is
  said: "start → stop for you". It is written to the file and counted in the five. It is started also when
  there are five already: say so, and offer nothing new. The same for a start a session asks for on the
  person's yes. With no board running it is a plain dispatch, with no lane and no file.
- A running lane is changed the same way ("C, land it too", "stop A after the review"): in the file, and
  to its session as the person's words. "Drop B" ends the lane; what already ran stays.

## Where it is written down

In `~/.config/dev/board.md`, on this machine. Only the planner writes it. It holds the lanes that were
picked, never the ones only offered, so that a new planner knows what was agreed to and how far it is:

```markdown
# The board
Picked 2026-12-22 21:40: "A and B"

## A. Street: running
- [x] review again: street/12-upload-page
- [ ] fix the clear findings: street/12-upload-page (with its session)
- [ ] land: street/12-upload-page (with its session)

## B. App installs from main: waiting for A
- [x] install main: gargoyle
- [x] install main: pasta
- [ ] install main: street (once A lands)
```

- **Write it before the first step starts**, and again whenever something changes. A step the planner runs
  itself is marked `(running)` before it is begun. The steps a session was given are all marked
  `(with its session)` when they are sent: which of them it is at is read from its status, the markers on
  the issue and git, not from the file. A releaser's steps are marked `(with its releaser)` before it is
  opened, and checked as `planner.md` says before they are run again: its tab may have closed by itself. A lane is `running`, `waiting for <letter>`,
  `stopped: <at what, and what it needs>` or `ended`.
- **The file says what was agreed to; the sessions and git say what happened.** A step is ticked once it
  was checked, not because the file or a report says so. A step marked `(running)` may have finished:
  check before running it again.
- **Read it at the start of every answer.** A new planner that finds one says what is running, then goes
  on with it: the steps left were agreed to. When it was last changed on an earlier day, ask once first.
- **A pick while a board runs** adds its lanes and its words to the file. When every lane has ended, tell
  the person, then delete the file.

## Running a lane

| The step | Who runs it |
|---|---|
| start, build, review, fix, land | the item's session, all in one message |
| release, install | a releaser: a session in the repo's main checkout, opened when the step is due (`releaser.md`, "Opening one"). A release and its install in one repo are one releaser; installs of several apps are one each, one at a time |

1. **Give the item's session all of its steps at once.** No session yet: dispatch it ("Starting a
   session" in `SKILL.md`), with this added to its first message. A session is there: `hc send` it.

   > From the person, who picked this lane: \<review it again, fix the clear findings, land it>, in that
   > order, without stopping in between. Not included: \<a release, an install>. When to stop and what to
   > report is in dispatched.md of the dev-dispatch skill, under "A lane".

   "Not included" names what the person might take for granted: landing too, when the lane does not land.
2. **Check that it started** (`SKILL.md`, "Starting a session", step 7), also after an `hc send`. A session
   that waits at "Trust this folder?" or refused the message has not started: the lane is `stopped`.
3. **When a session reports**, check it: landed is read from the repo (`planner.md`, "'It is done' or 'it
   landed'"), a release or an install as "What a session sends back" there says, a review and its fixes
   from the markers on the issue (`dev-done`, step 2). Then tick the
   steps and start what is due: the lane's next step, and the steps in other lanes that waited for it.
   The report itself is no yes. The pick was, and it still holds for a lane that stopped and went on.
4. **A report can go missing**: `hc send` refuses a planner that is `blocked`. So before every
   answer read the session of every lane that has not ended, and take up what it did. That includes a lane
   the file has as `stopped`: the person may have answered in the session's own tab. A session that waits
   to land for a releaser is told when it can (`releaser.md`, "The repo while a releaser is there").

## When a lane stops

A step failed or needs the person. That lane runs no later step; the others go on. Say at once, under
👉 **Needs you:**

- which lane, at which step, and what it needs, in a few words;
- **every lane that waits for it**: "A is stopped, and B waits for it: one answer frees both";
- what to say to go on.

Their answer goes to the session as their words, or they give it in the session's own tab. The lane then
goes on to its end with no second question. The planner answers nothing in their place.
