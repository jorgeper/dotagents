# The planner's board

The planner's plan is a **board of lanes**, and it offers new lanes in place of the two options of the
global rules. Lanes run at the same time. The steps in a lane run one after another. Only the planner has
a board, and only with Herdr: without it no session can be told its steps or report back, so the two
options stay.

The board is kept **as data, in a file**. The terminal app's panel draws the board, the planner's
questions and the sessions that wait from that file, and reads none of it from the planner's answer. So
the file is exact, and the answer is written for the person alone.

## The file

`~/.config/dev/board.json`, on this machine. Only the planner writes it, and only through `board.py`,
beside this file, never with an editor: the script checks every change, refuses one that is not in
order and leaves the file as it was, and puts the new file in place in one step, so the panel never
reads half of one.

```sh
python <this folder>/board.py check                              # is it in order, and one line that counts what it holds
python <this folder>/board.py get lanes.A                        # the file, or one part of it
python <this folder>/board.py set lanes.A.steps.0.done true      # put a value at a path
python <this folder>/board.py set lanes.A.state stopped lanes.A.needs "at the review: a finding is the person's"
python <this folder>/board.py add lanes @<a file with the lane>  # add to a list. - in place of @<file> reads the input
python <this folder>/board.py del offers.C                       # take away
python <this folder>/board.py pick C "A and C"                   # the lane C on offer becomes a picked one: the person's words
python <this folder>/board.py write < <a file with the whole board>   # all of it at once: for carrying over an older planner's files
python <this folder>/board.py fields                             # every field, and what it holds
```

- **A path** is names with dots between them. In a list, a number counts from 0, and anything else is
  the item with that letter, id, terminal or name: `lanes.A.steps.2.done`, `asks.street-install`,
  `waits.t7`.
- **A value** is JSON when it reads as JSON (`true`, `3`, an object) and plain text when not
  (`ended`). Anything with double quotes in it, a lane or a question, is given from a file (`@<file>`,
  written in the session's scratch folder) or on the input (`-`), not on the command line. Text that
  would read as something else has `=` before it: `=12` for a tab called 12, `=true`, `=@home`.
- **Several `set` in one call are one change:** all are written, or none. A lane's `state` set anew
  drops `waits_for` and `needs`: the new state's own is given in the same call.
- **What names a thing goes before it, and comes after it:** an issue is added to `issues` before
  the lane, the session or the goal that names it. A lane is taken out after everything that names
  its letter: its entry in `waits`, a question's `lanes`, another lane's `waits_for`, a step's
  `after`. The script refuses the other order, and says what still names it.
- **Refused:** the lines say what is wrong and where. Put it right and run it again. Never write the
  file another way.
- `board.py fields` is where a field is looked up. Read it once, before the first change.

What it holds, with one of each:

```json
{
  "lanes": [
    {"letter": "A", "repo": "street", "title": "the upload page",
     "issues": [{"repo": "street", "number": 12}],
     "picked": {"at": "2026-12-22 21:40", "words": "A and B"},
     "steps": [{"name": "review", "done": true, "by": "session", "given": true},
               {"name": "fix", "done": false, "by": "session", "given": true},
               {"name": "land", "done": false, "by": "session", "given": true}],
     "state": "stopped", "needs": "at the fix: the sixth finding is the person's", "terminal": "t7"},
    {"letter": "B", "repo": "all apps", "title": "installs from main", "issues": [],
     "picked": {"at": "2026-12-22 21:40", "words": "A and B"},
     "steps": [{"name": "install main: gargoyle", "done": true, "by": "releaser", "given": true},
               {"name": "install main: street", "done": false, "by": "releaser", "after": "A"}],
     "state": "waiting", "waits_for": "A"}
  ],
  "offers": [
    {"letter": "C", "repo": "tofu", "title": "the shell bug", "issues": [{"repo": "tofu", "number": 8}],
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}],
     "why": "Nothing else touches Tofu.", "recommended": true}
  ],
  "asks": [
    {"id": "street-install", "story": "Street has never been installed on this machine, and a first install asks you things.",
     "ask": "Install it in lane B, or leave it out, and lane B ends after Gargoyle?",
     "say": ["install it", "leave it out"], "lanes": ["B"]}
  ],
  "waits": [
    {"terminal": "t7", "space": "street", "tab": "12-upload-page", "lane": "A",
     "issues": [{"repo": "street", "number": 12}],
     "story": "Reviewed, and 5 of its 6 findings are fixed. Not landed.",
     "ask": "The sixth finding is yours to decide."}
  ],
  "could": [
    {"id": "pasta-port", "about": "Pasta (lane B)",
     "text": "Its install prints a warning about its port on every start. Not filed.", "say": ["file it"]}
  ],
  "told": [
    {"id": "street-9", "title": "the phone page", "issue": {"repo": "street", "number": 9}, "lane": "Z",
     "decided": 4, "left": 3, "at": "2026-12-23 14:20"}
  ],
  "goals": [{"name": "search", "issue": {"repo": "pasta", "number": 12}, "done": 2, "total": 5, "note": "Lane C serves it."}],
  "issues": [{"repo": "street", "number": 12, "title": "the upload page"}, {"repo": "tofu", "number": 8, "title": "the shell bug"},
             {"repo": "street", "number": 9, "title": "the phone page"}, {"repo": "pasta", "number": 12, "title": "the search goal"}],
  "plan": ["Once A lands: offer the release of Street 0.9.0, then its install in lane B."]
}
```

`version`, `written`, `planner` and `last_letter` are the script's own: it writes them.

| Part | Holds | Put in | Taken out |
|---|---|---|---|
| `lanes` | the lanes the person picked | at the pick, before the first step starts | once its ended row was shown to the person |
| `offers` | the lanes on offer | when one is offered | when it is picked (it becomes a lane) or no longer on offer |
| `asks` | the planner's own questions | when it asks | when the person answered |
| `waits` | the sessions that wait on the person | when one is seen to wait | when it no longer does |
| `could` | the planner's other offers, and what was noticed and not filed | when it is told | when the person acted on it or said no to it, or it no longer holds |
| `told` | what waits for "got it" (`planner.md`) | in the turn it is first told | when the person dealt with it |
| `goals` | the open goals, as read for the answer | when a figure or a note changed | when the goal is closed |
| `issues` | every issue another part names, with its few words | with the part that names it | when no part names it |
| `plan` | what the planner means to offer or start next, and why | when it changes | when it is done, or no longer the plan |

- **The file is brought up to date before the answer is written**, in every turn where something it
  holds changed, and the answer says nothing the file contradicts. A turn that changed nothing writes
  nothing.
- **The file says what was agreed to and what the planner knows; the sessions and git say what
  happened.** A step is `done` once it was checked, not because the file or a report says so. A step
  that was `given` to a session or a releaser may have finished: check before giving it again.
- **Words in the file are plain:** no markers, no bold, no code spans, no issue numbers inside a
  title. An issue is in `issues`, as its repo and its number.
- **Read it whole once** (`board.py get`): at the planner's first answer, also after it was cleared.
  Only the planner writes it, so after that it reads the part it is about to change
  (`board.py get lanes.A`), and `board.py check` for the line that counts what the file holds. A new
  planner that finds lanes says what is running, then goes on with it: the steps left were agreed to.
  When `written` is an earlier day, ask once first. That is for lanes: offers, questions and the plan
  are taken up as they are.
- **A file that is not in order** (`board.py check` says so: someone wrote it by hand) is not written
  over. Say what the check said, and ask.

**From before the file:** a `~/.config/dev/board.md` or `told.md` is an older planner's. Carry over
what still holds, the lanes that have not ended, each section of `told.md` as an entry of `told`, the
notes "For the next planner" as `offers`, `asks`, `could` and `plan`, then delete both.

## In the answer

The person reads the board as a table, a row for each lane in `lanes`:

> 📋 **Planning:**
>
> | | Repo | Lane | Steps | State |
> |---|---|---|---|---|
> | **A** | **street** | the upload page `#12` | review ✓ → fix → land | 🟠 needs you |
> | **B** | **all apps** | installs from main | Gargoyle ✓ → Street (once A lands) | 🟣 waits for A |

| In the file | In the table |
|---|---|
| `stopped` | 🟠 needs you |
| `running` | 🔵 in progress |
| `waiting` | 🟣 waits for A, or for what else |
| `ended` | 🟢 done |

An issue's number stands without its repo's name where the column before it says the repo. Keep a row
short: the terminal folds one that does not fit. What a 🟠 lane needs is not in its row: it is said
further down ("When a lane stops").

The lanes in `offers` are a table of their own, under 💡, with where each comes from and why now:

> 💡 **You could start:**
>
> | | Repo | Lane | Steps | From | Why now |
> |---|---|---|---|---|---|
> | **C** | **tofu** | the shell bug | start → review → fix → stop for you | `tofu #8` | Nothing else touches Tofu. |
>
> I recommend C. "Go" runs C only.

The line under it names the lanes recommended and what "Go" runs.

## Offering one

Read what is true first: the board already running, the sessions, git, and the open goals with what
is left under each (`dev-goals`, "The goals, and how far each is").

- **What serves a goal is offered first:** an item that is open, under a goal, with no session, and
  that no open issue blocks (`dev-goals` says which). Then what serves none. An item under a goal that
  an open issue blocks comes after both, and its `why` says what it waits for. What blocks an item
  under no goal is not read. This sets the order of what is offered and recommended, and holds nothing
  back: the person may start anything.
- **Why now** is one short sentence. A lane whose item is under a goal names the goal first, by its
  short name: "Serves the search goal. Nothing else touches Pasta."
- **At most five lanes**, the ones that have not ended included, and about three recommended.
  Each session uses the weekly limit and brings its own questions. One lane is a board too.
- **Lanes have letters**, so a bare number keeps its meaning. A lane added while others run takes the
  next letter: a letter is not used twice, also not one of a lane that has ended or was on offer and
  is not any more. The file remembers the last one given, and the line the script prints after every
  change, and for `check`, says which is next ("the next lane is C").
- **A lane's item has its issue before the lane is offered:** where an item has none, file it first
  (`dev-issues`). A lane with no item, such as an install, has none to file.
- **A lane on offer keeps its letter and its steps** until it is picked or is no longer on offer.
- **Every step is named**, and the version a release would get ("release 0.34.0"). "fix" is always the
  clear findings of the review before it, and no others. "review" is the item's session reviewing its
  own work. A review by a session that did not write it is a step of its own name, "review by another",
  or "review with codex" when a harness or a model is named. It is offered only when the person asked
  for it, for that lane or as how they want reviews done: it opens one more session. "Land" is shown when
  the lane lands the item. A lane with an item it does not land ends in "stop for you".
- **What must not run together is in one lane**, or waits and says so (`after`): installs that
  depend on each other, two items that change the same files, and a release or an install of `main` of a
  repo that another lane lands in.
- **What a bundle may never hold, a lane may not either** (`dev-done`, "A bundle of steps", which
  also says when one may release). Read that list before offering a lane.
- **A lane at "stop for you" has not ended**: its item is not landed, and its session waits for the
  person's word. It stays on the board, `stopped` with `needs` "its item is not landed", until the
  item is landed or given up.

## Picking

| Said | Run |
|---|---|
| "go" | the recommended lanes, of the ones on offer only |
| "go all" | every lane on offer |
| "A and C" | those lanes |
| "C, and land it too" | C, made longer |
| "C, reviewed by another", "C, review with codex" | C, with that step in the place of its "review" |
| "B, stop after Gargoyle" | B, made shorter |

- **The pick is the person's word for every step the lane shows, and for no other.** "Land" in a picked
  lane is their "it is done" for that item. A release or an install runs only when the lane names it.
- **A lane that was picked is not picked again.** "Go" never starts one over, and is no answer to what a
  stopped one needs.
- They mean the offers as the file has them. When the planner asked something else since, and "go"
  could be the answer to that, ask which.
- **A picked lane moves from `offers` to `lanes`** before its first step starts: `board.py pick
  <letter> "<the person's words>"`, one call for each lane. It is then `running`, with no step done. A
  lane they made longer or shorter is changed on offer first, then picked.
- **Say each lane back** in one line, as it will run, and start. Ask nothing, unless a change they made is
  not plain or adds a step a lane may not hold.
- **"Start jackrabbit 7", said while a board runs**, is a new lane under the next letter, picked as it is
  said: "start → stop for you". It is written to the file and counted in the five. It is started also when
  there are five already: say so, and offer nothing new. The same for a start a session asks for on the
  person's yes. With no lane in the file it is a plain dispatch, with no lane.
- A running lane is changed the same way ("C, land it too", "stop A after the review"): in the file, and
  to its session as the person's words. "Drop B" ends the lane; what already ran stays `done`, and
  the steps that did not run stay as they are. A step taken off the end of a lane is taken out of
  `steps`.
- **When a lane has ended**, its row is shown once more to the person, 🟢, and it is then taken out of
  the file.

## Running a lane

| The step | Who runs it | `by` |
|---|---|---|
| start, build, review, fix, land | the item's session, all in one message | `session` |
| review by another, review with codex | a reviewer, which the item's session opens when the step is due, and waits for (`reviewer.md`, beside this file). The step is sent to the item's session with the others | `session` |
| release, install | a releaser: a session in the repo's main checkout, opened when the step is due (`releaser.md`, "Opening one"). A release and its install in one repo are one releaser; installs of several apps are one each, one at a time | `releaser` |
| filing an issue, or anything else the planner does itself | the planner | `planner` |

1. **Give the item's session all of its steps at once.** No session yet: dispatch it ("Starting a
   session" in `SKILL.md`), with this added to its first message. A session is there: `hc send` it.

   > From the person, who picked this lane: \<review it again, fix the clear findings, land it>, in that
   > order, without stopping in between. Not included: \<a release, an install>. When to stop and what to
   > report is in dispatched.md of the dev-dispatch skill, under 'A lane'.

   "Not included" names what the person might take for granted: landing too, when the lane does not land.
   The lane's text holds no double quotes, whichever way it is sent (`SKILL.md`, "Starting a session",
   step 5): what the person added in their own words stands in single ones.

   Its steps are then all `given`, and the lane has its `terminal`. "start" is `done` once the
   session was seen to work (step 2), and "stop for you" never is: the lane ends when its item is
   landed or given up. Which step the session is at is
   read from its status, the markers on the issue and git, not from the file. A releaser's steps are
   `given` before it is opened, and checked as `planner.md` says before they are run again: its tab may
   have closed by itself.
2. **Check that it started** (`SKILL.md`, "Starting a session", step 7), also after an `hc send`. A session
   that waits at "Trust this folder?" or refused the message has not started: the lane is `stopped`.
3. **When a session reports**, check it: landed is read from the repo (`planner.md`, "'It is done' or 'it
   landed'"), a release or an install as "What a session sends back" there says, a review and its fixes,
   and whether the session used the item, from the markers on the issue (`dev-done`, step 2). Then mark
   the steps `done` and start what is due: the lane's next step, and the steps in other lanes that
   waited for it (their `after` is taken out).
   The report itself is no yes. The pick was, and it still holds for a lane that stopped and went on.
4. **A report can go missing**: `hc send` refuses a planner that is `blocked`. So before every
   answer read the session of every lane that has not ended, and take up what it did. That includes a lane
   the file has as `stopped`: the person may have answered in the session's own tab. A session that waits
   to land for a releaser is told when it can (`releaser.md`, "The repo while a releaser is there").

## When a lane stops

A step failed or needs the person. That lane runs no later step; the others go on. It is `stopped`,
with what it needs, and that is said at once, in the part it belongs to (`planner.md`, "The parts of an
answer"):

- under 🟠 **Other sessions:**, and in `waits`, when its session asks, which is nearly always;
- under 👉 **The planner asks:**, and in `asks`, only when no session does: its session is gone, or a
  releaser could not be opened.

A lane that waits for it is `waiting`, with its letter in `waits_for`, and a question of the planner's
own names every such lane in `lanes`.

They answer a session in its own tab, and the planner here. The lane then goes on to its end with no
second question. The planner answers nothing in their place.
