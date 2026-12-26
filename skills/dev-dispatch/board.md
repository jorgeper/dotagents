# The planner's board

The planner's plan is a **board of lanes**: all that is left in the goals the person is on now, what of it
runs, and what "go" would start. It stands in the place of the two options of the global rules. Lanes run at
the same time. The steps in a lane run one after another. Only the planner has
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
  anything else is changed in the file, also before a lane that ended is taken out of it. Only what a lane is to
  run on is changed before that, when they said it with the pick: it moves no number.
- **A number is free once its lane is out of the file.** A lane that ended is taken out only after its row
  was shown as ended ("Picking").
- **The planner numbers nothing else:** no numbered options, no numbered list, also not beside a board.
  An issue always has its `#`, or its repo and its `#`. An answer the planner offers to its own
  question is words, never a number alone.
- **In words a lane is always "lane 2"**, each with the word before it ("lane 2 and lane 3"), in the
  answer and in the file: the panel draws it as the lane's mark. In a table's first column and at the
  start of a session's line it is the number in bold.
- **A bare number that is no lane there:** say so under 💬, once, with the words for each thing they may have
  meant: how many run at once ("five at once"), or an item, by its repo and number ("start kite 47"), named only
  when an answer still in sight had it as that lane. It is no question about the plan, so it goes in no part of the file, and nothing is said of it again.
  "Start jackrabbit 7" names a repo, so 7 is an issue. "Start 4" is the lane 4 on offer.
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
python <this folder>/board.py set lanes.1.on_hold true           # lane 1 is put on hold ("On hold"). del lanes.1.on_hold takes it up again
python <this folder>/board.py add left @<a file with the lane>   # add to a list. - in place of @<file> reads the input
python <this folder>/board.py del left.bar                       # take away
python <this folder>/board.py left                               # all that is left, in order: what "go" starts, what else can, why the others wait
python <this folder>/board.py go "go 1 and 3"                    # what the person picked starts, as one change ("What a page sends")
python <this folder>/board.py pick bar "start the bar now"       # one lane that is left starts, by its number or its id: the person's words
python <this folder>/board.py runs 2 "on Fable at high"          # what one lane runs on, in the person's words ("What a lane runs on")
python <this folder>/board.py runs                               # what every lane that is left runs on, put in line with the settings
python <this folder>/board.py argv 2                             # what Claude Code is started with for a lane's session
python <this folder>/board.py write < <a file with the whole board>   # all of it at once: for carrying over an older planner's files. A first board needs none: the first set or add makes it
python <this folder>/board.py run "search" "the end"             # a swarm runs a goal from now on, and the other commands for one ("A goal that a swarm runs")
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
  is left is never named by a number**: a question's `lanes` take its id, and words say what it is.
  `needs_first` and `collides_with` always take an id, of a picked lane too.
- **Several `set` in one call are one change:** all are written, or none. A lane's `state` set anew
  drops `waits_for` and `needs`: the new state's own is given in the same call. Any state but `stopped`
  drops `on_hold` too.
- **A `set` can depend on what was seen.** Before its paths it takes `--if <path>=<value>`: the change is
  made only when that value is at the path now (`<path>=` when nothing is to be there). When it is not,
  nothing is written, the script says `Not changed, and the file is as it was:` and ends with status 3,
  which is no refusal. `--del <path>` takes away what is at a path, in the same change.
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
  "dial": {"lanes": 3, "swarm": 2, "week": 70},
  "goals": [
    {"name": "tofu", "issue": {"repo": "tofu", "number": 31}},
    {"name": "search", "issue": {"repo": "pasta", "number": 12},
     "ready": [{"line": "after", "holds": true, "says": "it says what you are after"},
               {"line": "done-when", "holds": true, "says": "4 lines, 3 an agent can check, 1 for your eyes"},
               {"line": "not-included", "holds": true, "says": "2 lines"},
               {"line": "decided", "holds": true, "says": "3 decided, 1 left to the agents, 1 kept for you"},
               {"line": "plan", "holds": true, "says": "1 lane left"},
               {"line": "proven", "holds": true, "says": "pasta says how a change is proven, tried on 2026-12-20"},
               {"line": "how", "holds": true, "says": "only the end, landing only"}],
     "run": "swarm", "stops": "the end", "included": "landing only", "since": "2026-12-22 21:35"},
    {"name": "fixes", "issue": {"repo": "pasta", "number": 31},
     "night": {"lanes": ["typo"], "until": "2026-12-23 07:00", "since": "2026-12-22 21:50"}}
  ],
  "lanes": [
    {"number": 1, "id": "upload", "goal": "street", "repo": "street", "title": "the upload page",
     "issues": [{"repo": "street", "number": 12}], "how_hard": {"how": "light", "why": "a wording fix"},
     "runs": {"model": "sonnet", "effort": "high", "by": "cranked"},
     "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
     "steps": [{"name": "review", "done": true, "by": "session", "given": true},
               {"name": "fix", "done": false, "by": "session", "given": true},
               {"name": "land", "done": false, "by": "session", "given": true}],
     "state": "stopped", "needs": "at the fix: the sixth finding is the person's", "terminal": "t7"},
    {"number": 2, "id": "installs", "repo": "all apps", "title": "installs from main", "issues": [],
     "runs": {"model": "sonnet", "effort": "high", "by": "always"},
     "collides_with": [{"lane": "upload", "both": "both restart Street", "anyway": true}],
     "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
     "steps": [{"name": "install main: gargoyle", "done": true, "by": "releaser", "given": true},
               {"name": "install main: street", "done": false, "by": "releaser", "after": 1}],
     "state": "waiting", "waits_for": 1},
    {"number": 4, "id": "covers", "repo": "lagos", "title": "covers in the list", "issues": [{"repo": "lagos", "number": 6}],
     "runs": {"model": "opus", "effort": "medium", "by": "picked"},
     "picked": {"at": "2026-12-22 18:05", "words": "start lagos 6"},
     "steps": [{"name": "start", "done": true, "by": "session", "given": true},
               {"name": "stop for you", "done": false, "by": "session", "given": true}],
     "state": "stopped", "needs": "its item is not landed", "on_hold": true, "terminal": "t5"}
  ],
  "left": [
    {"number": 3, "id": "shell", "goal": "tofu", "repo": "tofu", "title": "the shell bug", "issues": [{"repo": "tofu", "number": 8}],
     "how_hard": {"how": "hard", "why": "nobody knows the cause yet"}, "runs": {"model": "opus", "effort": "high", "by": "picked"},
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}]},
    {"id": "bar", "goal": "tofu", "repo": "tofu", "title": "the bar on a phone", "issues": [{"repo": "tofu", "number": 9}], "how_hard": {"how": "usual"},
     "runs": {"model": "opus", "effort": "medium", "by": "picked"},
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}],
     "collides_with": [{"lane": "shell", "both": "both change the shell"}]},
    {"id": "tofu-out", "goal": "tofu", "repo": "tofu", "title": "the release of Tofu", "issues": [],
     "runs": {"model": "sonnet", "effort": "high", "by": "always"}, "steps": [{"name": "release 0.36.0", "by": "releaser"}],
     "needs_first": [{"lane": "shell"}, {"lane": "bar"}]},
    {"id": "dates", "goal": "search", "repo": "pasta", "title": "search by date", "issues": [{"repo": "pasta", "number": 18}],
     "how_hard": {"how": "usual", "why": "a new box and its list"}, "runs": {"model": "fable", "effort": "medium", "by": "named"},
     "steps": [{"name": "start"}, {"name": "review by another"}, {"name": "fix"}, {"name": "land"}],
     "needs_first": [{"lane": "tofu-out", "why": "its date box is new in that release"}, {"what": "the list of day words you are to send"}]},
    {"id": "typo", "goal": "fixes", "repo": "pasta", "title": "a typo in the footer", "issues": [{"repo": "pasta", "number": 32}],
     "how_hard": {"how": "light"}, "runs": {"model": "sonnet", "effort": "medium", "by": "picked"},
     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}]}
  ],
  "asks": [
    {"id": "street-install", "story": "Street has never been installed on this machine, and a first install asks you things.",
     "ask": "Install it in lane 2, or leave it out, and lane 2 ends after Gargoyle?",
     "say": ["install it", "leave it out"], "lanes": [2]}
  ],
  "waits": [
    {"terminal": "t7", "space": "street", "tab": "Build “the upload page”, street #12", "lane": 1,
     "issues": [{"repo": "street", "number": 12}],
     "story": "Reviewed, and 5 of its 6 findings are fixed. Not landed.",
     "ask": "The sixth finding is yours to decide."},
    {"terminal": "t5", "space": "lagos", "tab": "Build “the covers”, lagos #6", "lane": 4, "issues": [{"repo": "lagos", "number": 6}],
     "story": "Built, and used by nobody yet. Not landed.", "ask": "Try it, or say it is done."}
  ],
  "notes": [
    {"id": "count-port", "terminal": "t9", "space": "the-count", "tab": "Build “the first round”, the-count #1",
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
  "issues": [{"repo": "pasta", "number": 31, "title": "the pasta fixes"}, {"repo": "pasta", "number": 32, "title": "a typo in the footer"},
             {"repo": "street", "number": 12, "title": "the upload page"}, {"repo": "tofu", "number": 8, "title": "the shell bug"},
             {"repo": "tofu", "number": 31, "title": "the tofu goal"}, {"repo": "pasta", "number": 12, "title": "the search goal"},
             {"repo": "tofu", "number": 9, "title": "the bar on a phone"}, {"repo": "pasta", "number": 18, "title": "search by date"},
             {"repo": "street", "number": 9, "title": "the phone page"}, {"repo": "the-count", "number": 1, "title": "play the first round"},
             {"repo": "lagos", "number": 6, "title": "covers in the list"}],
  "plan": ["Once lane 1 lands: offer the release of Street 0.9.0, then its install in lane 2."]
}
```

`version`, `written` and `planner` are the script's own: it writes them, and it gives the lanes their
numbers, their order and what they run on (`runs`).

| Part | Holds | Put in | Taken out |
|---|---|---|---|
| `dial` | how many lanes run at once: 3 is the usual. And what the swarms may take: how many lanes of their own, and the line on the week ("A goal that a swarm runs") | when the person says another number | never |
| `goals` | the goals the person is on now, in their order (`dev-goals`), as many as there are. Empty when there is none. One that a swarm runs says so here, with its checklist | when a goal is made now, or their order changes | when it is now no more, with its lanes in `left` in the same change |
| `lanes` | the lanes the person picked | at the pick, before the first step starts | once its ended row was shown to the person |
| `left` | all that is left in those goals, and not picked: also what has to wait, and why | when it is known: an item is filed under one of them, a goal is made now | when it is picked (it becomes a lane), or is nothing to do any more |
| `asks` | the planner's own questions, each with one to three answers | when it asks | when the person answered |
| `waits` | the sessions that wait on the person, and those of the lanes on hold, which the script does not count | when one is seen to wait | when it no longer does. Never because its lane was put on hold |
| `notes` | what happened in a session, only to know | when it is told | when it no longer holds. One that will always hold: at the person's next words after a whole answer said it |
| `could` | what else the planner could be told to do: an issue to file, a goal to make now, a thinker, a cleanup | when it is told | when the person acted on it or said no to it, or it no longer holds |
| `told` | what waits for "got it" (`planner.md`) | in the turn it is first told | when the person dealt with it |
| `issues` | every issue another part names, with its few words, also one that a line of `could` names in its words | with the part that names it | when no part names it |
| `plan` | what the planner means to do next that no other part says, and what the person said about it ("no goal today") | when it changes | when it is done, or no longer the plan |

- **The file is brought up to date before the answer is written**, in every turn where something it
  holds changed, and the answer says nothing the file contradicts. A turn that changed nothing writes
  nothing.
- **The file says what was agreed to and what the planner knows; the sessions and git say what
  happened.** A step is `done` once it was checked, not because the file or a report says so. A step
  that was `given` to a session, a releaser or another runner may have finished: check before giving it again.
- **`notes` or `could`: one rule.** What the person could tell the planner to do goes in `could`, under
  "You could", with the words that act on it. What happened in a session goes in `notes`, with that
  session. The panel cannot tell the two apart, so the planner does, for every line it writes:

  | The line | Where |
  |---|---|
  | Tofu's bar is 8px taller than it needs. Not filed. | `could`: "file the bar's height" |
  | The kit's release, which the icon goal's plan has. | `left`: it is a lane of a goal that is now |
  | Lane 3 landed, outside the goals that are now, and Street could be released. | `could`: "release street 0.9.0" |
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
now, and what is left in them, and take out of `left` what serves none of them ("Steering by the goals"):
name those lanes once, in the news. When the person has just picked, start that first: `go` and `pick` take the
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

- **The goals that are now are the only ones here**, and the first is filled before the second. A lane with no
  goal is in `left` only while it is picked, and stands after all the others.
- **Under way** is every lane that was picked and has not ended: one that works, one that waits for
  another, one that waits for the person, and one outside the goals that are now. Each takes a place, but
  for one that is on hold ("On hold") and one that a night started and that waits for the person ("A night on a fixes goal"). A thinker is no lane, and takes none.
- **Free** is the dial less those, the lanes that a run started not counted: they take the swarm's places
  ("A goal that a swarm runs"). More may be under way than the dial says: nothing is stopped for it.
- **What can start** is what waits for nothing. A lane waits for each lane in its `needs_first` until that
  one ended, for what is no lane there (`what`) until the planner takes it out, and for each in its
  `collides_with` until that one ended or the person said to run it anyway (`anyway`). It waits for a lane
  that is only left, too: what stands first in the plan goes first.
- **Of two that would collide the one with the entry waits**, and the planner puts it on the later one in the
  plan. When goals change their order and that puts the two the other way round, the planner moves it. One
  that is under way waits for nothing. When it was run anyway before the other had started, the script puts the
  entry on that other one, with the person's word (`anyway`) on it: that word was for the two of them, so that one
  can still start. One that was given up and put back waits.
- **Up to the cut-off**, and so on offer, are the first ones that can start, as many as there are free
  places: goal after goal, in the order they stand in. "Go" starts those. A lane that a run starts by itself
  is none of them: it has no number until it starts, and its line says "starts by itself".
- **Numbers:** a picked lane keeps its own. The ones up to the cut-off get the lowest that no lane in
  `lanes` has, in their order. One that ended has its number for as long as its row is in the file.

**An issue stands in one lane**, of those that have not ended, and so does a session: the script refuses a second one, since
two sessions would then work in one worktree. Two parts of one issue are two issues, or one lane. Only the walkthrough's lane has
the goal's own issue beside another.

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
- The dial in words, one to eight, also when it was not turned. Turned with nothing to start: "Three at
  once." alone.

It is the person's word, as if typed. Give it to the script as it is: `board.py go "<the line>"` turns the
dial, starts the lanes and gives them the numbers the page showed them with, all of it or nothing. It takes
what is typed in the same way: "go", "go 1 and 3", "3", "three at once". What it refuses it says why: a
lane that landed or started since, one that has to wait, more than there are places. Say that to the
person, and do no part of it unasked: the dial is not turned either. Any other words the planner takes up itself, with `set` and `pick`.

For a goal's run the page has buttons that send plain words, the same the person types, with the goal's
short name in them. They are the person's word, and are taken up as `planner.md` says ("A goal that a swarm
runs"):

| The page sends | From |
|---|---|
| `run the search goal` | "Run it as a swarm" on a goal whose checklist holds, and "Ready for a swarm?" on one with no checklist yet. It starts nothing: it is the first word of "Run the search goal" |
| `interview me on the search goal` | "Interview me", under a checklist with its "done when" or "decided ahead" line open |
| `hold search`, `go on with search`, `take search back` | "Hold", "Go on" and "Take it back" on a goal that runs |
| `take search on a phone in` | "Take it in" on a lane that came later, by its title |

The page starts no run by itself: what the person sees of it ("each item", "the end") is asked by the
planner and answered in words.

## In the answer

The goals that are now and the dial are one line, and under it is one table: a row for each lane in `lanes` that
is not on hold, by their numbers, then one for each lane that "go" would start.

> 📋 **Planning:** tofu 6 of 9, then search 2 of 5. Four at once.
>
> | | Repo | Lane | Steps | State |
> |---|---|---|---|---|
> | **1** | **street** | the upload page `#12`, outside your goals | review ✓ → fix → land | 🟠 needs you |
> | **2** | **all apps** | installs from main, outside your goals | Gargoyle ✓ → Street (once lane 1 lands) | 🟣 waits for lane 1 |
> | **3** | **tofu** | the shell bug `#8` | start → review → fix → stop for you | 💡 "go" starts it on Opus high, hard |
>
> 3 have to wait: "show me the whole plan".
>
> On hold: lane 4, covers in the list `lagos #6`. Say "take lane 4 up again".
>
> One place stays free. Only lane 3 can start: the bar would collide with the shell bug, and the other two need both first.

- **The first line** has the goals in their order, each with how far it is (`done` of `of`, in the call of
  `dev-goals`; for one with a branch of its own `done` and `built` together, and what is on `main`: "search 3 of 5 built, none on main"), and then the dial in words. A vague one is "away, not worked out yet". With none: "No goal is now."
- **The rows:**

  | In the file | In the table |
  |---|---|
  | `stopped` | 🟠 needs you |
  | `running` | 🔵 in progress |
  | `waiting` | 🟣 waits for lane 1, or for what else |
  | `ended` | 🟢 done |
  | in `left`, with a number | 💡 "go" starts it on Opus high, hard |

  What it starts on, and why, are the script's words: `board.py check` and `left` have them for each lane
  ("What a lane runs on"). A lane that was picked says nothing of it: the terminal app's list does.

  An issue's number stands without its repo's name where the column before it says the repo. Keep a row
  short: the terminal folds one that does not fit. What a 🟠 lane needs is not in its row: it is said further
  down ("When a lane stops"). A lane whose goal is not now, or that has none, says ", outside your goals" after
  its issues, once at least one goal is now. The lane with the entry in
  `collides_with` says "beside lane 1" there too, for as long as that one is under way; the other one does not. The row of one that landed ends in "landed ✓" in the place of "stop for you".
- **One line counts the rest**, by what `board.py check` says: "2 more can start and 9 have to wait: "show me
  the whole plan"." With no place free it is "2 more can start once a place is free". A half with nothing to count is
  left out, and so is the line when nothing is left.
- **What is on hold has one line**, after the one that counts, in every whole answer, and no row. In the whole
  plan it stands after the lists.
- **One sentence says why no more is on offer** whenever "go" would start nothing, or fewer than there are free
  places, also when nothing is left ("When there is little to offer"). With no goal now there is no such sentence,
  and none while a swarm runs a goal and the free place is the person's (`planner.md`, "While a goal runs").

**"Show me the whole plan"** gives all of it, once: in the place of the line that counts there are two lists,
from `board.py left`. The plan is the answer, so there is no 💬. A lane there has no number. It is told by a few
words with its issues, after its goal in bold and its repo when that is another than its goal's. Lanes that wait for the very same thing are one line. An
item that its goal's plan does not have says so when that plan has a release: "not in the plan, so not in its
release". Each that can start too has the words that start it, since "go" does not. On another day, with every place
taken:

> Can start too, once a place is free. "Four at once" would offer the first of them, and its own words run one beside
> the others now:
> - **search**: a box above the list `pasta #18`, on Opus medium, usual. "Start pasta 18"
>
> Has to wait:
> - **tofu**: the bar on a phone `tofu #9` would collide with lane 3: both change the shell. Say "run the bar
>   anyway" to run it all the same.
> - **tofu**: the release of Tofu needs the shell bug and the bar first.
> - **search**: search by date `pasta #19` and by app `pasta #21` each need the release of Tofu first. Then they
>   can go side by side.

"What else could I add?", which the button of an older page sends, asks for the same and is answered with it.

## Steering by the goals

Work is offered from the goals that are now, and from nothing else. Read what is true first: the board already
running, the sessions, git, and the goals with what is left under each (`dev-goals`, "The goals, and how far
each is"). Any session may have changed a goal's place or filed an issue since, so the file follows that call in
every turn.

### What goes in the file

- **All that is left in the goals that are now goes in `left`**, not only what can start: every item that
  is open under one, not landed and in no lane. Small ones that touch the same part are one lane. A
  release and its install are one after the work they belong to, with an entry in `needs_first` for each lane
  they take in.
- **An item that a session is on already, in no lane, is not put there:** the person started it themselves, and "go"
  would start nothing for it. The sessions' labels say so, or the folder a session is in. It takes no place on the dial. A lane that waits for it, or would collide with
  it, has it as a `what` in `needs_first`. The answer has it as a 👀 line (`notes`), also in the whole plan, so that
  what is left adds up. One that has a branch and no session is an item to go back to, and is put there.
- **A goal's plan has its lanes**, their order and why one has to wait (`plan.md` of the `dev-goals` skill,
  "Reading one"): put them in as it says, and make up no others. "Needs all above first" is an entry of
  `needs_first` for each lane above it that is not done.
- **Why a lane has to wait is written with it**: an open issue that blocks its item (`dev-goals` says
  which) is an entry of `needs_first`, by the id of the lane that has it, or in `what` when no lane here
  has. Two that change the same thing are an entry of `collides_with` on the later one, with what both
  change.
- **How hard an item is goes with it**, as `how_hard`: the call has it for each item, in the form the file
  takes. Null, the issue does not say: leave the field out. Of a lane of several issues it is the hardest, where
  one that does not say counts as usual, with that one's reason. It is left out when none of them says. An issue
  whose line changed since has it changed here.
- **What serves no goal that is now is not put there**, and an issue of it is not offered. The call has no items
  for a goal that is later, so an issue that is in none of its goals may still be under one: `gh issue view
  <n> -R <owner>/<repo> --json parent` says so. Two things that serve none are said, as a line of `could`: a
  release of what landed outside, and a cleanup that names each thing that goes. No lane stands in `left`
  without a `goal`, but for the moment in which one that they asked for is picked.
- **A lane's item has its issue before the lane is offered:** where an item has none, file it first
  (`dev-issues`). A lane with no item, such as an install, has none to file.
- **A lane that is left keeps its id and its steps** until it is picked or is nothing to do any more. `add` puts
  one after the others of its goal. For one that belongs further up, set all of `left` anew.
- **The usual lane of an item is "start → review → fix → stop for you".** "start" opens its session, which builds it before anything else. One that was
  asked for as "start street 7" and was not in `left` is "start → stop for you": no more was asked.
- **Every step is named**, and the version a release would get ("release 0.34.0"), as far as it can be told: look
  again when it is on offer. "fix" is always the
  clear findings of the review or the try before it, and no others. "review" is the item's session reviewing its
  own work. A review by a session that did not write it is a step of its own name, "review by another",
  or "review with codex" when a harness or a model is named. "Try by another" is a tester: a session that
  did not build the item uses it, and does not review it. No lane has the item's own session use it. Either
  step is offered only when the person asked
  for it, for that lane or as how they want reviews or tries done: it opens one more session. "Land" is shown when
  the lane lands the item. A lane with an item it does not land ends in "stop for you".
- **What must not run together is in one lane**, or waits and says so (`needs_first`, `collides_with`):
  installs that depend on each other, two items that change the same files, and a release, an install of `main` or a
  cleanup of a repo that another lane lands in. A release that a goal's plan has waits for what the plan says and no
  more: a lane that lands there meanwhile waits for the releaser (`releaser.md`, "The repo while a releaser is there").
- **What a bundle may never hold, a lane may not either** (`dev-done`, "A bundle of steps", which
  also says when one may release). Read that list before offering a lane.

### How a place is filled

**One rule, whoever says "go":** the lanes up to the cut-off start, as many as there are free places ("What the
script works out"). The planner chooses none and holds none back. One line on the goal's issue says who fills a
place (`dev-goals`, "How a goal is run"):

> `Run: manual`: a free place waits for the person's "go". A goal that says `by hand` is manual.
>
> `Run: swarm`: the goal is meant for a swarm. That line starts nothing. Once the person started a run
> (the file's `run` on the goal), its lanes start by themselves, in places of the swarm's own ("A goal that
> a swarm runs").

- **The dial is the person's**, and is said in words: "three at once". Three is the usual one. When more run than
  it says, they go on, and nothing is offered until fewer do.
- **What waits for the person keeps its place.** A lane at "stop for you" has not ended: its item is not
  landed. It is `stopped`, with `needs` "its item is not landed", until the item is landed or given up. So
  finished work does not pile up. Only the person frees such a place before that, by putting the lane on hold ("On hold").
  A lane of a night is the exception: its list says how much may pile up.
- **When a lane lands, what could take its place is offered** in that same answer, and is never started by the
  planner itself. When nothing is, that answer says why, also when it is only that the places are still taken: "No
  place is free yet: three run, and the dial is at three."

### When there is little to offer

Each is one sentence, under the table or in the part the last column names. Look for them in this order, in every
turn. The first stands alone: with no goal now, none of the others is said. Of the rest more than one may hold.

| What is true | What is said | In the file |
|---|---|---|
| no goal is now | "You are on no goal. What are you after?", under 👉, with up to three suggestions: the goals that are next, then the later ones, older ones first, or in their own words | `asks`, id `goal-now`: "count now", "search now". With no goal at all: "make a goal", "no goal today" |
| every place is taken, and only by lanes that wait for the person | under the table: "Nothing new is offered until one of the three that wait has landed: go to the tab of lane 1, lane 2 or lane 4, or put one on hold." 🟠 has what each asks | |
| every place is taken, and some of those lanes work | under the table: "No place is free: two work and one waits for you." With more under way than the dial says: "Four run, one of them beside lane 1 on your word, and the dial is at three." | |
| places are free, and fewer can start than there are | under the table: how many can, and what the others wait for: "Nothing more can start now: the bar would collide with lane 3, and the release needs both first." What can be run anyway is named first, with "run the bar anyway". With nothing left at all: "Nothing is left to start in your goals." | |
| a place is free and no lane that is left can start, so "go" would start nothing; or a goal was just reached. This holds however many goals are now | under 💡: the first goal that is next, and how many of its lanes can start, those under way not counted, or that it is not worked out yet | `could`, id `next-goal`: "count now" |
| everything under a goal that is now is built, and it is on a branch of its own (`dev-goals` says when that is) | under 💡: "Everything under the search goal is built, 5 of 5, and none of it is on main." | `could`, id `land-search`: "land the search goal" |
| everything under a goal that is now is done (`dev-goals` says when that is), a fixes goal too | under 💡: "Everything under the search goal is done, 5 of 5." | `could`, id `reached-search`: "the search goal is reached" |
| a goal that is now is vague: no items and no plan | under 💡: "Away has nothing to start: it is not worked out yet." | `could`, id `plan-away`: "plan the away goal" |

- **That a goal is reached is the person's word** (`dev-goals`, "Reached"). The planner says what is done and
  no more.
- **"Plan the away goal" opens the goal's guide** (`guide.md`, beside this file). It is a talk, and takes no place on
  the dial. While it is there (a terminal with the label `dev.think` whose `dev.goal` names the goal: `dev.goal` alone is any agent that works for it), the line under 💡 is out, and the first line of the plan
  says "away, being worked out". What it filed is in the plan at the next answer.
- **When no goal is next**, say so in the place of offering one, with "show me the later ones". A goal that is
  later is offered only where no goal is now.
- **Told that they want no goal** ("no goal today"), the goals that are now become next (`dev-goals`, "Now, next and
  later"). Take the question out, write that in `plan`, and do not ask again until they name a goal or a new day
  begins.

## What a lane runs on

**Each lane says what its session will run on, and why, before "go"**: "Opus high, hard". The script works it
out and writes it as `runs`: an item's session from how hard its issue says the work is, and a release, an install
or a cleanup from the setting of a releaser (`models.md`, beside this file, has the settings). "Go" opens each
session on what its lane said.

| Its row says | Why |
|---|---|
| Sonnet medium, light | picked, from how hard its issue says the work is |
| Opus medium, usual: its issue does not say | picked. One that does not say counts as usual |
| Opus high, always | that kind of agent is fixed on it: the releasers, and the workers once the person fixed them |
| Fable medium, you said so | the person named it for this lane |
| Sonnet high, cranked up by you | they said "crank it up" |

**The person changes it for one lane in words**, and starts nothing by it. Only that lane changes, and the next one
is picked as before:

| Said | Run |
|---|---|
| "crank lane 2 up" | `board.py runs 2 up`: the same model, one step more effort. It stops at extra high, and does nothing on Fable. Max has to be named |
| "lane 2 at extra high", "2 at max" | `board.py runs 2 "at extra high"` |
| "lane 2 on Fable", "lane 2 on Fable at high" | `board.py runs 2 "on Fable"`. A model named alone brings its own effort (`models.md`): Fable is at medium, unless light, usual or hard work has it lower |
| "lane 2 is light", "2 is hard" | the issue first: it is written on each open issue of that lane (`dev-issues`, "How hard it is"), in the place of what stood there. Then `board.py runs 2 light`: the lane is picked by it, also when a model was named for it before. Of a lane with no item, a release or an install, it cannot be said |
| "lane 2 as the rule says" | `board.py runs 2 rule`: what they said for it is taken back |
| "crank the bar up", of a lane with no number | the same, with its id: `board.py runs bar up` |

- **Say back what the script answers**, in a line under 💬: "The shell bug `tofu #8` runs on Opus extra high now, cranked
  up by you. Only that one." Where it did nothing, it says why: say that.
- **No lane named** ("crank it up"): the only one on offer, or the one just spoken of. Else ask which.
- **With a pick in the same sentence** ("go, and lane 2 on Fable", "start 2 on Fable") it is changed first, then started: a
  session has its model from the moment it opens.
- **A session that is open is not changed**, and the script refuses it: say so. How hard its item is may still be said,
  and is written on the issue.
- **It holds for the lane's own session**: the item's, or in a lane with no item each releaser and runner. A
  reviewer or a tester, and the releaser of a lane that also has an item, go by their own settings.
- **A row says the same until the lanes are put in line with the settings**, which `board.py runs` does and no other
  change: a model or an effort that the person said for one lane stays then too. How hard they said it is does not hold
  a lane against a setting: with the workers fixed, it runs as they all do. Run it after a change of the settings ("workers are always
  Opus"), and when the line after a command says that lanes are behind them: a page may have changed the settings. When
  that changes what "go" starts something on, the answer says it, under 📋.
- **When they picked, start that before the lanes are put in line.** A lane that then starts on what its row said, with other settings by
  now, is said in the news.
- **When `go` or `pick` says that nobody has read how hard an issue is**, from a file of before this, read it before the
  session is opened, and do what the line says.
- **Fable is never suggested here.** Its week has a limit of its own, which the planner cannot see: the terminal app's
  page suggests it. Nor is a lighter model when little of the week is left. Fewer lanes are the answer to that, and the
  page suggests those too, at its dial.
- **It is Claude Code's only.** A lane that opens in another harness ("2, with codex"), or whose steps go to a session
  that is open already, runs on what that has: take the field out once it is picked (`board.py del lanes.2.runs`), and
  say nothing of a model.

## Picking

| Said | Run |
|---|---|
| "go", "go all" | every lane on offer |
| "1 and 3", or a number alone ("3") | those lanes, of the ones on offer |
| "3, and land it too", "go, and land them too" | lane 3, or every lane on offer, made longer: "land" in the place of "stop for you" |
| "3, reviewed by another", "3, review with codex" | lane 3, with that step in the place of its "review" |
| "3, tried by another", "3, and have a session try it" | lane 3, with "try by another" before its "fix", or before its last step when it has none |
| "2, stop after Gargoyle" | lane 2, made shorter |
| "three at once" | nothing: it turns the dial, and other lanes are on offer after it. "Go 3" is lane 3 |
| the line a page sends ("go: rows, bugs. Three at once.") | the lanes it names ("What a page sends") |
| "run the bar anyway", said of one that would collide | that lane, once its `anyway` is written, also when no place is free (`pick`): say so. "Run it anyway", below. Never one that needs another first, whatever is said |
| "start street 7", which serves no goal that is now | that lane, and "it is outside your goals for now", once |
| "start street 7", which needs another first | nothing: "What they asked for and has to wait", below |
| "show me the whole plan" | nothing: "In the answer" |
| "crank lane 2 up", "2 on Fable", "lane 2 is light" | no lane starts: "What a lane runs on", above |
| "put lane 4 on hold", "take lane 4 up again" | no lane starts: "On hold", below |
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
- **Two things in one sentence** ("three at once, and show me the whole plan") are given to the script one at a time.
  A number they said is the lane they last read there: with "run the bar anyway, and 3", lane 3 is picked first, since
  writing `anyway` gives new numbers to what is on offer.
- **Say each lane back** in one line under 💬, as it will run, on what, and with its tab, and start. Ask nothing, unless a change they made is
  not plain or adds a step a lane may not hold.
- **"Start jackrabbit 7", said while a board runs**, is a lane that is picked as it is said: the one in
  `left` that has the issue, or a new one, "start → stop for you", put in `left` and picked. It is started
  also when no place is free: say so. Not when it needs another first. It takes a place, so fewer are on offer after it. The same for a start a session asks for on the
  person's yes. With no lane in the file it is a plain dispatch, with no lane.
- A running lane is changed the same way ("3, land it too", "stop 1 after the review"): in the file, and
  to its session as the person's words. "Drop 2" ends the lane; what already ran stays `done`, and
  the steps that did not run stay as they are. A step taken off the end of a lane is taken out of
  `steps`.
- **What was asked for outside the goals that are now** is done with no argument. It takes a place as any lane
  does, and says that it is outside in a few words, in its row and where it is said back. `left` takes no goal
  that is not now, so its goal is written after the pick (`set lanes.2.goal quiz`): once that goal is now, the
  lane is no longer outside.
- **What they asked for and has to wait** is not started. Say what it needs first, that this cannot be overruled,
  and the words that start what it needs ("start tofu 8"). That they asked for it is a line of `plan`, with what it
  waits for. It goes in `left` only when it serves a goal that is now, so that a plain "go" never starts work
  outside those. Once it can start, it is a line of `could`: "The upload page, which you asked for, can start now",
  with "start street 7". It is not started for them: that may be days later. When they send its goal away after
  that ("icon later"), what they asked for goes with it, out of `plan` and `could`, and say so.
- **When a lane has ended**, its row is shown once more to the person, 🟢, in the next whole answer. It is
  taken out of the file in a later turn, once they have spoken after that answer, and its number is
  then free.

## Running a lane

| The step | Who runs it | `by` |
|---|---|---|
| start, build, review, fix, land | the item's session, all in one message | `session` |
| review by another, review with codex, try by another | a reviewer or a tester, which the item's session opens when the step is due, and waits for (`reviewer.md`, beside this file). The step is sent to the item's session with the others | `session` |
| release, install | a releaser: a session in the repo's main checkout, opened when the step is due (`releaser.md`, "Opening one"). A release and its install in one repo are one releaser; installs of several apps are one each, one at a time | `releaser` |
| cleanup | a runner: the same kind of session for a chore, opened when the step is due (`runner.md`, "Opening one"). The step names each thing that goes. One for each repo. A setup is no step: it asks its own question | `runner` |
| filing an issue, or anything else the planner does itself | the planner | `planner` |
| walk through | the walkthrough at the end of a run: a session in the main checkout of the goal's repo, on what a reviewer runs on (`walkthrough.md`, beside this file). Its lane is made by the script | `walker` |

1. **Give the item's session all of its steps at once.** No session yet: dispatch it ("Starting a
   session" in `SKILL.md`), on what its lane said (`board.py argv <its number>` prints the `argv`), with this added
   to its first message. A session is there: `hc send` it.

   > From the person, who picked this lane: \<review it again, fix the clear findings, land it>, in that
   > order, without stopping in between. Not included: \<a release, an install>. When to stop and what to
   > report is in dispatched.md of the dev-dispatch skill, under 'A lane'.

   A lane that begins with "start" says "build it" first, and one with "stop for you" ends with "and then stop for
   them": "build it, review it, fix the clear findings, and then stop for them". "Review by another" is "have another
   session use it and review it", and "try by another" is "have another session try it". A lane of several issues names them
   all ("Work on issues #18, #21 and #22"), in one worktree.

   A lane whose row says "cranked up by you" or "you said so" has the sentence for that at the very end
   (`SKILL.md`, "Starting a session", step 5).

   "Not included" names what the person might take for granted: landing too, when the lane does not land.
   The lane's text holds no double quotes, whichever way it is sent (`SKILL.md`, "Starting a session",
   step 5): what the person added in their own words stands in single ones.

   Its steps are then all `given`, and the lane has its `terminal`: written as soon as the session is opened, since
   until then what the lane runs on can still be changed. "start" is `done` once the
   session was seen to work (step 2), and "stop for you" never is: the lane ends when its item is
   landed or given up. Which step the session is at is
   read from its status, the markers on the issue and git, not from the file. The
   steps of a releaser or another runner are `given` before it is opened, and checked as `planner.md` says before they are run again: its tab may
   have closed by itself.
2. **Check that it started** (`SKILL.md`, "Starting a session", step 7), also after an `hc send`. A session
   that waits at "Trust this folder?" or refused the message has not started: the lane is `stopped`.
3. **When a session reports**, check it: landed is read from the repo (`planner.md`, "'It is done' or 'it
   landed'"), a release, an install or a cleanup as "What a session sends back" there says, a review and its fixes,
   and whether a tester used the item, from the markers on the issue (`dev-done`, step 2). Then mark
   the steps `done` and start what is due: the lane's next step, and the steps in other lanes that
   waited for it (their `after` is taken out).
   The report itself is no yes. The pick was, and it still holds for a lane that stopped and went on.
4. **A report can go missing**: `hc send` refuses a planner that is `blocked`. So before every
   answer read the session of every lane that has not ended, and take up what it did. That includes a lane
   the file has as `stopped`: the person may have answered in the session's own tab. A session that waits
   to land for a releaser or another runner is told when it can (`releaser.md`, "The repo while a releaser is
   there").

## Run it anyway

Two lanes that change the same thing run side by side, on the person's word. That has a price, which is said when
the lane is said back: "Both change the shell: whichever lands second takes the other's work in, and you try that
one again."

The other one may not have started yet. Then say the price for when it does: "The shell bug can still start beside
it. Whichever ..." It keeps its place among what can start, and "go" starts it.

1. **The lane that starts while the other one is under way is told**, in its first message, after its steps: "It
   runs beside \<repo> \<slug>, on the person's word: both \<change the shell>. Whichever lands second takes the
   other's work in first, as dispatched.md of the dev-dispatch skill says, under 'A lane'." The other one is not
   told yet: it may be the first to land.
2. **When one of the two has landed, the other gets a step more**, "take in \<the shell bug>" by `session`: right
   after "start" when it is still being built, so that its review sees both, and otherwise before its "land" or its
   "stop for you", also when it had stopped there already. Write its `steps` whole
   (`board.py set lanes.2.steps @<file>`), and its `state` as `running`. Then tell its session, whichever of the
   two it is:

   ```sh
   hc send <t> "From the person, who ran this beside <repo> <slug>: that one has landed, and both <change the shell>. Take it in as dispatched.md of the dev-dispatch skill says, under 'A lane', once what you are at is built, then go on with your steps."
   ```

   Its landing, or its question to the person, comes after that. Refused because it is `blocked`: say so, and
   send it once it is not.
3. **It is said in the news**: "The shell bug landed first, so lane 2 takes it in, and you try it after that."

When one of the two is given up, the other takes nothing in.

A lane on hold gets that step too, and stays on hold: its state is left as it is, and the step is not `given`. Its name says all that
the message needs, since the other lane may be out of the file by then: "take in the upload page (street 12-upload-page): both change the
list". Its session is told once the lane is taken up again ("On hold"), and the news says so.

## A goal that a swarm runs

The same board, the same lanes and the same rule. What changes is who says "go": the person said yes once,
for the whole plan of a goal, after an interview settled ahead what a run would otherwise ask them. That a
goal's issue says `Run: swarm` means only that it is meant for one (`dev-goals`, "How a goal is run"): what
runs is what this file says. What the planner says and asks around a run is in
`planner.md`, "A goal that a swarm runs". Here is what the file holds and who does what.

```sh
python <this folder>/swarm.py ready "search"                     # the checklist: worked out, written in the file, and said line by line
python <this folder>/board.py would "search" "the end"           # what a run would be. It changes nothing
python <this folder>/board.py run "search" "the end, and at match marks"   # the run begins, in the person's words. Refused while a line of the checklist is open
python <this folder>/swarm.py start                              # the program that fills its places, in a tab of its own
python <this folder>/swarm.py tick                               # one round of it, done by the planner while the program does not run
python <this folder>/board.py fill --week 41                     # what a round starts, as picked lanes. A round does it: the planner never needs to
python <this folder>/board.py hold "search"                      # nothing new starts for it
python <this folder>/board.py on "search"                        # it is filled again
python <this folder>/board.py back "search"                      # the goal is manual again
python <this folder>/board.py hold "match day"                   # a goal's name stands in quotes, always: it may have two words
python <this folder>/board.py in phone                           # a lane that came later is in the run from now on
python <this folder>/board.py over 2                             # a lane of a run whose session is gone or stuck gets a new one, at the next round
python <this folder>/board.py go "two for the swarm"             # how many lanes the swarms run at once
python <this folder>/board.py go "stop at 80%"                   # the line on the week
```

A goal that runs says so in the file: `run`, `stops`, `included`, `since`. The script writes them (`run`,
`back`), and they are never `set`. Its issue then has `Stops:` and `Included:` too, which the planner
writes. **Whether a goal runs is read here and nowhere else**: the issue's `Run: swarm` may be there long
before a run, and after one was taken back the planner writes `Run: manual`.

### The swarm's places

The swarms have a count of their own, `dial.swarm`, beside the person's (`dial.lanes`): "three for me, two
for the swarm". Two is the usual one, and eight the most, as for the person's.

- **A lane that a run started takes one of the swarm's places**, and none of the person's: its `picked.by` is
  `run`. A lane the person picked takes one of theirs, also a lane of a swarm goal that they started by name.
- **Neither count waits for the other.** A lane that is on offer for "go" holds none of the swarm's places,
  and a run takes none of the person's.
- **A lane of a run that the person put on hold takes none** ("On hold"): the run fills its place, as it
  fills any that is free. Taken up again it runs all the same, as one more than the swarm's count says.
- **With more than one goal that runs** the swarm's places are filled goal after goal, in the order of the
  goals that are now.
- **What would collide holds across both counts**: it is the plan's entry, whoever started the other lane. A
  run never starts a lane beside one it would collide with. "Run it anyway" stays the person's word.

### What a run starts by itself

The first lanes of the goals that run which can start, as many as the swarm has free places.
`board.py left` says "starts by itself" for each, and the line after every change says what `fill` would start.
Not started by a run, whatever is free:

- **a lane that came later** (`later`): an issue filed under the goal after the run began. `add left` marks
  it, and says so. It stands at the end, outside the plan the person said yes to, and is offered as a line
  of `could`, with "take it in" (`board.py in <its id>`). It is never added to a lane of the run;
- **a release or an install that the goal does not include**, and every cleanup: on offer when it is due, with
  a number, and it waits for "go" as in a manual goal;
- **anything of a goal that is held** (`held`);
- **anything at all once the week is past the line** ("The limits").

A first install, a roll back, giving an item up, running two lanes side by side that would collide, turning a
dial and saying that a goal is reached are never a run's: each is asked of the person, as ever.

### A lane's steps follow the goal's stops

The script writes them when the run begins, for each item's lane that is left. A lane under way keeps the
steps it has.

| The goal's stops | Its lanes' steps |
|---|---|
| `each item` | start → review → fix → stop for you. The usual lane: only its start needs no "go". Its session has a tester use the item before it stops, with no step naming it (`dispatched.md`, "A lane of a run") |
| `the end` | start → review by another → fix → land, which is on the goal's branch and not on `main` |
| `the end`, and a lane named after it | that lane as with `each item`, the others as with `the end` |

"Review by another" is a session that did not write the item: it uses the item before it reads the code, and
then reviews it (`reviewer.md`). A lane that lands by itself always has it. The item's own session never uses
what it built to prove it, so in a run every item is used by a second session. What its session may decide
alone, and when it asks the person, is `dispatched.md`, "A lane of a run".

### The program that fills the places

`swarm.py`, beside this file, in a tab of its own called `swarm`. It is a script and no session: it needs no
model, so a run goes on while the planner is at its limit, was summarized, or is closed. It does a round every
minute, and ends by itself once no goal runs and no lane that a run started is under way. `swarm.py start`
opens it, once, in the space the planner's tab is in. When it runs already, it says so, and when its last
round was.

A round does only what takes no judgment, and writes it in the file through `board.py`, under the same lock.
Each change of a lane is made only if the lane is as the round saw it (`set --if` on its id, state, terminal
and `needs`): a lane the planner changed in between is left as written, and looked at again at the next round.
The file stays the planner's: the planner's name in it stays, whoever does a round. One more thing is written
by a session that is not the planner: `swarm.py ready "<goal>"`, which a thinker runs after an interview, writes
that goal's checklist (`goals.<name>.ready`) and nothing else.

| It sees | It does |
|---|---|
| a lane's worktree is gone, and GitHub says of each of its issues that it landed since the lane began: it is closed as done, has the label `built`, or has the comment that `dev-done` ends with its mark, for this item and not for another whose commit names the issue. A commit that names the issue is no proof. A worktree in the middle of a rebase is still there | the lane has `ended`, with every step `done`. The script lists its issues on the goal, in `landed`, for the walkthrough |
| a session of a run waits for the person: the mark of the global rules | its lane is `stopped`, with `needs` "its agent waits for you", and the planner is sent a line |
| a session waits at a question of its harness | its lane is `stopped`, with "its agent waits at a question of its harness", and the planner is sent a line |
| a session stopped with no word, and stays so for five minutes | it is told to go on, once. The second time its lane is `stopped`: "its agent stopped twice without a word" |
| the same, and its own status line says that the 5-hour limit is used up | the limit stopped it: it is told to go on every half hour, until it works again, and that is not counted |
| a session stopped with no word, and a reviewer or a tester is at work on its item (a terminal with the label `dev.review` or `dev.try` for its worktree) | nothing: it waits to be told, as `reviewer.md` says, and is not silent until that session is through |
| a lane's session ended or stopped, its worktree and its branch are gone, and GitHub does not say that it landed | nothing is started over: the item was given up, or landed in a way nobody can tell. Its lane is `stopped`: "its worktree and its branch are gone, and GitHub does not say that it landed", and the planner is sent a line |
| the terminal app or GitHub does not answer, or git does not list the worktrees | nothing: the lane is left as it is, and that is said once in the program's tab |
| a session ended: the terminal app says that its terminal is not there | a new one is opened in the same worktree, once (`again` is 1), with the steps that are left. The second time its lane is `stopped`: "its agent ended twice without a word" |
| a lane's tab is there and has a shell in front, with no session: a restart brought it back so. It stays so for five minutes | nothing is sent there, and no second session is opened. Its lane is `stopped`: "its agent is not in its tab any more", and the planner opens it again in its own tab (`planner.md`, "After a restart") |
| the program's own tab has its label and the program was not heard of for five minutes, as after a restart. It says that it is there before each lane of a round | `start` takes the label off that tab and opens the program in a new one. A program whose label was taken off ends before its next lane |
| a lane that a run started has no session, and one of its issues is closed or has the label `built` | it does not start: its lane is `stopped`, and the planner is sent a line |
| the same, and a session is there: one whose `dev.item` or `dev.items` names the item, that stands in its worktree, or that took the issue on in the worktree of another one, where a commit names it. A reviewer and a tester are none | it does not start, and the worktree is not touched, nor put on another branch. Its lane is `stopped`: "an agent is at work on it already", with which, and the planner is sent a line. Once that session has landed it, the lane has `ended` |
| a lane that a run started has no session, and none of that holds | its worktree, named `<its issues' numbers>-<its id>`, an issue of another repo as `kiln-3`, and made from the branch of its goal (`branches.py`), which first takes `main` in. Where it cannot, the lane starts all the same, and the planner is sent a line. And its session, on what its row says, with all of its steps in the first message (`swarm.py message <lane>` prints it). The steps are then `given`, and the lane has its `terminal`. The session has the labels `dev.item`, `dev.goal`, `dev.planner` and `dev.swarm`, the goal's name |
| a label of these is missing on a session of the run, or its lane is under another goal now | the label is written. When that fails for three rounds in a row, the planner is sent a line, once |
| a release or an install of a goal that runs, and that goal is on its branch and not on `main` | it has to wait: `needs_first` gets "the search goal is on main", which goes once no repo has the branch any more. The walkthrough does not wait for it. Where an item needs that release first, the run cannot get past it: the planner is sent a line, once |
| a release or an install that the run includes is due | the planner is sent a line: a releaser is the planner's to open ("Running a lane") |
| all of a goal's plan is done | the walkthrough's lane, `walk-<the goal>`, with a hyphen for each space (`walk-match-day`), which `fill` makes, and its session (`walkthrough.md`) |
| a lane of one goal cannot start, since the file with it would not be in order | that goal is left out of the round, and the other goals go on. The planner is sent a line, "left out, the match day goal: ...", once for as long as the reason stays the same and nothing of that goal started |
| a walkthrough's session is gone: it closes its own tab once the person has answered | its lane has `ended`, and is never started over |
| a lane of a run and other work change the same file | a note on each, once ("The person's own work beside a run"). The planner may take the note out: it is not written again |
| the settings of what agents run on cannot be read | nothing is opened and no lane is stopped. The planner is sent a line when it lasts a second round |
| a lane's model cannot be opened from here | its lane is `stopped`, with that reason |
| a round fails, or is refused twice in a row | the program goes on with the next round, and the planner is sent a line, once for each kind of failure |

- **A lane that the program stopped, in its own words, is set going by it** when its session works again, or once
  its session's turn has moved since the lane stopped, when no round saw it at work: the person may have
  answered in the session's tab. A lane the planner stopped is the planner's.
- **A lane whose session stopped or ended twice** stays stopped until the person says so ("start 2 over"):
  `board.py over 2`, and the next round opens a new session in its worktree, with the steps that are left. **The old
  one holds the item no more:** it is told so, its labels come off (`dev.was` says what it had), and the planner is told that
  its tab can be closed. While it is still at work, or at a question of its harness, the new one waits until it has stopped. Landed by the old one in that time, the lane has `ended`; given up in that time, it is `stopped`.
  A lane on hold is taken up again by "start 2 over". Its
  line under 🟠 says what the old session's screen shows last, when its tab is still there.
- **It decides nothing.** Answering a session, changing the plan, turning a dial, a release, a first install,
  the news and every question to the person stay the planner's.
- **While the program does not run**, since no tab could be opened or it ended, the planner does a round itself,
  before every answer while a goal runs: `swarm.py tick`. It says what the round did, a line each. Only one
  round runs at a time, whoever asks for it.
- **What it remembers besides** is in `swarm.json`, beside the board: how long a session has been silent, what it
  has said already and to which session, where a session stood when its lane stopped, which notes it wrote,
  the session each lane had last, and a session that is about to be opened, before it is, or that is not in the file yet: a round
  that was cut off leaves no second one. Nobody else reads it.

### The limits

- **How many at once:** the swarm's own count. "Two for the swarm", "four for the swarm".
- **The line on the week,** `dial.week`: "stop at 80%", "nothing new past 70%". 70 is the usual one. Once that
  share of the week's limit is used, a run starts nothing new. What is under way finishes, and the person's own
  "go" still starts a lane. It is said once a day, and is no question.
- **How much of the week is used** is the highest that a session's status line shows (`swarm.py week`). When
  no session shows it, that is said once, and the run goes by the count alone.
- **The 5-hour limit** stops every session where it is, the planner too. Nothing is lost. The program is no
  session: it tells each session that the limit stopped to go on, every half hour, until the limit has started
  anew and the session works again. It knows the limit from the session's own status line. With no status line
  that shows it, such a session is one that stopped with no word.
- **No estimate at the start.** What a run would take is said as a count: how many lanes, on which models.

### The person's own work beside a run

The person goes on working while a goal runs, in the same repo too.

- **What the plan knows** is as ever: a lane of theirs that would collide with one of a run's is said when
  they say "go", and "run it anyway" is their word.
- **What no plan knows** shows when the second of the two lands. Each item has its own worktree, so nothing
  breaks before that.
- **Theirs wins.** A run's lane never changes back what the person landed or is working on. It takes it in,
  and runs the checks again (`dispatched.md`, "A lane of a run").
- **It is seen earlier.** A round reads which files each lane of a run has changed, in its worktree, and which
  every other worktree of that repo has. Where both change a file it writes a note on the run's lane, and on the
  other when that is a lane, and sends the planner one line. Nobody is stopped.
- **Before a big change of their own** the person says "hold search", and "go on with search" after it.

## A night on a fixes goal

A goal with no end, as an app's fixes goal, is not run by a swarm: there is no end to walk through. Its light
issues can be run for **one night** in place of that: the ones on a list the person said yes to start by
themselves until the morning, and each stops for the person. What the planner says and asks is in `planner.md`,
"A night on a fixes goal".

```sh
python <this folder>/swarm.py tonight "fixes" 5               # what a night would take, in order, and why not the others. It changes nothing
python <this folder>/swarm.py night "fixes" "typo, port" 7    # the night begins, with these lanes. Nothing starts after 7:00
python <this folder>/board.py back "fixes"                    # the night is over now
```

- **The file says it with `night` on the goal**: the lanes of the list, and until when. The goal has no `run`, and
  its issue still says `Run: manual`. The script writes `night` (`board.py night "fixes" "<ids>" "<the time>"`, which `swarm.py night`
  calls), and it is never `set`.
- **A night takes** a lane that is an issue's own work, is light, and can start now, in a repo that says how a change is
  proven and has tried it. Nothing lands during a night, so one that has to wait for another now would
  wait all night: of two that would collide only the first is on the list.
- **Its lanes take the swarm's places**, two at once when the person has not said, and none of the person's. **One that is
  `stopped` takes no place**, so the next one starts. It takes none in the morning either: five items that wait for
  the person hold up neither a run nor their own "go". `picked.by` is `night`.
- **Its steps**, once it starts, are start → review → fix → stop for you, whatever they were before. One that is not started keeps its own. No lane of a night lands, releases or installs.
- **Beside another goal's run** it shares the swarm's places, and the goals are filled in their order. A stopped lane of a run keeps
  its place, so a run whose lanes all wait for the person leaves the night nothing: `tonight` says it.
- **The line on the week and the 5-hour limit** hold as in a run ("The limits"), and the same program fills its places.
- **It ends by itself** once nothing of its list is left to start, or when its time is over: `fill` takes `night` off the goal, and what
  was not started is ordinary again. What is under way goes on to where it stops, and the program looks after it until then.
- **An issue filed during the night** is an ordinary one, and so is every other lane of the goal: "go" starts them.

## When a lane stops

A step failed or needs the person. That lane runs no later step; the others go on. It is `stopped`,
with what it needs, and that is said at once, in the part it belongs to (`planner.md`, "The parts of an
answer"):

- under 🟠 **Other agents:**, and in `waits`, when its session asks, which is nearly always;
- under 👉 **You decide:**, and in `asks`, only when no session does: its session is gone, or a
  releaser or another runner could not be opened, or a restart cut sessions off, which is one question for all of
  them (`planner.md`, "After a restart").

A lane that waits for it is `waiting`, with its number in `waits_for`, and a question of the planner's
own names every such lane in `lanes`.

They answer a session in its own tab, and the planner here. The lane then goes on to its end with no
second question. The planner answers nothing in their place.

## On hold

A lane that waits for the person can be put on hold, on their word and never on the planner's: its place is free, and
nothing of it is lost. On hold is said of a lane, never of a goal. "Later" is the word for a goal.

| Said | Done |
|---|---|
| "put lane 4 on hold" | `board.py set lanes.4.on_hold true`, and `hc label <t> dev.hold=<its label dev.waits>`, or `-` when it has none: what it had asked by then. With no session there is no label. Its session is told nothing and its tab stays open; its worktree, its commits, its number, `needs` and its entry in `waits` stay as they are |
| "take lane 4 up again" | `board.py del lanes.4.on_hold`: it is `stopped` again, with its question where it was, under 🟠 or 👉, also in an answer to a session's message: it is as one that began to wait. Its label `dev.hold` means nothing from then on, and stays. Nothing is sent to its session, but for a step "take in" that waits to be given ("Run it anyway", step 2): then that message is, and the lane is `running` |
| an answer in its session's own tab, words for it here ("4, it is done"), or an answer to the planner's own question about it | it is taken up again by that. Words said here are passed on. With a step "take in" that was not given yet, that message goes first, and "it is done" is not passed on: it was said of the item without the other's work. Say so, and that they try it anew once that is in. Then its state is what its session does now: `running` takes it off hold, and one that stopped again is taken up as above, with what it asks now. The news says that it is off hold, and why |

- **Only a lane that is `stopped` can be put on hold**, and the script refuses any other. One that works, or waits for
  another lane, goes on until it stops for them: say so, and that they can say it again then. It is not put on hold for them later.
- **Its place is offered** in the same answer, as when a lane lands, and nothing starts by itself. "Put lane 4 on hold, and go"
  is two things: the hold is written first, then "go".
- **It is no session that waits**: not under 🟠, not in the count of 🧭, also while its status or its label `dev.waits` says it
  waits. A question of the planner's own that names no other lane stays in `asks` and is not said under 👉 either: the script
  does not count it. It has its line under the plan's table ("In the answer").
- **Other lanes still wait for it.** One that would collide with it says so, and may be run anyway. One that needs it first waits
  until it has landed. Where that is why something waits, the answer says that it is on hold: "The bar would collide with
  lane 4, which is on hold."
- **Taken up with no place free it runs all the same**, as one more than the dial says, and the answer says so: "Four run now, and the
  dial is at three."
- **Its session is still read** before every answer ("Running a lane", step 4), since they may have answered it in its tab. They did
  when it works, when its item landed, or when it asked anew: its `dev.waits` is another than its `dev.hold`, or what it asks is
  not what `waits` says.
