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
| 4 | An agent can use it | so that a session can check its own work without the person | each repo of its items says how a change is proven | no | yes |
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
- **When a stage begins, say in a sentence or two why it is there.** Once, not with every answer.
- **One question at a time, each with a proposal**, so that "yes" is an answer.
- **At every stop, the list of stages**, short, with where the goal is. It is the last thing before the
  question, or before 🏷️:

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

  The marks are those three. A stage the goal does not go through is left out.
- **It does not send the person to another tab** before the last stage. What another session has to do, it
  asks of the planner itself, on the person's yes ("What it asks of the planner", below).
- **It writes down what was settled before it goes on.** What stage 1 settled is in the goal's text. A pick
  from a mock is a comment on the goal, headed "How it looks", which says what was picked and describes it,
  since the item's session cannot see the mock.

## Each stage

1. **What you are after.** `SKILL.md`, "Making one". Read the repo and its open issues first. A mock is
   made when the person asks, as `dev-mock` says, and the goal is filed once the look is settled. The goal is
   shown whole before it is filed, and filed on their yes.
2. **Manual or a swarm.** Asked when the goal is shown whole, so that one yes files it with the line. Say
   both ways in a sentence each, and which you would take: a goal of one or two items the person wants to
   steer is manual; one whose "done when" can be checked by using the thing, and whose choices can be seen
   coming, suits a swarm. Say that it can be changed later, in either direction. The answer is written as
   the goal's `Run:` line (`SKILL.md`, "How a goal is run"). **Writing `Run: swarm` starts nothing.**
3. **The items and the plan.** `plan.md`, "Working a goal out": the whole breakdown is shown once, and one
   yes files the items and writes the plan. For a swarm, each item says how hard it is.
4. **An agent can use it.** For each repo the script names: read how the project is run and tried, and say
   what the missing row would hold, in a sentence. Writing it is a change to the repo, so it is not this
   session's: ask the planner, on the person's yes. While that is done, go on with the reading for stage 5.
5. **The interview.** `interview.md`, in this same tab. It ends with what it wrote on the goal.
6. **Its place.** Ask it at the latest here, when it was not said: "Do you want to be on it now, or keep it
   for next?" Say what each means for this goal: now, and the planner offers it at once, or a swarm can run
   it; next, and it waits, out of the planner's way, until they say "search now". The labels are swapped as
   `SKILL.md`, "Now, next and later" says.
7. **Handed to the planner.** "The hand-over", below.

**A goal that is there already.** "Get the search goal ready for a swarm", "turn search into a swarm",
"interview me on the search goal", "plan the away goal": run the script, say where the goal stands, and
begin at the stage that is open. For the first two, the person's words are their answer to stage 2: write
`Run: swarm`, and say that nothing is started by it.

## What it asks of the planner

A guide changes no file and starts no session. What needs either, it asks of the planner in one line, on
the person's yes, and says to the person that it did (`dispatched.md` of the `dev-dispatch` skill, "What it
knows", says how the planner is found, and what such a line may not hold):

```sh
hc send <planner> "A goal's guide in <repo> asks, on the person's yes there: set <repo> up, so that it says how a change is proven"
```

With no planner, give the person the words for another session, in a sentence that says what they do. The
planner sends one line back when it is done. Until then the stage is open: say so, and never that it is done
because it was asked for.

## The hand-over

The last stage is the only one where the person's next step is somewhere else. Make it one yes.

**A manual goal.** Once it is now, the planner offers its first lanes by itself. Say so, and what the
person does there: 'The planner now has the search goal. In its tab, "go" starts the first lane, the search
box. You say "review it" and "it is done" for each item, as ever.' Where the goal is next, say that it
waits, and the words that make it now.

**A goal for a swarm.** A run starts on the person's word for what they want to see, and never on less.

1. Run `python <the dev-dispatch skill's folder>/swarm.py stages ...` once more. Any stage open: that is
   where you are, and nothing is handed over.
2. Ask what they want to see, with what each means and what you would take: **each item**, where every item
   stops for them before it lands, or **only the end**, where each item is reviewed by another session and
   lands, and they are walked through the finished goal. And whether releases and installs are included:
   not, unless they say so.
3. On their answer, ask the planner, in one line:

   ```sh
   hc send <planner> "A goal's guide in <repo> asks, on the person's word there: run the <name> goal, <each item, or the end>, <landing only, releases included, or releases and installs>"
   ```

   The planner checks the goal itself, and starts the run or says what is open
   (`planner.md` of the `dev-dispatch` skill, "A goal that a swarm runs").
4. Say what happens now, in sentences: that the planner starts the first lanes by itself, where the person
   sees them (the list, the planner's page), what makes a lane stop and wait for them, and the three things
   they can say to the planner at any time: "hold search", "go on with search", "take search back".

With no planner, give them the words for the session they call the planner, with what each does.

When the goal is handed over, the guide's work is done. Say that this tab can be closed, and that opening a
guide for the goal again goes on from where the goal then stands.
