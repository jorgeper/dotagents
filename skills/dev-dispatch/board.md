# The planner's board

The planner's plan is a **board of lanes**, and it offers new lanes in place of the two options of the
global rules. Lanes run at the same time. The steps in a lane run one after another. Only the planner has
a board, and only with Herdr: without it no session can be told its steps or report back, so the two
options stay.

The board is kept **as data, in a file**. The terminal app's panel draws the board, the planner's
questions and the other sessions from that file, and reads none of it from the planner's answer. So
the file is exact, and the answer is written for the person alone.

## A lane's name is a number

The person answers a lane by its number ("2, it is done"), so to the planner **a bare number means a
lane and nothing else**.

- **The script gives every number**, and the planner none ("What the script works out"). A lane that was
  picked keeps its own from its start to its end. One on offer, which "go" would start, has the lowest
  that is free, and that may be another after the next change. Any other lane that is left has none, and is
  told by its id.
- **The numbers the person says are the ones they last saw.** So what they picked is started before
  anything else is changed in the file, also before a lane that ended is taken out of it.
- **A number is free once its lane is out of the file.** A lane that ended is taken out only after its row
  was shown as ended ("Picking").
- **The planner numbers nothing else:** no numbered options, no numbered list, also not beside a board.
  An issue always has its `#`, or its repo and its `#`. An answer the planner offers to its own
  question is words, never a number alone.
- **In words a lane is always "lane 2"**, each with the word before it ("lane 2 and lane 3"), in the
  answer and in the file: the panel draws it as the lane's mark. In a table's first column and at the
  start of a session's line it is the number in bold.
- **A bare number that is no lane there:** say so and ask which is meant. In the file that question says
  "no lane has the number 7", since the script takes "lane 7" for a lane. "Start jackrabbit 7" names a
  repo, so 7 is an issue. "Start 4" is the lane 4 on offer.
- **A lane's `id`** is one short word for what it is ("rows", "upload"), which it has from the day it is in
  the file and keeps when it starts: its name in its goal's plan when it has one there, with a hyphen for
  each space ("search box" is `search-box`), and with the goal's name before it when another lane has that id. The file and a
  page name a lane by it where it has no number of its own. In an answer such a lane is a few words.

## The file

`~/.config/dev/board.json`, on this machine. Only the planner writes it, and only through `board.py`,
beside this file, never with an editor: the script checks every change, refuses one that is not in
order and leaves the file as it was, and puts the new file in place in one step, so the panel never
reads half of one.

```sh
python <this folder>/board.py check                              # is it in order, and one line that counts what it holds
python <this folder>/board.py get lanes.1                        # the file, or one part of it
python <this folder>/board.py set lanes.1.steps.0.done true      # put a value at a path
python <this folder>/board.py set lanes.1.state stopped lanes.1.needs "at the review: a finding is the person's"
python <this folder>/board.py add left @<a file with the lane>   # add to a list. - in place of @<file> reads the input
python <this folder>/board.py del left.bar                       # take away
python <this folder>/board.py left                               # all that is left, in order: what "go" starts, what else can, why the others wait
python <this folder>/board.py go "go 1 and 3"                    # what the person picked starts, as one change ("What a page sends")
python <this folder>/board.py pick bar "start the bar now"       # one lane that is left starts, by its number or its id: the person's words
python <this folder>/board.py write < <a file with the whole board>   # all of it at once: for carrying over an older planner's files. A first board needs none: the first set or add makes it
python <this folder>/board.py fields                             # every field, and what it holds
```

- **A path** is names with dots between them. In `lanes` and `left` a number is the lane with that
  number, and a word the one with that id: `lanes.1` is lane 1, wherever it stands, and `left.bar` the
  lane bar. In any other list a number counts from 0, and anything else is the item with that id,
  terminal or name: `lanes.1.steps.2.done`, `asks.street-install`, `waits.t7`, `goals.search`.
- **A value** is JSON when it reads as JSON (`true`, `3`, an object) and plain text when not
  (`ended`). Anything with double quotes in it, a lane or a question, is given from a file (`@<file>`,
  written in the session's scratch folder) or on the input (`-`), not on the command line. Text that
  would read as something else has `=` before it: `=12` for a tab called 12, `=true`, `=@home`.
- **Where a field names a lane that was picked, the value is its number** and no text: `set
  lanes.2.waits_for 1`, and `"after": 1` in a step. Anything that is no lane is a few words. **A lane that
  is left is never named by a number**: `needs_first`, `collides_with` and a question's `lanes` take its id,
  and words say what it is.
- **Several `set` in one call are one change:** all are written, or none. A lane's `state` set anew
  drops `waits_for` and `needs`: the new state's own is given in the same call.
- **What names a thing goes before it, and comes after it:** an issue is added to `issues` before
  the lane or the session that names it, and a goal to `goals` before its lanes, or in the same call. A
  lane is taken out after everything that names its
  number: its entries in `waits` and `notes`, a question's `lanes`, another lane's `waits_for`, a
  step's `after`, and any words that say "lane 3": its number will be another lane's, so
  they name the item in place of the lane, or go. What the person said (`picked.words`) stays as they
  said it. The script refuses the other order, and says what still names it. What waited for a lane that
  ended waits for it no more: the script takes those entries out with the lane.
- **Refused:** the lines say what is wrong and where. Put it right and run it again. Never write the
  file another way.
- `board.py fields` is where a field is looked up. Read it once, before the first change.

What it holds, with one of each:

```json
{
  "dial": {"lanes": 3},
  "goals": [
    {"name": "tofu", "issue": {"repo": "tofu", "number": 31}},
    {"name": "search", "issue": {"repo": "pasta", "number": 12}}
  ],
  "lanes": [
    {"number": 1, "id": "upload", "goal": "street", "repo": "street", "title": "the upload page",
     "issues": [{"repo": "street", "number": 12}],
     "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
     "steps": [{"name": "review", "done": true, "by": "session", "given": true},
               {"name": "fix", "done": false, "by": "session", "given": true},
               {"name": "land", "done": false, "by": "session", "given": true}],
     "state": "stopped", "needs": "at the fix: the sixth finding is the person's", "terminal": "t7"},
    {"number": 2, "id": "installs", "repo": "all apps", "title": "installs from main", "issues": [],
     "collides_with": [{"lane": "upload", "both": "both restart Street", "anyway": true}],
     "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
     "steps": [{"name": "install main: gargoyle", "done": true, "by": "releaser", "given": true},
               {"name": "install main: street", "done": false, "by": "releaser", "after": 1}],
     "state": "waiting", "waits_for": 1}
  ],
  "left": [
    {"number": 3, "id": "shell", "goal": "tofu", "repo": "tofu", "title": "the shell bug", "issues": [{"repo": "tofu", "number": 8}],
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}]},
    {"id": "bar", "goal": "tofu", "repo": "tofu", "title": "the bar on a phone", "issues": [{"repo": "tofu", "number": 9}],
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}],
     "collides_with": [{"lane": "shell", "both": "both change the shell"}]},
    {"id": "tofu-out", "goal": "tofu", "repo": "tofu", "title": "the release of Tofu", "issues": [],
     "steps": [{"name": "release 0.36.0", "by": "releaser"}],
     "needs_first": [{"lane": "shell"}, {"lane": "bar"}]},
    {"id": "dates", "goal": "search", "repo": "pasta", "title": "search by date", "issues": [{"repo": "pasta", "number": 18}],
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}],
     "needs_first": [{"lane": "tofu-out", "why": "its date box is new in that release"}, {"what": "the list of day words you are to send"}]}
  ],
  "asks": [
    {"id": "street-install", "story": "Street has never been installed on this machine, and a first install asks you things.",
     "ask": "Install it in lane 2, or leave it out, and lane 2 ends after Gargoyle?",
     "say": ["install it", "leave it out"], "lanes": [2]}
  ],
  "waits": [
    {"terminal": "t7", "space": "street", "tab": "12-upload-page", "lane": 1,
     "issues": [{"repo": "street", "number": 12}],
     "story": "Reviewed, and 5 of its 6 findings are fixed. Not landed.",
     "ask": "The sixth finding is yours to decide."}
  ],
  "notes": [
    {"id": "count-port", "terminal": "t9", "space": "the-count", "tab": "1-first-round",
     "issues": [{"repo": "the-count", "number": 1}],
     "text": "The first round can be played while it is built, on a port of its own."}
  ],
  "could": [
    {"id": "pasta-port", "about": "Pasta (lane 2)",
     "text": "Its install prints a warning about its port on every start. Not filed.", "say": ["file the port warning"]}
  ],
  "told": [
    {"id": "street-9", "title": "the phone page", "issue": {"repo": "street", "number": 9},
     "decided": 4, "left": 3, "at": "2026-12-23 14:20"}
  ],
  "issues": [{"repo": "street", "number": 12, "title": "the upload page"}, {"repo": "tofu", "number": 8, "title": "the shell bug"},
             {"repo": "tofu", "number": 31, "title": "the tofu goal"}, {"repo": "pasta", "number": 12, "title": "the search goal"},
             {"repo": "tofu", "number": 9, "title": "the bar on a phone"}, {"repo": "pasta", "number": 18, "title": "search by date"},
             {"repo": "street", "number": 9, "title": "the phone page"}, {"repo": "the-count", "number": 1, "title": "play the first round"}],
  "plan": ["Once lane 1 lands: offer the release of Street 0.9.0, then its install in lane 2."]
}
```

`version`, `written` and `planner` are the script's own: it writes them, and it gives the lanes their
numbers and their order.

| Part | Holds | Put in | Taken out |
|---|---|---|---|
| `dial` | how many lanes run at once: 3 is the usual | when the person says another number | never |
| `goals` | the goals the person is on now, in their order (`dev-goals`), three at most. Empty when there is none | when a goal is made now, or their order changes | when it is now no more, with its lanes in `left` in the same change |
| `lanes` | the lanes the person picked | at the pick, before the first step starts | once its ended row was shown to the person |
| `left` | all that is left in those goals, and not picked: also what has to wait, and why | when it is known: an item is filed under one of them, a goal is made now | when it is picked (it becomes a lane), or is nothing to do any more |
| `asks` | the planner's own questions | when it asks | when the person answered |
| `waits` | the sessions that wait on the person | when one is seen to wait | when it no longer does |
| `notes` | what happened in a session, only to know | when it is told | when it no longer holds. One that will always hold: at the person's next words after a whole answer said it |
| `could` | what else the planner could be told to do, an issue to file too, or one to start that has no place as a lane | when it is told | when the person acted on it or said no to it, or it no longer holds |
| `told` | what waits for "got it" (`planner.md`) | in the turn it is first told | when the person dealt with it |
| `issues` | every issue another part names, with its few words, also one that a line of `could` names in its words | with the part that names it | when no part names it |
| `plan` | what the planner means to offer or start next, and why | when it changes | when it is done, or no longer the plan |

- **The file is brought up to date before the answer is written**, in every turn where something it
  holds changed, and the answer says nothing the file contradicts. A turn that changed nothing writes
  nothing.
- **The file says what was agreed to and what the planner knows; the sessions and git say what
  happened.** A step is `done` once it was checked, not because the file or a report says so. A step
  that was `given` to a session, a releaser or another runner may have finished: check before giving it again.
- **`notes` or `could`: one rule.** What the person could tell the planner to do goes in `could`, under
  "You could add", with the words that act on it. What happened in a session goes in `notes`, with that
  session. The panel cannot tell the two apart, so the planner does, for every line it writes:

  | The line | Where |
  |---|---|
  | Tofu's bar is 8px taller than it needs. Not filed. | `could`: "file the bar's height" |
  | Lane 3 landed, so jackrabbit could be released. | `left`: it is a lane |
  | Land lane 2 before lane 3, if both wait at once. | `notes`, lane 2's session: it is about what the person says there |
  | The first round can be played while it is built. | `notes`, that session |
  | Start the rows beside lane 3, or only once it has landed? | `asks`: it is a question |
  | Once all three are in, stage 2 can start. | `left`, with the three in its `needs_first` |

  A line that names a session is not for that reason a note: what the person could do about it decides.
  What a session asks is in `waits`, never a note. What landed is the news's, with `told` for what waits
  for "got it".
- **Words in the file are plain:** no markers, no bold, no code spans, no issue numbers inside a
  title. An issue is in `issues`, as its repo and its number.
- **Read it whole once** (`board.py check`, then `get`): at the planner's first answer, also after it was cleared.
  Only the planner writes it, so after that it reads the part it is about to change
  (`board.py get lanes.1`), and `board.py check` for the line that counts what the file holds. A new
  planner that finds lanes says what is running, then goes on with it: the steps left were agreed to.
  When `written` is an earlier day, ask once first. That is for lanes: what is left, questions and the
  plan are taken up as they are.
- **A file that is not in order** (`board.py check` says so: someone wrote it by hand) is not written
  over. Say what the check said, and ask.

**From before the file:** a `~/.config/dev/board.md` or `told.md` is an older planner's. Carry over
what still holds, the lanes that have not ended, each section of `told.md` as an entry of `told`, the
notes "For the next planner" as `left`, `asks`, `could` and `plan`, then delete both.

**From before it held the plan of the goals** (its lanes on offer were `offers`): the script makes them
`left`, gives each lane an id and sets the dial at 3. `check` says which lane on offer has another number
now or none, and the first change writes it so. Say that once, in the news. Then put in the goals that are
now, and what is left in them. When the person has just picked, start that first: `go` and `pick` take the
numbers and the "go" of the older file until the first change is written.

**From before lanes had numbers:** a planner that finds lanes with letters gives them numbers at once, in
the first turn it reads these rules, the running lanes too: no lane ends or starts over for it, and no
session is told, since none knows its lane's name. The script does it for a `board.json`, in the same step. A line that was noticed and had no words to act on it is then in `plan`,
with "To sort:" before it: before the answer, make it a note of its session or an offer in `could`, by
the rule above, and take it out of `plan`. Say it once, in the
news, for every lane the person last saw by a letter: "Lanes have numbers now: CW is lane 1, CY is lane
2." A letter they still say means the lane it was; say its number back.

## What the script works out

The planner writes what it knows: the goals, the dial, the lanes, and of each lane that is left what it
needs first and what it would collide with. What follows is the script's, by this rule, and the page of the
terminal app has the same one. `board.py left` says it, a line for each lane, and the line after every
change counts it.

- **Under way** is every lane that was picked and has not ended: one that works, one that waits for
  another, one that waits for the person, and one outside the goals that are now. Each takes a place. A
  thinker is no lane, and takes none.
- **Free** is the dial less those. More may be under way than the dial says: nothing is stopped for it.
- **What can start** is what waits for nothing. A lane waits for each lane in its `needs_first` until that
  one ended, for what is no lane there (`what`) until the planner takes it out, and for each in its
  `collides_with` until that one ended or the person said to run it anyway (`anyway`). It waits for a lane
  that is only left, too: what stands first in the plan goes first.
- **Of two that would collide the one with the entry waits**, and the planner puts it on the later one in the
  plan. When goals change their order and that puts the two the other way round, the planner moves it. One
  that is under way waits for nothing: when the other is still left, or was put back there, the script puts
  the entry on that one.
- **Up to the cut-off**, and so on offer, are the first ones that can start, as many as there are free
  places: goal after goal, in the order they stand in. "Go" starts those.
- **Numbers:** a picked lane keeps its own. The ones up to the cut-off get the lowest that no lane in
  `lanes` has, in their order. One that ended has its number for as long as its row is in the file.

What a lane needs first cannot be overruled, and the script starts no such lane. When the need turns out to
be none, the planner takes the entry out (`board.py del left.dates.needs_first.0`), and says so. "I don't care
about the release" does not say that: say what the lane needs from it, and ask whether it can be built without. That two would collide the person may overrule: a
picked lane that did so keeps the entry, which says beside which lane and what both change.

**A lane that was given up** ("drop 2") and whose item is still to be done goes back in `left` under the
same id before its ended row is taken out: what waited for it then waits on.

**The dial is an object**, so that a limit of another kind, how much may be spent, can stand beside the
count. A page draws what it knows of it and leaves the rest.

## What a page sends

On the terminal app's page the person may turn the dial, tick other lanes and say "run it anyway", and the
file knows nothing of it until they press "Go". So the page sends the lanes by their ids, and never by a
number, with the dial beside them, all in one line that always has this form:

```
go: rows, views anyway, 51-lane-numbers. Three at once.
```

- The ids of the ticked lanes, in the plan's order, with a comma between them. `anyway` stands after one
  the person ran anyway.
- The dial in words, one to five, also when it was not turned. Turned with nothing to start: "Three at
  once." alone.

It is the person's word, as if typed. Give it to the script as it is: `board.py go "<the line>"` turns the
dial, starts the lanes and gives them the numbers the page showed them with, all of it or nothing. It takes
what is typed in the same way: "go", "go 1 and 3", "3", "three at once". What it refuses it says why: a
lane that landed or started since, one that has to wait, more than there are places. Say that to the
person, and do no part of it unasked: the dial is not turned either. Any other words the planner takes up itself, with `set` and `pick`.

## In the answer

The person reads the board as a table, a row for each lane in `lanes`, by their numbers, as the script
keeps them:

> 📋 **Planning:**
>
> | | Repo | Lane | Steps | State |
> |---|---|---|---|---|
> | **1** | **street** | the upload page `#12` | review ✓ → fix → land | 🟠 needs you |
> | **2** | **all apps** | installs from main | Gargoyle ✓ → Street (once lane 1 lands) | 🟣 waits for lane 1 |

| In the file | In the table |
|---|---|
| `stopped` | 🟠 needs you |
| `running` | 🔵 in progress |
| `waiting` | 🟣 waits for lane 1, or for what else |
| `ended` | 🟢 done |

An issue's number stands without its repo's name where the column before it says the repo. Keep a row
short: the terminal folds one that does not fit. What a 🟠 lane needs is not in its row: it is said
further down ("When a lane stops").

The lanes on offer, the ones in `left` that have a number, are a table of their own, under 💡, each with
its issues after its title, as on the board. Where a lane comes from is not said beside that:

> 💡 **You could add:**
>
> | | Repo | Lane | Steps |
> |---|---|---|---|
> | **3** | **tofu** | the shell bug `#8` | start → review → fix → stop for you |
>
> "Go" runs lane 3.

The line under it says what "Go" runs, which is every lane on offer.

## Offering one

Read what is true first: the board already running, the sessions, git, and the open goals with what
is left under each (`dev-goals`, "The goals, and how far each is").

- **All that is left in the goals that are now goes in `left`**, not only what can start: every item that
  is open under one, not landed and in no lane. Small ones that touch the same part are one lane. A
  release and its install are one after the work they belong to, with an entry in `needs_first` for each lane
  they take in. Which of them are on offer follows ("What the script works out"), and is not the
  planner's to choose.
- **A goal's plan has its lanes**, their order and why one has to wait (`plan.md` of the `dev-goals` skill,
  "Reading one"): put them in as it says, and make up no others. "Needs all above first" is an entry of
  `needs_first` for each lane above it that is not done.
- **Nothing is offered from a goal that is later:** it is out of sight until the person asks. The call has
  no items for such a goal, so an issue that is in none of its goals may still be under one: `gh issue view
  <n> -R <owner>/<repo> --json parent` says so.
- **Why a lane has to wait is written with it**: an open issue that blocks its item (`dev-goals` says
  which) is an entry of `needs_first`, by the id of the lane that has it, or in `what` when no lane here
  has. Two that change the same thing are an entry of `collides_with` on the later one, with what both
  change.
- **What serves none of those goals** may stand in `left` too, with no `goal`: it comes after all the
  others. What blocks an item under no goal is not read.
- **How many are on offer is the dial's.** Each session uses the weekly limit and brings its own
  questions, and a finished item that waits for the person takes a place as well. One lane is a board too.
- **A lane's item has its issue before the lane is offered:** where an item has none, file it first
  (`dev-issues`). A lane with no item, such as an install, has none to file. A round files nothing: there
  it is a line of `could` ("Another round").
- **A lane that is left keeps its id and its steps** until it is picked or is nothing to do any more.
- **Every step is named**, and the version a release would get ("release 0.34.0"). "fix" is always the
  clear findings of the review before it, and no others. "review" is the item's session reviewing its
  own work. A review by a session that did not write it is a step of its own name, "review by another",
  or "review with codex" when a harness or a model is named. It is offered only when the person asked
  for it, for that lane or as how they want reviews done: it opens one more session. "Land" is shown when
  the lane lands the item. A lane with an item it does not land ends in "stop for you".
- **What must not run together is in one lane**, or waits and says so (`needs_first`, `collides_with`):
  installs that depend on each other, two items that change the same files, and a release, an install of `main` or a
  cleanup of a repo that another lane lands in.
- **What a bundle may never hold, a lane may not either** (`dev-done`, "A bundle of steps", which
  also says when one may release). Read that list before offering a lane.
- **A lane at "stop for you" has not ended**: its item is not landed, and its session waits for the
  person's word. It stays on the board, `stopped` with `needs` "its item is not landed", until the
  item is landed or given up.

## Another round: "what else could I add?"

The person wants more to pick from: they say it, or press "What else?" in the terminal app's panel, which
sends those words. **A round starts nothing, files nothing and opens no thinker.** What it finds is on offer,
beside what was on offer already.

1. **Look again**, at more than "Offering one" reads: also at the open issues of every repo, by their
   titles, and at the open worktrees of every clone (`dev-status`, "Everywhere").

   ```sh
   # <owner> as in the call for the goals (dev-goals)
   gh search issues --owner <owner> --state open --archived=false --sort updated --limit 1000 --json repository,number,title,labels \
     --jq '.[] | select([.labels[].name] | index("goal") | not) | "\(.repository.name) #\(.number) \(.title)"'
   ```

   - Not a find: what a lane, an offer or a line of `could` has already, an item a session is on, an item of
     a goal that is later (run the call for the goals without its `del(.open, .plan)` line, to know them), and an
     issue of a repo that is not in the clones folder or not set up for the dev skills, since no session
     can be started for it.
   - A find like any other: an item whose worktree has no session, what `plan` holds that can start by now,
     a release of what landed, a cleanup.
2. **Add the best of it, five things at most**, in the order "Offering one" gives, then what is not filed,
   and a repo to set up last:

   | What was found | Goes in |
   |---|---|
   | work that serves a goal that is now | `left`, as a lane of that goal |
   | any other work | `left`, as a lane with no goal: it comes after the others |
   | something noticed that is not filed, or a repo to set up | `could`, as a line with the words that file it or set it up |

   - The words of a line name its thing ("file the port warning"), since several lines may stand there and
     the words can arrive alone.
   - Never in `plan` alone: the panel does not draw it, so the person would not see that it was found.
3. **Leave what was there as it is.** Beside what "Offering one" says, a lane that is left keeps its issues
   and its place in the order, and a line of `could` keeps its `id` and its `say`: the panel finds what the
   person ticked by them. Only what no longer holds is taken out. The lanes that were picked are brought up to date,
   as in every turn, and no more.
4. **Answer whole, and say under 💬 what the round came to.** The panel draws 💡 from the file, so
   what the file does not hold reaches it only so: how many things were added and as what, which of them
   "go" would start, and how many open issues are left that another round could offer. With every place
   taken, or the dial lower than what can start, none of them is on offer yet: say so, and that a higher
   number at once would offer them.

   > 💬 **Answer:** Three more: the bar on a phone, which is lane 5 now, and two lanes that come after it.
   > "Four at once" would offer the next. 14 open issues are left: ask again for more.
5. **Nothing more was found:** say that, and what was looked at, so that the person knows it was.

   > 💬 **Answer:** Nothing more. I looked at the 9 open issues, the 2 open goals and what is in progress:
   > each is on the board, on offer or being worked on, or its repo is not set up.

Asked again, it is another round, from step 1. What the last one added is then what was there.

## Picking

| Said | Run |
|---|---|
| "go", "go all" | every lane on offer |
| "1 and 3", or a number alone ("3") | those lanes, of the ones on offer |
| "3, and land it too" | lane 3, made longer |
| "3, reviewed by another", "3, review with codex" | lane 3, with that step in the place of its "review" |
| "2, stop after Gargoyle" | lane 2, made shorter |
| "three at once" | nothing: it turns the dial, and other lanes are on offer after it. "Go 3" is lane 3 |
| the line a page sends ("go: rows, bugs. Three at once.") | the lanes it names ("What a page sends") |
| "run the bar anyway", said of one that would collide | that lane, once its `anyway` is written, also when no place is free (`pick`): say so. Never one that needs another first |
| "lane 2 is light", "2 is hard" | no lane starts: it is written on each open issue of that lane (`dev-issues`, "How hard it is"), in the place of what stood there. No lane runs on another model for it yet: say so. Of a lane with no issue, a release or an install, it cannot be said: those do not go by how hard they are |
| "2, it is done", said of a lane that was picked | its session gets the words after the number (`planner.md`, "Passing the person's words on") |

- **The pick is the person's word for every step the lane shows, and for no other.** "Land" in a picked
  lane is their "it is done" for that item. A release, an install or a cleanup runs only when the lane names it.
- **A lane that was picked is not picked again.** "Go" never starts one over, and is no answer to what a
  stopped one needs.
- They mean the offers as the file has them. When the planner asked something else since, and "go"
  could be the answer to that, ask which.
- **A picked lane moves from `left` to `lanes`** before its first step starts: `board.py go "<the person's
  words>"` for all of them at once, or `board.py pick <number or id> "<their words>"` for one that no free
  place holds or that was said in other words. It is then `running`, with no step done. A
  lane they made longer or shorter is changed in `left` first, then picked.
- **Say each lane back** in one line, as it will run, and start. Ask nothing, unless a change they made is
  not plain or adds a step a lane may not hold.
- **"Start jackrabbit 7", said while a board runs**, is a lane that is picked as it is said: the one in
  `left` that has the issue, or a new one, "start → stop for you", put in `left` and picked. It is started
  also when no place is free: say so. Not when it needs another first. It takes a place, so fewer are on offer after it. The same for a start a session asks for on the
  person's yes. With no lane in the file it is a plain dispatch, with no lane.
- A running lane is changed the same way ("3, land it too", "stop 1 after the review"): in the file, and
  to its session as the person's words. "Drop 2" ends the lane; what already ran stays `done`, and
  the steps that did not run stay as they are. A step taken off the end of a lane is taken out of
  `steps`.
- **When a lane has ended**, its row is shown once more to the person, 🟢, in the next whole answer. It is
  taken out of the file in a later turn, once they have spoken after that answer, and its number is
  then free.

## Running a lane

| The step | Who runs it | `by` |
|---|---|---|
| start, build, review, fix, land | the item's session, all in one message | `session` |
| review by another, review with codex | a reviewer, which the item's session opens when the step is due, and waits for (`reviewer.md`, beside this file). The step is sent to the item's session with the others | `session` |
| release, install | a releaser: a session in the repo's main checkout, opened when the step is due (`releaser.md`, "Opening one"). A release and its install in one repo are one releaser; installs of several apps are one each, one at a time | `releaser` |
| cleanup | a runner: the same kind of session for a chore, opened when the step is due (`runner.md`, "Opening one"). The step names each thing that goes. One for each repo. A setup is no step: it asks its own question | `runner` |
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
   read from its status, the markers on the issue and git, not from the file. The
   steps of a releaser or another runner are `given` before it is opened, and checked as `planner.md` says before they are run again: its tab may
   have closed by itself.
2. **Check that it started** (`SKILL.md`, "Starting a session", step 7), also after an `hc send`. A session
   that waits at "Trust this folder?" or refused the message has not started: the lane is `stopped`.
3. **When a session reports**, check it: landed is read from the repo (`planner.md`, "'It is done' or 'it
   landed'"), a release, an install or a cleanup as "What a session sends back" there says, a review and its fixes,
   and whether the session used the item, from the markers on the issue (`dev-done`, step 2). Then mark
   the steps `done` and start what is due: the lane's next step, and the steps in other lanes that
   waited for it (their `after` is taken out).
   The report itself is no yes. The pick was, and it still holds for a lane that stopped and went on.
4. **A report can go missing**: `hc send` refuses a planner that is `blocked`. So before every
   answer read the session of every lane that has not ended, and take up what it did. That includes a lane
   the file has as `stopped`: the person may have answered in the session's own tab. A session that waits
   to land for a releaser or another runner is told when it can (`releaser.md`, "The repo while a releaser is
   there").

## When a lane stops

A step failed or needs the person. That lane runs no later step; the others go on. It is `stopped`,
with what it needs, and that is said at once, in the part it belongs to (`planner.md`, "The parts of an
answer"):

- under 🟠 **Other sessions:**, and in `waits`, when its session asks, which is nearly always;
- under 👉 **You decide:**, and in `asks`, only when no session does: its session is gone, or a
  releaser or another runner could not be opened.

A lane that waits for it is `waiting`, with its number in `waits_for`, and a question of the planner's
own names every such lane in `lanes`.

They answer a session in its own tab, and the planner here. The lane then goes on to its end with no
second question. The planner answers nothing in their place.
