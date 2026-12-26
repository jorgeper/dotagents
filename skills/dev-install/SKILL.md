---
name: dev-install
description: Use when the person asks to put a version of a project on this machine, or asks what is on it ("install it", "install the release", "install 1.4.0", "update it", "install main", "try it", "install this worktree", "install 22", "roll back", "what is installed"), in a repo whose "How work is done here" table has an Install row. Not for cutting a version (dev-release) or landing an item (dev-done). A Space Monkey app is installed by spacemonkey-install.
---

# Installing a project on this machine

Installing puts one **source** on this machine: a release, `main`, or an item's worktree. Releasing is
another step (`dev-release`): it makes a version exist and installs nothing. The process is the same in
every project and is here. How it is done is the project's own: one command, in the **Install** row of
its table.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for installing (`install` or
   `deploy` in `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **A Space Monkey app** (its `package.json` depends on `spacemonkey`) is installed by
   `spacemonkey-install`: follow that skill and stop reading this. The same when the **Install** row
   names a skill: follow the skill it names.
3. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`, and its
   **Install** row. No section: say the project is not set up for the dev skills and offer `dev-setup`.
   A section without the row: say that nothing here says how this project is installed, and offer to
   add the row (`dev-setup`, run again). On a no, stop.
4. **Know where you are**, from git and not from memory:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # <main>, the main checkout: always the first entry
   ```

## Which source

| Said | Source | The row's command runs in |
|---|---|---|
| "install the release", "update it" | the newest release | `<main>` |
| "install 1.4.0" | that release | `<main>` |
| "install main", "put main back" | what is on `main` | `<main>` |
| "try it", "install this worktree", "install 22" | the item's worktree, as it is now | that worktree (`git worktree list`) |
| "try the search goal", "install the search goal's branch" | the branch of that goal, as it is now: all of it that is built (`branch.md` of the `dev-goals` skill) | the worktree of `goal/search` (`git worktree list`), as for an item |
| "roll back" | what was installed before: "Roll back", below | `<main>` |
| "what is installed" | none: "What is installed", below | anywhere |

"Install it" with no source named: in a worktree it is the worktree, right after a release was cut it is
the release, otherwise ask.

"Try it" in a project whose **Try a change** row is not an install (it runs the work on a spare port, say)
is that row, as `dev-start` says, and not an install.

## Installing

1. **For a release, learn of new ones:** `git -C <main> fetch --tags origin`.
2. **The plan.** Run the row's command for the source with its plan flag. It changes nothing. Say in a
   few words what is installed now and what would be.
3. **Being asked to install was the yes**: go on without a question, unless the plan shows something the
   person could not have known:

   | The plan shows | Do |
   |---|---|
   | a refusal | report its words and the choices. A flag that skips a check is the person's to say |
   | something that was changed on this machine since the last install, and would be replaced | show what, and ask |
   | this item's own worktree is installed now, and another source would replace it | say that the try ends there. Ask nothing |
   | a worktree of another item is installed now, and would be replaced | "Another item's try", below |

4. **Install:** the same command, without the plan flag.
5. **What the project asks for after an install:** the rest of the row, and any section of `AGENTS.md`
   about installing (a check to run, lines to report).
6. **Report:** what was installed before and what is now, every line that is not a plain success, and
   what the person must now do. A worktree's install is a **try**: say that this machine now has work in
   progress, and that "roll back", "install the release" or "install main" ends the try.
   After a release's install: `plan.md` of the `dev-goals` skill, "Ticking a box".

## Another item's try

One checkout of a project is installed at a time. So an install over another item's worktree ends that
item's try, and the person may be in the middle of it: part of what they are looking at is gone, and they
take that for a fault of the thing they are trying. Whose try it is, is the item of the worktree the plan
names, and the command says since when it is installed.

| This install was asked | Do |
|---|---|
| by the person, in this session ("try it", "install main"), also in words the planner passed on as theirs | install, and begin the answer with it, before anything else: "This ends the try of the upload page `street #12`, installed since 14:20." |
| as a step of a lane, by a message that says that the other item's try ends by it | install: the person was told where they picked the lane. The report says that the try ended |
| as a step of a lane, also of a run's, and nothing said so | do not install. Stop there, as at any step that needs the person (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane"), and say whose try it is and since when. The person's word decides, said here or passed on |

A releaser's steps are a lane's. After such an install, where there is a planner (`dispatched.md`, "What it
knows"), tell it in one line, so that it tells the other item's session:

```sh
hc send <planner> "<repo>: <what is installed now> was installed on the person's word. The try of <the other item's slug> ended by it."
```

## Roll back

Run the row's roll back with its plan flag, and say what is installed now and what would be put back.
Roll back **only on a yes** to that, each time. When the command refuses (nothing before is known; what
was there before had changes never committed), report its words and offer "install the release" or
"install main" in its place.

## What is installed

The row's command for it. Say it in two or three lines: the source, the version or the commit, since
when, and what a roll back would put back. Mark a worktree, or changes not committed: that is work in
progress on the machine the person really uses.

## Rules

- **Only when asked, each time.** A yes for one install is not a yes for the next, and a fix made after
  a try is not installed until the person says so. A bundle the person picked that named this install is
  the ask; its plan is still read first (`dev-done`, "A bundle of steps").
- **The row's command does all of it.** Nothing is copied into place or put back by hand. When the
  command fails, report its words and the choices.
- **A releaser** (its first message said so, or its terminal has the label `dev.run`) ends as `releaser.md`
  in the `dev-dispatch` skill's folder says, with no options.
- **Any other session ends in the form the global rules give.** The options: after a try, "it is done" or "roll back", and
  one bundle in place of the second once the person tried the item or it was reviewed, "it is done, release <version>
  and install it"; after a release is installed, "work on <n>" or "file an issue for …".

## What the Install row holds

One command of the project's own, and how to ask it for each thing above. To fit, the command:

1. takes the source: the newest release, a release by its number, `main`, the checkout it is run in;
2. shows a plan for any of them, changing nothing;
3. writes down what it installed (the source, the version, the commit, and whether the checkout had
   changes not committed), and says it when asked;
4. rolls back to what was installed before.

A row as it is written:

```markdown
| Install | `bash install.sh --release` for the newest release, `--release <version>` for one, `--main` for `main`, no flag for the checkout it is run in. `--plan` with any of them shows what would change and changes nothing. `--installed` says what is installed. `--rollback` puts back what was installed before the last install |
```

A command that lacks one of the four says so in its row. What it lacks is said to the person ("this
project's install has no roll back") and never done by hand: bringing the command up to the four is a
piece of work on the project (`dev-start`).
