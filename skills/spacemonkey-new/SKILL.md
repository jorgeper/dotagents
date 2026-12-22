---
name: spacemonkey-new
description: Use when the person asks for a new Space Monkey app ("make a new app called photos", "start a Space Monkey app for my recipes", "create the hello world app"). Makes the app from the kit's template, checks it, asks before making its repo, and offers the icon and the first install. Not for installing an app that exists (spacemonkey-install), and not for starting work on an issue (dev-start).
---

# A new Space Monkey app

The kit writes the whole app: `spacemonkey new` gives it its code, page, icons, `AGENTS.md`, README and
changelog. This skill runs that, checks the result, makes the repo once the person says yes, and says what is next. It writes no file
of the app by hand: when something a new app should have is missing, that is a change to the kit's
template, and it is said, not patched here.

## What is needed

| | From | When not said |
|---|---|---|
| The name | the person: lower-case letters, digits and `-`, starting with a letter. It is the command, the folder `~/.<name>` and the repo | ask |
| What it is for | the person, in a sentence | ask: it goes in the README and in the app's `about` |
| Where the clone goes | the folder named in `~/.config/dev/home` | `~/src`, and say so |
| The GitHub owner | the person | the account `gh api user --jq .login` gives; named in the question before the repo is made |
| Private or public | the person | private |

Stop when `<folder>/<name>` or the home `~/.<name>` is already there, or when a command of that name is on
the PATH (`command -v <name>`): say which, and ask for another name.

## Making it

1. **The app**, from the newest kit release:

   ```sh
   cd <the clones folder>
   bunx github:jorgeper/spacemonkey new <name>
   cd <name> && git init -b main && bun install
   ```

2. **Say what it is for** in the two places the template marks: the `about` sentence in `src/app.ts` and the
   first paragraph of `README.md`. Nothing else is changed yet.
3. **Check it:** `bun run typecheck`, `bun test`, then `bun run standard`. The tests write `api.json`: it is
   committed. Anything `standard` names in a new app is a fault of the kit's template: say what it named.
4. **The first commit**, after reading what it holds (`git add -A`, `git diff --cached --stat`): a new app
   has no secrets, and `.gitignore` already keeps `.env*` out.
5. **The repo, and the first push: ask first.** Everything so far stayed on this machine; this does
   not. Say, in a few lines: the repo it would make (`<owner>/<name>`) and that it is private, what the
   first commit holds (how many files, and that nothing secret is in it), and that a yes makes the repo
   and pushes `main`. Ask once, and wait. Only when the person asked for the repo in their own words
   ("and make its repo", "push it to my GitHub") is that already the yes. On a yes:

   ```sh
   gh repo create <owner>/<name> --private --source . --push
   ```

   On a no, the app is whole and local: say "make its repo" is what to say later, and that installing a
   release needs it. A refusal from GitHub (the name is taken, no right to make repos for that owner) is
   said, with the choices.

## Then say, and offer

- Where the app is, its repo, and its ports (`port` in `src/app.ts`, and the one after it for the page).
- **Its icon** is its first letter until it has a drawing: "say 'design its icon'" (`spacemonkey-iconography`).
- **It is not installed.** "Say 'install it'" (`spacemonkey-install`), which asks how the page is to be
  reached and whether it starts at sign-in. Give this and the icon as options, the install first, and
  pick neither for the person.
- Work on it from here on is `dev-start`, in a worktree: its `AGENTS.md` has the table.
