---
name: spacemonkey-issues
description: Use when the person asks to see or browse a repo's GitHub issues ("show me the issues", "the open issues", "what issues are there", "what's waiting for me", "what needs confirming", "show me the video issues", "show me issue 19"). Read-only. Not for starting work on one (spacemonkey-start).
---

# Browsing the issues

The person keeps the work in GitHub issues and forgets what each number is. This shows them as one compact
table they can read at a glance and click. It changes nothing, and works in any repo with a GitHub remote,
set up for the Space Monkey skills or not.

When the repo has a skill of its own for this (`issues` in `.claude/skills` or `.agents/skills`), follow that one and stop reading this.

## Which issues

| Said | `gh issue list` with |
|---|---|
| "show me the issues", "the open issues" | `--state open` |
| "what's waiting for me", "what needs confirming" | `--state open --label "waits for confirmation"` |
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
| [#22](https://github.com/owner/repo/issues/22) | Video effects | Reverse after recording; the face filters were taken out | waits for you |
| [#19](https://github.com/owner/repo/issues/19) | Themes | Themes that come with the app, and one made from a description | open |

- **#**: the number, as a link to the issue (its `url`), so it can be clicked in the terminal.
- **Issue**: the title, shortened to a few words.
- **What it is**: one line, at most about twelve words, in plain words: what a person could do, or what goes
  wrong. Not how it is built.
- **Status**, the first that fits:

  | Status | When |
  |---|---|
  | `waits for you` | the label "waits for confirmation" |
  | `in progress` and the worktree's name | a `work/*` branch's commits name it |
  | `built` | open, no label, and commits on `main` name it: `git log --oneline -E --grep "#<n>\b" main` |
  | `bug` | the label |
  | `open` | none of the above |
  | `closed` and the date | closed |

Under the table, one line: how many, and the ones that wait for the person, by number ("2 wait for you to
try them: #21, #22"). Nothing else: no advice on what to do next unless asked.
