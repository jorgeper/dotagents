---
name: dev-issues
description: Use when the person asks to see or browse a repo's GitHub issues ("show me the issues", "the open issues", "show me the video issues", "show me issue 19") or to file one ("file an issue for that", "create an issue for the banner that stays up", "add that to issue 19"). Not for starting work on one (dev-start).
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
git log --format=%B main..<branch> | grep -oE "Refs #[0-9]+" | sort -u
```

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
  | `built in part` | open, and commits on `main` name it: `git log --oneline -E --grep "#<n>\b" main` |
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
   - the body: what happens and what should, how to see it, and every decision already made about it in
     this conversation. Leave out how to build it unless that was decided.
   - the label `bug` for something that goes wrong, when the repo has that label.
3. **Look at the open goals**, in one call, and find the one it goes under, as `dev-goals` says ("Putting
   an issue under a goal"). That is nearly always told and not asked: it says when there is a question.
4. **Read it for secrets and personal data** before it leaves, as the global rules say, then
   `gh issue create -R <owner>/<repo> --title "<title>" --body-file <a file in the scratch folder> --parent <the goal's url>`,
   with `--label bug` where step 2 says so, and without `--parent` when it goes under no goal.
5. **Say** its number as a link and what it is, then in one line the goal it was filed under, by its short
   name, and that this goal is next or later when it is not now. Filed under none, say that. Then what
   could be done next: "work on <n>" to start it (with the others of its lane, when it joined one), or nothing,
   when the person said it is for later or it has to wait for another one.
