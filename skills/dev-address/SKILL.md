---
name: dev-address
description: Use in a repo set up for the dev skills when the person asks to deal with what a review found, or with what a tester could not make work ("address", "address the review", "address the comments", "address 1 and 3", "fix what the review found", "fix what the tester found", "leave 2 alone"). Reads the newest review on the item's issue, and the newest try by a tester, checks each finding, fixes the real ones in the worktree and answers on the issue. Not for reviewing (dev-review), and not for landing (dev-done).
---

# Addressing a review

`dev-review` writes a review on an item's issue as numbered findings. This skill takes the newest
one, decides finding by finding whether it is real, fixes the real ones in the item's worktree, and writes
on the issue what became of each. What a tester could not make work (`dev-prove`) is dealt with in the
same way.

The issue is the record. The person reads the outcome in the conversation, never on GitHub.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for this (`address` in
   `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the dev skills and offer `dev-setup`. On a no, stop.
3. **Know where you are**, from git and not from memory:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # <main>, the main checkout: always the first entry
   ```

   The item is the worktree the session is in, or the one named. Everything is changed there, never in the
   main checkout: when the session is not in the worktree, move into it as `dev-start` says.

## Rules

- **A finding is checked before it is acted on.** A review is sometimes wrong. Fix what is real; never
  change code only because a review said so.
- **Nothing is landed, pushed or closed.** The fixes are commits on the item's branch. The rest is
  `dev-done`, when the person says so.
- **Ask only what is the person's to decide** (below). Everything else: do it, then say what was done.

## Which findings

1. **The item's issues:** `git log --format=%B <base>..HEAD | grep -oE "Refs #[0-9]+" | sort -u`, where `<base>` is what
   `python <the dev-dispatch skill's folder>/branches.py base` prints in the worktree: `main`, or the branch of its goal.
2. **The newest review.** For each of those issues:

   ```sh
   gh issue view <n> --json comments --jq '.comments[].body'
   ```

   A review starts with the marker `<!-- dev-review commit=<commit> findings=<n> -->`; an answer to
   one starts with `<!-- dev-address review=<commit> ... -->`. Take the last review, and the last
   answer whose `review=` is that review's commit. A marker written before the skills were renamed says
   `spacemonkey-review` or `spacemonkey-address`: it counts the same.
   - **No review:** go on to step 3. With nothing there either, say so, and that `dev-review` makes a
     review. Stop.
   - **No answer yet:** every finding of the review is to be dealt with.
   - **An answer:** only the findings it marks `open`. None: say that the review is fully answered, and
     stop, unless step 3 has something.
3. **What a tester could not make work** (`dev-prove`): the newest comment on those issues that starts
   with `<!-- dev-prove-other commit=<commit> ... broken=<n> -->`. With `broken` not 0, each numbered line
   under "Does not work" there is a finding too, under that number. Not when the review of step 2 has
   those lines already, as its first findings, each marked **Tried**: then they are dealt with there, once.
   An answer to a try starts with `<!-- dev-address try=<commit> ... -->`, and is read as an answer to a
   review is: with none yet every line is to be dealt with, and otherwise only those it marks `open`.
4. **What the person said** narrows it. "Address 1 and 3": only those; the others stay `open`. "Leave 2
   alone": 2 is `left`, with "the person said to leave it" as the reason. With a review and a try both
   open, their numbers are the review's, unless they name the try ("fix what the tester found").

## Each finding

Read the code the finding is about as it is now, and the issue where the finding rests on it. Then one of:

| The finding is | Do |
|---|---|
| real | fix it |
| wrong: the code is right, or the review misread the issue | leave the code alone, and say why in one sentence |
| already fixed by a later commit | say which commit |
| real, but the person's to decide | ask (below) |

**Ask the person, once per finding, only when:**

- the fix would change what someone using the project sees or can do, or goes against what the issue asks
  for. That is a choice about the product, not a bug;
- the fix is much larger than the finding: restructuring a file to settle a small point.

Ask with what you would do and why, in the conversation, and go on with the other findings meanwhile. A
finding with no answer when the rest is done stays `open`.

A finding you think is wrong is not asked about. Leave the code alone and say why: the person can overrule
you.

**A finding marked Tried, and a line under "Does not work"**, is what a session that did not build the
item saw when it used it, with the issue alone to go by (`reviewer.md` in the `dev-dispatch` skill's
folder, "It uses the item"). It is checked by doing what that session did, not by reading the code alone, in a throwaway folder with
data made for it: nothing the person uses is touched (`dev-prove`, "Rules").
When the item does what its session meant and not what the issue says, the issue is right: fix the item.
Doing it again after the fix is part of fixing, and no proof: only a tester says that it works now.

**In a lane of a run** (the session's first message said that a swarm runs its goal) the person is not
there to be asked, and decided ahead what they could. In the place of the two points above, go by "the one
test for asking" (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane of a run"): what the goal,
what was decided ahead or the issue settles is fixed that way, what is cheap to undo and would not be
noticed is decided and written under "Decided on the way", and only what is left is asked, as a stop of
the lane.

## The fixes

- **Commits on the item's branch**, each naming its issue (`Refs #<n>`, never `Fixes` or `Closes`), one
  finding to a commit where the work allows, and the finding's number in the message ("Review, finding 2").
- **The changelog**, as `dev-start` says: a fix that only corrects something still under
  `## Unreleased` changes that line; one that a person would notice by itself gets a line.
- **Check each fix** with the **Check a change** row, where the project has one, and at the end the
  **Check before landing** row.
  Something that fails is fixed, or said.

## The answer

1. **On the issue** that holds the review, one comment:

   ```markdown
   <!-- dev-address review=<the review's commit, whole> head=<the worktree's HEAD now, whole> 1=fixed 2=left 3=open -->
   ## Review of `<the review's commit, short>` addressed

   1. Fixed in `abc1234`.
   2. Left alone: the banner is taken down by the app once the file is written, a few lines further on.
   3. Needs the person: hiding the banner when nothing is unsaved would change what the issue asks for.
   ```

   The marker is the first line, exactly in that form, with every finding of the review in it: `fixed`
   (also for one a later commit had fixed), `left`, or `open`. A second answer to the same review repeats
   the findings settled before, so the newest answer says where every finding stands.

   **What a tester could not make work** has a comment of its own, in the same form: the marker starts
   `<!-- dev-address try=<the try's commit, whole> head=<...>`, and the heading reads
   ``## Try of `<the try's commit, short>` addressed``.
2. **To the person**, the same list, one line per finding, each with what the finding was in a few words
   (they never saw the numbers of a try), and what the checks showed. This session does
   not use the fixes to prove them (`dev-prove`): where one changed more than words, say in one plain
   sentence that nobody has used the item since. Then end in the form the global rules give,
   with two of: "review it again", "have a session try it", "it is done". "Have a session try it" is the
   first, and the one recommended, when `dev-prove` has it so ("What the item's own session does").
   In a lane the person picked that names the next step, go on to that step in place of these
   options, unless a finding is `open` (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane").
