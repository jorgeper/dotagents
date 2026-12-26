---
name: dev-review
description: Use in a repo set up for the dev skills when the person asks for a review of the work in an item's worktree ("review this", "do a code review", "review issue 22", "review it again"), also by a session that did not write the code ("review it with codex", "have another session review it", "have another agent review it"). Has Matt Pocock's code-review skill review the item's commits, shows the findings and writes them on the item's issue. Not for a pull request, and not for fixing what a review found (dev-address).
---

# Reviewing an item

The work in an item's worktree is reviewed before it lands: against the issue it was built for, and against
the project's written rules. The reviewing itself is done by **Matt Pocock's `code-review` skill**. This
skill hands it the item, numbers what it finds, shows that to the person, and writes it on the issue, where
`dev-address` and `dev-done` read it.

The issue is the record. The person reads the review in the conversation, never on GitHub.

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for this (`review` in
   `.claude/skills` or `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the dev skills and offer `dev-setup`. On a no, stop.
3. **Know where you are**, from git and not from memory:

   ```sh
   git rev-parse --show-toplevel                 # the checkout this session is in
   git worktree list --porcelain | head -1       # <main>, the main checkout: always the first entry
   ```

   The item is the worktree the session is in, or the one named. In the main checkout with none named, ask
   which item; with no worktree at all, say there is nothing to review.

   `<base>` below is what the item is built on, `main` or the branch of its goal:
   `python <the dev-dispatch skill's folder>/branches.py base`, run in the worktree. Against anything else the review
   would take in what other items did.
4. **Matt Pocock's skill must be there.** Look in your list of skills for `code-review` from his skills
   (`mattpocock-skills:code-review` in Claude Code). Another skill that is also called `code-review` is not
   it. When it is not there, **stop: review nothing in its place.** Say that the review needs his skills,
   and how to get them:

   | Agent | Run |
   |---|---|
   | Claude Code | `claude plugin install mattpocock-skills@claude-plugins-official` |
   | Codex | `codex plugin marketplace add mattpocock/skills`, then `codex plugin add mattpocock-skills@mattpocock` |
   | Copilot CLI | `copilot plugin marketplace add mattpocock/skills`, then `copilot plugin install mattpocock-skills@mattpocock` |
   | another agent | what <https://github.com/mattpocock/skills> says under "Installation" |

   A session started before the install does not have the skill: say that a new session is needed.

## Who reviews

| Said | Who |
|---|---|
| "review this", "review it again", a lane's step "review" | this session, by the rest of this file |
| "review it with codex", "have another session review it", "have another agent review it", a lane's step "review by another" or "review with codex" | a reviewer: a session of its own, opened in the item's worktree, that did not write the code. `reviewer.md` in the `dev-dispatch` skill's folder, "Opening one", says how it is opened and what is done when it reports |
| "have another session try it and review it", "try and review it with codex", and every lane's step "review by another" or "review with codex" | the same reviewer, which uses the item before it reads the code, with the issue alone to go by, and writes what it saw on the issue (`reviewer.md`, "It uses the item") |
| "have a session try it", "have an agent try it", "try it with a tester", a lane's step "try by another" | nobody: that is a tester, which uses the item and reviews nothing (`dev-prove`) |

A reviewer is asked for by name, and never opened in the place of a plain "review it". A session that is
one (its first message said so, or its terminal has the label `dev.review`) follows this file as
`reviewer.md` says, "What a reviewer does": it asks nothing, and ends as that file says in place of step 7.

## Rules

- **Nothing is changed.** No file is edited, nothing is committed, landed or pushed. The one thing written
  is the comment on the issue, and calling this skill is the yes for it.
- **The findings are his skill's.** Add none of your own and drop none without saying so.
- **Ask nothing.** Review, write, show, stop. In a lane the person picked that names the next step, go on
  to that step in place of stopping (`dispatched.md` in the `dev-dispatch` skill's folder, "A lane").

## The review

1. **What is reviewed is committed.** `git status --short` in the worktree. Changes not committed are not
   in the review: show them and ask whether to commit them first or review without them.

   ```sh
   git log --oneline <base>..HEAD                # none: say there is nothing to review, and stop
   git rev-parse HEAD                            # <commit>: the commit this review is of
   ```
2. **The issues**, from the commits, never from the worktree's name:

   ```sh
   python <the dev-dispatch skill's folder>/branches.py refs      # in the worktree: #14, or someone/kiln#3 for one of another repo
   ```

   Read each one whole: `gh issue view <n> --comments`. The decisions are in the comments.
3. **The earlier rounds.** In those comments, a review written by this skill starts with a marker
   (`<!-- dev-review ... -->`), and an answer to one with `<!-- dev-address ... -->`. Note
   every finding that was answered "left alone", and why. A marker written before the skills were renamed
   says `spacemonkey-` where these say `dev-`: it counts the same.
4. **Have his skill review it.** Call his `code-review` skill with:
   - the fixed point: `<base>`;
   - the spec: the text of each issue, with its comments, as you just read it. Hand it over; do not leave
     his skill to look for it;
   - nothing else. It finds the project's written rules itself.

   When his skill says its own setup is missing (`/setup-matt-pocock-skills`), stop and tell the person: that
   setup is theirs to run.
5. **Number the findings**, from his two reports, the worst first. A reviewer that used the item first
   puts what did not do what the issue says before them, each marked **Tried** (`reviewer.md`, "It uses
   the item"): those are its own, and the only ones that are not his skill's. For each:
   - which report it is from: **Spec** or **Standards**;
   - the file and line;
   - what is wrong, and why it matters, in a sentence or two;
   - `(judgement call)` when his skill marked it as one.

   Leave out a finding that an earlier round answered "left alone" when the code it is about has not changed
   since, and say under the list how many were left out for that.
6. **Write it on the issue.** One comment, on the issue with the lowest number of those the commits name:

   ```markdown
   <!-- dev-review commit=<commit, whole> findings=<how many> -->
   ## Code review of `<commit, short>`

   `<base>..<commit, short>`, <n> commits, against #<n> and the project's written rules. Reviewed by Matt Pocock's `code-review` skill.

   1. **Spec** · `web/main.ts:120` · The banner stays up after Save As. The issue asks for it to go once the file is saved.
   2. **Standards** · `mac/Sources/AppDelegate.swift:310` · Possible duplicated code: the file is read in three places. (judgement call)
   ```

   The marker is the first line, exactly in that form: the other skills read it and not the words. With no
   findings, write the comment all the same, with `findings=0` and the line "Nothing found.", so that it
   is known the item was reviewed.

   **The commits name no issue:** there is nowhere to write it. Show the review, and say that it is not
   recorded, so `dev-done` will not know of it.
7. **Show the person** the same numbered list, as short as on the issue, and under it one line: they can say
   "address" for all of it, "address 1 and 3" for some, or name a finding to leave alone. Then stop.

## A later round

"Review it again" is the same from the top: the whole change since `<base>`, not only what was fixed, since a
fix can break something elsewhere. It is a new comment with its own commit and its own numbers from 1.
