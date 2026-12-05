---
name: spacemonkey-deploy
description: Use when the person asks to install, deploy or try a project's code ("deploy it", "deploy v0.3.0", "update the server", "roll back", "what is deployed", "what is it running") or to try work in progress ("try it", "run it", "deploy this worktree", "deploy 22"). Not for cutting a version (spacemonkey-release), and not for landing an item on main (spacemonkey-done).
---

# Deploying, and trying a change

Two different things are asked for with the same word:

| | What it is | Reaches | Asking |
|---|---|---|---|
| **A try** | work in progress, run on this machine | nobody | needs none |
| **A deploy** | a released version, installed where people use it | everyone who uses it | each time |

## First

1. **The repo's own skill wins.** When the repo has a skill of its own for deploying (`deploy` in `.claude/skills` or
   `.agents/skills`), follow that one and stop reading this.
2. **Read the project's section**: the heading `## How work is done here` in `AGENTS.md`. Not there: say the
   project is not set up for the Space Monkey skills and offer `spacemonkey-setup`. On a no, stop. A **More** row names a
   longer manual: read it before a deploy, and where its rules are stricter than these, they win.

## A try ("try it", "deploy this worktree", "deploy 22")

The **Try a change** row, run in the worktree that holds the item (`git worktree list`), with the quick
check first (the **Check a change** row).

- **A port and a folder of its own**, so two items do not meet: a port nothing listens on
  (`lsof -iTCP -sTCP:LISTEN -P -n`, or `ss -ltn` on Linux), never one the row says to keep clear, and
  throwaway files under the session's scratch folder, or one made with `mktemp -d`.
- **Give the person what they need to look at it**: the address, the app to open, the sign-in the try
  printed.
- **Stop it when the try is over**, and remove what it made.
- **No way to try is written down:** say so, say how you would run it, and offer to add the row.

Work in progress never goes where other people use the project. That gets only a released version.

## A deploy

**The Deploy row is `none`, or there is no such row** (a client app): there is nothing to install. Say so in
one line, and say what may have been meant: cutting a release (`spacemonkey-release`), or a try.

**The Deploy row has commands:**

| Said | Run |
|---|---|
| "deploy it", "update it" (a version was just cut) | the row's command to install the newest |
| "deploy v0.3.0" (a tag that exists) | the row's command to install that tag |
| "what is deployed" | the row's command to list. It only looks |
| "roll back" | the row's command to roll back, after the yes below |

"Deploy it" when work is on `main` and no version holds it yet is two asks: cutting one (`spacemonkey-release`),
then installing it. Say that both will happen before the first.

## Rules for a deploy

- **Only when asked, each time.** A yes for one deploy is not a yes for the next. A fix made after a deploy
  is not deployed until the person says so.
- **Only a tag that exists.** Never a branch, a worktree or a commit, unless the person asks for exactly
  that in words, that time.
- **Never work around a refusal.** Say what the command said and what the choices are. A flag that skips a
  check is the person's to say, never yours to add.
- **Nothing else on the server.** Only the commands the row and its manual name. Anything more, say the
  command for the person to run themselves.
- **Before a roll back**, say what is lost (what the manual says: data written since, usually) and that a
  fixed version may be better. Only on a yes.
- **Report what it said**, word for word where it matters: what ran before and what runs now, every line
  that is not a plain success, and anything the person must now do themselves.
