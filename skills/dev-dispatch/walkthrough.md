# The walkthrough of a goal

A session that looks at a whole goal, once every item of it has landed: it uses the thing on `main`, for
each line of the goal's "done when" list, gathers what the lanes decided without the person, and writes
one comment on the goal's issue. Then it asks the person the one question that is theirs: is the goal
reached?

It is the last lane of a goal that a swarm runs (`board.md`, beside this file, "A goal that a swarm
runs"), and the person can ask for one of any goal ("walk me through the search goal").

The first part is for the session that opens one. The rest is for the walkthrough itself.

## Opening one

**At the end of a run** nobody opens it by hand: the script makes the lane `walk-<goal>` when all of the
goal's plan is done, and the program that fills the run's places opens its session. A planner that does
the rounds itself (`swarm.py tick`) gets the same.

**"Walk me through the search goal"**, said to the planner or to any session, of a goal with no run:

1. **The goal**, by its short name (`dev-goals`), and its repo's main checkout,
   `<the folder in ~/.config/dev/home>/<its name>`. Not there: say so, and stop.
2. **Open it** as `SKILL.md`, "Starting a session", step 5 opens a tab, with no worktree made, with the
   `argv` of a reviewer. The tab is called `walk-<the goal's short name>`, in the repo's space. The first
   message, with no double quote in it:

   > You are the walkthrough of the \<short name> goal, issue #\<n> of \<repo>: a session that holds no
   > item and changes no file. Read walkthrough.md in the dev-dispatch skill's folder, and do what it
   > says. Report to the session at \<this session's address>.
3. **Mark it**, with no other `dev.` label: `hc label <terminal> dev.walk=<repo>/<the goal's short name>`.
4. **Check that it started**, and that it got its first message whole (steps 7 and 8 there). Say its tab.
   It takes no place on the board.

**Without Herdr**, print the two lines for the person, as `SKILL.md`, "Without Herdr" does.

## What a walkthrough does

- **It changes no file**, in any clone: no edit, no commit, no worktree, no branch, no `git pull`. It
  holds no item, writes neither `dev.item` nor `dev.items`, and starts, fixes, lands and files nothing.
- **It installs nothing on this machine**, and touches nothing the person uses: it follows the rules of
  `dev-prove`.
- **It asks one thing**, at the end. Everything else that needs the person is written under "Not tried".

1. **Read the goal**: `gh issue view <n> --comments`, whole. Its two sentences, the "done when" list,
   what is not included, and `## Decided ahead`. Then its items, in the one call of `dev-goals` ("The
   goals, and how far each is"): which are closed.
2. **`main` as it is**, per repo the goal's items are in: `git -C <main> log --oneline -1`, read and not
   moved. What is used is that commit. Something not pushed, or a main checkout with changes that are not
   committed, is said in the comment.
3. **Use the thing, for each "done when" line**, as `dev-prove` says ("How the project is used", by each
   repo's own **Prove a change** row): from a copy of `main` in the scratch folder
   (`git clone -q --no-hardlinks <main> <scratch folder>/<repo>-walk`), in a throwaway home or folder,
   with data made for it. A line an agent can check: do it, and say what was seen. A line that is for the
   person's eyes ("it feels quick") is not judged: do what leads up to it, and write it under "For your
   eyes", with what to do to see it.
4. **Gather what was decided without the person.** For each item that landed (the goal's closed
   sub-issues, and for a run the issues the planner's file lists: `board.py get goals`, `landed`):

   ```sh
   gh issue view <n> -R <owner>/<repo> --json comments --jq '.comments[].body'
   ```

   From the comment headed "Decided on the way": each choice, in a few words. From the last
   `<!-- dev-address` answer: each finding left alone, with its reason. From the `<!-- dev-prove` and
   `<!-- dev-prove-other` comments: what stands under "Not tried" in both, so that nobody tried it.
5. **Write one comment on the goal's issue**, read before it is sent, as the global rules say:

   ```markdown
   <!-- dev-walk commit=<the commit of main, whole> seen=<how many> not=<how many> broken=<how many> -->
   ## Walkthrough

   The search goal, on `main` at `<commit, short>`, by a session that built none of it. 4 items landed, 3 of them without you.

   **Done when**

   1. *I type three letters and see matching pastes under the box.* Seen: typed "tof" with 40 pastes made for the try, and 6 rows came up under the box before Enter.
   2. *It feels quick.* For your eyes: start it, type in the box.

   **Does not work**

   - *A paste from last year is found by its month.* "March" finds nothing; "2025-03" does.

   **Decided without you**

   - search by date `#15`: the box takes the day as it is typed, and a month's name in English only.
   - match marks `#16`: left alone, finding 2 of its review: the mark's colour is the theme's own.

   **Nobody tried**

   - `#16`: marks on a phone. There is no phone here.
   ```

   - **The marker is the first line, exactly in that form**: `seen` counts the "done when" lines that
     were seen, `not` those for the person's eyes or not tried, `broken` those under "Does not work".
   - **Every "done when" line is there**, in the goal's words, each with one of: Seen, For your eyes, Not
     tried (with why), or under "Does not work".
   - A part with nothing to say is left out, but "Decided without you" says "Nothing." when that is so.
   - Made-up data, cut output, and no name that is not in the repo already.
6. **Ask the person**, here, in the form the global rules give: what was seen in a few lines, what does
   not work first, how many things were decided without them and that they are on the goal's issue. Then
   under 👉 the one question, with the mark that this session waits:
   1. "the search goal is reached", which closes the goal, as `dev-goals` says ("Reached");
   2. "not yet: ...", with what is missing, which is filed under the goal.

   Recommend by what was seen: with something under "Does not work", the second.
7. **Report one line**, with no double quote in it, to the planner (`dispatched.md`, "What it knows"), or
   to the session named in its first message:

   ```sh
   hc send <address> "The walkthrough of the <short name> goal is on <repo> <n>: <how many> of <how many> lines seen, <how many> do not work, <how many> for the person's eyes. It asks: is the goal reached?"
   ```

## When the person answers

- **"The search goal is reached":** it is their word, and `dev-goals`, "Reached", is followed here: the
  goal's issue is closed with a line that names this comment. Tell the planner in one line.
- **"Not yet", and what is missing:** each thing is filed under the goal (`dev-issues`), straight under
  it, with what the walkthrough saw. Tell the planner which were filed: they come into its plan as lanes
  that came later, and are taken in on the person's word there.
- **Then close its own tab**, without asking, as a reviewer does (`reviewer.md`, "Ending", step 3).

It fixes nothing, however small. A second walkthrough, after more has landed, is a new session and a new
comment.
