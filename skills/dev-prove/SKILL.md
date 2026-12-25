---
name: dev-prove
description: Use in a repo set up for the dev skills when an item's session has built the item and is about to stop for the person, or to land it in a lane, and when the person asks whether the item was used ("show me it works", "prove it", "did you use it yourself", "use it and tell me what you saw"). The session uses what it built, the way the person would, without touching what the person uses, and writes what it saw on the item's issue as one comment headed "Tried". Not for the person's own try on this machine ("try it" is dev-install), and not for reading the code (dev-review).
---

# Showing that an item works

A check runs the tests and a review reads the code. Neither uses the thing. So before an item comes back
to the person, its session uses what it built, the way the person would, and writes what it saw on the
item's issue. The person decides from that comment, and tries the item themselves when they want to.

The issue is the record. The person reads what was seen in the conversation, never on GitHub.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for this (`prove` in
   `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the dev skills and offer `dev-setup`. On a no, stop.
3. **Know where you are**, from git and not from memory:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # <main>, the main checkout: always the first entry
   ```

   The item is the worktree the session is in, or the one named. It is used from there. In the main
   checkout with none named, ask which item; with no worktree at all, say there is nothing to use.

## When

| The session | Tries the item |
|---|---|
| built it, in no lane, and is about to end its answer with the options "try it", "review it", "it is done" | before that answer |
| fixed a review's findings (`dev-address`), in no lane, and the fixes changed more than words | before the answer that follows |
| is in a lane the person picked | once: after the lane's last step that changes the item, before the lane stops for the person or lands (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane") |
| is asked by the person | then |

It is tried once for a commit. When the newest "Tried" comment on the item's issues is of the worktree's
`HEAD`, nothing is tried again: say what that comment says.

```sh
gh issue view <n> --json comments --jq '.comments[].body' | grep -oE '<!-- dev-prove [^>]*-->' | tail -1
git rev-parse HEAD
```

A change nothing can use is not tried: a comment in the code, a test alone, a changelog line. It gets
the comment all the same, with `seen=0 not=0 broken=0` and the one line "Nothing in it to use:" and
why, so that it is known the question was asked.

## Rules

- **The checks are not a try.** A test that passes, a typecheck, a build that ends with status 0 and a
  reading of the code are said under what was checked, never as something seen.
- **Nothing the person uses is touched.** The work is never installed on this machine, never run on the
  person's data or account, and never on a port something listens on. It runs in a throwaway home or
  folder, with data made for the try. This holds also when the **Try a change** row installs the worktree
  on this machine: that row is the person's.
- **Nothing leaves this machine but the comment.** No message is sent, nothing is published or pushed,
  and nothing is written on an issue but the "Tried" comment. What the item would send is pointed at something made for the
  try, or not tried.
- **Ask nothing.** What needs the person (a sign-in, a device, their own data, their eyes on an
  animation) is written under "Not tried", with why.
- **Say what was seen, not what should be there.** Every line under "Seen" is something this session
  did and read the result of, in this run.
- **A try is short**: what the issue asks for, done once the way the person would do it, and the one
  thing beside it most likely to have broken. Not a second test suite.
- **Stop what was started**: servers, sessions, and the throwaway folders, when the try is over.

## How the project is used

The first of these that the project has:

1. **The Prove a change row** of the table: how an agent uses work in progress here, and what to look at.
   A row that ends with `Not safe:` is not run, and nothing else here is taken in its place: a try of it
   changed something of the person's (`dev-setup`). The whole try is written under "Not tried", with those words.
2. **The Try a change row**, when it does not install on this machine and needs no person: with a port
   nothing listens on, and a throwaway folder for its data.
3. **By what the project is**, below.

| What was built | It is used by | What is seen |
|---|---|---|
| a page or a web app | starting it from the worktree on a free port, with data made for the try, and opening the page in a browser the agent drives. Then doing what the issue is about: the click, the upload, the form | a picture at a phone's width (390) and at a desktop's (1280), each one looked at, and the errors in the browser's console |
| a command line tool or a script | running the command the person would type, in a throwaway folder, with real arguments | the output, cut to the lines that matter, and the exit status |
| something installed on a machine | installing the worktree into a throwaway home (`HOME="$(mktemp -d)"`), then using what was put there | what was put where, and the output of using it |
| a skill, a rule, or other words an agent follows | a session that has not seen this one, started in a throwaway copy or repo: a subagent, or the agent's own command for one answer (`claude -p`, `codex exec`). It is given the file from the worktree, and a situation the change is about, as the person would say it. It is told to write nothing outside that folder, and to print what it would write on an issue | what that session did, step by step, and where it left what the words ask for |
| a desktop or phone app | building it and starting it, and a picture of its window where the agent can take one | the picture, looked at. Without one: that it started, and "not seen" |
| a mod of an app the person is running (the terminal, an editor) | a second copy of that app with its own settings folder, when the project's row says how to start one | as for an app. With no such way: not tried |

- **A browser the agent drives** is whatever it has: a browser tool, or a headless one the project
  already depends on. Never the person's own browser windows and sign-ins. With none, fetch the page
  (`curl`), say what came back, and write under "Not tried" that the page was not seen.
- **A picture is looked at before it is named.** Read the file: what it shows is written in words in the
  comment, since the picture itself is not on the issue. A picture that shows a secret, a private
  address or another person's data is deleted, and what it showed is said without it.
- **A session that follows a skill** shows that the words can be followed, not that an agent picks the
  skill by itself: write that under "Not tried" unless the session found the skill unaided. It also has
  this machine's installed rules and skills, from before the change. Tell it that the file from the
  worktree is the one to follow where an installed one has the same name, and say in the comment that
  the installed ones were there too.

**Something does not work**: the item does not do what its issue asks, or broke something that worked
on `main`. It is the item's own bug: fix it in the worktree, in a commit that names the issue (`Refs
#<n>`), run the **Check a change** row (**Check before landing** when there is none), and use it again,
all of it. Only the commit tried last gets a comment, with one line above "Seen" saying what the
earlier try showed and which commit fixed it; that line is counted nowhere in the marker. What cannot
be fixed without the person is written under "Does not work", first in the comment, and first in the
answer.

Something the issue does not ask for is not fixed here, however near: it is a line under "Not tried"
or, when it is a bug, one more line in the answer, offered as an issue (`dev-start`, "A bug the person
mentions in passing"). A try never makes the item larger.

## Where the pictures are kept

On this machine, outside the worktree, which is removed when the item lands:

```
~/.config/dev/tried/<repo>/<slug>/<what it shows>-<width>.png
```

`<repo>` is the name of `<main>`'s folder and `<slug>` the worktree's. Pictures of an earlier try of the
same item are replaced. Nothing is uploaded: an issue's comment names the files and says what each
shows. Never commit one to the repo.

## The comment

One comment for a try, on the issue with the lowest number of those the item's commits name
(`git log --format=%B main..HEAD | grep -oE "Refs #[0-9]+" | sort -u`). Read it before it is sent, as the
global rules say: output is cut to the lines that matter, and holds no token, no address of a private
machine and no name that is not already in the repo.

```markdown
<!-- dev-prove commit=<commit, whole> seen=<how many> not=<how many> broken=<how many> -->
## Tried `<commit, short>`

By the session that built it, from its worktree, with a throwaway folder for its data. Used as: the **Try a change** row, on port 4873.

**Seen**

1. Opened `/upload` with an empty library: the drop area and "No files yet" under it. At 390 wide the two stack, at 1280 they are side by side. Pictures: `upload-390.png`, `upload-1280.png`.
2. Dropped a 3 MB photo on it: the bar ran to the end, and the file is first in the list with its size. Nothing in the console.

**Not tried**

- Drag and drop on a phone: there is no phone here.

**Checked, not used:** `bun test`, 212 pass.

Pictures are on the machine it was tried on, in `~/.config/dev/tried/street/12-upload-page/`.
```

- **The marker is the first line, exactly in that form**: `dev-done` and the planner read it and not the
  words. `seen` counts the lines under "Seen", `not` those under "Not tried", `broken` those under
  "Does not work".
- **The heading starts with "Tried".** The line under it says who used it, where, and which way of "How
  the project is used" it was: the row's name, or what the project is ("a command line tool, run from
  the worktree").
- **"Does not work"** comes before "Seen", when it has a line. "Not tried" is always there: with nothing
  in it, the line "Nothing was left out." A part with nothing else to say is left out.
- **"Seen" is numbered**, each line what was done and then what was seen, in a sentence or two. Output
  goes under its line in a code block, ten lines at most.
- **The commits name no issue:** there is nowhere to write it. Show it to the person, and say that it
  is not recorded.

## To the person

The same, shorter, in the part of the answer it belongs to (💬 when they asked, 📣 when not): how many
things were seen and the one that matters most, everything under "Not tried", and where the pictures
are. Something that does not work is said first, and a commit the try added is said too: nobody has
read it. Then the answer goes on as the skill that sent the session here says, or, when the person
asked, ends in the form the global rules give. In a lane, go on to what the lane says next.

## A try by a session that did not build it

The item's own session tries what it built, and that is not always what was asked for: a session that
misread the issue sees its own reading work. So a reviewer can be asked to use the item first, with the
issue alone to go by (`reviewer.md` in the `dev-dispatch` skill's folder, "It uses the item first"). It
follows this file in a copy of its own, and its comment has a marker of its own,
`<!-- dev-prove-other commit=… seen=… not=… broken=… -->`, under the heading "Tried by another session".

- **It uses a copy and fixes nothing.** Where this file says that the item is used from its worktree, and
  that what does not work is fixed there, that is for the item's own session.
- **It does not stand in for this session's try**, and this session's does not stand in for it: "tried
  once for a commit" ("When") counts the marker `dev-prove` alone.
- **In a lane, the step "review by another" has it.** Outside a lane the person asks for it by name ("have
  another session try it and review it").
- **What it could not make work** comes back as a finding of the review, and is answered as findings are
  (`dev-address`).

## A later round

The item changed since it was tried: the whole try again, from the top, since a fix can break something
elsewhere. It is a new comment, of the new commit.
