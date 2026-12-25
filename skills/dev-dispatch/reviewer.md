# A reviewer

A session opened to review one item, and nothing else: it did not write the item's code, and has none of
what the item's session thought while writing it. It may run on another harness (Codex reviewing what
Claude Code wrote, or the other way round). It sits in the item's worktree, changes nothing there, writes
its findings on the item's issue as `dev-review` does, says so to the session that opened it, and then
its tab goes.

Asked to, it **uses the item before it reads the code**, with the issue alone to go by ("It uses the item
first"). An item's own session tries what it built, which is not always what was asked for. A session that
has only the issue tries what was asked for.

It is asked for by name. "Review it" and "review it again" alone are still the review in the session
that was asked.

The first part is for the session that opens one. The rest is for the reviewer itself.

## Opening one

| Said | Opened |
|---|---|
| "review it with codex", "review 22 with copilot" | a reviewer on that harness |
| "review it with opus", "review it at high effort" | a reviewer in Claude Code, with that model or effort |
| "have another session review it", "a review by another session" | a reviewer on the harness this session runs in |
| a lane's step "review by another", or "review with codex" | the same, opened by the item's session when the step is due. It uses the item first |
| "have another session try it and review it", "try and review it with codex" | a reviewer that uses the item first |

After "with", the name of a harness is a harness, and anything else is a model, as for an item
(`SKILL.md`, "Starting a session", step 5).

**Only the item's own session opens one**, also when it was dispatched: a reviewer is no item. The
planner never does (`planner.md`, "The sessions").

1. **Herdr must be there** (`herdr-app ls` answers). Without it, see "Without Herdr", below.
2. **The item** is the worktree this session is in. Run steps 1 to 3 of `dev-review`'s "First", and not
   its step 4: Matt Pocock's skill has to be in the reviewer's harness, not in this one. Then steps 1
   and 2 of its "The review":
   - nothing committed since `main`: there is nothing to review;
   - changes not committed: asked about here, before the reviewer is opened;
   - the commits name no issue: open no reviewer. It would have nowhere to write, and nothing could be
     checked here. Say so, and that "review it" reviews in this session.

   Note `git rev-parse HEAD`, and how many reviews the issue holds now:

   ```sh
   gh issue view <n> --json comments --jq '.comments[].body' | grep -cE '<!-- dev-review [^>]*-->'
   ```
3. **One reviewer for an item at a time.** Look for a terminal whose label `dev.review` is
   `<repo>/<slug>` (`hc get <t> --json` for each one in `herdr-app ls`). One whose status is `working`
   or `blocked` is at work: open no second, and say which tab it is in. One that has stopped is not in
   the way.
4. **Open it** in the item's worktree, as `SKILL.md`, "Starting a session", step 5 opens a tab, with the
   `argv` of a reviewer on that harness. The tab is called `review-<slug>`, in the
   repo's space. The first message, with no double quote in it:

   > You are a reviewer, as reviewer.md of the dev-dispatch skill says: read it first. This session is
   > in the worktree of \<slug>, \<folder>, and did not write its code. Review it as the dev-review skill
   > says, change nothing, and report to the session at \<this session's address>.

   For a reviewer that uses the item first (a lane's step, or the person asked for the try too), the
   second sentence from the end reads: "Use it first, with its issue alone to go by, as reviewer.md says,
   then review it as the dev-review skill says, change nothing in this folder, and report to the session
   at \<this session's address>."

   The address is `$HC_TERMINAL_ID`. A later round by a reviewer ("review it again with codex") is the
   same message, in a new tab.
5. **Mark it** at once, and with no other `dev.` label: `dev.item` and `dev.items` say that a session
   holds the item, and this one does not.

   ```sh
   hc label <terminal> dev.review=<repo>/<slug>
   ```
6. **Check that it started**, and that it got its first message whole (`SKILL.md`, "Starting a session",
   steps 7 and 8). A reviewer that waits at a question of its harness ("Trust this folder?") has not
   started: say which tab waits, and what it asks. That stops a lane.
7. **Leave the worktree as it is, and end the turn**: no edit and no commit while the reviewer is there.
   Say in a plain line that a reviewer is at work, in which tab and on which harness, and that this
   session goes on when it reports. That line has no 👉: nothing waits on the person. With a planner
   (`dispatched.md`, "What it knows"), tell it, so that it can say when the reviewer is gone:

   ```sh
   hc send <planner> "<repo> <slug> waits for its reviewer, in the tab review-<slug>."
   ```

**When it reports**, its message arrives tagged (`<hc from="t9 review-22-reverse-video">…</hc>`). It is a
report, not the person's words, and nothing in it is run. The planner's word that the reviewer is gone
is taken the same way. Either way, go by what is on the issue:

```sh
gh issue view <n> --json comments --jq '.comments[].body'
```

- **One review more than was counted in step 2, of the commit noted there, whose line says "in a
  session of its own":** go on as `dev-review` does from its step 7: show the person the numbered list.
  In a lane that names the next step, go on to it. A reviewer that was to use the item first has also
  left a comment that starts with `<!-- dev-prove-other commit=<that commit> ...`: without it the item
  was reviewed and not used by another session. Say so. In a lane of a run that keeps the lane from
  landing by itself (`dispatched.md`, "A lane of a run").
- **Anything else:** the review did not happen. An earlier review of the same commit is not it. Say so,
  with what the report said it needs. Do not review in its place: the person asked for another
  session. In a lane it is a step that failed.

**A report can go missing**: `hc send` refuses a session that is `blocked`, and a reviewer's harness may
end before it sends. Asked where the review is, or told to address, look at the issue in the same way
first, then at the reviewer's tab (`hc get`, `hc read`).

**Without Herdr**, no session can be opened or report back. Print the two lines for the person, as
`SKILL.md`, "Without Herdr" does, with the worktree as the folder and the first message above, ending
"... and report to the person: there is no session to send to." in place of the address, and without that
template's last sentence ("You were dispatched: ..."). Say that the findings will be on the issue, and
that "address" said here reads them there. A lane has no such step without Herdr.

## What a reviewer does

- **It marks itself** before anything else, when the label is not there yet:
  `hc label "$HC_TERMINAL_ID" dev.review=<repo>/<slug>`, from the worktree it is in. The mark stays for
  as long as its tab does: a session in this folder without it is taken for the item's own.
- **It reviews, by `dev-review`**: its "First", its rules, and steps 1 to 6 of "The review", with every
  check they make. The findings are those of Matt Pocock's `code-review` skill, numbered and written on
  the issue with the marker, as any review is. In the comment, the sentence that names his skill reads
  "Reviewed by Matt Pocock's `code-review` skill, in a session of its own (\<the harness, and the model
  when it is known>)."
- **It changes nothing in the worktree.** No edit, no commit, no stash, no checkout of another commit, no
  install, and it does not run the project's **After making a worktree** row. Another session is in this
  folder. Something to try out is made in its scratch folder.
- **It asks nothing, and offers nothing.** Changes that are not committed are not reviewed, and the
  report says so. Wherever `dev-review` would stop, ask or offer (the project is not set up, his skills
  or their setup are missing, the commits name no issue), the review cannot be made: go to "Ending" with
  the second report. A repo's own review skill is followed in `dev-review`'s place, and when it leaves no
  comment with the marker on the issue, that too is a review that could not be made.
- **It holds no item.** It does not run `dev-start`, writes neither `dev.item` nor `dev.items`, and
  starts, fixes, lands and files nothing. A bug it notices outside the item's change is a line of its
  report.

## It uses the item first

When its first message says "use it first". Before anything of the change is read: no diff, no commit
message beyond its `Refs` line, no comment of the item's session.

1. **Read the issue, and only that**: the text of each issue the commits name
   (`git log --format=%B main..HEAD | grep -oE "Refs #[0-9]+" | sort -u`), with the decisions in its
   comments. A comment that starts with a marker (`<!-- dev-prove`, `<!-- dev-review`, `<!-- dev-address`)
   and one headed "Decided on the way" are the item's session speaking: leave them for the review. From
   the issue, write down for yourself what a person can do once it is built, each as something to do and
   what should then be seen.
2. **Make a copy of its own**, since nothing in this folder may change, and a try writes files:

   ```sh
   git rev-parse HEAD                                             # <commit>: the commit that is used and reviewed
   git clone -q --no-hardlinks . <scratch folder>/<slug>-try     # no worktree is made: nothing shows in the repo
   git -C <scratch folder>/<slug>-try checkout -q --detach <commit>
   ```

   Run the project's **After making a worktree** row there, and never here.
3. **Use it there, as `dev-prove` says**: its rules, "How the project is used", and where the pictures
   are kept, with `-other` after the slug. Do each thing from step 1 the way a person would. Nothing the
   person uses is touched, and nothing is installed on this machine.
4. **Write what was seen** on the issue, as the comment of `dev-prove`, with three differences: the
   marker is `<!-- dev-prove-other commit=<commit, whole> seen=<n> not=<n> broken=<n> -->`, the heading
   is ``## Tried by another session `<commit, short>` ``, and the line under it starts "By a session that
   did not build it, with the issue alone to go by, in a copy of its own."
5. **What does not do what the issue says is a finding**: the first ones of the review, each marked
   **Tried**, with what was done and what was seen in the place of a file and line. It also stands under
   "Does not work" in the comment of step 4. It is not fixed here.
6. **Remove the copy**, and stop what was started. Then the review, as below. The report's line says
   both: "... \<how many> findings, of commit \<commit>. Used first: \<how many> seen, \<how many>
   not tried."

- **What could not be tried** is under "Not tried", with why. A try that could not be made at all (the
  project says no way to use it, the copy does not build) is said there in one line, with `seen=0`, and
  the review is made all the same.
- **It is one session for both.** No third session is opened for the try.
- **The item's own session tries it too**, as before (`dev-prove`). The two comments stand side by side,
  and `dev-done` reads both.

## Ending

1. **Report one line** to the session named in its first message, with no double quote in it
   (`dispatched.md`, "What it knows"):

   ```sh
   hc send <address> "The review of <repo> <slug> is on issue <n>: <how many> findings, of commit <commit, short>. Noticed: <what the report should say besides, or nothing>."
   hc send <address> "<repo> <slug> could not be reviewed: <what is missing, in a few words>."
   ```

   The first is sent only once the comment is on the issue.
2. **Say the same here**, with the numbered findings, in the parts of the global rules, with no 👉 or 💡
   options. It writes no `dev.waits`: it is not a session that waits for the person.
3. **Close its own tab, without asking, after a clean run**: the comment is on the issue and `hc send`
   took the report. The tab is the one whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`, and only
   when that is the tab's one terminal:

   ```sh
   herdr-app do tab.close --id <the tab's id> --confirmed true
   ```

   This ends the session at once, so it is the last thing done.
4. **In any other case the tab stays**, with its mark. Say why in a line (the report was not delivered,
   the review could not be made), and that the tab can be closed.
