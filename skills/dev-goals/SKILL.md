---
name: dev-goals
description: 'Use when the person asks to make a goal ("make a goal: I can find an old paste in Pasta in a few seconds"), to see their goals ("show me my goals", "how far is the search goal", "what is under the kit goal"), asks to get one ready for a swarm ("interview me on the search goal", "turn search into a swarm") or for its guide again ("open the guide for search"), says which goals they are on ("count now", "icon first", "fixes later", "search next"), asks for the plan of one ("plan the away goal", "show me the plan of the kit goal"), puts an issue under one or takes it out ("put pasta 18 under the search goal"), asks whether a goal has a branch of its own, or says one is reached ("the search goal is reached"). Also for a session that files an issue, starts work that may be outside the goals that are now, lists what could be worked on next, or says where things stand, when another dev skill sends it here. Not for filing an issue that is no goal (dev-issues), and not for starting work on one (dev-start).'
---

# Goals

The person's work has goals above its issues: what they are after, written down, so that they stop
carrying it in their head. They plan with a few goals, and not with 200 issues. A goal is worked in one of
two ways ("How a goal is run"). **Manual:** the person picks each item and says "done". **By a swarm:** they
decide ahead, in an interview, and the planner then starts each item without them. Nothing here starts,
lands or closes an item.

**The person is led through a goal, and not handed commands**: `stages.md`, beside this file, says the
stages a goal goes through from an idea to the planner, how to say where it stands, and how the session that
makes it speaks. Whoever makes a goal, plans one or gets one ready for a swarm goes by it.

**"Open the search goal's guide", "open the guide for search", "where does the search goal stand"**, said to
any session: that goal's guide is opened, or the tab it is in is named (`guide.md` of the `dev-dispatch`
skill, "Opening one"), at whatever stage the goal is, also once it is handed over and a swarm runs it.

| | |
|---|---|
| A goal | a GitHub issue with the label `goal`, in the repo most of its work is in |
| Its items | its own sub-issues, in whatever repo each belongs to. An issue under one of those is not an item |
| Its branch | a goal can have a branch of its own, which its items land on in the place of `main`, until the person says "land the search goal" (`branch.md`, beside this file) |
| How far it is | how many of its sub-issues are closed. With a branch: how many are built, and how many of those are on `main` |
| Its place | **now**, **next** or **later**: a label on its issue ("Now, next and later") |
| Its plan | its lanes in order, and why one has to wait: the section `## Plan` of its issue (`plan.md`, beside this file) |
| How it is run | `Run: manual`, or `Run: swarm` for one meant for a swarm, a line at the top of its issue ("How a goal is run") |
| Where it stands | which of its stages are done: worked out from its issue (`stages.md`) |
| The order between two items | "blocked by" |
| Its short name | one or two words ("search", "match day"): how it is spoken of ("the search goal"). It stands in quotes in every command: `swarm.py ready "match day"` |

- **Every issue of the person's belongs to a goal**, and is put there when it is filed ("Putting an issue
  under a goal").
- **A goal has an end, or is a bucket.** With an end, it can be said what "reached" looks like. A bucket
  is a standing thing, as an app's fixes goal is: it ends when the person says so.
- **A goal may be vague**: what they are after, and no items yet. Nothing in it can start until it is
  worked out (`plan.md`, "Working a goal out").
- **Goals are one flat list.** A goal is not put under a goal.
- **A goal is never worked on itself:** it gets no worktree that anyone works in, no commit names it, and landing an item never
  closes it. It is closed on the person's word alone ("Reached").
- **`Run:` says who works a goal, and its place says when.** The two have nothing to do with each other.

## The goals, and how far each is

One call gives every open goal of an owner, in their order: now, next, later.

```sh
gh api graphql -f q="owner:<owner> label:goal is:issue is:open" -f query='
query($q:String!){search(query:$q,type:ISSUE,first:50){issueCount nodes{... on Issue{
  number title url body createdAt repository{nameWithOwner} labels(first:50){nodes{name}}
  subIssuesSummary{total completed}
  subIssues(first:100){nodes{number title url state body repository{name nameWithOwner} labels(first:20){nodes{name}}
    subIssuesSummary{total completed}
    blockedBy(first:50){nodes{number state repository{nameWithOwner}}}}}}}}}' --jq '
def how_hard: [.body | gsub("\r";"") | split("\n")[] | capture("^How hard: (?<how>light|usual|hard)(?:, (?<why>.+?))?\\.?$")][0]
  | if . and .why == null then del(.why) else . end;
def line($l): [.body | split("\n")[] | select(startswith($l)) | ltrimstr($l) | gsub("^\\s+|\\s+$";"")][0];
def built: .state=="OPEN" and any(.labels.nodes[].name; ascii_downcase == "built");
def id: "\(.repository.nameWithOwner)#\(.number)";
.data.search as $s | ($s.nodes | length) as $read
| [$s.nodes[] | [.labels.nodes[].name] as $l
    | .nth = ([$l[] | ascii_downcase | capture("^now (?<n>[1-9][0-9]{0,3})$").n | tonumber] | min)
    | .at = (if .nth then "now \(.nth)" elif any($l[]; ascii_downcase == "next") then "next" else "later" end)]
| sort_by(.nth // {"next":10000,"later":10001}[.at], .createdAt) | to_entries[] | .key as $k | .value
| [.subIssues.nodes[] | select(built) | id] as $built
| {goal: "\(.repository.nameWithOwner)#\(.number)", title, url, name: line("Short name:"),
  run: (line("Run:") | if . == "by hand" then "manual" else . end), stops: line("Stops:"), included: line("Included:"),
  branch: (if line("Run:") == "swarm" then "goal/" + (line("Short name:") // "" | ascii_downcase | gsub("[^a-z0-9]+";"-") | gsub("^-|-$";"")) else line("Branch:") end),
  place: (if .nth then "now, \($k + 1)" else .at end), label: .at,
  done: .subIssuesSummary.completed, built: ($built | length), of: .subIssuesSummary.total,
  below: [.subIssues.nodes[] | {item: "\(.repository.nameWithOwner)#\(.number)", url,
    open: (.subIssuesSummary.total - .subIssuesSummary.completed)} | select(.open > 0)],
  open: [.subIssues.nodes[] | select(.state=="OPEN" and (built | not)) | {item: "\(.repository.nameWithOwner)#\(.number)", title, how_hard: how_hard,
    waits_for: [.blockedBy.nodes[] | select(.state=="OPEN") | id | select(IN($built[]) | not)]}],
  plan: ([.body | gsub("\r";"") | split("\n## ")[] | select(startswith("Plan\n")) | ltrimstr("Plan\n")][0])}
| .boxes = [.plan // "" | split("\n")[] | select(startswith("- [ ] ")) | ltrimstr("- [ ] ")]
| if .place == "later" then del(.open, .plan) else . end
| if $s.issueCount > $read then .goals_not_read = $s.issueCount - $read else . end'
```

- **`<owner>`** is the account `gh` is signed in as (`gh api user --jq .login`): the person's goals are
  in their own repos. When the repo at hand has another owner
  (`gh repo view --json owner --jq .owner.login`), as a fork's or an organisation's has, run the call
  for that owner too. The goals of both are in one order, by `label`.
- **`name`** is the goal's short name. A goal with none is spoken of by its title, cut to a few words.
- **`place`** is what counts, and `label` what its issue has ("Now, next and later").
- **`run`** is `manual` or `swarm`, and `stops` and `included` what a swarm goal says besides, or null
  ("How a goal is run").
- **`branch`** is the goal's own branch, `none` when the person was asked and said no, or null (`branch.md`).
  `built` counts the open items that have the label `built`: they are on that branch, and not on `main`.
- **`open`** is what is left to build under it: a built item is not in it. `waits_for` is what an item is blocked by. A
  built item of the same goal holds nothing back, and is left out there.
  `how_hard` is what its issue
  says of the work, light, usual or hard, and why, or null (`dev-issues`, "How hard it is").
- **`plan`** is the text of its plan, or null. `plan.md` says how it is read, and what can start.
- **`boxes`** names each lane of its plan that has something left to do which no issue says, a release or an
  install.
- **A goal that is later has neither `open` nor `plan`**: later is out of sight, and every answer would
  carry it. When one of those is asked about or is about to be changed, leave out the line with
  `del(.open, .plan)`.
- **`below`** names each item, open or closed, that has open issues under it, and how many. It is empty
  where the rule was kept ("Putting an issue under a goal"). Where it is not: "An issue found under a
  goal's item".
- **Everything under a goal is done** when `done` is `of`, `of` is not 0, and `below` and `boxes` are empty.
- **Everything under a goal is built** when `done` and `built` together are `of`, and `built` is not 0. It is not done,
  and not reached: "land the search goal" is what comes next (`branch.md`).
- **Nothing is cut short unseen.** The call reads 50 goals, and all the items of each: GitHub takes no more
  than 100 under one issue. With more than 50 goals open, each line has `goals_not_read`. Say then how many
  were not read, and that goals which are reached or were given up could be closed. Say no order and no
  count of all the goals from such an answer.
- No goal comes back: the person has none open. Say so in a line where goals were asked for.
- A goal filed a moment ago may not be found yet: GitHub's search runs a little behind. A label or a text
  that was changed is there at once.

A goal is said in one line: its short name in bold, its issue, then how far it is.

```
- **search** `pasta #12`: 2 of 5 done.
- **kit** `spacemonkey #40`: nothing under it yet.
- **sync** `tofu #31`: 6 of 6 done, 1 open below `tofu #28`.
- **swarm** `dotagents #67`: 9 of 12 built, none on `main`.
```

The last form is for a goal that has a branch: `done` and `built` together, then how many are on `main` (`done`), or "none".

**"Show me my goals"**: the ones that are now, numbered in their order, then the ones that are next, then
one line that counts the rest. An empty group is said in a word ("Now: none").

```
Now:
1. **fixes** `street #30`: 5 of 21 done.
2. **icon** `spacemonkey #44`: 0 of 7 done.

Next:
- **count** `the-count #9`: nothing under it yet.

4 more are later: say "show me the later ones".
```

"Show me the later ones" is a line each for those, from the same call. A goal that this session filed or
changed a moment ago is counted as it now is, also when the call does not have it yet.

"Show me the search goal": `gh issue view <the goal's url> --json title,body,subIssues`, and say its
"done when" list as it is written, then its items, a line each: the issue, a few words, and closed
or open (`subIssues` has each one's `state`). An open one that waits says for what, from `waits_for`
in the call above. "Show me the plan of the search goal" is `plan.md`, "Showing one".

## Now, next and later

| Its place | Its label | |
|---|---|---|
| **now** | `now 1`, `now 2` and so on, as many as there are goals now | what the person is on, in an order |
| **next** | `next` | what comes after, in no order of its own |
| **later** | none | out of sight until asked for |

**The order is by the label's number, then by which goal is older.** Two goals with the same label, or a gap,
break nothing. Every goal with a label for now is now. The call gives all of it as `place`. Jackrabbit's list
reads and writes the same labels by the same rule.

**The person says it, to any session**, and that is the yes for the labels:

| Said | Done |
|---|---|
| "count now" | the last of those that are now |
| "icon first", "icon second", "icon before fixes" | that place among those that are now. One that was not now is now |
| "count next" | next |
| "fixes later" | later: it keeps its items, and is out of sight |
| "count now, fixes later" | both |
| "no goal today", "none today", "none of these now" | those that are now become next |

- **As many are now as the person wants.** However many there are, another one is made now with no question
  and no warning, and none of the others goes for it.
- **A name that could be two goals** ("fixes", with `fixes` and `pasta fixes` open): in a session in one of
  their repos it is that one, and anywhere else ask which.
- **Changing it** is a swap of labels, never an edit of the issue's text:
  1. Read the goals, and write down the new order of those that are now.
  2. The first gets `now 1`, the second `now 2`, and so on to the last. One that is not now any more gets
     `next`, or none when it is to be later. Change only the issues whose `label` is another. That closes
     gaps and doubles too.

     ```sh
     gh label create "now 1" -R <owner>/<repo> --color ff6fb5 --description "A goal the person is on: the first."     # "now 2": "...: the second.", "now 3": "...: the third.", "now 4": "...: number 4.", and so on
     gh label create next -R <owner>/<repo> --color ff6fb5 --description "A goal that comes after the ones that are now."
     gh issue edit <n> -R <owner>/<repo> --add-label "now 1" --remove-label "<the label it had>"
     ```

     Make only the label that is about to be put on. Where the repo has it, the command fails with
     "already exists": go on, and never use `--force`. Leave `--remove-label` out for a goal that had none,
     and `--add-label` for one that goes to later.
  3. Read the goals again, and say what is now, in order ("Now: icon, count. Fixes is later.").
- **What runs goes on.** A goal that is no longer now stops no session. Say so when you know of one; do not
  look for it.
- **A vague goal may be now.** Say that it has nothing to start, and what to say to have it worked out:
  "plan the away goal".

**Work outside the goals that are now** is done when it is asked for, with no argument and no question.
Whoever is asked for it says so in a few words, once: "It is outside your goals for now." That is
an issue among the `open` of no goal that is now. With no goal now, nothing is outside, and nothing is said.

## How a goal is run

A goal says it in up to four lines at the top of its issue, after its short name. They are written exactly
so: jackrabbit and the planner's script read them.

```markdown
Short name: search
Run: swarm
Branch: goal/search
Stops: the end
Included: landing only
```

| Line | It says | Values |
|---|---|---|
| `Run:` | who the goal is meant for | `manual`: the person starts each item with "go" and says when it is done. `swarm`: it is meant for a swarm, which builds it once the person starts a run. The line starts nothing. A goal that says `by hand`, as every goal did before, is read as `manual`, and is not changed for that |
| `Branch:` | whether the goal has a branch of its own | `goal/<its short name>` with a hyphen for each space (`goal/match-day`), or `none`. A goal for a swarm always has one: the line is written together with `Run: swarm`. A manual one is asked about once (`branch.md`) |
| `Stops:` | what the person sees before an item lands | `each item`, or `the end`. A lane may be named after it: `the end, and at match marks` |
| `Included:` | what a run does besides landing | `landing only`, `releases`, or `releases and installs` |

- **`Run: swarm` says what the goal is meant for, and no more.** It is written on the person's word, by the
  session they said it to: when the goal is made (`stages.md`, stage 2), or later ("turn search into a
  swarm", "make search a swarm goal"). Nothing starts by it, and no session writes it without their word.
  "Take search back", and "make search manual", write `Run: manual`, and leave the line `Branch:` as it is.
- **A goal that is meant for a swarm is in one of three states**, which are worked out and never written:

  | | It is | Where that is read |
  |---|---|---|
  | not ready | a line of its checklist is open | its issue, and the planner's file where it has the goal |
  | ready | no line is open, and no run is started | the same |
  | run by a swarm | the person started a run | the planner's file alone: the goal there has `run` |

  Jackrabbit's list shows the three: a bolt on the pill for the first two, with "not ready: ..." or "ready"
  beside it, and the glow only for a goal that a swarm runs.
- **`Stops:` and `Included:` are written when a run starts**, by the planner, and changed on the person's
  word ("show me each item from now on"). A goal that does not run has neither.
- **A fourth line may stand with them: `Open again:`**, with the keys of the stages the person went back to
  (`Open again: plan, interview`). It is the goal's guide's alone, to write and to take away (`stages.md`,
  "Going back to a stage"), and says nothing of how the goal is run. Whoever changes the other lines
  leaves it as it is.
- **A run is asked of the planner**: "run the search goal" (`planner.md` of the `dev-dispatch` skill, "A goal
  that a swarm runs"), said of a goal meant for a swarm or of a manual one: for a manual one it is also
  their word that the goal is meant for a swarm now. A goal's guide passes their word for a run on to the
  planner (`stages.md`, "The hand-over"). Any other session that is asked for a run says that it is the
  planner's, with what to say there and what it does.
- **The lines are changed in the text**, and nothing else of it:

  ```sh
  gh issue view <n> -R <owner>/<repo> --json body --jq .body > <scratch folder>/goal.md
  # put the lines right after "Short name:", in the place of the ones that are there; a line "Open again:" stays as it is
  gh issue edit <n> -R <owner>/<repo> --body-file <scratch folder>/goal.md
  ```

  On Windows in Git Bash, as for an issue's "How hard" line (`dev-issues`).
- **A goal with no end is not run by a swarm.** Its light issues can be run for one night: "run the fixes goal tonight", said to the
  planner (`planner.md` of the `dev-dispatch` skill, "A night on a fixes goal"). It stays `Run: manual`.
- **`Run:` says who works a goal, and its place says when.** A swarm goal that is not now does not run.
- **How many lanes a swarm runs at once, and how much of the week it may use**, are not on the goal: they are
  the person's, for everything that runs (`board.md` of the `dev-dispatch` skill, "A goal that a swarm runs").

**A goal is ready for a swarm** when each line of its checklist holds. The planner's script works six of
them out and says each with what is there or what is missing
(`python <the dev-dispatch skill's folder>/swarm.py ready "<its short name>"`), for a goal that is now:

| | Line | It holds when |
|---|---|---|
| 1 | What I am after | the goal has its sentences, in the person's words |
| 2 | Done when | the interview went through its lines: each can be checked by using the thing, or says that it needs the person's eyes |
| 3 | Not included | there is such a list, also when it is short |
| 4 | Decided ahead | the goal was interviewed: each choice that was found is decided, left to the agents, or kept for the person |
| 5 | The plan | it has its lanes in order, what needs what and what would collide, and each item says how hard it is |
| 6 | An agent can use it | each repo of the plan says how a change is proven, in the **Prove a change** row of its table, and the row ends with the day it was tried (`Tried on 2026-03-09.`): `dev-setup` tries it once, where nothing of the person's is touched |
| 7 | How it runs | the person said what they see, each item or only the end, and what is included. The planner asks it when the run is started |

Lines 2 and 4 are the interview's: **"interview me on the search goal"**, said to the planner or to any
session, is `interview.md`, beside this file. A manual goal can be interviewed too: its sessions then ask less.

The checklist is what a run is refused for. The stages of `stages.md` are the way there, in the order the
person is led through them: each open line of the checklist is a stage that is not done.

## Making one

Any session the person asks may make one. The planner opens a goal's guide for it (`guide.md` of the
`dev-dispatch` skill): a goal is worked out in a conversation, and the guide leads them from here through
the rest of the goal's stages (`stages.md`). This is the first stage. A vague one is not: whoever was asked, the
planner too, files it at once from the words they said, with steps 1 to 3 and the form of step 5. Asking for
it, or the yes to "Shall I start a goal for it?", is the yes for filing it.

1. **What kind is it?** One with an end; a bucket ("everything that is wrong in Pasta"); or a vague one,
   when the person wants it kept and not worked out now ("just note it", "for later").
2. **Read the open goals** ("The goals, and how far each is"). One already says it: name it, and ask
   whether to add to that one.
3. **The repo** is the one most of its work is in. Ask only when that is not plain.
4. **Write it with the person.** The two sentences are theirs: their words, tidied and no more. The rest
   is worked out with them, one question at a time, each with a proposal:
   - **Done when:** a short list, each line something the person can check by using the thing ("I type
     three letters and the paste is on the screen within a second"). Never "its issues are closed", never
     how it is built. A bucket has the one line "I say it is done.", and a vague goal "Not worked out yet."
   - **Not included:** what someone might take for granted that it covers.
   - **The short name:** one or two words, in small letters, that no other open goal has.
   - A vague goal has "Nothing named yet." under what is not included, and one sentence of theirs is enough.
   - **Its place:** next, or now when they say so. A session that leads them through the stages
     (`stages.md`) files it with no place where they said none, and asks at stage 6.
   - **Manual or a swarm:** a question of its own, once the goal is filed (`stages.md`, stage 2).
5. **Show it whole, with its place, and file it on their yes** (a vague one is filed without this). The
   body has this form, and the two lines at its top are written exactly so: jackrabbit reads them.

   ```markdown
   Short name: search
   Run: manual

   ## What I am after

   <the person's two sentences>

   ## Done when

   - <something that can be checked by using the thing>

   ## Not included

   - <what it does not cover>
   ```

   - `Branch:` is written with the answer at stage 2. A bucket has no such line, and nobody asks: it never has a branch.
   - `Run:` is `manual` for a goal that was only noted, or filed by a session that does not lead them
     through the stages. One that does leaves the line out, and writes it with their answer at stage 2. A
     goal with no such line is read as manual everywhere. `Run: swarm` says what the goal is meant for and
     starts nothing ("How a goal is run").
   - The title is what the person is after, in a few words, as they would say it.
   - `## Plan` comes after these, once the goal is worked out (`plan.md`), and `## Decided ahead` before
     it, once the goal was interviewed (`interview.md`).
   - The label is made where the repo does not have it. Where it has, the command fails with "already
     exists": that is as it should be, so go on. Never with `--force`, which would overwrite the label:

     ```sh
     gh label create goal -R <owner>/<repo> --color ff6fb5 --description "What the person is after. Its items are its sub-issues."
     ```
   - Read the body for secrets and personal data before it leaves, as the global rules say, then
     `gh issue create -R <owner>/<repo> --label goal --title "<title>" --body-file <a file in the scratch folder>`,
     and then the label of its place.
6. **Say** its short name, its number as a link, and its place. Then where the goal stands, and the next
   stage with why it is there, as `stages.md` says ("How the session speaks"): its items and its plan
   (`plan.md`, "Working a goal out"). Ask whether to go on with it now. Do none of it without a word.

A goal is changed as any issue is (`gh issue edit`), on the person's word: a line added to "done when",
another short name. Say what changed.

## Putting an issue under a goal

**It goes straight under the goal, never under one of the goal's items**, when it is filed and when it is
there already. GitHub, the list in jackrabbit and the planner count a goal's own sub-issues and nothing
deeper: the goal would read "6 of 6" with that issue still being built. What ties it to an item is said in
words in the issue ("Found while building `tofu #28`"), or with "blocked by" where it really has to wait.

**When an issue is filed** (`dev-issues`, "Filing one"), it lands under a goal without the person's doing
it. Read the open goals first, the later ones too, and take the first of these that holds:

1. **It fits a goal:** a line of the goal's "done when" list cannot be true without it, or it makes what the
   goal is after work better, and its "not included" does not rule it out. The same page or the same part
   of the app is not enough: that a paste's row shows how long the paste is has nothing to do with finding
   one, and does not fit the search goal. File it there. The person is told,
   not asked: "Filed under the search goal `pasta #12`." A title does not settle it: read the text of the
   goals that could be meant (`gh issue view <url> --json body`). When it fits two, the one whose "done
   when" needs it, then the one that is now, and the line names the other.
2. **It is a small fix that fits none:** it goes under that app's **fixes goal**, the open goal in the app's
   repo whose short name is `fixes` or ends in ` fixes`. The app is the one the person sees go wrong, also
   when the change is in another repo. They are told, not asked. With no such goal, make it first ("A fixes
   goal", below).
3. **It is bigger and new:** something they could not do before, that takes several issues or a talk to
   settle, and that no goal is after. This holds too when they only say that they want it, and ask for no
   issue. Only then ask, once, before anything is filed: "That is new, and fits none of your goals. Shall I
   start a goal for it, for next or for now?" Say the repo and the short name it would get, so that the yes is for
   those too. On a yes it is filed as a goal ("Making one"): vague, in their words, unless they want to work it out at once. On a no there is no goal:
   an issue they had asked for is filed under none, and that is said. An idea they only mentioned is not
   filed.

What is neither small nor new, a change to something that is there, goes with the fixes when it is one
issue. When you cannot tell a fix from something bigger, it is a fix: under the wrong goal it is moved with
a sentence, and a question costs the person more.

```sh
gh issue create ... --parent <the goal's url>
```

- **An issue that is worked on moves to another goal**, or comes under one, or is taken out: its agents' label moves with it, where there is an
  `hc`. They are the terminals whose `dev.item`, `dev.items`, `dev.review` or `dev.try` names its worktree (`hc ls`, then `hc get <t> --json`):
  `hc label <t> dev.goal=<the goal's repo>/<its number>`, or `dev.goal=` for none. **Where there is a planner, tell it first**, since the
  program of a run writes the label by the board, and would put the old goal back: `hc send <planner> "<repo> <n> is under the <name>
  goal now, <repo>/<the goal's number>: change the goal of its lane"`, or `"<repo> <n> is under no goal now: ..."`. The planner itself
  changes the lane's `goal` in its file, then the labels.
- **The goal is not now:** the line says so too ("Filed under the street fixes goal `street #30`, which is
  later.").
- **The goal has a plan:** the issue joins it (`plan.md`, "An issue that comes later").
- **It would plainly collide with a lane in the plan of another goal:** the issue's own text says so, and the
  person is told.
- **A goal that is full** (100 items, closed ones counted) refuses it: file it with no goal, say so, and
  that the goal could be ended and a new one started.
- **Only in the person's own repos.** In a repo of another owner an issue goes under a goal that is open
  there and that it fits, or is filed as ever: no goal is made there and nothing is asked.

**A fixes goal** is made without a question, the first time an app needs one, in the app's repo and by the
form in "Making one", with no label for its place, so it is later. Look first in the repo itself, since the
search may not know one that was made a moment ago:
`gh issue list -R <owner>/<repo> --label goal --state open --json number,body`. The label `goal` is made
where the repo does not have it. Its title is `Fix what is wrong in <app>`, and its body, with the app's
name as the repo has it:

```markdown
Short name: <app> fixes
Run: manual

## What I am after

Small things to put right or make better in <app>, listed as I come across them and worked through one at a time.

## Done when

- I say it is done. Until then things may be added, also when everything under it is closed.

## Not included

- Nothing named yet.
```

Say it in the same line as the issue: "Filed under the pasta fixes goal `pasta #31`, which I made for it: it
is later."

**An issue that is there already** is put under a goal on the person's word ("put pasta 18 under the
search goal"). A thinker asked to tidy offers it first, issue by issue. A goal with a plan: "An issue that
comes later" in `plan.md` holds here too.

```sh
gh issue edit <n> -R <owner>/<repo> --parent <the goal's url>
```

An issue has one parent, and this command replaces it. When it is under another issue already, say which,
and ask before moving it.

**An issue that is started or built** has code somewhere, and moving the issue does not move that. Look before it is put
under a goal, moved to another one or taken out: its worktree (`git -C <main> worktree list`) and the label `built`.

| It is | Then |
|---|---|
| started, and not built | moved on their word. Then its worktree goes where the issue lands now: `python <the dev-dispatch skill's folder>/branches.py item <main> <slug> "<goal>"`, or `--main` for a goal with no branch or for none. With a session at work in it, that session is told to run it. Say where the item lands from now on |
| built, on the branch of its goal | its code goes on `main` with **that** goal, whatever goal the issue is under. Say so, and suggest moving it once that goal is on `main`. Where they want it now all the same, move it, leave the label, and say in a comment on it which goal's landing puts it on `main`: that landing closes it (`branch.md`) |

**An issue found under a goal's item** (`below`, in the call above) is said in a line, wherever that goal
is said, with the offer to move it straight under the goal. `gh issue view <the item's url> --json
subIssues` names it. It is moved on the person's word, with the same command. When nothing in it says what
ties it to the item, a comment on it then does: the move takes that link away.

**The order** is "blocked by". Set it when an item cannot be built before another one is landed, and the
person said so or the two issues plainly say so. Never guess it: an item that only seems to come later
waits for nothing.

```sh
gh issue create ... --blocked-by <the other item's url>
gh issue edit <n> -R <owner>/<repo> --add-blocked-by <the other item's url>
```

**An item that turns out to serve nothing** under its goal is taken out, on the person's word. It goes
under the goal it does fit, or its app's fixes goal; with neither it stays open with no goal. A comment on
it says why. Closing it is a second word. A session that notices one says so and offers this. It never
does it by itself.

```sh
gh issue edit <n> -R <owner>/<repo> --remove-parent
```

## Reached

That a goal is reached is the person's word, and theirs alone. They give it in one of two ways:

- **They say it to a session**: "the search goal is reached". The steps below are for that.
- **They press "It is reached" in jackrabbit's list**, in its Goals view. The list then closes the goal's
  issue itself, with the comment of step 3, and nothing is left for a session to do.

No session says it, offers to close a goal because its items are closed, or checks the "done when" list in
their place. That the list offers it ("Reached?", once everything under the goal is done) is the list's, and
no reason for a session to. When the last item under a goal lands, the session that landed it says so in a
line, and what to say when it is reached.

**A goal that a swarm ran is walked through first.** When all of its plan is done, a session of its own goes
down the "done when" list, uses the thing for each line, and writes one comment on the goal's issue, headed
"Walkthrough", which begins with `<!-- dev-walk commit=<the commit it used> seen=<n> not=<n> broken=<n> -->`
(`walkthrough.md` of the `dev-dispatch` skill). It then asks whether the goal goes on `main` ("land the search
goal"), since a goal that a swarm runs is on a branch of its own, or, for one that has none, "Is the search goal reached?".
The answer is the person's, as ever. "Not yet", with what is missing: that is filed under the goal (`dev-issues`), and
the planner is told, so that it joins the run on their word. Any goal is walked through when the person
asks: "walk me through the search goal", said to the planner.

**A goal whose items are on its branch is not reached yet:** the person cannot have it, since it is on no `main`. Said of
one, name what is built and not on `main`, and ask whether to land it first: "land the search goal"
(`branch.md`). Close nothing until they answer.

1. **Find it** among the open goals, by its short name. Two that could be meant: ask which. None: it may be
   closed as reached already, from the list. Then say that it is, and since when, and change nothing:

   ```sh
   gh search issues "reason:completed" --owner <owner> --label goal --state closed --json repository,number,title,body,closedAt
   ```
2. **Name what is still open under it**, before anything else: each item, a few words and its number,
   what is open below an item (`below`), and what is in `boxes`.
3. **Close it**, with a comment:

   ```sh
   gh issue close <n> -R <owner>/<repo> --comment "Reached, on the person's word. Still open under it: <the items, or nothing>."
   ```

   The items are written as the list writes them: `pasta #18, tofu #28 (1 open below)`. One of another
   owner than the goal's has that owner first (`someone/tofu #28`).
4. **Say** that it is closed, and of what is still open under it, that each stays open as it is. The
   person may say "close them too" or "take them out": each on that word, for the ones they name. When it
   was now, say which goals still are, and which are next. Its label stays on it and means nothing: only an
   open goal has a place.

Reached by mistake: `gh issue reopen <n>`, on their word. It has the label it had, so it may
be now again: say its place.
