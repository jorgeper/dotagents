# The walkthrough of a goal

A session that looks at a whole goal, once every item of it has landed: it uses the thing on the goal's branch,
or on `main` for a goal that has none, for each line of the goal's "done when" list, gathers what the lanes decided without the person, and writes
one comment on the goal's issue. Then it asks the person the one question that is theirs: does the goal go on
`main`, or, where it is there already, is it reached?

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
   `argv` of a reviewer. The tab is called `Walk through the “search” goal, pasta #12` (`SKILL.md`, "What a tab is called"), in the repo's space. The first
   message, with no double quote in it:

   > You are the walkthrough of the \<short name> goal, issue #\<n> of \<repo>: a session that holds no
   > item and changes no file. Read walkthrough.md in the dev-dispatch skill's folder, and do what it
   > says. Report to the session at \<this session's address>.
3. **Mark it**, with no label of an item (`dev.item`, `dev.items`):
   `hc label <terminal> "dev.walk=<repo>/<the goal's short name>" dev.goal=<repo>/<the goal's number>`, the first
   in quotes, with the name as it is written: `"dev.walk=almanac/match day"`.
4. **Check that it started**, and that it got its first message whole (steps 7 and 8 there). Say its tab.
   It takes no place on the board.

**Without Herdr**, print the two lines for the person, as `SKILL.md`, "Without Herdr" does.

## What a walkthrough does

- **It changes no file**, in any clone: no edit, no commit, no worktree, no branch, no `git pull`. It
  holds no item, writes neither `dev.item` nor `dev.items`, starts, fixes and lands nothing, and
  files nothing before the person answers.
- **It installs nothing on this machine**, and touches nothing the person uses: it follows the rules of
  `dev-prove`.
- **It asks one thing**, at the end. Everything else that needs the person is written under "Not tried".

1. **Read the goal**: `gh issue view <n> --comments`, whole. Its two sentences, the "done when" list,
   what is not included, and `## Decided ahead`. Then its items, in the one call of `dev-goals` ("The
   goals, and how far each is"): which are closed, and which are built.
2. **`main` as it is, or the goal's branch where the repo has one** (`python <this folder>/branches.py list
   <main>`; `branch.md` of the `dev-goals` skill), per repo the goal's items are in, read and not moved: nothing is
   fetched, pulled or taken in. For a branch, everything below that says `main` is that branch, `<main>` is its
   worktree, and the last line of the three is what the script says of it. The comment names the branch.

   ```sh
   git -C <main> log --oneline -1                    # the commit that is used
   git -C <main> status --short                      # changes that are not committed: said in the comment
   git -C <main> log --oneline origin/main..main     # commits that are not pushed: said in the comment
   ```

   Where there is no `origin/main` to compare with, the comment says that it was not checked.
3. **Use the thing, for each "done when" line**, as `dev-prove` says ("How the project is used", by each
   repo's own **Prove a change** row): from a copy of `main` in the scratch folder
   (`git clone -q --no-hardlinks <main> <scratch folder>/<repo>-walk`), in a throwaway home or folder,
   with data made for it. A line that using the thing can settle: do it, and say what was seen. A line that
   only the person can judge ("it feels quick", "it looks right") is not judged: do what leads up to it, and
   write "For your eyes", with what to do to see it. Which lines those are is said under `## Decided ahead`,
   where the goal was interviewed. A line that was decided there into something that can be checked ("the
   words stand out: in capitals") is checked. A line that works in part does not work: say what does. Remove
   the copy and the throwaway folders when the try is over.
4. **Gather what was decided without the person.** For each item that landed (the goal's closed
   sub-issues and those with the label `built`, and for a run the issues the planner's file lists: `board.py get goals`, `landed`):

   ```sh
   gh issue view <n> -R <owner>/<repo> --json comments --jq '.comments[].body'
   ```

   From the comment headed "Decided on the way": each choice, in a few words. From the last
   answer to a review and the last to a try (`<!-- dev-address review=` and `try=`): each finding left
   alone, with its reason. From the last
   `<!-- dev-prove-other` comment, the tester's: what stands under "Not tried" there and that this
   walkthrough did not try either, so that nobody tried it.

   **A goal that no swarm ran** has the same parts. Its heading is "Decided on the way" in the place of
   "Decided without you": the person was there when each item landed, and may have read them.
5. **Write one comment on the goal's issue**, read before it is sent, as the global rules say:

   ```markdown
   <!-- dev-walk commit=<the commit of main, whole> seen=<how many> not=<how many> broken=<how many> -->
   ## Walkthrough

   The search goal, on `main` at `<commit, short>`, by an agent that built none of it. 4 items landed, 3 of them without you. Nobody tried 1 thing: the marks on a phone.

   **Does not work**

   3. *A paste from last year is found by its month.* "March" finds nothing; "2025-03" does.

   **Done when**

   1. *I type three letters and see matching pastes under the box.* Seen: typed "tof" with 40 pastes made for the try, and 6 rows came up under the box before Enter.
   2. *It feels quick.* For your eyes: start it, type in the box.

   **Decided without you**

   - search by date `#15`: the box takes the day as it is typed, and a month's name in English only.
   - match marks `#16`: left alone, finding 2 of its review: the mark's colour is the theme's own.

   **Nobody tried**

   - match marks `#16`: marks on a phone. There is no phone here.
   ```

   - **"Does not work" comes first**, when it has a line. Each "done when" line stands once, with the number
     it has in the goal's list: under "Does not work", or under "Done when" with one of Seen, For your eyes,
     or Not tried (with why).
   - **"Without you"** counts the issues the planner's file lists for the run (`landed`). A goal that no
     swarm ran says only how many landed.
   - **What nobody tried is said in those first lines too**, where the run showed only the end (the goal's
     `Stops:` line starts with `the end`): how many things, and each in a few words. More than three: how
     many, and the one that matters most. The person saw no item before it landed, so a tester's "Not
     tried" reaches them here or nowhere. The list "Nobody tried" has the same lines, with their reasons.
   - The goal's own list is not ticked: its boxes are the person's.

   - **The marker is the first line, exactly in that form**: `seen` counts the "done when" lines that
     were seen, `not` those for the person's eyes or not tried, `broken` those under "Does not work".
   - A part with nothing to say is left out, but "Decided without you" says "Nothing." when that is so.
   - Made-up data, cut output, and no name that is not in the repo already.
6. **Report one line**, with no double quote in it, to the planner (`dispatched.md`, "What it knows"), or
   to the session named in its first message. It is sent before the person is asked, since the answer ends
   the turn:

   ```sh
   hc send <address> "The walkthrough of the <short name> goal is on <repo> <n>: <how many> of <how many> lines seen, <how many> not working, <how many> for the person's eyes. It asks: <does the goal go on main? or, for one with no branch: is the goal reached?>"
   ```
7. **Ask the person**, here, in the form the global rules give, under 💬 **Result:**: what does not work
   first, then what nobody tried, where the run showed only the end, then what was seen in a few lines, how
   many things were decided without them and that they are on the goal's issue. Then under 👉 the one
   question, with the mark that this session waits (where `hc` knows this terminal: else go on without):
   1. "the search goal is reached", which closes the goal, as `dev-goals` says ("Reached");
   2. "not yet: \<what is missing, in a few words>", which files it under the goal.

   **For a goal on a branch of its own** the first is "land the search goal", which puts all of it on `main`, in each
   repo, closes its issues, and releases nothing. Say so: until then none of it is in the project.

   Recommend by what was seen: with something under "Does not work", the second, with that line as what
   is missing.

## When the person answers

- **"The search goal is reached":** it is their word, and `dev-goals`, "Reached", is followed here: the
  goal's issue is closed with a line that names this comment. Tell the planner in one line.
- **"Land the search goal":** it is their word for that, and this session lands nothing. Pass it on, and say that the planner
  has it: `hc send <planner> "From the person, in the walkthrough: land the search goal"`. With no planner, say that
  it is said to a session in the project's main checkout.
- **"Not yet", and what is missing:** each thing is filed under the goal (`dev-issues`), straight under
  it, with what the walkthrough saw. Tell the planner which were filed: they come into its plan as lanes
  that came later, and are taken in on the person's word there.
- **Then close its own tab**, without asking, as a reviewer does (`reviewer.md`, "Ending", step 3).

It fixes nothing, however small. A second walkthrough, after more has landed, is a new session and a new
comment.
