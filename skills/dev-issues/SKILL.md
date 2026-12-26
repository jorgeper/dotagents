---
name: dev-issues
description: Use when the person asks to see or browse a repo's GitHub issues ("show me the issues", "the open issues", "show me the video issues", "show me issue 19"), to file one ("file an issue for that", "create an issue for the banner that stays up", "add that to issue 19"), or says how hard one is ("18 is light", "that one is hard work"). Not for starting work on one (dev-start).
---

# The issues

The person keeps the work in GitHub issues and forgets what each number is. This shows them as one compact
table they can read at a glance and click, and files a new one when asked. It works in any repo with a
GitHub remote, set up for the dev skills or not. Browsing changes nothing.

When the repo has a skill of its own for this (`issues` in `.claude/skills` or `.agents/skills`), follow that one and stop reading this.

## Which issues

| Said | `gh issue list` with |
|---|---|
| "show me the issues", "the open issues" | `--state open` |
| "the closed ones", "what was done lately" | `--state closed --limit 15` |
| "the video issues", "anything about themes" | `--state all --search "<words>"` |
| "show me issue 19" | `gh issue view 19 --comments`: say what it is and where it stands in a few lines, no table |

Always with `--limit 100 --json number,title,body,labels,state,updatedAt,url`, and read each body: the "what
it is" line comes from it, not from the title alone.

What is in progress is read from the worktrees. For each `work/*` branch in `git worktree list`:

```sh
python <the dev-dispatch skill's folder>/branches.py refs <the worktree>
```

It prints the issues that the worktree's own commits name, one a line: `#14`, or `someone/kiln#3` for one of another repo.

## The table

Newest first. One row per issue, nothing wrapped onto a second line where it can be helped:

| # | Issue | What it is | Status |
|---|---|---|---|
| [#22](https://github.com/owner/repo/issues/22) | Video effects | Reverse after recording; the face filters were taken out | in progress: 22-reverse-video |
| [#19](https://github.com/owner/repo/issues/19) | Themes | Themes that come with the app, and one made from a description | open |

- **#**: the number, as a link to the issue (its `url`), so it can be clicked in the terminal.
- **Issue**: the title, shortened to a few words.
- **What it is**: one line, at most about twelve words, in plain words: what a person could do, or what goes
  wrong. Not how it is built.
- **Status**, the first that fits:

  | Status | When |
  |---|---|
  | `in progress` and the worktree's name | a `work/*` branch's commits name it |
  | `built`, and where ("built, on goal/search") | open, with the label `built`: it is on the branch of its goal, and not on `main` (`branch.md` of the `dev-goals` skill) |
  | `built in part` | open, and commits on `main` name it: `python <the dev-dispatch skill's folder>/branches.py refs <main> main <n>` |
  | `goal`, its place and how far it is ("goal, now: 2 of 5") | the label `goal`: its `place`, `done` and `of` in the one call of `dev-goals` |
  | `bug` | the label |
  | `open` | none of the above |
  | `closed` and the date | closed |

Under the table, one line: how many, and the ones in progress, by number ("2 are in progress: #21, #22").
Nothing else: no advice on what to do next unless asked.

"Show me my goals", "what is under the search goal" and "count now" are `dev-goals`.

## Filing one

Asking for an issue is the yes for filing it. A bug only mentioned in passing is offered first, as
`dev-start` says. A goal ("make a goal: ...") is not filed here: `dev-goals` has its form.

1. **Look for one that already says it:** `gh issue list --state all --search "<words>"`. When there is
   one, name it and ask whether to add to it (`gh issue comment <n>`) or file a new one.
2. **Write it** for someone who was not in this conversation:
   - the title: what a person sees go wrong, or what they could do, in a few words;
   - the body's first line, with an empty line after it: how hard the work is ("How hard it is", below);
   - the rest of the body: what happens and what should, how to see it, and every decision already made about it in
     this conversation. Leave out how to build it unless that was decided.
   - the label `bug` for something that goes wrong, when the repo has that label.
3. **Look at the open goals**, in one call, and find the one it goes under, as `dev-goals` says ("Putting
   an issue under a goal"). That is nearly always told and not asked: it says when there is a question.
4. **Read it for secrets and personal data** before it leaves, as the global rules say, then
   `gh issue create -R <owner>/<repo> --title "<title>" --body-file <a file in the scratch folder> --parent <the goal's url>`,
   with `--label bug` where step 2 says so, and without `--parent` when it goes under no goal.
5. **Say** its number as a link and what it is, with how hard you wrote that it is.
   Then in one line the goal it was filed under, by its short name, and that this goal is next or later when
   it is not now. Filed under none, say that. Then what could be done next: "work on <n>" to start it (with
   the others of its lane, when it joined one), or nothing, when the person said it is for later or it has
   to wait for another one.

## How hard it is

An issue says whether its work is light, usual or hard, and why, so that a model can be picked for its
session (`models.md` of the `dev-dispatch` skill). Whoever files or plans it knows the work. The planner
reads the title and this line only, and cannot know.

| | The work |
|---|---|
| `light` | a wording fix, or a clear bug in one place |
| `hard` | the cause is unknown, or several parts change at once |
| `usual` | everything else, most new features too, and whenever you cannot tell |

Judge by what you know when you write it, and read no code for it alone.

It is the **first line of the issue's body**, written exactly so, since a script reads it:

```markdown
How hard: hard, nobody knows the cause yet.
```

- **The reason is a few words** about the work, on the same line.
- **No issue says which model or effort to work it with**, in this line or below: what light, usual and hard
  work runs on is the person's setting. Only when the person named one for this very issue does the text say
  so, in a sentence of its own and as their word. No session is opened by that sentence: tell them the words
  that do it ("start 44 with opus").
- **An issue with no such line is usual.** Do not go through old ones to add it. One that is planned or
  worked out anew gets it, since it was read for that.
- **A goal has none:** nobody works on a goal itself.
- **The person's word counts over the one that is there.** "18 is light" is the yes for writing it, as
  `How hard: light, the person said so.`, or `How hard: light, the person said so: it is one label.` when
  they gave a reason. No session changes such a line by itself: one that thinks it is wrong says so, and
  asks. To a planner with a board a number alone is a lane, so there an issue is named with its repo
  ("pasta 18 is light").
- **No model changes** in a session that is open already.

For a script, the pattern is the one in the first command below, and stands in one more place, the call of
`dev-goals`: every `\r` is taken out of the body, and the first line that fits is the one that counts.

```sh
# reading it, with the title and without the rest of the text. null: it does not say, so it is usual
gh issue view <n> -R <owner>/<repo> --json title,state,body --jq \
  '{title, state, how_hard: [.body | gsub("\r";"") | split("\n")[] | capture("^How hard: (?<how>light|usual|hard)(?:, (?<why>.+?))?\\.?$")][0]}'
# writing it on an issue that is there: put the line first with an empty line after it,
# or in the place of the one it has, and change nothing else
gh issue view <n> -R <owner>/<repo> --json body --jq .body > <scratch folder>/issue.md
gh issue edit <n> -R <owner>/<repo> --body-file <scratch folder>/issue.md
```

Read it right before it is written, and read it back after. On Windows run these in Git Bash: Windows
PowerShell's `>` puts a mark before the first line, and the line is then no longer found.
