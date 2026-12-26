# A releaser

A session the planner opened in a repo's **main checkout** to run one thing the person picked: a release,
an install, or a release and then its install. It reports to the planner, and then its tab goes. It holds
no item and no worktree. It is one kind of **runner**: the others run a cleanup or a setup, and
`runner.md`, beside this file, has them.

The first part is for the session that opens one. The rest is for the releaser itself.

## Opening one

**No release of a goal that is still on a branch of its own**: a release is a tag on `main`, and the goal is not there. Its release
waits for "land the search goal" (`branch.md` of the `dev-goals` skill).

Only the planner opens one: for a lane's step (`board.md`, "Running a lane"), or when the person asks the
planner for a release, an install or a roll back with no board. Asked of any other session, that session
runs it itself, by `dev-release`, `dev-install` or `spacemonkey-install`.

1. **One in a repo at a time, and not while an item lands there.** Look for a terminal whose label
   `dev.run` starts with `<repo>/` (`hc get <t> --json` for each one in `herdr-app ls`), and for a session
   of that repo that is at its landing.
   - A releaser or another runner at work, or an item landing: wait for it, and say so.
   - One that stopped: open no second one. What it needs is the person's to answer, or to drop ("The
     repo while a releaser is there", below).
2. **What goes in one.** A release and the install of it, in one repo, are one releaser. An install alone
   is one too. Installs of several apps are a releaser each: the next is opened only when the last one's
   install was checked.
3. **Open it** in the main checkout, as `SKILL.md`, "Starting a session", step 5 opens a tab, with no
   worktree made, and with the `argv` of a releaser, or for a lane of the board that has no item what
   `board.py argv <lane>` prints. The tab is called `Release pasta 0.34.0` (`Release pasta` when no version was named), or for an install alone
   `Install pasta 0.34.0`, `Install the newest release of pasta` or `Install pasta from main`, or `Roll pasta back` (`SKILL.md`, "What a
   tab is called"). The first message:

   > You are a releaser, as releaser.md of the dev-dispatch skill says: read it first. This session is in
   > the main checkout of \<repo>, \<folder>. From the person, who picked these steps: \<release 0.34.0,
   > then install that release>, in that order. Not included: \<an install, or anything else that might be
   > taken for granted>.

   When the person named no version, the message says so: the releaser works it out and asks, and then
   writes it in its label and its tab's name ("What the releaser does").
4. **Mark it**, and never with `dev.item`, which says that a session holds a worktree:

   ```sh
   hc label <terminal> dev.run=<repo>/<the run> dev.planner=<the planner's address>
   hc label <terminal> dev.goal=<the goal's repo>/<its number>     # only for a release or an install that is a goal's: its lane has the goal
   ```

   `<the run>` is one word, here and in every report below: `release-<version>` (`release` when no version was named), `install-<version>`,
   `install-release` or `install-main` for an install alone, or `rollback`. It is no tab's name.
5. **Check that it started**, and that it got its first message whole (`SKILL.md`, "Starting a session",
   steps 7 and 8), and say so in a line.

**Without Herdr**, print the two lines for the person, as `SKILL.md`, "Without Herdr" does, with the main
checkout as the folder, the first message above, and a releaser's model and effort. Leave out that
template's last sentence ("You were dispatched: ..."): it is how a session knows that it holds an item.

## The repo while a releaser is there

A releaser **holds its repo** while it is at work, and no landing is started there then. A lane whose next
step is to land there waits, and so does "it is done" for an item there: say that the release is running,
and pass the word on once it has ended. An item may be started and built meanwhile.

An item's session may have been given "land" with its other steps before the releaser was opened. It looks
for itself before it lands (`dispatched.md`, "A lane"), and reports that it waits. Once the releaser has
ended, or stopped in a way that leaves the repo free, tell it, and nothing waits on the person:

```sh
hc send <t> "Nothing holds <repo> any more: land, as the person picked."
```

| The releaser | Its repo |
|---|---|
| is at work (its status is `working`, or `blocked` at a question of its harness) | held |
| stopped, with its release commit on the local `main` and not pushed (`git -C <main> log origin/main..main`) | held: a landing would push half a release |
| was cut off by a restart (`planner.md`, "After a restart") | held, until it went on and ended, or the person drops it: nothing says how far it came |
| stopped anywhere else, at a check that failed, say | free: the fix can land. Then it is told to go on, on the person's word, and starts over from the checks |
| ended, with its tab still open | free: its label is `dev.ran`, and no longer `dev.run` |

**The person drops what a stopped one has left** ("forget the release"): pass that on. It ends as "Ending"
says, with what was done and what was not.

## What the releaser does

- **Each step is run by its own skill, in order, with every check it makes:** `dev-release`, then
  `dev-install` or `spacemonkey-install`. The steps in the first message are asked for, and no other is.
  They count as a bundle the person picked, also when there is one: when the version works out as the one
  named, say it and why, and go on without waiting for a yes.
- **It says its version once that is settled**, when its label does not have it: it was opened as `release`,
  with no version named, or the person said yes to another version than the one there. As soon as
  they said yes, and before a file is edited or the project's own command is run, it writes the version in
  both its label and its tab's name, without a `v`, and says nothing about it:

  ```sh
  hc label "$HC_TERMINAL_ID" dev.run=<repo>/release-<version>
  herdr-app do tab.rename --id <the tab's id> --name 'Release <repo> <version>'
  ```

  The tab is the one whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`. Until then jackrabbit's list
  says "no version yet" on its row. `<the run>`, in the reports and in `dev.ran` below, is
  `release-<version>` from then on, also when one of the two could not be changed: that holds up nothing.
  An install's name stays as it is.
- **It changes nothing but the release.** Its one commit is the release commit. Bringing the main
  checkout's packages up to date, as `dev-release` does before the checks, changes no tracked file. A
  check that fails, or anything else that needs a change, is an item for a session of its own: say what it would be, and that
  the planner can start it. It starts no item and opens no session.
- **`main` may move under it:** the person can land something by hand. Note the commit before the checks
  (`git rev-parse HEAD`), and read it again once they pass, before the changelog or any other file is
  edited, or before the project's own release command is run. When it is another one, start `dev-release` over from its refusals
  and the version: what was checked is not what would be released.
- **A message from the planner** that passes the person's words on ("From the person: ...") is taken as
  theirs, as in `dispatched.md`, "What it knows". The same place says how the planner is found, and what
  a message to it may not hold.

## What stops it

- a check that fails, or a refusal of the skill or of the project's command;
- the packages of the main checkout: an install that fails or leaves a file behind, or a row that may
  rewrite the lockfile (`dev-release`, "The main checkout's packages");
- no version named, or one that works out different from the one picked;
- a push that is refused, or a step after the tag that fails;
- an install's plan that shows a first install, a change to the data's tables, or anything else the skill
  asks about; a roll back, which always asks;
- an install's plan that shows another item's worktree installed, when the first message does not say that
  this item's try ends by it (`dev-install`, "Another item's try"): the report says whose try it is, and
  since when.

No later step is run. Say here, under 👉 **Next:**, what is needed and what to say to go on, and report:

```sh
hc send <planner> "<repo> <the run> stopped at <the step>: <what it needs, in a few words>. Done: <steps>. Left: <steps>."
```

The person's answer, here or passed on, sets it going again to the end of the steps, with no second
question for the ones they picked. When `main` moved while it was stopped, before the release was made, it
starts `dev-release` over. When they drop the steps that are left, go to "Ending": the tab stays.

## Ending

1. **Report one line to the planner**, with the parts that apply:

   ```sh
   hc send <planner> "<repo> <the run> finished: released <version>, <the link>. Installed: <what is now>, before it <what was>. Noticed: <every line that was not a plain success, or nothing>."
   ```
2. **Move the mark**, in one call, with what `dev.run` said:

   ```sh
   hc label "$HC_TERMINAL_ID" dev.run= dev.ran=<repo>/<the run>
   ```

   A tab that stays open is then not taken for one at work, and still says what it was: jackrabbit's list
   gives it a Close button by that label. One that stopped keeps `dev.run`, and has no such button: it
   still has steps to do, and may hold a half-made release. When the person drops those steps, it has
   ended, and moves the mark.
3. **Say the same here**, in the parts of the global rules, with no 👉 or 💡 options.
4. **Close its own tab, without asking, after a clean run**: every step done, nothing stopped it on the
   way, nothing to put under "Noticed", and `hc send` took the report. The tab is the one whose terminal
   is `$HC_TERMINAL_ID` in `herdr-app ls`, and only when that is the tab's one terminal:

   ```sh
   herdr-app do tab.close --id <the tab's id> --confirmed true
   ```

   This ends the session at once, so it is the last thing done.
5. **In any other case the tab stays.** Say why in a line (the report was not delivered, say), and offer
   to close it.

**Asked for more in a tab that has ended** ("install it too"): it is at work again. Look first for another
one in this repo, and for an item landing ("Opening one", step 1), then move the mark back before anything
is run: `hc label "$HC_TERMINAL_ID" dev.ran= dev.run=<repo>/<the run>`.
