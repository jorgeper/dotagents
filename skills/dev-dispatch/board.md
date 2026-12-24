# The planner's board

The planner's answer shows its plan as a **board of lanes**, and offers new lanes in place of the two
options of the global rules. Lanes run at the same time. The steps in a lane run one after another. Only
the planner has a board, and only with Herdr: without it no session can be told its steps or report back,
so the two options stay.

## The table

A row for each lane, always these five columns:

> 📋 **Planning:**
>
> | | Repo | Lane | Steps | State |
> |---|---|---|---|---|
> | **A** | **street** | the upload page `#12` | review ✓ → fix → land | 🟠 needs you |
> | **B** | **all apps** | installs from main | Gargoyle ✓ → Pasta ✓ → Street | 🟣 waits for A |
> | **C** | **spacemonkey** | the port bug `#31` | start ✓ → review → fix → stop for you | 🔵 in progress |

- **The first column** is the lane's letter, in bold. Its heading is empty.
- **Repo:** the repo's name in bold, as its folder is called. "all apps" when the lane is about several apps.
- **Lane:** a few words for the item, then its issue number. The number stands without the repo's name
  (`#12`), because the column before it says the repo. When that column names no single repo, in the
  column "From" of the lanes on offer, and everywhere outside the table, it is `street #12`.
- **Steps:** a word or two each, joined with →, in the order they run. A step that is finished has ✓ after
  it; the first one without ✓ is where the lane is. A later step that waits for another lane says so in
  brackets: "Street (once A lands)". When it is the lane's next step that waits, the State says it, and
  the brackets are left out.
- **State:** a dot and its words, one of these four and no other:

  | State | When | In the file |
  |---|---|---|
  | 🟠 needs you | it goes no further until the person answers, or its steps are done and its item is not landed | `stopped` |
  | 🔵 in progress | a step is running | `running` |
  | 🟣 waits for A | its next step waits for something else: another lane, by its letter, or a release, in a few words | `waiting for` |
  | 🟢 done | it has ended. Its row stays in every answer to a session's message, and in the next answer to the person, which is its last | `ended` |

- **Keep a row short:** a few words for the lane, a word or two for a step. The terminal draws the table
  in boxes as wide as its longest row, and folds a row that does not fit.

What a 🟠 lane needs is not in its row: it is said once, further down the answer ("When a lane stops").

Lanes that are only offered are not on the board. They are a table under 💡, and nothing waits for a
pick. It has no State column, and two of its own, which say where a lane comes from and why it is
offered now. 💡 is the last part of planning, before the other sessions, and what is on offer is counted
in the answer's last line (`planner.md`, "The parts of an answer"):

> 💡 **You could start:**
>
> | | Repo | Lane | Steps | From | Why now |
> |---|---|---|---|---|---|
> | **D** | **tofu** | the shell bug | start → review → fix → stop for you | `tofu #8` | Nothing else touches Tofu. |
> | **E** | **librarian** | the whole screen, to try with your own library | install main | `librarian #7`, on main and not installed here | Lets you try the new layout with your real library. |
>
> I recommend D. "Go" runs D only.

- **Lane** is a few words for the item, with no issue number: "From" has it.
- **From** is the issue by its number alone, with the repo's name in the code span and no title: the 🏷️
  line has the title. A few words may follow it ("on main and not installed here"). Where there is no
  issue, a few words alone ("what is on main since 0.4.0").
- **Why now** is one short sentence for that lane. A lane whose item is under a goal names the goal
  first, by its short name: "Serves the search goal. Nothing else touches Pasta."
- **The line under the table** always has that form: the letters recommended, then what "Go" runs, and
  no reason, since "Why now" has it. With several: `I recommend D and E. "Go" runs D and E only.`

Once a lane is picked, its row on the board is as every row there: the issue's number is back in
"Lane", and "From" and "Why now" are gone.

## Offering one

Read what is true first: the board already running (below), the sessions, git, and the open goals with
what is left under each (`dev-goals`, "The goals, and how far each is").

- **What serves a goal is offered first:** an item that is open, under a goal, with no session, and
  that no open issue blocks (`waits_for` is empty). Then what serves none. An item under a goal that
  an open issue blocks comes after both, and its "Why now" says what it waits for. What blocks an item
  under no goal is not read. This sets the order of what is offered and recommended, and holds nothing
  back: the person may start anything.

- **With a board running, show it**, under 📋 **Planning:**. The lanes offered new take the next letters.
  With no lane to offer, 💡 has no table: it holds the planner's other offers alone, or is left out when
  there are none (`planner.md`, "The parts of an answer").
- **At most five lanes**, the ones that have not ended included, and about three recommended.
  Each session uses the weekly limit and brings its own questions. One lane is a board too.
- **Lanes have letters**, so a bare number keeps its meaning. A lane added while others run takes the next
  letter: a letter is not used twice on one board.
- **A lane's item has its issue before the lane is offered**, so that "From" can name it: where an item
  has none, file it first (`dev-issues`). A lane with no item, such as an install, has none to file.
- **A lane on offer keeps its letter, its words and its steps** from one answer to the next, with where
  it comes from and why now, until it is picked or is no longer on offer. Its letter is then not given to another lane of this board.
- **Every step is named**, and the version a release would get ("release 0.34.0"). "fix" is always the
  clear findings of the review before it, and no others. "review" is the item's session reviewing its
  own work. A review by a session that did not write it is a step of its own name, "review by another",
  or "review with codex" when a harness or a model is named. It is offered only when the person asked
  for it, for that lane or as how they want reviews done: it opens one more session. "Land" is shown when
  the lane lands the item. A lane with an item it does not land ends in "stop for you".
- **What must not run together is in one lane**, or waits and says so ("once A lands"): installs that
  depend on each other, two items that change the same files, and a release or an install of `main` of a
  repo that another lane lands in.
- **What a bundle may never hold, a lane may not either** (`dev-done`, "A bundle of steps", which
  also says when one may release). Read that list before offering a lane.
- **A lane at "stop for you" has not ended**: its item is not landed, and its session waits for the
  person's word. It stays on the board, 🟠, until the item is landed or given up.

## Picking

| Said | Run |
|---|---|
| "go" | the recommended lanes, of the new ones only |
| "go all" | every new lane |
| "A and C" | those lanes |
| "C, and land it too" | C, made longer |
| "C, reviewed by another", "C, review with codex" | C, with that step in the place of its "review" |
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
picked, never the ones only offered, so that a new planner knows what was agreed to and how far it is.
Lanes on offer are in it only in the notes of a planner about to be cleared, the last bullet below:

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

- **Write it before the first step starts**, and again whenever something changes. The steps a session was
  given are all marked `(with its session)` when they are sent: which of them it is at is read from its
  status, the markers on the issue and git, not from the file. A releaser's steps are marked
  `(with its releaser)` before it is opened, and checked as `planner.md` says before they are run again: its
  tab may have closed by itself. A lane is `running`, `waiting for <a lane's letter, or what else>`,
  `stopped: <at what, and what it needs>` or `ended`. At "stop for you" it is `stopped: its item is not
  landed`.
- **The file says what was agreed to; the sessions and git say what happened.** A step is ticked once it
  was checked, not because the file or a report says so. A step given to a session or a releaser
  may have finished: check before giving it again.
- **Read it at the start of every answer.** A new planner that finds one says what is running, then goes
  on with it: the steps left were agreed to. When it was last changed on an earlier day, ask once first.
- **A pick while a board runs** adds its lanes and its words to the file. When every lane has ended, show
  the board once more, with their rows 🟢, tell the person, then delete the file.
- **One section is no lane:** `## For the next planner`, the notes a planner writes before the person
  clears it (`planner.md`, "When its context fills up"). A file that has it is not deleted when every
  lane has ended: the lanes and the line with the pick are taken out. It may be all the file holds, and
  no board is running then: "ask once first" is for lanes, not for notes. What is in the section, and
  who takes it out, is said there.

## Running a lane

| The step | Who runs it |
|---|---|
| start, build, review, fix, land | the item's session, all in one message |
| review by another, review with codex | a reviewer, which the item's session opens when the step is due, and waits for (`reviewer.md`, beside this file). The step is sent to the item's session with the others |
| release, install | a releaser: a session in the repo's main checkout, opened when the step is due (`releaser.md`, "Opening one"). A release and its install in one repo are one releaser; installs of several apps are one each, one at a time |

1. **Give the item's session all of its steps at once.** No session yet: dispatch it ("Starting a
   session" in `SKILL.md`), with this added to its first message. A session is there: `hc send` it.

   > From the person, who picked this lane: \<review it again, fix the clear findings, land it>, in that
   > order, without stopping in between. Not included: \<a release, an install>. When to stop and what to
   > report is in dispatched.md of the dev-dispatch skill, under 'A lane'.

   "Not included" names what the person might take for granted: landing too, when the lane does not land.
   The lane's text holds no double quotes, whichever way it is sent (`SKILL.md`, "Starting a session",
   step 5): what the person added in their own words stands in single ones.
2. **Check that it started** (`SKILL.md`, "Starting a session", step 7), also after an `hc send`. A session
   that waits at "Trust this folder?" or refused the message has not started: the lane is `stopped`.
3. **When a session reports**, check it: landed is read from the repo (`planner.md`, "'It is done' or 'it
   landed'"), a release or an install as "What a session sends back" there says, a review and its fixes,
   and whether the session used the item, from the markers on the issue (`dev-done`, step 2). Then tick the
   steps and start what is due: the lane's next step, and the steps in other lanes that waited for it.
   The report itself is no yes. The pick was, and it still holds for a lane that stopped and went on.
   The answer that follows is written as `planner.md` says ("An answer to a session's message").
4. **A report can go missing**: `hc send` refuses a planner that is `blocked`. So before every
   answer read the session of every lane that has not ended, and take up what it did. That includes a lane
   the file has as `stopped`: the person may have answered in the session's own tab. A session that waits
   to land for a releaser is told when it can (`releaser.md`, "The repo while a releaser is there").

## When a lane stops

A step failed or needs the person. That lane runs no later step; the others go on. Its row is 🟠, and
what it needs is said at once, in the part it belongs to (`planner.md`, "The parts of an answer"):

- under 🟠 **Other sessions:** when its session asks, which is nearly always;
- under 👉 **The planner asks:** only when no session does: its session is gone, or a releaser could not
  be opened.

Either way the line says where the lane's item stands, then `**It asks:**` and what is needed. A lane
that waits for it says so in its own row ("🟣 waits for A"), and a question of the planner's own names
every such lane too.

They answer a session in its own tab, and the planner here. The lane then goes on to its end with no
second question. The planner answers nothing in their place.
