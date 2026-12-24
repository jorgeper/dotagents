---
name: dev-goals
description: 'Use when the person asks to make a goal ("make a goal: I can find an old paste in Pasta in a few seconds", "that should be a goal"), to see their goals ("show me the goals", "how far is the search goal", "what is under the kit goal"), to put an issue under one or take it out ("put pasta 18 under the search goal", "take 18 out of the search goal"), or says one is reached ("the search goal is reached"). Also for a session that files an issue, lists what could be worked on next, or says where things stand, when dev-issues, dev-dispatch or dev-status sends it here. Not for filing an issue that is no goal (dev-issues), and not for starting work on one (dev-start).'
---

# Goals

The person's work has goals above its issues: what they are after, written down, so that they stop
carrying it in their head. A goal is worked by hand: the person picks each item and says "done", exactly
as with no goal. Nothing here starts, lands or closes an item.

| | |
|---|---|
| A goal | a GitHub issue with the label `goal`, in the repo most of its work is in |
| Its items | its own sub-issues, in whatever repo each belongs to. An issue under one of those is not an item |
| How far it is | how many of its sub-issues are closed |
| The order of its items | "blocked by", between the items |
| Its short name | one or two words ("search", "kit"): how it is spoken of ("the search goal") |

- **A goal has an end.** It can be said what "reached" looks like. A standing thing ("fix bugs", "keep
  Pasta fast") is not a goal.
- **An issue may serve no goal**, and most small ones do not. Work with no goal goes on as ever.
- **A goal is never worked on itself:** it gets no worktree, no commit names it, and landing an item never
  closes it. It is closed on the person's word alone ("Reached").

## The goals, and how far each is

One call gives every open goal of an owner, with its items:

```sh
gh api graphql -f q="owner:<owner> label:goal is:issue is:open" -f query='
query($q:String!){search(query:$q,type:ISSUE,first:30){nodes{... on Issue{
  number title url body repository{nameWithOwner}
  subIssuesSummary{total completed}
  subIssues(first:50){nodes{number title url state repository{name}
    subIssuesSummary{total completed}
    blockedBy(first:10){nodes{number state repository{name}}}}}}}}}' --jq '
.data.search.nodes[] | {goal: "\(.repository.nameWithOwner) #\(.number)", title, url,
  name: ([.body | split("\n")[] | select(startswith("Short name:")) | ltrimstr("Short name:") | gsub("^\\s+|\\s+$";"")][0]),
  run: ([.body | split("\n")[] | select(startswith("Run:")) | ltrimstr("Run:") | gsub("^\\s+|\\s+$";"")][0]),
  done: .subIssuesSummary.completed, of: .subIssuesSummary.total,
  open: [.subIssues.nodes[] | select(.state=="OPEN") | {item: "\(.repository.name) #\(.number)", title, url,
    waits_for: [.blockedBy.nodes[] | select(.state=="OPEN") | "\(.repository.name) #\(.number)"]}],
  below: [.subIssues.nodes[] | {item: "\(.repository.name) #\(.number)", url,
    open: (.subIssuesSummary.total - .subIssuesSummary.completed)} | select(.open > 0)]}'
```

- **`<owner>`** is the account `gh` is signed in as (`gh api user --jq .login`): the person's goals are
  in their own repos. When the repo at hand has another owner
  (`gh repo view --json owner --jq .owner.login`), as a fork's or an organisation's has, run the call
  for that owner too.
- **`name`** is the goal's short name. A goal with none is spoken of by its title, cut to a few words.
- **`open`** is what is left under it. An item with nothing in `waits_for` can be started now.
- **`below`** names each item, open or closed, that has open issues under it, and how many. It is empty
  where the rule was kept ("Putting an issue under a goal"). Where it is not: "An issue found under a
  goal's item".
- **Everything under a goal is done** when `done` is `of`, `of` is not 0, and `below` is empty.
- No goal comes back: the person has none open. Say so in a line where goals were asked for, and nothing
  where they were not: an issue is then filed as ever, with no word about goals.
- A goal filed a moment ago may not be found yet: GitHub's search runs a little behind.
- It reads at most 30 goals, and 50 items of each. `done` and `of` count them all: a goal with more
  than 50 items has some that `open` and `below` do not show. That is said when its items are listed,
  and when everything under it seems done.

A goal is said in one line: its short name in bold, its issue, then how far it is.

```
- **search** `pasta #12`: 2 of 5 done.
- **kit** `spacemonkey #40`: nothing under it yet.
- **sync** `tofu #31`: 6 of 6 done, 1 open below `tofu #28`.
```

"Show me the search goal": `gh issue view <the goal's url> --json title,body,subIssues`, and say its
"done when" list as it is written, then its items, a line each: the issue, a few words, and closed
or open (`subIssues` has each one's `state`). An open one that waits says for what, from `waits_for`
in the call above.

## Making one

Any session the person asks may make one. The planner opens a thinker for it (`thinker.md` of the
`dev-dispatch` skill): a goal is worked out in a conversation.

1. **Is it a goal?** It needs an end. When the "done when" list could not be written, say so, and offer
   an issue in its place (`dev-issues`), or nothing.
2. **Read the open goals** ("The goals, and how far each is").
   - One already says it: name it, and ask whether to add to that one.
   - Three or more are open: say so once, with their names, and go on when the person still wants it.
     More than about three goals at once is what goals are there to end. Nothing is refused.
3. **The repo** is the one most of its work is in. Ask only when that is not plain.
4. **Write it with the person.** The two sentences are theirs: their words, tidied and no more. The rest
   is worked out with them, one question at a time, each with a proposal:
   - **Done when:** a short list, each line something the person can check by using the thing ("I type
     three letters and the paste is on the screen within a second"). Never "its issues are closed", never
     how it is built.
   - **Not included:** what someone might take for granted that it covers.
   - **The short name:** one or two words, in small letters, that no other open goal has.
5. **Show it whole, and file it on their yes.** The body has this form, and the two lines at its top are
   written exactly so: jackrabbit reads them.

   ```markdown
   Short name: search
   Run: by hand

   ## What I am after

   <the person's two sentences>

   ## Done when

   - <something that can be checked by using the thing>

   ## Not included

   - <what it does not cover>
   ```

   - `Run:` is always `by hand`. Running a goal by the agents is not built yet: a person who asks for it
     is told so, and the line stays.
   - The title is what the person is after, in a few words, as they would say it.
   - The label is made where the repo does not have it. Where it has, the command fails with "already
     exists": that is as it should be, so go on. Never with `--force`, which would overwrite the label:

     ```sh
     gh label create goal -R <owner>/<repo> --color ff6fb5 --description "What the person is after. Its items are its sub-issues."
     ```
   - Read the body for secrets and personal data before it leaves, as the global rules say, then
     `gh issue create -R <owner>/<repo> --label goal --title "<title>" --body-file <a file in the scratch folder>`.
6. **Say** its short name and its number as a link. Then offer what could go under it, and do none of it
   without a word: open issues that plainly serve it, each named, and the items it still needs, with the
   title each would get.

A goal is changed as any issue is (`gh issue edit`), on the person's word: a line added to "done when",
another short name. Say what changed.

## Putting an issue under a goal

**It goes straight under the goal, never under one of the goal's items**, when it is filed and when it is
there already. GitHub, the list in jackrabbit and the planner count a goal's own sub-issues and nothing
deeper: the goal would read "6 of 6" with that issue still being built. What ties it to an item is said in
words in the issue ("Found while building `tofu #28`"), or with "blocked by" where it really has to wait.

**When an issue is filed** (`dev-issues`, "Filing one"): read the open goals first.

- **It plainly serves one:** file it as that goal's sub-issue, and say so in one line ("Filed under the
  search goal `pasta #12`.").

  ```sh
  gh issue create ... --parent <the goal's url>
  ```
- **It serves none** of the goals that are open: file it as ever, and say that in one line ("It serves
  no open goal.").
- **Never force one.** An issue plainly serves a goal when a line of its "done when" list cannot be true
  without it. In the same repo, or about the same part of the app, is not enough. When it could serve
  one and that is not plain, file it under none and say which goal it might belong to: the person says.
- A goal is not put under a goal.

**An issue that is there already** is put under a goal on the person's word ("put pasta 18 under the
search goal"). A thinker asked to tidy offers it first, issue by issue.

```sh
gh issue edit <n> -R <owner>/<repo> --parent <the goal's url>
```

An issue has one parent, and this command replaces it. When it is under another issue already, say which,
and ask before moving it.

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

**An item that turns out to serve nothing** under its goal is taken out, on the person's word. It stays
open, with no goal, and a comment on it says why. Closing it is a second word. A session that notices
one says so and offers this. It never does it by itself.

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

1. **Find it** among the open goals, by its short name. Two that could be meant: ask which. None: it may be
   closed as reached already, from the list. Then say that it is, and since when, and change nothing:

   ```sh
   gh search issues "reason:completed" --owner <owner> --label goal --state closed --json repository,number,title,body,closedAt
   ```
2. **Name what is still open under it**, before anything else: each item, a few words and its number, and
   what is open below an item (`below`).
3. **Close it**, with a comment:

   ```sh
   gh issue close <n> -R <owner>/<repo> --comment "Reached, on the person's word. Still open under it: <the items, or nothing>."
   ```

   The items are written as the list writes them: `pasta #18, tofu #28 (1 open below)`. One of another
   owner than the goal's has that owner first (`someone/tofu #28`, from its `url`), and `, 3 more` at the
   end stands for the open ones that the call did not show.
4. **Say** that it is closed, and of what is still open under it, that each stays open as it is. The
   person may say "close them too" or "take them out": each on that word, for the ones they name.

Reached by mistake: `gh issue reopen <n>`, on their word.
