# The plan of a goal

The session that breaks a goal down knows what needs what and what would collide. It writes that down
once, on the goal's issue, so that the planner, which reads little more than titles, and every other session can go by
it. Whoever works the goal takes on the plan that is there, and writes no other.

A **lane** is what one session takes on and the person tries once: one issue, or several small ones that
touch the same part.

## Its form

The section `## Plan` of the goal's issue, the last one there. It is written exactly so, since a script
may read it, and the person reads the same lines on GitHub:

```markdown
## Plan

- **search box**: a box above the list that finds a paste as I type.
  - Issues: jorgeper/pasta#18, jorgeper/pasta#21, jorgeper/pasta#22
- **dates**: say a day or a month, and see the pastes of then.
  - Issues: jorgeper/pasta#19, jorgeper/pasta#24
- **match marks**: the words that were found are marked in the list.
  - Issues: jorgeper/pasta#20
  - Would collide with **search box**: both change how a row of the list is drawn.
- **shared parser**: tofu reads a date in words, for every app.
  - Issues: jorgeper/tofu#31
  - Needs **dates** first: its words have to be picked.
- [ ] **release**: release pasta and install it.
  - Needs all above first.
```

| Line | Its form |
|---|---|
| A lane | `- **<name>**: <what it is, in a few words>.` In the order they would start |
| A lane with something to do that no issue says, a release or an install | the same, with a box first: `- [ ] **<name>**: ...`. Ticked (`- [x]`) once that is done |
| Its issues | `  - Issues: <owner>/<repo>#<n>, <owner>/<repo>#<n>`. Always with the owner and the repo: GitHub shows it as a link, and short where it can |
| It needs another lane first | `  - Needs **<name>** first: <why>.` A line for each lane it needs. The reason may be left out: `  - Needs **<name>** first.` |
| It needs every lane that stands above it | `  - Needs all above first.` For a release, which takes in what was planned before it |
| It would collide with another | `  - Would collide with **<name>**: <what both change>.` A line for each. What both change is never left out: it is what running them side by side will cost |

- **A name** is one to three words in small letters, with no `*` in it, and no other lane of the plan has
  it. It is kept once written: the other lines point to it. It is no number, since a number is a place on
  the planner's board.
- **A lane has issues, a box, or both.** Work that changes a project has an issue. A lane with neither is
  not written.
- **An issue is in one lane.** Found in two, it is in the first.
- **Something of another goal** is named by its issue in the place of `**<name>**`:
  `Needs jorgeper/tofu#31 first: the kit takes that release.`
- Two spaces before a line that belongs to a lane. Nothing else is in the section: no other text, no
  heading.

For a script, line by line, where `<issue>` is `[\w.-]+/[\w.-]+#\d+` and `<what>` is `\*\*([^*]+)\*\*|(<issue>)`:

```
^- (?:\[([ xX])\] )?\*\*([^*]+)\*\*: (.+)$
^  - Issues: (<issue>(?:, <issue>)*)$
^  - Needs (?:<what>|all above) first(?:: (.+))?\.$
^  - Would collide with (?:<what>): (.+)\.$
```

## Reading one

`plan` in the call of `SKILL.md` ("The goals, and how far each is") has the text, and `open` the items that
are left. What is under the goal is said by its sub-issues, and never by the plan:

- **An issue of the plan that is not among `open`** is closed, built and on the goal's branch, or no longer under the
  goal. Either way nothing is left to do for it.
- **An open item that no lane has** is a lane of its own at the end, with its title. So nothing filed under
  the goal is ever lost, and a goal with no plan is one lane for each item.
- **A lane is done** when none of its issues is left and its box, if it has one, is ticked. A done lane
  stays in the plan and is not shown.
- **A lane is under way** when it is not done and a branch holds one of its open issues. In the clone of the
  repo that the issue is in, a branch `work/<slug>` whose slug starts with the issue's number, or whose
  commits name it:

  ```sh
  git -C <clone> for-each-ref --format='%(refname:short)' refs/heads/work        # 18-search-box, 18-21-search-box
  python <the dev-dispatch skill's folder>/branches.py base <its worktree>      # <base>: main, or the branch of its goal
  git -C <clone> log --format=%B <base>..<branch> | grep -oE "Refs #[0-9]+" | sort -u
  ```

Any other lane that is not done **has to wait** for the first of these that holds, and otherwise it **can
start**:

1. **It needs another one first.** This cannot be overridden.
   - An issue in it waits for an open issue that is not in the same lane (`waits_for`: GitHub's "blocked
     by"). Between two issues, that is what counts.
   - A `Needs` line names a lane that is not done and has a box, or the lane it stands in has a box.
     Between two lanes that are issues and no more, the line only says why, and GitHub's "blocked by"
     is what holds the lane back.
   - It needs all above, and a lane that stands above it in the plan is not done. An item that the plan
     does not have stands at the end, so it holds no release up: a fixes goal gets new ones all the time.
   - It is a release or an install, and the goal has a branch that is not on `main` yet: a release is a tag on
     `main`, and the goal is not there. It waits for "land the search goal" (`branch.md`), also where all above is built.
2. **It would collide with another one**, since both change the same thing. The person may say "run it
   anyway". The line stands once, on the later of the two in the plan. That lane waits until the one it
   names is done. The one it names waits only while the later one is under way, because it was started
   first.

**A lane is started whole:** all of its open issues in one worktree ("work on 18, 21 and 22"). One that joined
it and was left out keeps it from being done.

An issue named in the place of a lane is done when it is closed. One of another goal that is only built is not: it is
on that goal's branch, and not on `main`.

A line that is in none of the forms, or that names a lane that is not there, holds nothing back. Say so to
the person where the plan is shown, with what it seems to mean, and offer to put it right.

**A goal with no items and no plan is vague**: nothing in it can start. Say so, with what to say: "plan the
away goal".

## Showing one

"Show me the plan of the search goal": what is left, in order, in three groups. A lane is a line: its name,
a few words and its open issues. An item that the plan does not have is a line with its title, and says so
when the plan has a release, since that will not hold it. A group with nothing in it is left out, but when
nothing can start, say in a sentence why.

```
Under way:
- **page title**: the tab says which paste is open, `pasta #27`

Can start:
- **search box**: a box above the list that finds a paste as I type, `pasta #18`, `#21`, `#22`
- **dates**: say a day or a month, and see the pastes of then, `pasta #19`, `#24`
- Search ignores accents, `pasta #41`. Not in the plan, so not in its release.

Has to wait:
- **match marks**: the words that were found are marked in the list, `pasta #20`. Would collide with search box: both change how a row of the list is drawn. You may run it anyway.
- **shared parser**: tofu reads a date in words, for every app, `tofu #31`. Needs dates first: its words have to be picked.
- **release**: release pasta and install it. Needs all above first.
```

## Working a goal out

"Plan the away goal", "work out the away goal", said of a vague goal or of one that has items and no plan.
It is a conversation, and it takes reading: the planner opens the goal's guide for it (`guide.md` of the
`dev-dispatch` skill), and any other session that is asked does it itself. It is the third of a goal's
stages (`stages.md`, beside this file): say what comes after it, and never only what to run.

1. **Read** the goal whole, its items with their comments, and the code they would change. What collides is
   seen in the code, and not in the titles. For a goal that is later, the call is run without its
   `del(.open, .plan)` line.
2. **Finish the goal's text** with the person, where it is still vague: "Making one", step 4, in `SKILL.md`.
3. **The items it needs:** each something the person could notice or try, or that another one needs first.
   An issue that is there already and fits is used, and not filed again. Say of each whether it is light,
   usual or hard, and why (`dev-issues`, "How hard it is"): the code was read for this, and the planner
   will not read it.
4. **The lanes:**
   - **Small things that touch the same part are one lane**, tried once. A lane is no bigger than the
     person can try in one go.
   - **Needs it first** only where the one cannot be built or tried without the other. That it would be
     nicer afterwards is no reason.
   - **Would collide** where both change the same thing: the same part of a page, the same function, the
     same section of a text. The same repo is not enough. Of two lanes where one needs the other, only
     that is written.
   - **A release and its install** are proposed where the goal is reached only once its work is released.
     They are a lane right after the work they belong to, and say `Needs all above
     first.` Where only some of what is above belongs to it, the line names those lanes.
   - **A part that is useful by itself** is said, for a goal with a branch: nothing of the goal is on `main`, or in a release,
     before all of it is. Where some lanes would already give the person something they can use without the rest,
     suggest those as a goal of their own that lands first, with the name it would get. They decide, once.
   - **No item needs a release of the same goal first**, in a goal with a branch: that release is only made once the whole
     goal is on `main`, so the item would wait for good. What comes before the release is then a goal of its own.
   - **No circle:** a lane never waits, through others, for itself.
   - **The order** is the one the person would want when only one could run at a time: first what others
     need, then what they feel most.
5. **Show the whole breakdown once**, before anything is filed: the goal's text where it changed, the lanes
   with their issues, those that are new with the title each would get, which work is light or hard and
   where that is not what the issue says now, and why each one that waits does. Say in a sentence how many can start at once.
6. **On their yes, all of it:** file the new issues under the goal (`dev-issues`, "Filing one"), put those
   that were there under it, write how hard it is on each that does not say or has it wrong, set "blocked
   by" for each `Needs` between two issues, then write the goal's text and its plan in one change
   ("Changing one"). The one yes is for all of these. A line on how hard it is that has the person's word
   is changed only when the breakdown named it.
7. **Say how it came out**, once, in full sentences: how many items and how many lanes, why (what the
   goal's text has under "Not included", by name), and that nothing is broken down further later: whoever
   works the goal takes the plan as it is. `stages.md`, "Each stage", 3, has the words, and what is asked
   where a goal meant for a swarm came out as one lane.

The goal stays in the place it has. When that is later, say that nothing is offered from it until it is next
or now.

## An issue that comes later

One filed under a goal that has a plan, or put there. Write only what is plain from its text, and guess
nothing:

- **It touches the same part as a lane that is not under way**, and would be tried with it: add it to that
  lane's `Issues:`. When another lane has a line that it needs that one first, the open issues of that
  other lane now wait for the new issue too: set "blocked by" for them.
- **That lane is under way:** it takes no more. The new issue is a lane of its own at the end that would
  collide with it, with what both change.
- **It needs another one first:** set "blocked by", as `SKILL.md` says ("The order").
- **Anything else** is a lane of its own at the end. Write nothing: it is read as one without a line.

A release that is in the plan does not wait for a lane at the end: say so. When the person wants it in that
release, its lane is written above the release.

A goal with no plan is given none for this. The line that says where the issue was filed also says the lane
it joined ("Filed under the search goal `pasta #12`, with the search box.").

**Under a goal that a swarm runs** (the planner's file has its `run`) the issue joins no lane, whatever it touches: the run
works the plan the person said yes to. It is a lane of its own at the end, with what it would collide with
or needs first when that is plain. The line says so ("Filed under the search goal `pasta #12`, which a
swarm runs: it is not in the run until you say 'take it in' to the planner."), and the goal is to be
interviewed again for it (`interview.md`, "Again").

## Changing one

The person's word is needed to change what waits for what, or which lanes there are. Not for an issue
that comes later, whether it joins a lane or gets one of its own, and not for a box.

```sh
gh issue view <n> -R <owner>/<repo> --json body --jq .body > <scratch folder>/goal.md
# change the lines under "## Plan" in it, and nothing else: only a goal that was just worked out has its text changed too
gh issue edit <n> -R <owner>/<repo> --body-file <scratch folder>/goal.md
```

- **Read it right before it is written**, each time: another session may have added a line since. Then read
  it back, and look that the whole text is there.
- On Windows run these in Git Bash: Windows PowerShell's `>` puts a mark before the first line, and
  `Short name:` is then no longer found.
- **A lane is taken out** only when the person gives it up. One that is done stays. The lines that name
  a lane that is taken out go with it.
- More work after a release in the plan gets a new lane for the next one, under another name
  ("release 2").

## Ticking a box

The session that ran a release or an install ticks the box that stands for it, with no question, once it was
checked that it is there: the release is on GitHub, the install says its version. A releaser is such a
session.

`boxes`, in the call of `SKILL.md`, names every open one, of the goals that are later too. None that is about
this app: nothing is to be done or said. A lane that stands for a release and an install is ticked once both
are there, whichever session did the other, and keeps its open box until then. It is one line of the plan:
`- [ ]` becomes `- [x]` ("Changing one"). Say it with how far the goal is, in one line. When everything under
the goal is done with that, add what to say: "the search goal is reached".
