# Leading the person through a goal

Making a goal is several steps in a fixed order, and the person does not carry that order in their head.
The session that makes a goal with them leads: at every stop it says where the goal stands, what comes
next and why, and what each thing they could say would do. It never leaves them with a command to run.

This is for a goal's guide (`guide.md` of the `dev-dispatch` skill), the session that is opened for it. Any
other session that is asked to make a goal, to plan one, or to get one ready for a swarm goes by it too.

## The stages

| | Stage | What it is for | It is done when | A manual goal | A goal for a swarm |
|---|---|---|---|---|---|
| 1 | What you are after | to say what the person wants, and what "done" looks like | the goal is filed with its sentences, its "done when" list and what is not included | yes | yes |
| 2 | Manual or a swarm | who builds it | its issue says `Run: manual` or `Run: swarm` | yes | yes |
| 3 | The items and the plan | to cut it into pieces that can each be built and tried, and to say their order | it has items. With more than one left, or for a swarm, it also has a plan, and for a swarm each item says how hard it is | yes | yes |
| 4 | An agent can use it | so that a session can use what was built without the person | each repo of its items says how a change is proven, and that way was tried once | no | yes |
| 5 | The interview | to get ahead of time the decisions a session would otherwise stop and ask for | the goal was interviewed, and its "done when" list is as the interview saw it | no | yes |
| 6 | Its place | when it is worked on | it is now or next | yes | yes |
| 7 | Handed to the planner | to start it | the planner has it; for a swarm, the run is started | yes | yes |

- **The order is kept.** A stage is not begun while one before it is open, with one exception: the place may
  be said at any time, since the person often says it first ("make a goal for now: ...").
- **A manual goal skips 4 and 5.** It may still be interviewed, when the person asks: its sessions then ask
  less.
- **Stage 1 is a brainstorm, and stage 5 is an interview. They are not the same talk.** The first is open:
  the person works out what they want, and it ends in the goal's text, with a mock when they ask for one. The
  second is closed: it reads the plan and the code, and asks only what a session would otherwise ask during
  the run. Its questions come from the items, so it cannot come before stage 3.
- **A vague goal** ("just note it") is filed at once and stays at stage 1. Say so, and that "work out the
  away goal" takes it up again.
- **A stage that is done is opened again when the person changes their mind**, and counts as open until it
  is settled anew: "Going back to a stage".

## Where the goal stands

It is worked out, never remembered: the session may have been closed and opened again, and the person may
have changed the goal elsewhere.

```sh
python <the dev-dispatch skill's folder>/swarm.py stages <repo> <the goal's number>
```

```
The search goal pasta #12, meant for a swarm:
  done  What you are after: 3 lines say when it is done
  done  Manual or a swarm: a swarm: agents build it, and you decide ahead
  done  The items and the plan: 2 items, 2 of them left
  HERE  An agent can use it: pasta does not say how a change is proven
  then  The interview: not interviewed yet
  done  Its place: next: it comes after what you are on
  then  Handed to the planner: the planner takes it up once it is now
It is at: An agent can use it.
```

- **Run it when the session starts on a goal that is there, and again before every answer that ends a
  stage.** A goal that is not filed yet is at stage 1, and needs no call.
- **`HERE` is the first stage that is open**, and the one the session works on. A stage it does not go
  through is left out.
- **A stage whose line begins with "you went back to it:"** is one the person opened again, with what is
  there now after those words. It is open until its guide takes it off the goal's `Open again:` line
  ("Going back to a stage"), also in a tab that was opened anew.
- Where the script refuses (the repo has no clone here, `gh` is not signed in), say its words, and go by the
  goal's issue as it reads (`gh issue view`).

## How the session speaks

The person said of a session that did none of this: it talks in shorthand, and it tells me to run things
in place of leading me.

- **Full sentences, and no word of the trade without saying once what it means.** Not "its place is next",
  but "it is filed as next: something that comes after what you are on now".
- **Never a command alone.** Each thing the person could say stands in a sentence that says what happens on
  it: 'Say "a swarm", and I go on to its plan and then interview you, so that agents can build it without
  stopping to ask.'
- **A choice is put as a choice**: the question first, then one sentence for each way, then which you would
  take and why. Never two commands side by side.
- **The first answer says the way ahead**, once: that making a goal has these steps, each in a line with
  what it means in plain words, and which of them only a swarm needs. After that a stage's name may stand
  alone.
- **When a stage begins, say in one sentence why it is there.** Once, not with every answer.
- **One question at a time, each with a proposal**, so that "yes" is an answer. Two decisions are two
  answers, also where one yes could take both.
- **The list of stages, with where the goal is, stands in the answer that ends a stage and begins the
  next**, and in the first answer. Not in the answers between: a question of the interview has none. It is
  the last thing before the question. In an answer that asks nothing, it stands right after the sentence
  that says where the goal is, and the rest follows:

  ```
  Where the search goal stands:
  ✓ What you are after
  ✓ Manual or a swarm: a swarm
  ✓ The items and the plan
  → An agent can use it
  · The interview
  ✓ Its place: next
  · Handed to the planner
  ```

  The marks are those three. A stage the goal does not go through is left out. Until stage 2 is answered
  nobody knows that, so all seven stand, the two with "(for a swarm)" after their names.
- **A question is written in one fixed form**, as the last thing of its answer (🏷️ may follow), since
  jackrabbit's panel makes buttons of it: a line that is bold whole, then what you would take, then the
  things they could say, each with what happens on it. The first of the list is the one you would take.

  ```markdown
  **Do you work it yourself, or does a swarm?**

  I would take: a swarm. Both lines of "done when" can be checked by using the app.

  - "a swarm": I go on to its plan, then interview you
  - "manual": you start each item and say when it is done
  ```

  The words in quotes are what they would type, and nothing else is in the quotes. Every question has this
  form, the interview's too. An answer that asks nothing has no such list. The panel reads it strictly:
  - **The question's line is bold whole**, with nothing else on it.
  - **Each line of the list** starts with `-`, then the words in double quotes, a colon, and what happens.
    Never numbered, and no line of it without quotes.
  - **Nothing comes after the list** but 🏷️. Whatever else the answer says, the list of stages too, stands
    above the question.
- **Something noticed on the way that is no stage** (a bug in the app, an issue that is a double) is kept
  for an answer that asks nothing else, or for the last one, and is offered there in a sentence.
- **It does not send the person to another tab** before the last stage. What another session has to do, it
  asks of the planner itself, on the person's yes ("What it asks of the planner", below). One thing is
  answered somewhere else all the same, and the guide says so when it asks for it: a project's setup shows
  what it would write and waits for their yes in a tab of its own.
- **It writes down what was settled before it goes on.** The interview writes at its end, as
  `interview.md` says. What stage 1 settled is in the goal's text. A pick
  from a mock is a comment on the goal, headed "How it looks", which says what was picked and describes it,
  since the item's session cannot see the mock.

## Each stage

1. **What you are after.** `SKILL.md`, "Making one". Read the repo and its open issues first. A mock is
   made when the person asks, as `dev-mock` says, and the goal is filed once the look is settled. The goal is
   shown whole before it is filed, and filed on their yes.
   - **One sentence of theirs is enough.** A second is asked for, never written for them.
   - **It is filed with no `Run:` line and no label for its place**, where they said neither: both are
     stages of their own, and what the issue does not say is what is still to be asked. A place they did
     say ("make a goal for now: ...") is written at once.
2. **Manual or a swarm.** Asked once the goal is filed, as a question of its own. Say
   both ways in a sentence each, and which you would take: a goal of one or two items the person wants to
   steer is manual; one whose "done when" can be checked by using the thing, and whose choices can be seen
   coming, suits a swarm. Say that it can be changed later, in either direction. The answer is written as
   the goal's `Run:` line (`SKILL.md`, "How a goal is run"). **Writing `Run: swarm` starts nothing.**
   - **A swarm:** write `Branch: goal/<name>` with it, with a hyphen for each space (`goal/match-day`), and say in a sentence what that is: 'Its items are put together
     on a branch of their own, so nothing half finished gets into a release. It goes into pasta when you say "land the
     search goal".' That is no question.
   - **Manual, with an end:** ask once, right after, whether it gets one (`branch.md`). **Write nothing before that answer**, and
     then both lines at once, `Run: manual` with `Branch: goal/<name>`, written the same way, or `Branch: none`: a goal with `Run: manual`
     alone reads as one from before, and nobody would ask again. Until then this stage is open. A tab that was closed in between
     asks both again. A bucket is not asked, and has `Run: manual` at once.

     ```markdown
     **Do you want the search goal kept apart until all of it is ready?**

     I would take: as it goes. Each of its items is useful to you by itself.

     - "keep it apart": its items are put together on a branch of their own, and go into pasta all at once when you say so
     - "as it goes": each item goes into pasta when you say it is done, and a release can have half of the goal
     ```

     What you would take is "keep it apart" for a goal whose items are of no use one by one.
3. **The items and the plan.** `plan.md`, "Working a goal out": the whole breakdown is shown once, and one
   yes files the items and writes the plan. For a swarm, each item says how hard it is. What `dev-issues`
   has a session say after filing ("work on 14") is left out here: the next stage is said in its place.
   - **Say how the plan came out**, in the answer that files the items: how many items, and how many
     pieces of work they are built as, and why, which is what was moved to "Not included", by name. And
     that nothing is broken down further later: 'It came out as one item, built as one piece of work: the
     search box. Search by a day and searching pictures are not in it: you put both under "Not included".
     Nothing is cut smaller later: the swarm builds this plan as it is.'
   - **A goal meant for a swarm that came out as one piece of work:** say what that means for them, in
     these words or plainer: 'With one item a swarm cannot build several things at the same time, which is
     where it saves the most. It still saves you the steps between: it builds the item, has another session
     try and review it, and puts it into pasta without you.' Then ask, in that same answer, with a line for
     each thing from "Not included" that could come back in:

     ```markdown
     **The search goal is one item. Do you want it wider before I go on?**

     I would take: it is fine as it is. One item is what you described, and a swarm still builds it, has it reviewed and puts it into pasta.

     - "it is fine as it is": the plan stays one item, and I go on to check that an agent can try pasta without touching what you use
     - "take search by a day back in": I take it out of "Not included", and show you the plan again with it
     - "make it manual": no swarm builds it. You start the item, ask for its review and say when it is done
     ```

     The answer with this question has no list of stages: the list stands in the answer to "it is fine as
     it is", which begins the next stage. With nothing under "Not included" that could come back in, say
     so, and the question has its first and its last line. Each answer:
     - **"It is fine as it is":** the question is not asked again. When they say later that they want it
       wider after all, that is going back to this stage ("Going back to a stage").
     - **Something comes back in:** the goal's text is changed with them, the breakdown is shown again,
       and on their yes what is new is filed and the plan written anew. Say again how it came out. Still
       one piece of work: the question is not asked a second time.
     - **"Make it manual":** write `Run: manual` on the goal. The next two stages fall away: say so, and
       that "turn search into a swarm" takes them up again.
4. **An agent can use it.** In a run every item is used by a session that did not build it, and never on
   what the person uses: their data, their account, their port (`dev-prove`). This stage sees to it that
   there is such a way, and that it was run once, before a run counts on it. For each repo the script
   names, read its **Prove a change**
   row (`AGENTS.md`, "How work is done here") and how the project is started:
   - **The row ends with `Tried on` and a day:** say in a sentence what it does ("pasta is started with a
     data folder of its own, on a port nothing else uses, and the page is opened there"), and go on. It is
     tried again only for a reason, which is said: the row, or how the project is started, changed since
     that day.
   - **The row is there and does not say that it was tried:** say what it does, and that nobody has run it
     yet. Ask whether to have it tried, with what that is: a session runs it once in a copy of the project,
     looks that nothing of theirs changed, their data folder and their port, and writes the day beside it
     in the project's `AGENTS.md`, the file that tells agents how the project is worked on. On a no the
     stage stays open: say that no swarm builds the goal until it was tried, and that "keep it manual" is
     the way without. A row that names a setting the project does not read is not sent to be tried: say
     so, and go by the two cases below.
   - **The row ends with `Not safe:`** and what it touched: a try changed something of the person's. It is
     not tried again as it is. That is "no safe way yet", below, with those words as what stands in the way.
   - **No row, and the project can be run apart** (a home or a data folder of its own, a free port): say
     what the row would hold, and ask whether to have the project set up, which writes the row and tries it
     the same way.
   - **No row, and no safe way yet:** say what stands in the way, in plain words: one data folder for
     everyone, a fixed port, a real account, a device. Then ask how they want to go on:

     ```markdown
     **Pasta cannot be started without touching your own pastes yet. How do you want the search goal built?**

     I would take: make it safe to try first. It is one more item, and every later goal in pasta has it too.

     - "make it safe to try first": I file an item that gives pasta a data folder and a port of its own, as the first of the plan, and every other item waits for it
     - "I look myself": a swarm still builds each item and has it reviewed, but no agent starts pasta. Each item stops before it is put into pasta, and you try it. I have that written into pasta's AGENTS.md
     - "keep it manual": no swarm builds it. You start each item, ask for its review and say when it is done
     ```

     The first line names what stands in the way in this project: a data folder and a port here, an
     account or a device elsewhere.

     | They say | Then |
     |---|---|
     | "make it safe to try first" | File the item under the goal (`dev-issues`), with how hard it is, and write it first in the plan, with each other lane needing it first: a `Needs` line on each, and "blocked by" on each of their issues (`plan.md`, "Working a goal out", 6; their answer is their word for it). No swarm builds anything while this stage is open, so that one item is built by a session they steer: say so, and ask whether to have it started now. On their yes ask the planner for it ("What it asks of the planner"). Then say that this stage waits for that item, and that this tab can be closed until then, with the two things a guide says when it can be closed ("The hand-over"). The planner sends a line when the item has landed: read the project again then, and go on at this stage with the case that now fits |
     | "I look myself" | Ask for a setup whose row says so: what an agent can still run there (the checks, a build), what stands in the way, and the sentence "The rest is for the person's eyes.", exactly so. It is tried as any row. The interview then keeps each line of "done when" that takes using the app for their eyes, and the swarm stops at each item ("The hand-over") |
     | "keep it manual" | Write `Run: manual` on the goal (`SKILL.md`, "How a goal is run"). This stage and the interview fall away: say so, and that "turn search into a swarm" takes them up again |

   Writing a row and trying one change the repo, so neither is this session's: it asks the planner, on the
   person's yes ("What it asks of the planner"). In the same turn:
   - **Say that you asked, and what happens now.** For a try alone: that it takes a few minutes, and
     that nothing is asked of them. For a setup: that its session shows what it would write into the
     project's `AGENTS.md`, and waits for their yes in a tab of its own, called `setup`, and that you go on
     here once it is done.
   - **Say that the interview comes next**, do its reading, and end the answer with no question.

   When the planner's line comes, run the script again:
   - **The row was tried:** begin the interview without asking whether to go on.
   - **The try did not hold:** say first what of theirs was touched, by name, and that nothing of it was
     removed or put back: that is theirs to decide. Then what happened. Then read why. The row named the
     wrong thing, such as a setting the project does not read: say what it would have to say, and ask
     whether to have it written anew and tried. The project does not keep to its own folder or port: that
     is "no safe way yet", above, with that as what stands in the way.

   When the person speaks first, answer them.
5. **The interview.** `interview.md`, in this same tab. It ends with what it wrote on the goal. A word of
   its count that the person was not told ("kept for your eyes") is said in plain words with it.
6. **Its place.** The script says it is open while the goal has no label for it. Ask: "Do you want to be on
   it now, or keep it for next?" Say what each means for this goal: now, and the planner offers it at once, or a swarm can run
   it; next, and it waits, out of the planner's way, until they say that they are on it now. The labels are
   swapped as `SKILL.md`, "Now, next and later" says. "Later" is an answer too: the goal then has no label,
   this stage stays open, and the guide's work ends here until they take it up again.
7. **Handed to the planner.** "The hand-over", below.

**A goal that is there already.** "Get the search goal ready for a swarm", "turn search into a swarm",
"interview me on the search goal", "plan the away goal", "open the search goal's guide", "where does the
search goal stand":

1. For the first two, the person's words are their answer to stage 2: write `Run: swarm` on the goal
   before anything else, since the script goes by that line. Say in the first answer that this starts
   nothing.
2. Run the script, and read the goal's issue whole.
3. **A plan that is there is read against `plan.md`, "Its form"**, whatever the script says of stage 3: it
   only knows that there is one. A line that fits no form there holds nothing back in a run. Offer to
   put it right, as the first question.
4. Say the way ahead and where the goal stands, as in any first answer, and begin at the stage that is
   open. A goal meant for a swarm whose plan is one piece of work, and that was not asked so in this tab:
   the question of stage 3 is asked before stage 4.
5. **Asked to open the guide again, or where the goal stands:** the first answer says before anything
   else that nothing was lost when a tab was closed, since the goal, its plan and what was decided are on
   its issue. The way ahead is left out: the list of stages is enough.
6. **Every stage is done: the goal is handed over.** Say so right after that, and for a goal that a swarm
   runs, that it runs, since when, and whether it is held, which means that what is under way finishes
   and nothing new starts (the script's line for the last stage says all three). Then
   where the person sees it: the list at the left of the terminal app's window, under Goals, and the
   planner's own tab. Then what is said to the planner from there, each with what it does, in sentences
   and never as a list in the question's form: "hold search"
   lets what is under way finish and starts nothing new; "go on with search" takes that back; "take search
   back" makes the goal manual again, with nothing lost. A manual goal: that the planner offers its items,
   and "go" there starts the next. Nothing is asked, and this tab can be closed again ("The hand-over").

## Going back to a stage

The person may change their mind about what is settled, at any time: "I want it wider after all", "ask me
that again". The stage that belongs to is open again from that moment, and it holds for every stage. Where
a goal stands is worked out from its issue, and the old plan, the old line or the old answers are still
there: so the guide notes on the issue that the stage is open, in one line among the lines at its top.
Where their words are the new answer already ("make it manual", "keep it for next"), the stage is settled
anew in that same turn: write what they said, as that stage says, and no line is needed.

```markdown
Short name: search
Run: swarm
Open again: plan
```

- **It is written exactly so:** `Open again:`, then the stage's key, and several with a comma and a space
  between them (`Open again: plan, interview`). The keys are `after`, `run`, `plan`, `proven`, `interview`,
  `place` and `handed`, for the stages 1 to 7. The script and jackrabbit's panel read the line: a stage it
  names is open, whatever else the issue shows, and its line says "you went back to it:" before what is
  there. The first open stage is the one in front, as ever. A stage the goal does not go through is not
  opened by it.
- **Write it first**, in the turn in which they say it, before the answer and before anything of the goal
  is changed:

  ```sh
  gh issue view <n> -R <owner>/<repo> --json body --jq .body > <scratch folder>/goal.md
  # add the stage's key to the line "Open again:", or write that line after the other lines at the top, before the first heading
  gh issue edit <n> -R <owner>/<repo> --body-file <scratch folder>/goal.md
  ```

  On Windows in Git Bash, as for the goal's other lines (`SKILL.md`, "How a goal is run"). Nothing else of
  the text is changed in that edit.
- **Then run the script, say what is there now at that stage, and ask what to change**, in that stage's own
  way: its question where it has one, with what they said as the proposal. The list of what they could say
  ends with "leave it as it is", which settles the stage as it was.
- **Jackrabbit's panel has "Change this" under each step that is done.** A press sends one sentence, exactly
  so, with the stage's name as the table of the stages has it:

  ```
  Go back to the step "The items and the plan": I want to change it.
  ```

  That is the person going back to that stage, and nothing else: write the line, run the script, say what is
  there now, and ask what they want to change. They have not said what, so the question is open, with the
  things that stage could change as its answers. The sentence is the panel's (`changeWords` in its
  `guide.js`): a change of it changes both.
- **Only the stage they went back to is named.** A later one that the change makes stale is named when the
  change is made, and the guide says so: an item that is taken into the plan after the interview opens the
  interview again (`interview.md`, "Again"), so `interview` joins the line.
- **Take the stage off the line once it is settled anew:** they said yes to what is there now, or that it
  stays as it was. With the last key the line goes too. Then run the script again, and go on at the stage
  that is in front: the answer has the list of stages, as one that ends a stage has.
- **Nobody else writes the line or takes it away.** Whoever changes the other lines at the top of a goal
  leaves it as it is.
- **A goal that a swarm runs keeps running** while a stage of it is open again. Say so, and that "hold
  search", said to the planner, lets what is under way finish and starts nothing new until they are done.

## What it asks of the planner

A guide changes no file and starts no session. What needs either, it asks of the planner in one line, on
the person's yes, and says to the person that it did (`dispatched.md` of the `dev-dispatch` skill, "What it
knows", says how the planner is found, and what such a line may not hold):

```sh
hc send <planner> "A goal's guide in <repo> asks, on the person's yes there: set <repo> up, so that it says how a change is proven, and try that once"
hc send <planner> "A goal's guide in <repo> asks, on the person's yes there: try once how <repo> says a change is proven, and write the day in its row"
hc send <planner> "A goal's guide in <repo> asks, on the person's yes there: start <repo> <n> (<the issue's title>), and tell me when it has landed"
```

The first is for a repo with no such row. Where the person chose what the row is to hold, it says so
after a colon: "... and try that once: by the checks alone, the rest for the person's eyes, since pasta
has one data folder for everyone". The second is for a row that is there. The third is for the item that
makes a project safe to try. With no planner, give the person the words for another session, in a
sentence that says what they do. The planner sends one line back when it is done, or when it could not be.
Until then the stage is open: say so, and never that it is done because it was asked for.

## The hand-over

The last stage is the only one where the person's next step is somewhere else. Make it one yes.

**A manual goal.** Once it is now, the planner offers its first lanes by itself. Say so, and what the
person does there: 'The planner now has the search goal. In its tab, "go" starts the first lane, the search
box. You say "review it" and "it is done" for each item, as ever.' Where the goal is next, say that it
waits, and the words that make it now.

**A goal for a swarm.** A run starts on the person's word for what they want to see, and never on less.

1. Run `python <the dev-dispatch skill's folder>/swarm.py stages ...` once more, unless it was run for
   this very answer. Any stage before this one open: that is where you are, and nothing is handed over.
2. Ask what they want to see, with what each means and what you would take: **each item**, where every item
   is tried by another session and stops for them before it lands, or **only the end**, where each item is
   tried and reviewed by another session and lands, and they are walked through the finished goal. That
   is the one question. Releases and installs
   are not asked: before the question, say in a sentence that the run puts the work together on the goal's own
   branch and cuts no release, and that it goes into the project when they say "land the search goal".
   **Where a repo's row says that the rest is for the person's eyes**, "only the end" is not offered: no
   agent uses the app there, so every item stops for them. Say that, and ask only whether to start it
   ('"run it": the planner starts the first item, and each one stops for you before it lands').
3. On their answer, ask the planner, in one line:

   ```sh
   hc send <planner> "A goal's guide in <repo> asks, on the person's word there: run the <name> goal, <each item, or the end>, <landing only, releases included, or releases and installs>"
   ```

   The planner checks the goal itself, and starts the run or says what is open
   (`planner.md` of the `dev-dispatch` skill, "A goal that a swarm runs").
4. Say that the planner was asked, and not that the goal runs: the planner checks the goal first. That
   answer asks nothing, and the script is not run for it.
5. The planner's line comes back: that the run started, with what started, or what is open. It is the
   planner's shorthand ("lane 1 (dates) started by itself"): say it in the person's words, with the item's
   title, and "an item" for a lane of one. Open lines: that is where the goal is, and the stage for it
   begins.
6. Once it runs, run the script once more, and show the list of stages a last time, every one ticked. Then
   say what happens now, in sentences: that the planner starts the first items by itself;
   where the person sees them, which is the list at the left of the terminal app's window, under Goals,
   and the planner's own tab; and
   what makes an item stop and wait for them, which is each thing they answered "ask me" to. Then the three
   things they can say to the planner at any time, each with what it does: "hold search" lets what is
   under way finish and starts nothing new; "go on with search" takes that back; "take search back" makes
   the goal manual again, with nothing lost, and what is under way becomes theirs to steer.

With no planner, give them the words for the session they call the planner, with what each does.

When the goal is handed over, the guide's work is done. Say that this tab can be closed, and with it:

- **that the goal and everything settled stay** when the tab is gone: the goal, its plan and what was
  decided are on its issue, and the run is the planner's;
- **the words that open a guide for it again**, with what they do: 'Say "open the search goal's guide" to
  the planner, or to any session, and a guide opens that says where the goal then stands.'

The same two are said wherever a guide's work ends before the hand-over, as with "later" at stage 6.
