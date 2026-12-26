# The interview

In manual work the person decides as the work goes. A swarm makes those decisions for them, so it needs the
ones that are theirs **before** it starts. The interview gets them: it makes the goal's "done when" list
exact, and settles the choices that can be seen coming. What it writes is what each session of the run goes
by, in place of asking.

Asked for with "interview me on the search goal", and offered by the planner when "run the search goal"
finds the goal not ready. A manual goal can be interviewed too: its sessions then ask less.

**Who does it.** The goal's guide (`guide.md` of the `dev-dispatch` skill), in its own tab: the interview is
one of the goal's stages (`stages.md`, beside this file), and comes after its plan. The planner opens a
guide for the goal when there is none. Any other session that is asked does it itself, by this text, and
changes no file while it does. It is a talk: no parts in the answers, and the mark that the session waits
is written before each answer that ends with a question (`thinker.md`, "It marks a question": where `hc`
does not know this terminal, go on without).

## Read first, and ask nothing that this answers

1. **The goal:** its issue, whole. What the person is after, "done when", "not included", what was decided
   ahead before, its plan.
2. **Each item of the plan:** its issue with its comments.
3. **The code each lane would change:** enough to see where a session would have to choose. Read, and run
   nothing that changes anything.
4. **How a change is proven in each repo:** the **Prove a change** row of its `AGENTS.md`. That is what a
   session can use, and so what it can check.

What the goal, the plan, an item's issue or the thing as it already behaves settles is not asked. One
exception: a line of the "done when" list that cannot be checked as it stands is the person's own line. When
an item's issue says how, that is the proposal, and it is still asked.

Before the first question, make the whole list of what you would ask, in the order below. It is what is
counted, and what is dealt with on "enough".

## How it is asked

- **One question at a time.** Never a list of them, and never two in one answer.
- **Each comes with what you would choose, and why in a few words**, so that "yes" is an answer.
- **Each is written in the form `stages.md` gives** ("How the session speaks"): the question in bold,
  "I would take: ...", then the list of what they could say. In the interview that list is always these
  four, each with what it does for this very question: "yes", "you decide", "ask me then", "enough".
- **With the first question, say how many there are**, as a count, and the four ways to answer, "enough"
  among them: that it ends the interview at any point, and what then happens to what was not asked.
- **The person answers in one of three ways**:

  | They say | In a run |
  |---|---|
  | which one ("as I type") | the lane's session does that, and does not ask |
  | "you decide" | its session decides, and writes it on the issue under "Decided on the way" |
  | "ask me", "ask me then" | its session stops there and asks. It is a stop they know of ahead |

- **"Ask me" has a price, said when they say it**: that lane stops there in a run, and so does every lane
  that waits for it. Name them ("then find by day stops there, and match marks waits behind it").
- **Say how far it is** with every fifth question: how many are left after it, as a count, and that
  "enough" ends it.
- **"Enough" ends it** at any point. A question that got "enough" for its answer was not asked. Of what was not asked, a choice that is costly to undo is kept for the
  person, as if they had said "ask me", and one they would only notice is left to the agents, as if they had
  said "you decide". Say which were kept, and what each stops.

## What is asked, in this order

1. **What "done" means.** Take each line of the "done when" list, and ask of it: could a session check
   this by using the thing, the way that repo's row says, with data it makes up?
   - **Yes:** nothing is asked. "I type three letters and the note is on the screen within a second" can
     be checked.
   - **Not as it stands** ("search is fast", "it feels right"): propose words that can be checked, and ask.
     On their yes the line is changed on the goal, in their words, tidied and no more.
   - **Not by a session at all** (a phone, a printer, a feel): say so, and that it is kept for their eyes.
     It stays as it is, and is written down as theirs to look at (below).
   - **A line that is how it is built**, or "its issues are closed", is no "done when" line: say so, and
     propose what a person would see in its place.
2. **What is not included.** One question, and only when something a session could take for granted is
   not named: "Search in pictures: in, or out?"
3. **The choices that can be seen coming.** Only the ones a session would stop for, which is "The one test
   for asking" (`dispatched.md` of the `dev-dispatch` skill, "A lane of a run"):
   - it is **costly to undo**: data that is changed or deleted, something that is sent or published, a
     format that others read, what a release carries; or
   - the person **would notice it** when they use the thing, and nothing settles it: not the goal, not the
     plan, not the issue, nor how the thing already behaves. How a box behaves, what a word on the screen
     is, what happens on a mistake.

   **The costly ones come first**, of every lane: someone who says "enough" after three has then answered
   what matters most. After them the others, lane by lane, in the plan's order. A question that hangs on
   one they kept ("ask me") is kept with it, and not asked: it is said in the same line as the one it hangs
   on, and is not counted by itself.

**Not asked:** what is cheap to undo and what they would not notice. A name in the code, where a function
lives, which of two libraries when the repo already has one, how a test is laid out. A session decides
those, as it does today. Asking them is twenty questions for each lane, and the person stops answering.

**How many.** As many as there are of the kind above, and no more. A goal of five lanes that comes to more
than fifteen is asking too much: look again at which of them the person would really notice.

## Where it is written

When the last question is answered, or on "enough". Read each text for secrets and personal data before it
leaves, as the global rules say.

1. **On the goal's issue**, in a section `## Decided ahead`, after "Not included" and before `## Plan`. It
   is written whole each time, in the place of the one that is there. Its first line is the mark the
   planner's script reads, then a line for each thing:

   ```markdown
   ## Decided ahead

   <!-- dev-interview at=2026-12-25 done-when=2 agent=1 eyes=1 decided=2 agents=1 kept=1 -->

   - **Done when, line 2** is for my eyes: no session has a phone.
   - **the search box**: search starts as I type, not on Enter.
   - **dates**: it knows the months and "yesterday".
   - **the list's order**: you decide.
   - **the shared parser**: ask me before Kiln is released.
   ```

   | In the mark | It counts |
   |---|---|
   | `at` | the day of the interview |
   | `done-when` | the lines of the "done when" list as it now is, all of them |
   | `agent`, `eyes` | how many of those a session can check, and how many are for the person's eyes. Together they are `done-when` |
   | `decided`, `agents`, `kept` | the choices: decided by the person, left to the agents ("you decide"), kept for the person ("ask me"). Together they are the section's lines, without those on a "done when" line |

   - **The name in bold** is the lane's, as the plan has it, both names for what holds for two lanes
     ("**find, marks**"), or "the whole goal".
   - **The lines are in the person's voice**: "I" is the person and "you" is the agent that reads it. A yes
     to a proposal is written as what was proposed.
   - **A line that is kept for the person holds the words "ask me"**, and one left to the agents "you
     decide": the sessions and the planner look for those words.
   - **A "done when" line that changed** is changed in its own section, in the same edit. A choice that came
     with it ("in capitals, with no colour") is a line here too, under its lane.
   - **What they said is not included** is a new line of `## Not included`, in the same edit. It is not
     counted in the mark.
   - Read the goal's text right before it is written, since an interview takes a while:
     `gh issue edit <n> -R <owner>/<repo> --body-file <a file in the scratch folder>`.
2. **On each item's issue, as one comment** headed "Decided ahead", since that is what its session reads:
   the lines for its lane, and the ones for the whole goal. An item with none gets no comment
   (`gh issue comment <n> -R <owner>/<repo> --body-file <a file in the scratch folder>`). After a later
   interview it gets a new comment with all of its lines: its session goes by the newest.

   ```markdown
   ## Decided ahead

   For the run of the search goal (`almanac #12`), on 25 December 2026:

   - Search starts as I type, not on Enter.
   - The list's order: you decide.
   ```
3. **Say** what was written, as a count ("2 lines of 'done when' made exact, 1 kept for your eyes, 1 line
   added to 'not included', 5 choices: 3 decided, 1 left to the agents, 1 kept for you"), then each thing
   that is kept for them, with the lane that stops there and what waits behind it. Then where the goal
   stands and its next stage, as `stages.md` says: its place, when that was not said, and the hand-over to
   the planner. Where the planner's file has the goal (`board.py get goals` names it),
   `python <the dev-dispatch skill's folder>/swarm.py ready "<its short name>"` also works the checklist out
   and writes it in the planner's file, for the page, and nothing else there. A goal that is now by its
   label and not in that file yet is left to the planner. The interview starts no run.

## Again

A goal is interviewed again when its "done when" list changed, or an issue was taken into its plan. The
script notices the first when the list has another number of lines than the mark says, and nothing else: a
line that was rewritten, and an issue that was taken in, are the planner's and the person's to notice. Ask
only what is new, keep what was decided, and write the section and its mark anew.

## What it cannot do

It settles what can be seen coming. What nobody saw is still asked in the run, by the same test: the
better the interview, the fewer of those. An issue that is taken in later was not in it.
