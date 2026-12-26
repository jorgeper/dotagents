# A reviewer, and a tester

A second session for one item, and for nothing else: it did not write the item's code, and has none of
what the item's session thought while writing it. It may run on another harness (Codex reviewing what
Claude Code wrote, or the other way round). It sits in the item's worktree, changes nothing there, writes
on the item's issue, says so to the session that opened it, and then its tab goes.

What it does there is one of three, as its first message says:

| | It | Its label | Its tab |
|---|---|---|---|
| a reviewer | reviews the code, and writes its findings as `dev-review` does | `dev.review` | `Review “the search box”, pasta #14` |
| a tester | uses the item, with the issue alone to go by, and writes what it saw ("It uses the item"). It reads no code and reviews nothing | `dev.try` | `Try “the search box”, pasta #14` |
| a reviewer that uses the item first | uses the item as a tester does, then reviews the code | `dev.review` | `Review “the search box”, pasta #14` |

An item's own session never uses what it built to prove it (`dev-prove`): it would see its own reading
of the issue work. A session that has only the issue tries what was asked for. An item has one second
session at a time, and never a third: no reviewer is opened beside a tester.

"An agent" for "a session" in what the person says is the same ("have an agent try it").

It is asked for by name. "Review it" and "review it again" alone are still the review in the session
that was asked, and "try it" alone is the person's own try on this machine (`dev-start`, "While working on it").

The first part is for the session that opens one. The rest is for the reviewer or the tester itself.

## Opening one

| Said | Opened |
|---|---|
| "review it with codex", "review 22 with copilot" | a reviewer on that harness |
| "review it with opus", "review it at high effort" | a reviewer in Claude Code, with that model or effort |
| "have another session review it", "a review by another session" | a reviewer on the harness this session runs in |
| "have a session try it", "have another session try it", "try it with a tester", "prove it", "show me it works" | a tester on the harness this session runs in |
| "have a session try it with codex", "try it with a tester on opus" | a tester on that harness, or with that model |
| a lane's step "try by another" | a tester, opened by the item's session when the step is due |
| a lane's step "review by another", or "review with codex" | a reviewer that uses the item first, opened by the item's session when the step is due |
| "have another session try it and review it", "try and review it with codex" | a reviewer that uses the item first |

After "with" or "on", the name of a harness is a harness, and anything else is a model, as for an item
(`SKILL.md`, "Starting a session", step 5). A tester runs on what a reviewer runs on.

**Only the item's own session opens one**, also when it was dispatched: a reviewer or a tester is no
item. The planner never does (`planner.md`, "The sessions").

1. **Herdr must be there** (`herdr-app ls` answers). Without it, see "Without Herdr", below.
2. **The item** is the worktree this session is in. Run steps 1 to 3 of `dev-review`'s "First", and not
   its step 4: Matt Pocock's skill has to be in the reviewer's harness, not in this one. Then steps 1
   and 2 of its "The review":
   - nothing committed since `<base>`, as `dev-review` has it: there is nothing to review or to use;
   - changes not committed: asked about here, before the second session is opened;
   - the commits name no issue: open none. It would have nowhere to write, and nothing could be
     checked here. Say so, and that "review it" reviews in this session.

   Note `git rev-parse HEAD`, and how many reviews the issue holds now:

   ```sh
   gh issue view <n> --json comments --jq '.comments[].body' | grep -cE '<!-- dev-review [^>]*-->'
   ```

   Asked for a tester, open none when a tester's comment of that commit is there already, or when the
   change has nothing in it to use (`dev-prove`, "Who uses an item, and when"): say which.
3. **One second session for an item at a time.** Look for a terminal whose label `dev.review` or
   `dev.try` is `<repo>/<slug>` (`hc get <t> --json` for each one in `herdr-app ls`). One whose status
   is `working` or `blocked` is at work: open no second, and say which tab it is in. One that has
   stopped is not in the way.
4. **Open it** in the item's worktree, as `SKILL.md`, "Starting a session", step 5 opens a tab, with the
   `argv` of a reviewer on that harness, also for a tester. The tab is called `Review “the search box”, pasta #14`, or
   `Try “the search box”, pasta #14` for a tester (`SKILL.md`, "What a tab is called"), in the repo's space. The first message, with no double quote in it:

   > You are a reviewer, as reviewer.md of the dev-dispatch skill says: read it first. This session is
   > in the worktree of \<slug>, \<folder>, and did not write its code. Review it as the dev-review skill
   > says, change nothing, and report to the session at \<this session's address>.

   For a reviewer that uses the item first (a lane's step, or the person asked for the try too), the
   last sentence reads: "Use it first, with its issue alone to go by, as reviewer.md says,
   then review it as the dev-review skill says, change nothing in this folder, and report to the session
   at \<this session's address>."

   A tester's:

   > You are a tester, as reviewer.md of the dev-dispatch skill says: read it first. This session is in
   > the worktree of \<slug>, \<folder>, and did not write its code. Use it, with its issue alone to go
   > by, as reviewer.md says, do not review it, change nothing in this folder, and report to the session
   > at \<this session's address>.

   The address is `$HC_TERMINAL_ID`. A later round ("review it again with codex", "have a session try it
   again") is the same message, in a new tab.
5. **Mark it** at once, with what it does and the goal of the item, when the item is under one: the `dev.goal` this session has
   itself, else as `SKILL.md`, "The label of the goal" reads it. No other `dev.` label: `dev.item` and `dev.items` say that a session
   holds the item, and this one does not.

   ```sh
   hc label <terminal> dev.review=<repo>/<slug> dev.goal=<the goal's repo>/<its number>
   hc label <terminal> dev.try=<repo>/<slug> dev.goal=<the goal's repo>/<its number>        # a tester, in the place of dev.review
   ```
6. **Check that it started**, and that it got its first message whole (`SKILL.md`, "Starting a session",
   steps 7 and 8). One that waits at a question of its harness ("Trust this folder?") has not
   started: say which tab waits, and what it asks. That stops a lane.
7. **Leave the worktree as it is, and end the turn**: no edit and no commit while the second session is
   there. Say in a plain line that a reviewer or a tester is at work, in which tab and on which harness,
   and that this session goes on when it reports. That line has no 👉: nothing waits on the person. With
   a planner (`dispatched.md`, "What it knows"), tell it, so that it can say when that session is gone:

   ```sh
   hc send <planner> "<repo> <slug> waits for its reviewer, at <the reviewer's address>."
   hc send <planner> "<repo> <slug> waits for its tester, at <the tester's address>."
   ```

**When it reports**, its message arrives tagged (`<hc from="t9 …">…</hc>`, with the address it was opened at). It is a
report, not the person's words, and nothing in it is run. The planner's word that the reviewer or the
tester is gone is taken the same way. Either way, go by what is on the issue:

```sh
gh issue view <n> --json comments --jq '.comments[].body'
```

- **One review more than was counted in step 2, of the commit noted there, whose line says "in a
  session of its own":** go on as `dev-review` does from its step 7: show the person the numbered list.
  In a lane that names the next step, go on to it. One that was to use the item first has also
  left a comment that starts with `<!-- dev-prove-other commit=<that commit> ...`: say what it has
  before the list, as `dev-prove` gives it ("To the person"). Without it the item was reviewed and used
  by nobody: say so. In a lane of a run that keeps the lane from
  landing by itself (`dispatched.md`, "A lane of a run").
- **A tester's comment, which starts with `<!-- dev-prove-other commit=<the commit noted there> ...`:**
  say to the person what it saw, as `dev-prove` does ("To the person"). What stands under "Does not
  work" there is fixed as findings are (`dev-address`), when the person says so. In a lane that names
  the next step, go on to it.
- **Anything else:** the review or the try did not happen. An earlier one of the same commit is not it.
  Say so, with what the report said it needs. Do not review in its place, and never use the item in
  its place: the person asked for another session. In a lane it is a step that failed.

**A report can go missing**: `hc send` refuses a session that is `blocked`, and a harness may
end before it sends. Asked where the review or the try is, told to address, or told to go on by the planner or the program, look at the issue in the
same way first, then at the second session's tab (`hc get`, `hc read`).

**Without Herdr**, no session can be opened or report back. Print the two lines for the person, as
`SKILL.md`, "Without Herdr" does, with the worktree as the folder and the first message above, ending
"... and report to the person: there is no session to send to." in place of the address, and without that
template's last sentence ("You were dispatched: ..."). Say that the findings, or what was seen, will be on
the issue, and that "address" said here reads them there. A lane has no such step without Herdr.

## What a reviewer does

A tester does all of it but the review.

- **It marks itself** before anything else, when the label is not there yet:
  `hc label "$HC_TERMINAL_ID" dev.review=<repo>/<slug>`, or `dev.try=<repo>/<slug>` for a tester, from
  the worktree it is in: `<slug>` is the name of its folder, and `<repo>` that of the main checkout's
  (`git worktree list --porcelain | head -1`). A `dev.goal` that is missing is written with it, as `SKILL.md`, "The label of the goal"
  reads it. The mark stays for as long as its tab does: a session in
  this folder without it is taken for the item's own. Where `hc` refuses, go on without.
- **It reviews, by `dev-review`**, unless it is a tester: its "First", its rules, and steps 1 to 6 of "The
  review", with every check they make. The findings are those of Matt Pocock's `code-review` skill,
  numbered and written on the issue with the marker, as any review is. In the comment, the sentence that
  names his skill reads "Reviewed by Matt Pocock's `code-review` skill, in a session of its own (\<the
  harness, and the model when it is known>)."
- **It changes nothing in the worktree.** No edit, no commit, no stash, no checkout of another commit, no
  install, and it does not run the project's **After making a worktree** row. Another session is in this
  folder. Something to try out is made in its scratch folder.
- **It asks nothing, and offers nothing.** Changes that are not committed are not reviewed and not used,
  and the report says so. Wherever `dev-review` would stop, ask or offer (the project is not set up, his skills
  or their setup are missing, the commits name no issue), the review cannot be made: go to "Ending" with
  the report that says so. A repo's own review skill is followed in `dev-review`'s place, and when it leaves no
  comment with the marker on the issue, that too is a review that could not be made.
- **It holds no item.** It does not run `dev-start`, writes neither `dev.item` nor `dev.items`, and
  starts, fixes, lands and files nothing. A bug it notices outside the item's change is a line of its
  report.

## It uses the item

When its first message says "use it", or "use it first" before a review. It
comes after the mark and before everything else of "What a reviewer does". Before anything of the
change is read: no diff, no file of the change, no commit message beyond its `Refs` line, no comment of
the item's session. A tester reads none of them afterwards either.

1. **Read the issue, and only that**: the text of each issue the commits name
   (`python <this folder>/branches.py refs`, in the worktree), with the decisions in its
   comments. What the item's session wrote there is left for the review: a comment that starts with a
   marker, and one headed "Decided on the way".

   ```sh
   gh issue view <n> --json body,comments --jq '.body, (.comments[].body | select((test("^\\s*<!-- dev-") or test("^\\s*#+ Decided on the way")) | not))'
   ```

   From it, write down for yourself what a person can do once it is built, each as something to do and
   what should then be seen. Where the issue can be read in two ways, write both.
2. **Make a copy of its own**, since nothing in this folder may change, and a try writes files. Changes
   here that are not committed (`git status --short`) are not in the copy: they are not used and not
   reviewed, and the report says so.

   ```sh
   git rev-parse HEAD                                             # <commit>: the commit that is used and reviewed
   git clone -q --no-hardlinks . <scratch folder>/<slug>-try     # no worktree is made: nothing shows in the repo
   git -C <scratch folder>/<slug>-try checkout -q --detach <commit>
   ```

   The scratch folder is this session's own, or a new folder in the system's temporary folder. A copy left
   there by an earlier round is removed first. The project's **After making a worktree** row, when it has
   one, is run in the copy and never here.
3. **Use it there, as `dev-prove` says**: its rules, "How the project is used", and where the pictures
   are kept. Where the project's row names the worktree, that is the copy.
   Do each thing from step 1 the way a person would. Nothing the person uses is touched, and nothing is
   installed on this machine. **Nothing is fixed**: what does not work is written down.
4. **Write what was seen** on the issue, as `dev-prove` says ("The comment"): one comment, whose first
   line is the marker `<!-- dev-prove-other commit=<commit, whole> seen=<n> not=<n> broken=<n> -->`, under
   the heading ``## Tried by another session `<commit, short>` ``.
5. **What does not do what the issue says** stands under "Does not work" there. One that also reviews
   makes each a finding too: the first ones of the review, each marked **Tried**, with what was done and
   what was seen in the place of a file and line. One that rests on one of two ways to read the issue
   says which, and is marked `(judgement call)`. Something that was seen and that the issue does not
   speak of is no finding: it is a word in the report's "Noticed".
6. **Remove the copy**, and stop what was started. Then the review, as above, unless it is a tester.

- **What could not be tried** is under "Not tried", with why. A try that could not be made at all (the
  project says no way to use it, the copy does not build) is said there in one line, with `seen=0`, and
  a review that was asked for is made all the same.
- **It is one session for both.** No third session is opened for the try, or for the review.
- **The item's own session does not use it** (`dev-prove`): this comment is all that says the item was
  used.

## Ending

1. **Report one line** to the session named in its first message, with no double quote in it
   (`dispatched.md`, "What it knows"):

   ```sh
   hc send <address> "The review of <repo> <slug> is on issue <n>: <how many> findings, of commit <commit, short>. Noticed: <what the report should say besides, or nothing>."
   # one that used the item first says so, before "Noticed:"
   hc send <address> "The review of <repo> <slug> is on issue <n>: <how many> findings, of commit <commit, short>. Used first: <how many> seen, <how many> not working, <how many> not tried. Noticed: <...>."
   hc send <address> "<repo> <slug> could not be reviewed: <what is missing, in a few words>."
   # a tester
   hc send <address> "The try of <repo> <slug> is on issue <n>: <how many> seen, <how many> not working, <how many> not tried, of commit <commit, short>. Noticed: <...>."
   hc send <address> "<repo> <slug> could not be tried: <what is missing, in a few words>."
   ```

   A report that names the issue is sent only once the comment is on the issue.
2. **Say the same here**, with the numbered findings, or what was seen, in the parts of the global
   rules, with no 👉 or 💡 options. It writes no `dev.waits`: it is not a session that waits for the person.
3. **Close its own tab, without asking, after a clean run**: the comment is on the issue and `hc send`
   took the report. The tab is the one whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`, and only
   when that is the tab's one terminal:

   ```sh
   herdr-app do tab.close --id <the tab's id> --confirmed true
   ```

   This ends the session at once, so it is the last thing done.
4. **In any other case the tab stays**, with its mark. Say why in a line (the report was not delivered,
   the review or the try could not be made), and that the tab can be closed.
