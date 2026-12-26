# Swarm mode: the spec

A design, for the person to pick from. **It was written before anything was built**, and its end says what was built since. It is the first item (`#68`) of the goal
"A swarm works a goal by itself" (`#67`). The pictures are in `swarm-mode.html`, beside this file: a walk
through twelve scenarios, to click through. The apps and issues in the examples (Almanac, Kiln, Ferry) are
made up.

## In short

Today every goal is worked in **manual** mode: a free place on the planner's board waits for "go", every
item comes back to the person before it lands, and the person decides as the work goes.

Swarm mode is the same board, the same lanes and the same plan. What changes is who decides, and when.
The person decides **ahead**: an interview makes the goal exact, and settles the choices that can be seen
coming. The agents decide the rest as they work. From the person's "go" the planner fills each free place
by itself, and the items land without the person, up to the stops they asked for. A session stops for
them only for what nobody saw coming and they would mind. A run ends with a walkthrough of the goal's
"done when" list. The goal is reached on the person's word, as ever.

Manual work does not change, and a goal can go from one mode to the other at any time.

## What is there today, and what that changes in the first design

The first design is `#42`. Much of what it asked for was built since, for manual work. Checked against
dotagents 1.4.0, on 25 December 2026:

| The first design (`#42`) | Today | So this spec says |
|---|---|---|
| A **lead**: one session for each running goal | The planner goal (`#55`) picked one planner for all goals: one dial, and one session that sees what would collide. Its file holds all that is left in the goals that are now | **No lead.** The planner runs a swarm goal. A run is a state of a goal, and no session of its own |
| The lead breaks the goal down, and the person approves that once | A goal has a plan: its lanes in order, what needs what, what would collide. A thinker works it out with the person, on one yes | The breakdown is the plan. A run works the plan that is there |
| The person says what they are after, once | A goal is made in a short talk: what the person is after, "done when", "not included". Nothing asks whether an agent could check it, or what a session will have to ask | **The interview**, and a checklist that says whether a goal is ready |
| The next item starts without "go" | The planner's script works out what can start, in order, up to the dial. One line of the rules says who fills a free place, and that anything but "by hand" is not built | That line is what gets built |
| An item lands on proof and on a check by a second session | A lane can have a "review by another", and can land by itself today, when the person picks it so | A lane of a run is today's lane. New is when its session may ask, and that the second session uses the item (`#82`): a session never uses what it built to prove it (`#101`) |
| The stops are a dial of three | A lane ends in "stop for you" or in "land" | Two settings, and any lane by its name |
| What a run may take: open | The dial is kept as an object, made to hold a second limit. Each Claude Code session is told how much of the week is used, and the terminal app shows it | A line on the week |
| Who warns when two goals would change the same thing: open | The plan and the planner's file hold "would collide", also between two goals | As today. A run never runs two such lanes side by side by itself |
| A walkthrough at the end | When everything under a goal is done, the person is led to "Reached?", with the "done when" list as written | The walkthrough adds what was seen to each line |
| Take it back | Not there | New, and small |

## The words

- **Manual** is everything as it is today. The rules and the terminal app say "by hand" for it until this
  is built.
- **A swarm goal** is a goal whose issue says `Run: swarm`.
- **A run** lasts from the person's "go" for it until the goal is reached, or taken back.
- **The interview** is the talk in which the person says ahead what a run would otherwise ask them.
- **Decided ahead** is what the interview wrote down. **Decided on the way** is what a session decided by
  itself, as today.

## A goal says how it is run

Three lines at the top of the goal's issue, after its short name:

```markdown
Short name: search
Run: swarm
Stops: the end
Included: landing only
```

| Line | It says | Values |
|---|---|---|
| `Run:` | who fills a free place | `manual`, or `swarm`. `by hand`, which goals say today, is read as `manual` |
| `Stops:` | what the person sees before it lands | `each item`, or `the end`. A lane may be named after it: `the end, and at match marks` |
| `Included:` | what a run does besides landing | `landing only`, `releases`, or `releases and installs` |

- A manual goal has neither of the other two lines.
- The planner writes them, on the person's "go" for the run, and changes them on their word.
- The limits are not on the goal. They are the person's, for everything that runs: "What limits a run".
- `Run:` says who works a goal, and its place (now, next, later) says when. A swarm goal that is not now
  does not run.

## Getting a goal ready: the interview

In manual mode the person decides as the work goes: which lane is next, whether an item is right, what a
session does about a choice. A run makes those decisions for them. So it needs the ones that are theirs
**before** it starts. That is where the person's time goes in swarm mode.

### The checklist

A goal is ready for a swarm when each of these holds. The planner's page shows them line by line, each
with what is there or what is missing. "Run the search goal" starts nothing while a line is open.

| | Line | It holds when |
|---|---|---|
| 1 | What I am after | the goal has its two or three sentences, in the person's words |
| 2 | Done when | each line can be checked by using the thing, or says that it needs the person's eyes. "Search is fast" cannot be checked. "I type three letters and the note is on the screen within a second" can |
| 3 | Not included | there is such a list, also when it is short |
| 4 | Decided ahead | no choice that the interview found is open: each is decided, left to the agents, or kept for the person |
| 5 | The plan | it has its lanes in order, what needs what, and what would collide. Each item says how hard it is |
| 6 | An agent can use it | each repo of the plan says how a change is proven. Without that no session can use what it built |
| 7 | How it runs | the person said what they see, and what is included |

Lines 1, 3, 5 and 6 are there today (`dev-goals`, `dev-setup`). Line 7 is asked by the planner when the
run is started. Lines 2 and 4 are the interview's.

### The interview

Said to the planner, or to any session: "interview me on the search goal". The planner offers it when
"run the search goal" finds a line open. A thinker does it: a session that changes no file, and writes on
issues.

- **It reads first**: the goal, its plan, each item's issue, and the code each lane would change. It asks
  nothing that those answer.
- **One question at a time**, each with what it would choose and why, so that "yes" is an answer.
- **First what "done" means.** Each "done when" line that cannot be checked by using the thing is made
  exact, or marked as needing the person's eyes. Then what is not included.
- **Then the choices it can see coming**, lane by lane: only those a session would stop for, by "The one
  test for asking". For each the person says which, or "you decide", or "ask me then".
- **It ends** when it has no such question left, or on the person's "enough". What is open then is kept
  for the person.

| The person says | In a run |
|---|---|
| which one | the lane's session does that, and does not ask |
| "you decide" | its session decides, and writes it on the issue under "Decided on the way" |
| "ask me then" | its session stops there and asks. It is a stop the person knows of ahead |

**Where it is written.** On the goal's issue, under `## Decided ahead`: one line for each choice, with the
lane it is about. In each item's issue too, as a comment, since that is what its session reads. A "done
when" line is changed on the goal, on the person's yes to the new words.

```markdown
## Decided ahead

- **the search box**: search starts as I type, not on Enter.
- **dates**: it knows the months and "yesterday".
- **the shared parser**: ask me before Kiln is released.
```

**What it cannot do.** It settles what can be seen coming. What nobody saw is still asked in the run, by
the same test: the better the interview, the fewer of those. An issue that is taken in later was not in
the interview.

A manual goal can be interviewed too. Its sessions then ask less.

## Starting a run

Said to the planner: "run the search goal". On the planner's page: "Run it as a swarm" in the goal's box,
which sends those words. Words can come with it: "run search, show me each item", "run search, the release
included".

**What has to be there first.** When something is missing the planner says what, and starts nothing.

- The checklist has no open line. With one open the planner shows the checklist, and offers the interview
  for what a talk can settle, or "plan the search goal" for a goal with no plan.
- It is now. "Run search" makes it now when it is not, as the last, and says so.
- The terminal app is there. Without it there is no board, and no session can be told its steps.

**Then the planner shows what the run would be, once**, and starts nothing:

- the lanes of the plan in order, and which of them can start at once;
- what each runs on, from how hard its issue says the work is;
- what the person will see: each item, or only the end. This is asked when they did not say;
- what is included. Landing only, unless they said more;
- the limits: how many at once, and the line on the week with where the week stands;
- what the run cannot do alone and is known now: a choice kept for the person, a first install in the
  plan.

**Their answer is the person's word for the whole plan**: for starting each lane as a place is free, with
"the end" for landing each item, and with releases included for each release the plan names. It is what
they see ("each item", "the end") or "run it", and never a plain "go": "go" still starts the lanes on offer
by hand, and lanes of the same goal may be on offer at that moment. A session that tried the rules took one
for the other, so the build keeps them apart.

**It is never their word for** anything that was not in the plan at that moment, a first install, an
install that changes the data's tables, a roll back, giving an item up, running two lanes side by side
that would collide, turning the dial, or reaching the goal.

## What the agents do without the person

### The planner

- **It fills each free place.** When a place is free, the lanes of a swarm goal up to the cut-off start
  with no "go". What can start, in which order and why another has to wait is worked out as today.
- **The swarm has places of its own**, picked by the person on 25 December 2026: a count for manual work
  and a count for the swarms ("three for me, two for the swarm"). Neither waits for the other: a manual
  lane that is on offer holds none of the swarm's places, and a swarm takes none of the person's. With
  more than one swarm goal the swarm's places are filled goal after goal, in the order of the goals that
  are now. What would collide holds across both counts.
- **It opens each lane's session** on what its row says, with the steps that the goal's stops give.
- **It checks what a session reports**, as today: landed is read from the repo, a release from its tag.
- **It starts a session over, once.** A lane whose session ended without a word gets a new one in the same
  worktree, with the steps that are left. The second time the lane stops for the person.
- **It says little.** Each turn nobody asked for is short: what started by itself, what landed, what
  stopped.

It does not answer a session's question, change the plan, turn the dial, go past the line on the week,
land anything itself, or say that a goal is reached.

### A lane

| The goal's stops | The lane's steps |
|---|---|
| `each item` | start → review → fix → stop for you. Today's usual lane: only its start needs no "go" |
| `the end` | start → review by another → fix → land |
| `the end, and at <lane>` | that lane as with `each item`, the others as with `the end` |

The session of "review by another" uses the item before it reads its code, once `#82` is built.

A lane of the plan that is a release or an install runs when it is due and included. When it is not
included it is on offer when it is due, and waits for "go".

### An item lands without the person when all of this holds

1. It is built, and the project's checks pass.
2. A session that did not write it used it, with the issue alone to go by, and then reviewed it (`#82`).
   Each finding is answered on the issue: fixed, or left alone with the reason.
3. Nothing is under "Does not work" in that session's comment, or in the one of a second try after the
   fix. Its own session never uses the item to prove it (`#101`).
4. Nothing is open that only the person can answer.

Then it lands as any item does, its session reports to the planner and closes its own tab. What its
session could not try holds nothing up: it is carried to the walkthrough.

### The one test for asking

In a lane that lands by itself, a session asks the person only when

- the person said "ask me then" for it in the interview; or
- the choice is **costly to undo**: data that is changed or deleted, something that is sent or published,
  a format that others read; or
- the person **would notice it** when they use the thing, and nothing settles it: not the goal, not what
  was decided ahead, not the plan, not the issue; or
- **a step says stop**: a check that fails and it cannot fix, a try that shows something broken it cannot
  fix, a conflict where both sides cannot be had, a question of its harness.

Everything else it decides, writes on the issue under "Decided on the way", and goes on. In doubt it takes
the choice that is cheaper to undo, and says that one first.

### An issue that comes later

A run works the plan the person approved. An issue that is filed under the goal while it runs is not
started by the run, and is not added to one of its lanes. It stands at the end, outside the plan, and the
planner offers it: "take it in", or leave it for after.

### The person's own work beside a run

The person goes on working while a goal runs, in the same repo too. Picked by them on 25 December 2026.

- **What the plan knows** is as today: a lane of theirs that would collide with one of the swarm's is
  said when they say "go", and "run it anyway" is their word. A swarm starts no lane beside one of theirs
  that it would collide with.
- **What no plan knows** shows when the second of the two lands. Each item has its own worktree, so
  nothing breaks before that.
- **Theirs wins.** A swarm's lane never changes back what the person landed or is working on. It takes it
  in, and runs the checks again, at the commit that lands. Where both cannot be had it
  stops and asks: that is the last line of the test above.
- **The planner sees it earlier.** It reads which files each lane under way has changed, from the lane's
  worktree, and says once when a lane of the person's and one of a swarm's change the same file. It says
  so on both lanes, and stops nobody.
- **Before a big change of their own** the person says "hold search", and "go on with search" after it.

## Where a run stops for the person

| | What | Where it shows |
|---|---|---|
| 1 | **The stops they asked for.** With `each item`, and at a lane they named: the item is built, reviewed and used, and waits for "it is done" | on its lane, with what was tried |
| 2 | **What only they can answer**, by the test above, with any setting: what they kept for themselves, and what nobody saw coming. The other lanes go on | on its lane, with the question |
| 3 | **What a run never does by itself**: the list under "Starting a run" | offered, and waits for their word |
| 4 | **The line on the week.** Nothing new starts. It is no question: what is under way finishes | beside the dial |
| 5 | **The end**: the walkthrough | a card of its own |

A lane that waits keeps its place, as today. So finished work does not pile up: when every place is taken
by lanes that wait, the run stands still until the person looks.

Each of these is said once, in one count on the planner's card. Whether the person answers a session on
the planner's page or in its tab is one of the picks.

## What limits a run

- **How many at once**: the swarm's own count, beside the person's. "Two for the swarm" sets it.
- **A line on the week.** Beside the count: "nothing new past 70%". Once that share of the week's limit is
  used, a swarm starts nothing. What is under way finishes. The person's own "go" still starts a lane. It
  is said in words: "stop at 80%".
- **The 5-hour limit** stops every session where it is, the planner too. Nothing is lost. When it starts
  anew, each lane is told to go on ("The clock").
- **No estimate at the start.** What a run would take is said as a count: how many lanes, on which models.
  A share of the week can be said once landed items record what they took.

The planner reads how much of the week is used where it reads how full its own context is: on its status
line. When it cannot read it, it says so once, and the run goes by the count alone.

## The clock

A session's report gives the planner a turn. A session that died sends none, and neither does a limit
that ran out. So while a goal runs, something has to give the planner a turn when nobody speaks.

- **The terminal app does**: it is a program, outside any model's limit, and it knows when a limit starts
  anew. It sends the planner one line when a lane's session has stopped and the planner has not looked
  since, and when a limit that had run out starts anew.
- **On such a line** the planner reads its lanes, as before every answer, does what is due, and answers in
  a line or two.
- **A run outlasts the planner's context.** Everything a run needs is in the planner's file already. A
  planner that was cleared or summarized reads its rules and the file again before it does anything.

`#83` goes further, and was filed on the person's word: a program, and not the planner that was woken,
fills each free place. A run then goes on while the planner is at its limit or closed, and the planner is
left with what takes judgment.

## Holding a run, and taking a goal back

| Said | What happens |
|---|---|
| "hold search" | Nothing new starts for it. What is under way goes on to its end, landing too |
| "go on with search" | It is filled again |
| "take search back" | The goal says `Run: manual` again. Each free place waits for "go", and the lanes under way are the person's from then on: each takes one of their places. Each lane that would have landed by itself is told to stop for the person in the place of landing. A landing or a release that is running finishes: half of one is worse than a whole one |
| "show me each item from now on", "only the end from now on" | The lanes that start after this follow it. One under way keeps its steps, unless it is named: "2, stop for me" |

Taking a goal back loses nothing: no worktree goes, the items stay under the goal, the plan is as it was,
and what was decided ahead stays on the goal. What the run decided without the person so far is told
then, once. "Run search" starts it again.

Everything the person can say in manual mode they can say during a run: start an item, "run the marks
anyway", "drop 2", "three at once", or go to a session's tab and talk to it.

## How a run ends

When every lane of the plan is done, the planner opens one more session: **the walkthrough**. It holds no
item and changes no file.

- It goes down the goal's "done when" list. For each line it uses the thing as it is on `main`, where an
  agent can, in the way `dev-prove` says: a throwaway home, a port of its own, data made for it. Where it
  cannot, it says what would be needed.
- It gathers from each item's issue what was decided on the way, which findings were left alone, and what
  nobody tried.
- It writes one comment on the goal's issue, headed "Walkthrough":

  ```markdown
  ## Walkthrough

  **Done when**

  1. Seen: "I type three letters and the note is on the screen within a second." Typed "mar" with 400
     notes: three rows, in under a second.
  2. Not seen: "It works the same on my phone." There is no phone here.

  **Decided without you:** 10 things, in 5 items. The one you would most likely overrule: search waits a
  fifth of a second after your last key before it looks (`almanac #18`).

  **Nobody tried:** the list with more than 10,000 notes.

  **What it took:** 5 lanes, 10 sessions, from 21:10 to 01:40.
  ```

- It stops for the person: "Is the search goal reached?"

| The person says | What happens |
|---|---|
| "the search goal is reached" | The goal is closed, as `dev-goals` says. The run is over |
| "not yet", and what is missing | That is filed under the goal and joins the plan on their word. The run goes on, and a new walkthrough follows |

A line that does not hold is said first. The walkthrough fixes nothing.

A manual goal can be walked through too, when the person asks: "walk me through the search goal".

## What the person sees

### The swarm's pill

A goal that a swarm runs is told from a manual one wherever its pill stands: the list, the planner's
page, the page of goals. The diamond in the pill gives way to **the swarm's mark**. The mark fades while
the run is held, and a goal that is reached has its diamond back. In the planner's lines in the terminal,
which are text, the goal says "a swarm" after its name.

**The person picked the bolt in the glow**, on 25 December 2026: the pill of a goal that a swarm runs is
filled, pink into violet, with a bolt where the diamond stood. Scenario 12 of the walk has every mark in
every colour, side by side.

With the mark there, the word "by hand" under a goal goes. Whether a word stands there at all is still a
pick.

### The walk

`swarm-mode.html`, beside this file. Open it in a browser. It has the terminal app's window as a mock: the
list, the planner's page and the planner's terminal. "Next" goes through it, and each step says in one
sentence what just happened. Everything on the page can be pressed, and the terminal takes typed words.

| | Scenario | It shows |
|---|---|---|
| 1 | Manual, today | where things are now: every place waits for "Go", every item comes back |
| 2 | I say what I want, ahead | the checklist, the interview one question at a time, and what it writes down |
| 3 | I start a run | the last line of the checklist, what the run would be, and "Run it" |
| 4 | It runs by itself | a place is filled with no "Go", and the plan's rules still hold |
| 5 | It asks me | what nobody saw coming: the test, and where the person answers |
| 6 | A stop at each item | the same run with every item shown. It is also the night that `#41` asks for |
| 7 | Beside my manual work | a manual goal and a swarm at once. The picked one, places of its own for the swarm, is under the switch "The places" until the mock's next round |
| 8 | Something comes up | an issue that comes later, and a session that died |
| 9 | The limits | the line on the week, and the 5-hour limit in the night |
| 10 | Hold it, or take it back | one sentence each, and what happens to each lane |
| 11 | The end | the walkthrough, "not yet", and "reached" |
| 12 | The swarm's pill | every mark in every colour, and the word under a goal |

### To pick

Each is a switch in the mock, and changes it at once. The first of each is what this spec recommends and
describes. **1, 2 and 6 are picked**, by the person on 25 December 2026: the bolt, in the glow, and
places of its own for the swarm. The mock opens on the first of each until its next round.

| | The pick | The choices |
|---|---|---|
| 1 | The swarm's mark, in a goal's pill | **A bolt**, picked: it runs by itself, and it is the plainest shape at that size. Not picked: a swarm of dots, a cell of a hive, an orbit that turns while the run is on, a fast forward |
| 2 | Its colour | **A glow from pink to violet**, picked, over what this spec recommended: it draws the eye also when nothing needs the person. Not picked: the same colour as every goal's pill, where one colour still means "a goal", and a violet of its own |
| 3 | The word under a goal | **None**: the pill says it. Or "manual" or "swarm", where "by hand" stands today |
| 4 | The stops I can name | **Two, and any lane by name.** Or three: also "what I would see", where an item that gets a changelog line stops and the others land |
| 5 | Where I answer a session of a run | **On the planner's page**, with its own choices as buttons, and my words are passed on. Or in its tab, as today |
| 6 | The places | **Places of its own for the swarm**, picked, beside the manual ones, over what this spec recommended: the person works on while a goal runs, and neither waits for the other. Not picked: one dial for everything |
| 7 | What holds a run back | **A line on the week.** Or a share for this run ("search may take 15%"), which counts my other work in, since nobody can tell the two apart. Or the count alone |
| 8 | What landed without me | **Gathered for the end**: one line counts it, and the list is a press away. Or told as each one lands, each waiting for "got it" |
| 9 | A run's sessions in the list | **One line that counts them**, which unfolds. Or a row each, as today |
| 10 | The end | **A walkthrough that uses the thing.** Or a summary of what each item's session tried, with nothing used anew |

## Decided here, and the person can overrule it

1. **No lead.** The planner runs every goal. It follows from the pick made for the planner goal, and it
   keeps one place where the person looks. Its price: the planner's context fills faster. "The clock" has
   the answer to that.
2. **A run needs a goal that is ready**: the checklist, with no open line. The planner reads titles, so
   only the plan says what would collide, and only a "done when" list that can be checked says when a run
   is over.
3. **The interview asks only what a session would stop for.** A choice that is cheap to undo and that the
   person would not notice is not asked: it would be twenty questions for each lane.
4. **The interview is a part of `dev-goals`**, beside the plan, and a thinker does it, as it does the
   plan. It could be a skill of its own (`dev-interview`): the text is the same.
5. **"Manual" is the word**, in the app and on the goal's `Run:` line. A goal that says `by hand` is read
   as manual, so no goal has to be changed.
6. **A run never starts what was not in the plan**, and never puts a later issue into one of its lanes.
7. **A swarm never runs two side by side that would collide.** "Run it anyway" stays the person's word.
8. **With a stop at each item the review is the session's own**, as in manual mode. Only a lane that lands
   by itself needs a review by another session. Either way a session that did not build the item uses
   it, before the lane stops or lands (`#101`).
9. **What nobody could try holds no landing up.** It is said at the walkthrough.
10. **A lane's session closes its own tab after it landed**, without asking: nobody is there to ask.
11. **The walkthrough is a session of its own**, since it takes reading and using. It runs on what a
    reviewer runs on, so no new kind of agent is set up.
12. **The clock is the terminal app's**, and not the planner's own. A planner that hit a limit cannot wake
    itself.
13. **No estimate of what a run takes**, until there are records to make one from.

## What it leans on

- Sessions that work without asking for each command: the harness's own setting. For Codex and Copilot
  that is `#71` and `#72`.
- The planner's file as it is: the plan of each goal, the dial, the lanes with their numbers.
- The thinker, as it is, and the reviewer as `#82` leaves it: it uses the item before it reads its code.
  `dev-prove` as `#101` leaves it: the one who uses an item is never the session that built it.

## The goal's own text, proposed for `#67`

The two sentences under "What I am after" are the person's, and stay. Its `Run:` line stays as it is:
this goal is built in manual mode, and each stage is tried on a real goal before the next one starts.

```markdown
## Done when

- Before a run I am interviewed, one question at a time, until an agent can check each line of my "done
  when" list, and each choice that can be seen coming is decided, left to the agents, or kept for me.
- I say "run the search goal", see once what the run would be, and answer what I want to see.
- From then on the next lane starts without my "go", as many at once as I allow. Nothing new starts once
  the week is past the line I set.
- A run goes on while the planner's session is at its limit or closed: no model is needed for the next
  lane to start.
- I choose what I see: each item before it lands, or only the end. Nothing else stops for me unless I
  kept it for myself, it is costly to undo, or I would notice it when I use the thing.
- An item that lands without me was used and reviewed by a session that did not write it, and all of
  it is on its issue.
- I tell a goal that a swarm runs from a manual one at a glance, wherever its pill stands.
- At the end I am walked through my "done when" list, each line with what was seen, and told what was
  decided without me.
- I hold a run, or take a goal back, with one sentence, and lose nothing.
- I have run one real goal of mine this way, to its walkthrough: first with a stop at each item, then
  with only the end.

## Not included

- Manual work stays as it is.
- A lead for each goal, and agents that work together with no planner.
- A release or an install that the goal does not say is included. A first install, a roll back and giving
  an item up, ever.
- A run that starts at a set hour, and a run of a goal that is not ready. The lane that runs overnight
  (`#41`) rests on this goal, and stays for later.
- Sessions on another machine.
```

## To build

**Built in one go, on the person's word of 25 December 2026**: one issue, `#84`, on one branch in each
repo, with nothing landed until they have tried all of it. What follows is the plan as it was proposed,
kept for what each part means. Of its seventeen:

| | |
|---|---|
| Built | 1 to 7, 9 to 13, and `#82` and `#83` |
| Built in part | 8: the list has the swarm's pill, and no count of sessions at work. 15: the walkthrough is a lane on the page, and what landed without the person is a count in the goal's box |
| Not needed | 14: the program of `#83` does the rounds, so nothing has to wake the planner |
| Not built | 16 and 17: a session that waits is answered in its tab, and the interview is a talk in the thinker's tab |

What the build decided where this text was open is on `#84`, in the comment "Decided on the way".

**The first try changed four things in this text**, on the person's word of 25 December 2026. They stopped
before anything ran: making the goal and getting it ready lost them. Where the text above says otherwise,
this holds:

| | It was | It is | Issue |
|---|---|---|---|
| Who makes a goal with the person | a thinker, which files what it is asked and says what to run next | a goal's guide: a session of its own that leads them through seven stages, says at every stop where the goal stands and why, and hands the goal to the planner for them | `#85`, and the terminal app's two for the list and the panel |
| `Run: swarm` on a goal | written when its run starts | "meant for a swarm", written when the person says so, long before a run. It starts nothing. Whether a goal runs is read from the planner's file alone | `#86` |
| The pill | the glow for a goal whose issue says a swarm runs it | three looks: manual; a bolt for one meant for a swarm, with "not ready: ..." or "ready" beside it; the glow only while a swarm runs it | the terminal app's issue for the list |
| A session that was open before an install | went by its old rules until someone told it | the install names what changed, and the planner reads again and passes it on | `#87` |

Seventeen issues, in two stages. They are filed under the goal `#67` on the person's yes, and not before:
nine here, eight in the terminal app's repo. Each stage ends with a real goal run that way.

**Two more are filed already**, under the goal, on the person's word of 25 December 2026, after their way
of working was held against what others do:

| | Issue | Repo | How hard | What it means for the seventeen |
|---|---|---|---|---|
| `#82` | A second session uses an item before it reads its code | dotagents | hard | 9 needs it first. It works in manual mode by itself, so it can be built at any time |
| `#83` | A run goes on when the planner cannot: a program fills its free places | dotagents | hard | Stage 2. It takes over a part of 4, 11 and 14, whose texts are written again when they are filed |

**Stage 1: a goal that is ready, and a run with a stop at each item.** The person is still the check at
every item, so nothing lands that they did not see.

| | Issue | Repo | How hard | Needs first |
|---|---|---|---|---|
| 1 | A goal says that a swarm runs it, what I see, and what is included. "Manual" in place of "by hand" | dotagents | usual | |
| 2 | The interview: I am asked ahead what a run would otherwise stop for, and it is written on the goal | dotagents | hard, how to ask well is the whole of it | |
| 3 | The planner's file knows a swarm goal: whether it is ready, which lanes start by themselves, and which came later | dotagents | hard, the rule is shared with the page | |
| 4 | "Run the search goal": the planner says what is missing, shows what the run would be, and fills each free place by itself | dotagents | hard, several texts change at once | 1, 3 |
| 5 | Hold a run, and take a goal back | dotagents | usual | 4 |
| 6 | The planner's page runs a goal as a swarm: the checklist, the switch, what the run would be, lanes with no "Go" | the terminal app | hard | 3 |
| 7 | The swarm's pill: a goal that a swarm runs is marked wherever its pill stands, and "by hand" goes | the terminal app | light | 1 |
| 8 | The list shows a goal that runs: how far, how many at work, and whether anything is for me | the terminal app | usual | 1 |

**Stage 2: only the end.**

| | Issue | Repo | How hard | Needs first |
|---|---|---|---|---|
| 9 | An item of a run lands without me: on another session's try and review. Its session holds to what was decided ahead, and asks only what the test says | dotagents | usual | 2, 4, `#82` |
| 10 | A line on the week: a swarm starts nothing new past it | dotagents | usual | 3, 4 |
| 11 | A run goes on when nobody speaks: a session that died is started over, and a limit that ran out is waited for | dotagents | hard, nobody knows yet what a session looks like when a limit runs out | 4 |
| 12 | The walkthrough: at the end of a run I am walked through my "done when" list | dotagents | hard, a new kind of session | 9 |
| 13 | The line on the week, beside the dial | the terminal app | usual | 10 |
| 14 | The terminal app wakes the planner while a goal runs | the terminal app | usual | 11 |
| 15 | The walkthrough on the planner's page, and what landed without me | the terminal app | usual | 9, 12 |
| 16 | A session that waits is answered from the planner's page | the terminal app | usual | |
| 17 | The interview has a page: the checklist, the question with its choices as buttons, and what is decided so far | the terminal app | usual | 2, 16 |

- **Would collide:** 5 with 9, and 10 with 11. Each pair changes the same parts of the planner's rules.
- **It can be tried** once 1, 3, 4 and 6 are in: a run with a stop at each item. The interview (2) can be
  tried by itself, on any goal, before anything else is there.
- **16 is useful in manual mode too**, and waits for pick 5. Without 17 the interview is a talk in the
  thinker's tab, with typed answers.
- **Not filed:** running one real goal each way. That is on the goal's own list, and is done with the thing
  once it is there.
- **For later, and not filed:** a run at a set hour and a run of a bucket (`#41`), an estimate of what a
  run takes, and sessions on another machine.

### What each one changes, for the sessions that build them

| | Where |
|---|---|
| 1 | `dev-goals`: the three lines, the call that reads the goals, "Making one". One line of the global rules. "By hand" where a text names the mode |
| 2 | A new text in `dev-goals`, beside `plan.md`: what is read first, what is asked and what is not, the three answers, `## Decided ahead` and the comment in each item's issue. `thinker.md`: the interview as one of the things a thinker is opened for |
| 3 | `board.py`: a goal's run, stops, what is included and whether it is held; the checklist's lines; which lanes start by themselves, worked out where the cut-off is. Its cases, which the page shares |
| 4 | `planner.md` and `board.md`: "How a place is filled", what is said when a line is open, what a run would be, the lane's steps by the stops, the short answer for what started by itself. `dispatched.md`: a session that landed closes its tab |
| 5 | `board.md`, `planner.md`: the three sentences, and what each lane is told |
| 9 | `dispatched.md`, "A lane", and `dev-address`: the test, and reading what was decided ahead. `planner.md`: what was decided is gathered under the goal, for the walkthrough |
| 10 | `board.py`: the line, beside the count. `planner.md`: where the week is read, and what is said at the line |
| 11 | `planner.md`: the line the clock sends, a session started over, a planner that was summarized |
| 12 | A new text beside `planner.md` for the walkthrough's session, and its comment's marker in `dev-goals`, "Reached" |

## Open, for the build

- The exact fields in the planner's file. Each one the page reads is agreed with the terminal app's side
  first, as for the board.
- What each line of the checklist is worked out from, and which of them only the thinker can say (that a
  "done when" line can be checked is a judgment, not a count).
- How many questions an interview may ask before it is a burden: the first real one will say.
- What a session looks like to the planner when a limit ran out, and how it is told to go on.
- With `#83`: where the program runs, and what the planner is still woken for.
- Whether the page's ticks, which the file does not know until "Go", may give a place to a swarm lane.
- What the walkthrough does for a goal whose items are in several repos: one try in each, by each repo's
  own row.
