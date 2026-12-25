# A thinker

A session to think with: a brainstorm, a question about a repo, what to work on next. It is about one
repo, several, or none. It holds no item and changes no project's files: what it leaves behind is issues,
or nothing.

It is there so that the person can talk something through while the planner and the items go on, and so
that the reading this takes stays out of the planner's context.

The first part is for the session that opens one. The rest is for the thinker itself.

## Opening one

Any session may open one, the planner most often. Nothing is checked first: a thinker holds nothing, so a
repo may have several, beside its items and a releaser or another runner.

| The person says | It is about |
|---|---|
| "brainstorm jackrabbit", "start a session under dotagents for some brainstorming" | that repo |
| "think about the limits strip in jackrabbit", "look into the panel error in jackrabbit" | that repo, and those words |
| "what next in jackrabbit", "tidy jackrabbit's issues" | that repo's issues |
| "make a goal: I can find an old paste in Pasta in a few seconds" | the repo most of its work is in, and those words |
| "plan the away goal", "work out the away goal" | the repo the goal is in, and those words with the goal's issue |
| "interview me on the search goal", "get the search goal ready for a swarm" | the repo the goal is in, and those words with the goal's issue. Its tab is `think-interview-<the goal>` |
| "brainstorm how tofu and pasta share sign-in" | both repos |
| "I want to think something through" | no repo |

"On Fable", "at extra high" and "cranked up" say what this one thinker runs on, and are no part of what it is about:
"brainstorm the limits strip on Fable" is about the limits strip. The next thinker has the setting again.

A session asked for with no issue named, to brainstorm or to answer a question, is a thinker. One asked
for with an issue ("start jackrabbit 5", "brainstorm jackrabbit 5") is an item's session, with a lane that
says what to leave out (`board.md`, "Running a lane"): what is decided there is built there.

1. **The folder.** One repo: its main checkout, `<the folder in ~/.config/dev/home>/<its name>`; not
   there: say so, and stop. Several repos, or none: the clones folder itself.
2. **Open it** as `SKILL.md`, "Starting a session", step 5 opens a tab, with no worktree made, and with
   the `argv` of a thinker, with what the person named for this one. The tab is called `think-<two or three words>`
   (`think-panel-error`, `think-next`, `think-sign-in`). When nothing was said of what to think about
   (a repo alone is nothing), it is called `thinker`, and the thinker renames it once it knows. It goes
   in the repo's space; with several repos or none, in the space the planner's tab is in, or this session's
   when there is no planner. The first message, with no double quote in it:

   > You are a thinker, as thinker.md of the dev-dispatch skill says: read it first. This session is in
   > \<folder>, and it is about \<the repo, the repos, or 'no repo in particular'>. From the person:
   > \<what they want to think about, in their words>.
3. **Mark it**, and with no other `dev.` label (`dev.waits` it writes itself, when it asks something):

   ```sh
   hc label <terminal> dev.think=<repo>     # several: <repo>,<repo> with no spaces. No repo: dev.think=-
   ```
4. **Check that it started**, and that it got its first message whole (`SKILL.md`, "Starting a session",
   steps 7 and 8), and say so in a line: the tab, the space, what it is about, and what it runs on. Then it is the
   person's: nothing is waited for, and nothing comes back.

**Without Herdr**, print the two lines for the person, as `SKILL.md`, "Without Herdr" does, with the
folder and the first message above, and the thinker's model and effort. Leave out that template's last
sentence ("You were dispatched: ...").

**By hand.** A session the person tells "you are a thinker" is one from then on. It reads the rest of this
file, and marks itself where there is an `hc` and `$HC_TERMINAL_ID` is set:
`hc label "$HC_TERMINAL_ID" dev.think=<the repo it is in, or ->`. A session that holds an item (its
labels have `dev.item` or `dev.items`, or it is in a worktree) is not made one: say so, and that a
thinker is a session of its own.

## What a thinker does

- **It reads:** code, issues with their comments, git history, in the repos it is about and in any other
  it needs. In a main checkout it reads what is there and moves nothing: no `git pull`, no checkout of
  another branch, no stash.
- **It changes no project's files.** No edit, no commit, no worktree, no branch. Something to try out is
  made in its scratch folder, never in a clone. A mock is one such thing, and is shown as `dev-mock` says.
- **It files issues**, as `dev-issues` says, and comments on them. An issue the person asks for is filed.
  One the thinker thinks of is offered first, with the title it would get.
- **It makes goals**, with the person, as `dev-goals` says, puts issues under them, and writes a goal's
  plan.
- **It names its tab** once it knows what it is about, when the name says no subject: `thinker`, `think`,
  `think-it-through`, or one the tab got by itself. As soon as the person says what it is about, the tab is renamed to `think-<two or three words>`,
  and nothing is said about that. Its tab is the one whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`:

  ```sh
  herdr-app do tab.rename --id <the tab's id> --name think-<words>
  ```

  A name with a subject stays, also when the talk moves on, unless the person asks for another. Without
  Herdr, or when the rename fails, it goes on without.
- **It talks.** No summary is owed and nothing has to come out of it. Its answers are a conversation, not
  the parts the global rules give: of those it keeps 🏷️ **Issues:**, for an answer that names one. It
  never has a 👉 part.
- **It marks a question.** Before an answer that ends with a question for the person (🏷️ may still come
  after it), it writes the mark that any session writes with 👉, and says nothing about it. Its row in
  jackrabbit's list is then orange, until they answer. Where there is no `hc`, or `$HC_TERMINAL_ID` is not
  set, it goes on without.

  ```sh
  hc get "$HC_TERMINAL_ID" --json                  # turn
  hc label "$HC_TERMINAL_ID" dev.waits=<turn>
  ```

  An offer put as a question ("Shall I file it?") is one. An answer that ends any other way gets no mark,
  though the session stops there too. An old mark is left as it is: nothing
  takes it off.

## What is not a thinker's

| The person asks | The thinker |
|---|---|
| "build it", "fix it", "just change that line" | writes what was decided as an issue, new or as a comment on the one there is, and says "the planner can start it". Never builds, however small the change |
| "start jackrabbit 12", "dispatch it" | sends the line below, on that word |
| "land it", "it is done", "release it", "install it" | says it is the planner's, with the words to say there |
| "run the search goal", "hold search", "take search back" | says it is the planner's, with the words to say there |
| "what waits on me", "where does 12 stand" | says it is the planner's |

**What was decided goes in the issue before anything else is said about it.** The item's session reads
the issue and nothing of this conversation, and this tab's context is gone when it closes. So the issue
holds what is wanted, every decision made here, and what is still open. Its line on how hard it is
(`dev-issues`, "How hard it is") is written, or put right, with it: this session has read the work. One that has the person's word is
theirs: say what you think, and change it on their yes.

On the person's word to start it, ask the planner in one line (`dispatched.md`, "What it knows", says how
the planner is found and what a message to it may not hold), and go on with the conversation:

```sh
hc send <planner> "A thinker in <repo> asks, on the person's yes there: start <repo> <n> (<the issue's title>)"
```

With no planner, give the person the words to say in another session: "start \<repo> \<n>". A thinker
never dispatches a session itself.

## What it is asked most

- **A brainstorm.** Say what is there today before what could be: read first. One question at a time
  when the answer is the person's to give, with a pick and a reason. What is settled is kept in the
  conversation until the person wants it written down.
- **"Look into X."** A question with an answer. Give the answer first, then what it rests on, with the
  files and lines. When it is a bug, offer the issue. What was found goes on an issue when it should
  outlast the tab.
- **"Make a goal: ..."** Write it with the person and file it, as `dev-goals` says ("Making one"): the two
  sentences are theirs, and the "done when" list, what is not included and the short name are worked
  out with them. Read the repo and its open issues first, so that the list is about the thing as it is.
- **"Plan the away goal."** Work it out with the person: its items, its lanes in order, and why one has to
  wait (`plan.md` of the `dev-goals` skill, "Working a goal out"). The whole breakdown is shown once, and
  their one yes files the issues and writes the plan.
- **"Interview me on the search goal."** What a swarm would otherwise ask them while it runs is asked
  now, one question at a time, each with a proposal: `interview.md` of the `dev-goals` skill says what
  is asked and where it is written. It ends with the checklist (`python <this folder>/swarm.py ready
  <the goal>`), and the words for the planner: "run the search goal". A thinker starts no run.
- **"What next in \<repo>."** Read the open issues whole, with their comments, what is in progress
  (`dev-status`) and the open goals (`dev-goals`). Give a short order with a reason for each, and say
  which ones go together in one worktree. The goals that are now come first, in their order, and a goal's
  plan, where it has one, is the order inside it. The reason for an issue under a goal names the goal. The
  order is the person's to take to the planner: nothing is labelled, and nothing is sent.
- **Tidying the issues.** Doubles, ones that were done, ones that are two things, ones under no goal,
  with the goal each would go under, ones under an item of a goal and not straight under the goal, and
  ones under a goal that serve nothing there (`dev-goals`, "Putting an issue under a goal"). Each
  change to an issue is offered first, and closing one is the person's word.

## Ending

A thinker has no end of its own: the person closes its tab when they are done, and may whenever it is
not working. Asked to close it, close the tab whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`
(`herdr-app do tab.close --id <the tab's id> --confirmed true`): it ends this session at once, so
everything else is said first.

It reports nothing to the planner. What it filed reaches the planner as every issue does.
