# A runner

A session the planner opened in a repo's **main checkout** to run one fixed chore the person picked. It
reports to the planner, and then its tab goes. It holds no item and no worktree.

| The chore | Its label and its tab | Read |
|---|---|---|
| a release, an install, a roll back | `releaser.md` gives them | that kind of runner is a **releaser**: `releaser.md`, beside this file, and nothing here |
| a cleanup: a worktree that landed and is still there, the empty folder of one, a branch nobody holds | `cleanup` | this file |
| `dev-setup`, new or run again | `setup` | this file |

A runner is opened and ends as a releaser does. So this file says what is different, and names the part of
`releaser.md` that holds the rest.

The first part is for the session that opens one. The rest is for the runner itself.

## Opening one

Only the planner opens one: for a lane's step (`board.md`, "Running a lane"), or when the person asks the
planner for a cleanup or a setup with no board ("clean up jackrabbit", "set street up"). Asked of any
other session, that session runs it itself, by `dev-status` or `dev-setup`.

Open it as `releaser.md`, "Opening one", says, steps 1, 3, 4 and 5: the same look for one that is at work
or stopped, whatever its chore, and for an item that is landing. What is different:

- **The tab** is called `cleanup` or `setup`, and the label is `dev.run=<repo>/cleanup` or
  `dev.run=<repo>/setup`.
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

## What every runner does

- **The chore is run by its own skill**, with every check it makes: `dev-status`, "A cleanup, when asked
  for", or `dev-setup`. What the first message names is asked for, and nothing else is.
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
   | a worktree | it has commits that are not on `main` (`git -C <main> log --oneline main..<branch>`), or changes not committed; its issue is still open, since an item that was only just started has no commits either; a session is in it (`SKILL.md`, "Starting a session", step 5, says how that is read); or it holds an ignored file that no command makes again, such as an `.env` |
   | a branch | it has commits that are not on `main`, pushed or not; a worktree holds it; or its issue is still open |
   | a folder with no worktree | it is not empty: say what is in it. Only `rmdir` removes one |

3. **What was not named is never removed**, however clear it looks: it is in the list that is asked about.
4. **Force nothing**, also on a yes: `git worktree remove` and `git branch -d` refuse what would be lost.
   Commits that are not on `main` are an unfinished item: the choices are to leave it, to go back to it
   with a session of its own, or to give it up ("drop 19-themes", which is `dev-done`, "Giving an item
   up", and that skill's own question). Never offer to delete it as part of the cleanup.
5. **On Windows a folder with a terminal in it stays**, empty: name it in the report, with `rmdir
   <folder>` for once that tab is closed.

## A setup

It is `dev-setup`, whole, with its questions. It works in the main checkout, on `main`, as that skill says.

- **Look first:** `git -C <main> status --short` and the branch. The main checkout is not on `main`, or
  one of the files `dev-setup` writes has changes that are not committed: stop, and say so. They are
  another session's.
- **It stops at least once**, to show what it would write (`dev-setup`, "Show it, then write"). The likelier option
  is then "write it and commit it", which is the yes for both of that skill's questions; the other is
  "write it", or what to change.
- **It pushes nothing.** The report says that the commit is on the local `main`.

## What stops it

- a question of its skill, or anything above that is asked about;
- a check that fails, or a command that refuses.

Say here, under 👉 **Next:**, what is needed and what to say to go on, and report:

```sh
hc send <planner> "<repo> <cleanup or setup> stopped: <what it needs, in a few words>. Done: <what is done>. Left: <what is left>."
```

It keeps its label `dev.run` while it is stopped. The person's answer, here or passed on, sets it going
again. "Leave it" is an answer too: the chore is then over, and it ends.

## Ending

As `releaser.md`, "Ending", says, all of it: the report, the label moved to `dev.ran`, the same said here
with no 👉 or 💡 options, and its own tab closed after a clean run. The report is one of:

```sh
hc send <planner> "<repo> cleanup finished: removed <each thing>. Left: <each thing, and why, or nothing>. Noticed: <every line that was not a plain success, or nothing>."
hc send <planner> "<repo> setup finished: the section is in AGENTS.md, commit <short>, on the local main and not pushed. Noticed: <each row that could not be worked out, or nothing>."
```
