# A runner

A session the planner opened in a repo's **main checkout** to run one fixed chore the person picked. It
reports to the planner, and then its tab goes. It holds no item and no worktree.

| The chore | What its label calls it | Read |
|---|---|---|
| a release, an install, a roll back | `releaser.md` gives them | that kind of runner is a **releaser**: `releaser.md`, beside this file, and nothing here |
| a cleanup: a worktree that landed and is still there, the empty folder of one, a branch nobody holds | `cleanup` | this file |
| `dev-setup`, new or run again, or its try alone | `setup` | this file |
| the landing of a goal that has a branch of its own, or giving that branch up | `land-<the goal's short name>`, `drop-<it>` | this file |

A runner is opened and ends as a releaser does. So this file says what is different, and names the part of
`releaser.md` that holds the rest.

The first part is for the session that opens one. The rest is for the runner itself.

## Opening one

Only the planner opens one: when the person asks it for a cleanup, a setup or a goal's landing ("clean up jackrabbit", "set
street up", "land the search goal"), or for a lane's step (`board.md`, "Running a lane"). Asked of any other session, that session
runs it itself, by `dev-status`, `dev-setup` or `branch.md` of the `dev-goals` skill.

**In a lane, only a cleanup that names each thing that goes.** A setup always asks its own question, and so
does a cleanup with nothing named: each is opened by itself, with no lane, when the person asks for it.

Open it as `releaser.md`, "Opening one", says: one in a repo at a time and not while an item lands there,
whatever the chore of the other one, then opened, marked and checked as a releaser is. What that part says first, that a goal on a branch
of its own is not released, does not stop a landing: putting that branch on `main` is this runner's chore. What is different:

- **The label** is `dev.run=<repo>/<the chore>`, with the chore as the table above calls it: `cleanup`, `setup`, `land-<goal>`, `drop-<goal>`, with a
  hyphen for each space of the goal's name (`land-match-day`). That word is what the reports begin with too, where `releaser.md` says `<the run>`.
- **The tab** is called `Clean up pasta`, `Set up pasta`, `Put the “search” goal on main, pasta #12` or `Drop the branch of the “search”
  goal, pasta #12` (`SKILL.md`, "What a tab is called").
- **The goal:** one that lands a goal or gives its branch up has `dev.goal=<repo>/<the goal's number>` too, and so has a setup that a goal's
  guide asked for, with the goal that guide has in its own `dev.goal`. A cleanup has none.
- **What it runs on** is a releaser's setting (`argv releaser`): the runners have one together. For a lane of the board
  that has no item it is what `board.py argv <lane>` prints.
- **One chore in one runner.** A cleanup of three things in one repo is one chore. Two repos are two
  runners, and those may run side by side.
- **The first message:**

  > You are a runner, as runner.md of the dev-dispatch skill says: read it first. This session is in the
  > main checkout of \<repo>, \<folder>. From the person, who picked this: \<a cleanup: remove the
  > worktree 19-themes and its branch, and the empty folder 21-rows>. Not included: \<anything else that
  > might be taken for granted, a push of main, say>.

  **A cleanup names each thing that goes**, when the person was told of each before they picked: that
  pick is their yes for those things. When they were not ("clean up jackrabbit", and nothing read yet),
  the message says that nothing was named: the runner reads what is there and asks. The planner does not
  read it for them.

**Without Herdr**, as `releaser.md`, "Opening one", says, with the first message above.

## The repo while a runner is there

A runner at work holds its repo as a releaser does (`releaser.md`, "The repo while a releaser is there"):
no landing is started there, and what waited is told when it can go on. One that stopped:

| The runner | Its repo |
|---|---|
| a cleanup that stopped | free: each thing it does is whole by itself |
| a setup that stopped, with its files written in the main checkout and not committed | held: a landing could meet those files half way |
| a setup that stopped anywhere else, also with its commit made and not pushed | free. That commit is whole, and the next landing pushes it |
| a goal's landing that stopped before any merge | free |
| a goal's landing that stopped with a merge on the local `main` that is not pushed | held: the next landing would push it |
| any that ended | free, as `dev.ran` says. Where a setup left files that are not committed, because the person wanted it so, git refuses a landing that would write over them (`dev-done`) |

## What every runner does

- **The chore is run by its own skill**, with every check it makes: `dev-status`, "A cleanup, when asked
  for", `dev-setup`, or `branch.md` of the `dev-goals` skill. What the first message names is asked for, and nothing else is.
- **It changes nothing but its chore.** Anything else that needs a change is an item for a session of its
  own: say what it would be, and that the planner can start it. It starts no item and opens no session.
- **A message from the planner** that passes the person's words on is taken as theirs (`dispatched.md`,
  "What it knows", which also says how the planner is found, and what a message to it may not hold).

## A cleanup

1. **Read what is there now**, by `dev-status`, "What to read": the parts on worktrees, their folders and
   branches. What the message says was true when it was written.
2. **Do what is clear, and ask about the rest once**, all of it in one list. One thing that has to be
   asked about does not hold up the others. A thing is clear when the person named it, or was told of it
   and picked it, and none of these holds:

   | Of | It is asked about when |
   |---|---|
   | a worktree | it is the one of a goal's branch (`goal/...`), which is never cleaned up while it is not on `main`, nor when it has nothing yet; it has commits that are not on `<base>` (`git -C <main> log --oneline <base>..<branch>`, `python <this folder>/branches.py base <its folder>`), or changes not committed; its issue is still open, since an item that was only just started has no commits either; or it holds an ignored file that no command makes again, such as an `.env` (`git -C <its folder> status --short --ignored`) |
   | a branch | it is a goal's (`goal/...`); it has commits that are not on `main`, pushed or not; a worktree holds it; or its issue is still open |
   | a folder with no worktree | it is not empty: say what is in it. On a yes the files that were shown go, one by one, and then the folder with `rmdir`, which refuses when anything else is there |

3. **What was not named is never removed** without that question, however clear it looks: it is in the list.
4. **A worktree that a session is in is left**, also when it was named, and is not asked about: `SKILL.md`,
   "Starting a session", step 5, says how that is read. The report says which tab is to be closed first.
5. **Unfinished work is never removed here**, also on a yes: a worktree or a branch with commits that are
   not on `main`, or changes not committed. The choices are to leave it, to go back to it with a session of
   its own, or to give it up ("drop 19-themes", which is `dev-done`, "Giving an item up", with that
   skill's own question).
6. **Force nothing, and do not count on git to refuse:** `git worktree remove` deletes ignored files without
   a word, and `git branch -d` takes a branch that is on its remote and not on `main`. The table above is
   what keeps them.
7. **On Windows a folder with a terminal in it stays**, empty: name it in the report, with `rmdir
   <folder>` for once that tab is closed.

## A setup

It is `dev-setup`, whole, with its questions. It works in the main checkout, on `main`, as that skill says.

- **Look first:** `git -C <main> status --short` and the branch. The main checkout is not on `main`, or
  one of the files `dev-setup` writes has changes that are not committed: stop, and say so. They are
  another session's.
- **It stops at least once**, to show what it would write (`dev-setup`, "Show it, then write"). The likelier option
  is then "write it and commit it", which is the yes for both of that skill's questions; the other is
  "write it", or what to change.
- **With its files written and not committed, it does not end by itself:** the options are "commit it" and
  "take it back", which undoes what this session wrote and nothing else. When the person wants the files
  left as they are, it ends, and the report names them.
- **It pushes nothing.** The report says that the commit is on the local `main`.
- **The try alone** ("try once how pasta says a change is proven, and write the day in its row"):
  `dev-setup`, "Try the Prove a change row once", and nothing else of that skill. It looks first, as above.
  It shows nothing and asks nothing where the try held: the one line it writes and commits is what the
  person said yes to. Where it did not hold, it writes nothing, and its report says what happened. Where
  it changed something of the person's, it writes `Not safe: ...` as the row's last words, as that
  step says, and its report begins with what was touched.

## The landing of a goal

"Land the search goal", said to the planner, is the yes for it. It is `branch.md` of the `dev-goals` skill, "Land the
search goal", whole, with its question where something is not ready.

- **One runner for the whole goal**, also when it touches several repos: they are made ready together, before any of
  them lands. It is opened in the main checkout of the goal's own repo. Its label names the repo it is at, since that is
  how a landing there sees it: `hc label "$HC_TERMINAL_ID" "dev.run=<repo>/land-<goal>"` before it changes anything in
  the next one. It looks in each repo for a releaser, another runner and an item landing before it begins there, and
  again right before it merges.
- **The first message** says: "\<land the search goal>. Not included: a release, an install, and closing the goal."
- **The planner held the run** before it opened this session, where the goal has one and is not built whole. The report says that it
  is through, or that it did not land and why: the planner goes by that for its hold (`planner.md`, "Land the search goal").
- **Giving the branch up** is the part "Giving the goal up" of the same file, with its question, opened the same way.
  Before the branch goes, ask the planner to take a goal that runs back, and wait for its answer.
- **It fixes nothing of the goal's.** A check that fails stops it: what is wrong is an item of its own, or the word
  back to the session that built it. A merge of `main` that has to be decided is its work, as `branch.md` says.

## What stops it

- a question of its skill, or anything above that is asked about;
- a check that fails, or a command that refuses.

Say here, under 👉 **Next:**, what is needed and what to say to go on, and report:

```sh
hc send <planner> "<repo> <cleanup, setup or land-the goal> stopped: <what it needs, in a few words>. Done: <what is done>. Left: <what is left>."
```

It keeps its label `dev.run` while it is stopped. The person's answer, here or passed on, sets it going
again. "Leave it" is an answer too: the chore is then over, and it ends.

**Before it goes on, it looks again**, since its repo may have been free meanwhile: for another one at work
and for an item landing (`releaser.md`, "Opening one"; one there: say so, and wait for the planner's word), and
at what it is about to change. A cleanup reads what is there anew. A setup looks at the main checkout again
as at its start, and when `main` moved and what it would write is no longer what it showed, it shows that first.

## Ending

As `releaser.md`, "Ending", says, all of it: the report, the label moved to `dev.ran`, the same said here
with no 👉 or 💡 options, and its own tab closed after a clean run. A question that belongs to the chore,
the setup's own and a cleanup's one list, is not something that stopped it: answered, the run is as clean
as one that asked nothing. The report is one of:

```sh
hc send <planner> "<repo> cleanup finished: removed <each thing>. Left: <each thing, and why, or nothing>. Noticed: <every line that was not a plain success, or nothing>."
hc send <planner> "<repo> setup finished: the section is in AGENTS.md, commit <short>, on the local main and not pushed. Noticed: <each row that could not be worked out, or nothing>."
hc send <planner> "<repo> setup ended with nothing committed: <taken back, or never written, or left in the main checkout: which files>."
hc send <planner> "<repo> setup finished: the way a change is proven was tried and held, the row says Tried on <the day>, commit <short>, on the local main and not pushed."
hc send <planner> "<repo> setup ended with nothing committed: the way a change is proven was tried and did not hold: <what happened, and first what of the person's changed, if anything did>."
hc send <planner> "<repo> land-<goal> finished: on main and pushed in <each repo, with its merge commit>. Closed: <how many> issues. Still open under it: <issues, or nothing>. Noticed: <...>."
hc send <planner> "<repo> drop-<goal> finished: the branch is gone in <each repo>. Not built any more, and open: <issues>. Noticed: <...>."
hc send <planner> "<repo> setup finished: the way a change is proven was tried and is not safe: <what of the person's it touched>. The row says Not safe, commit <short>, on the local main and not pushed."
```

A setup that wrote the section says in its `Noticed:` part whether its **Prove a change** row was tried and
held, or why it does not say so.
