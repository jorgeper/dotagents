---
name: dev-prove
description: Use in a repo set up for the dev skills when the person asks for an item to be used by a session that did not build it ("have a session try it", "have another session try it", "try it with a tester", "prove it", "show me it works") or asks whether it was used ("did anyone use it"), when a session has built an item and is about to give it back or to go on in a lane, and by a tester itself. Says who uses an item, which is never the session that built it, and when, what the item's own session does in its place, and how a tester uses it, the way the person would, without touching what the person uses, with what it saw written on the item's issue as one comment headed "Tried by another session". Not for the person's own try on this machine ("try it" is dev-install), and not for reading the code (dev-review).
---

# Showing that an item works

A check runs the tests and a review reads the code. Neither uses the thing. And a session that uses what
it built sees its own reading of the issue work, which is not always what was asked for. So an item is
used by a **tester**: a second session, which did not build it and has the issue alone to go by. It uses
the item the way the person would, and writes what it saw on the item's issue. The person decides from
that comment, and tries the item themselves when they want to.

**The session that built an item never uses it to prove it**, in a lane and in a swarm either.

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

   The item is the worktree the session is in, or the one named. In the main checkout with none named,
   ask which item; with no worktree at all, say there is nothing to use.

## Who uses an item, and when

| The item | A tester uses it |
|---|---|
| is in a lane that a run started, of a goal that a swarm runs | always. The lane's step "review by another" has it: the second session uses the item, then reviews its code. A lane of a run without that step has a tester before it stops for the person (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane of a run") |
| is in a lane the person picked, in such a goal too | only when the lane names the step: "try by another" is a tester alone, and "review by another" the second session that also reviews |
| any other | when the person asks, or takes the offer |

| Said | Done |
|---|---|
| "have a session try it", "have another session try it", "try it with a tester", "prove it", "show me it works" | a tester is opened: it uses the item, and does not review it |
| "have a session try it with codex", "try it with a tester on opus" | the same, on that harness or with that model |
| "have another session try it and review it", "try and review it with codex" | one second session is opened: it uses the item, then reviews its code (`dev-review`) |
| "did anyone use it", "was it used" | nothing is opened: say what the tester's comment of this commit says. With one of an earlier commit: that, and that what changed since has not been used. With none: that nobody has used the item. Each with the offer, where one is due ("What the item's own session does", step 4) |
| "try it" | never a tester: it is the person's own try on this machine, by the **Try a change** row (`dev-start`, "While working on it") |

- **The item's own session opens the tester**, and waits for it, as `reviewer.md` in the `dev-dispatch`
  skill's folder says ("Opening one"). The planner opens none: it passes the words on.
- **An item has two sessions at a time, at most**: the one that built it, and one more, which tries,
  reviews, or does both. A review gets no session beside a tester. A new tester may follow, after a fix.
- **Once for a commit.** When a tester's comment on the item's issues is of the worktree's `HEAD`, none
  is opened: say what that comment says.

  ```sh
  gh issue view <n> --json comments --jq '.comments[].body' | grep -oE '<!-- dev-prove-other [^>]*-->' | tail -1
  git rev-parse HEAD
  ```
- **A change nothing can use gets no tester**: a comment in the code, a test alone, a changelog line.
  Asked for one, say that there is nothing in it to use, and open none. A reviewer that was to use it
  first is opened all the same, for the review.

## What the item's own session does

When it has built the item, and again when it has fixed what a review or a tester found:

1. **It runs the checks**: the **Check a change** row (**Check before landing** when there is none).
2. **It does not use the item to prove it**, and writes no comment of a try. What it started or looked
   at while it built is part of building, and is never said as the item having been used. Whatever it
   starts, then and when it checks what a tester found, touches nothing the person uses: that rule
   ("Rules", below) holds for it too.
3. **It says so in one plain sentence**, in the answer that gives the item back, with the item named:
   "Nobody has used the search yet: the checks pass, and no more is known." With a tester's comment of
   this commit, the sentence is what that comment says. With one of an earlier commit: that what changed
   since has not been used. When the person tried it themselves in this conversation, since it last
   changed: "You tried the search, and no session has." Of a change nothing can use: "There is nothing
   in it to use: the checks pass."
4. **It offers the tester**, among the options that answer ends with (`dev-start`, "Starting", step 7):
   "have a session try it", with what that does. Two options are shown at most, the likelier first:

   | The item | "Have a session try it" is |
   |---|---|
      | is a wording fix, a change only tests can see, or light work | not offered |
   | has a tester's comment of this commit | not offered |
   | was tried by the person themselves since it last changed | the second option, and not the one recommended |
   | is none of those, and changes what the person sees or does | the first option, and the one recommended |

   The first row that fits counts. The other option is the next of "try it", "review it" and "it is
   done" that has not happened yet.

   In a lane nothing is offered: its steps say what comes next.
5. **What a tester could not make work comes back to it**, and is fixed as a review's findings are
   (`dev-address`).

## The tester

The rest of this file is for the session that uses the item: a tester, or the second session of "try it
and review it". How it is opened, what it reads, the copy it makes and how it ends is in `reviewer.md`
("It uses the item"). What follows is how an item is used, and what is written.

## Rules

- **The checks are not a try.** A test that passes, a typecheck, a build that ends with status 0 and a
  reading of the code are never written as something seen.
- **Nothing the person uses is touched.** The work is never installed on this machine, never run on the
  person's data or account, and never on a port something listens on. It runs in a throwaway home or
  folder, with data made for the try. This holds also when the **Try a change** row installs the worktree
  on this machine: that row is the person's.
- **Nothing in the item's worktree is changed, and nothing is fixed.** The item is used in a copy of its
  own (`reviewer.md`, "It uses the item"): where a row of the project or "How the project is used" says
  the worktree, that copy is meant. What does not work is written down, and the item's own session fixes it.
- **Nothing leaves this machine but the comment.** No message is sent, nothing is published or pushed,
  and nothing is written on an issue but the comment of the try, and the review where one was asked for.
  What the item would send is pointed at something made for the try, or not tried.
- **Ask nothing.** What needs the person (a sign-in, a device, their own data, their eyes on an
  animation) is written under "Not tried", with why.
- **Say what was seen, not what should be there.** Every line under "Seen" is something this session
  did and read the result of, in this run.
- **A try is short**: what the issue asks for, done once the way the person would do it, and the one
  thing beside it most likely to have broken. Each thing the issue or its comments say outright is
  done, and not only the example they give. Not a second test suite.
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
| a skill, a rule, or other words an agent follows | a session that has seen neither this one nor the item's, started in a throwaway copy or repo: a subagent, or the agent's own command for one answer (`claude -p`, `codex exec`). It is given the file from the worktree, and a situation the change is about, as the person would say it. It is told to write nothing outside that folder, and to print what it would write on an issue | what that session did, step by step, and where it left what the words ask for |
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
on `main`. It is written under "Does not work", first in the comment, with what was done and what was
seen. It stands there only when no way to read the issue fits what was seen. Where the issue can be
read in two ways and the item does what one of them says, that is a line under "Seen", with the other
reading named: the person says which they meant. The item's own session fixes what does not work, as a
finding of a review (`dev-address`).

Something that was seen and that the issue does not speak of is not written there, however near: it is
a word in the report's "Noticed" (`reviewer.md`, "Ending"). A try never makes the item larger.

## Where the pictures are kept

On this machine, outside the worktree, which is removed when the item lands:

```
~/.config/dev/tried/<repo>/<slug>-other/<what it shows>-<width>.png
```

`<repo>` is the name of `<main>`'s folder and `<slug>` the worktree's. Pictures of an earlier try of the
same item are replaced. Nothing is uploaded: an issue's comment names the files and says what each
shows. Never commit one to the repo.

## The comment

One comment for a try, on the issue with the lowest number of those the item's commits name
(`git log --format=%B <base>..HEAD | grep -oE "Refs #[0-9]+" | sort -u`, with `<base>` as
`python <the dev-dispatch skill's folder>/branches.py base` prints it). Read it before it is sent, as the
global rules say: output is cut to the lines that matter, and holds no token, no address of a private
machine and no name that is not already in the repo. It is sent with
`gh issue comment <n> --body-file <a file in the scratch folder>`.

```markdown
<!-- dev-prove-other commit=<commit, whole> seen=<how many> not=<how many> broken=<how many> -->
## Tried by another session `<commit, short>`

By a session that did not build it, with the issue alone to go by, in a copy of its own. Used as: the **Try a change** row, on port 4873.

**Does not work**

1. Dropped a film of 3 GB on it: the bar stopped half way, and nothing said why. The issue asks for a line that says the file is too large.

**Seen**

1. Opened `/upload` with an empty library: the drop area and "No files yet" under it. At 390 wide the two stack, at 1280 they are side by side. Pictures: `upload-390.png`, `upload-1280.png`.
2. Dropped a 3 MB photo on it: the bar ran to the end, and the file is first in the list with its size. Nothing in the console.

**Not tried**

- Drag and drop on a phone: there is no phone here.

Pictures are on the machine it was tried on, in `~/.config/dev/tried/street/12-upload-page-other/`.
```

- **The marker is the first line, exactly in that form**: `dev-done`, `dev-address` and the planner read
  it and not the words. `seen` counts the lines under "Seen", `not` those under "Not tried", `broken`
  those under "Does not work".
- **The heading is "Tried by another session"**, with the commit. The line under it says who used it,
  where, and which way of "How the project is used" it was: the row's name, or what the project is ("a
  command line tool, run from a copy").
- **"Does not work"** comes before "Seen", when it has a line, and is numbered as "Seen" is: `dev-address`
  answers each line by its number. A thing that did not work stands there and not under "Seen". "Not
  tried" is always there: with nothing in it, the line "Nothing was left out." A part with nothing else
  to say is left out.
- **"Seen" is numbered**, each line what was done and then what was seen, in a sentence or two. Output
  goes under its line in a code block, ten lines at most.
- **Nothing in it to use**, found by a reviewer that was to use the item first: the comment all the
  same, with `seen=0 not=0 broken=0` and the one line "Nothing in it to use:" and why, so that it is
  known the question was asked. A try that could not be made at all (the project says no way to use
  it, the copy does not build) is one line under "Not tried", with `seen=0`.
- **A comment headed "Tried" alone**, with the marker `<!-- dev-prove commit=…`, is from the time when an
  item's own session used what it built. It is no tester's, and counts nowhere.

## To the person

By the item's own session, once the tester has reported (`reviewer.md`, "When it reports"). The same,
shorter, in the part of the answer it belongs to (💬 when they asked, 📣 when not): what does not work
first, then how many things were seen and the one that matters most, everything under "Not tried", and
where the pictures are. Then the answer ends in the form the global rules give: with something under
"Does not work", its first option is "address", which fixes what the tester could not make work
(`dev-address`). In a lane, go on to what the lane says next.

## A later round

The item changed since it was tried: the comment is of an earlier commit, and what changed since has
not been used. A new try is a new tester, asked for or due as the first was: the whole try again, from
the top, since a fix can break something elsewhere. It is a new comment, of the new commit.
