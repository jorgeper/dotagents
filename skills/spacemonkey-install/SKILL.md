---
name: spacemonkey-install
description: Use for how a Space Monkey app runs on this machine. Installing it ("install it", "install the release", "install 1.4.0", "install main", "update it"), trying work in progress ("try it", "install this worktree", "install 22"), "roll back", how its page is reached ("put it on Tailscale", "use a Dev Tunnel", "make it local"), "start it", "stop it", "start it at sign-in", and "what is it running", "what is installed". Not for cutting a version (dev-release), landing an item (dev-done) or checking a machine (spacemonkey-doctor).
---

# Installing a Space Monkey app, and how it runs

The app does all of this itself. This skill maps what was said to the app's own command, asks the person
the few things only they can answer, and reports what the command said. It never copies files, edits
`config.toml`, registers a task or sets up a network by hand: when a command fails, its words are reported
and the choices given.

## First

1. **Is it a Space Monkey app?** `package.json` in the repo depends on `spacemonkey`. When it does not,
   this skill has nothing to install here: any other project is installed with `dev-install`.
2. **The app's command.** `<app>` is the `name` in `package.json`. Once installed it is on the PATH
   (`command -v <app>`), and works from anywhere. Before that, and whenever the source is a worktree, the
   command is `bun src/main.ts`, run in the folder whose code is meant.
3. **Windows.** Installing, the network and start at sign-in are built for Windows. Elsewhere, say so
   before trying.

## What is said, and what is run

| Said | Run | Where |
|---|---|---|
| "install it", and nothing is installed yet | "A first install", below | the main checkout |
| "try it", "install this worktree", "install 22" | `bun src/main.ts install` | the item's worktree (`git worktree list`) |
| "install main", "put main back" | `<app> install main` | anywhere |
| "install the release", "install it" after a release was cut, "update it" | `<app> install release` | anywhere |
| "install 1.4.0" | `<app> install release 1.4.0` | anywhere |
| "roll back" | `<app> rollback`, after the yes below | anywhere |
| "put it on Tailscale", "use a Dev Tunnel", "make it local" | `<app> network tailscale`, `dev-tunnel` or `local` | anywhere |
| "start it", "stop it", "restart it" | `<app> start`, `stop`, `restart` | anywhere |
| "start it at sign-in", "do not start it at sign-in" | `<app> startup on`, `off` | anywhere |
| "what is it running", "what is installed" | "What is running", below | anywhere |

"Install it" when it is not plain which source is meant: in a worktree it is the worktree, after a
release was just cut it is the release, otherwise ask.

## Before every install: the plan

Run the same command with `--plan` first. It changes nothing and prints JSON:

| In the plan | Do |
|---|---|
| `build`, `installed` | say both in a few words: what runs now and what would |
| `installed` is a worktree, and of another item than the one this install is for | that item's try would end, and the person may be in the middle of it: `dev-install`, "Another item's try", holds here too. Asked by the person in this session, install, and begin the answer with whose try ends. In a lane that did not say so, do not install: stop, and say whose try it is |
| `database: "changes"`, `backupRemembered: false` | ask whether to save the data first: yes (`--backup`), no (`--no-backup`), or the same answer from now on for this app (add `--remember`). Recommend yes |
| `database: "changes"`, `backupRemembered: true` | say what `backup` says will happen; ask nothing |
| `database: "older"` | the install will refuse: say so, and that `<app> rollback` is the way back to older code |
| `first: true` | "A first install", below |
| `ports` other than the app's own | say that it moves, and to which |

Then run it with the flags the answers gave. A plan that shows nothing to ask about is followed by the
install without a question.

## A first install

Ask both before installing, in one message, with what is recommended:

1. **How the page is reached:** this computer only; Tailscale, under the app's own name, for the people of
   the tailnet; or a Dev Tunnel, for the one account that makes it. On a work machine, the Dev Tunnel.
2. **Whether it starts when they sign in to Windows.** Yes unless they say no (`--no-startup`).

Then, in the main checkout: `bun src/main.ts install` with the flags, and `<app> network <mode>` when the
answer was not this computer only. End with the address, and the link from `<app> web link` when the kit
signs the browser in.

## The network: where only the person can go on

`<app> network <mode>` ends with **exit code 3** when the next step is the person's: a sign-in in a browser,
approving a new device. Give them its sentence and its link as it printed them, wait for them to say it is
done, and run the same command again: it goes on from there. Any other failure is reported as it is.

## Roll back

Say first what `<app> rollback` does here: it goes back to the build before (`previous` in
`~/.<app>/install.json`), and, when the data was saved at that install, puts the data back as it was then;
what was written since is kept beside it, not in the app. `--keep-data` goes back to the code alone. Only
on a yes.

## What is running

`<app> about --json` (the version, the kit's and Tofu's, the build), `<app> network` and `<app> startup`.
When the app does not answer, say that it is not running, and read `build` and `previous` from
`~/.<app>/install.json`. Say it in three or four lines, and mark a build that is a worktree or has
uncommitted changes: that is work in progress, running where the app is really used.

## Rules

- **Only when asked, each time.** A yes for one install is not a yes for the next. A bundle the person
  picked that named this install is the ask; the plan is still read first, and one that shows the data's
  tables would change, or a first install, stops the bundle there (`dev-done`, "A bundle of steps"). A fix made after an
  install is not installed until the person says so.
- **A worktree's build is a try.** Say that the app now runs work in progress, and that "install main" or
  "install the release" ends the try. `dev-done` offers it when the worktree is landed.
- **After a release's install:** `plan.md` of the `dev-goals` skill, "Ticking a box".
- **Never work around a refusal.** A flag that skips a check is the person's to say.
- **A releaser** (its first message said so, or its terminal has the label `dev.run`) ends as `releaser.md`
  in the `dev-dispatch` skill's folder says, with no options.
- **Report** what ran before and what runs now, every line that is not a plain success, and anything the
  person must now do. Any session but a releaser ends in the form the global rules give. The options: after a try, "it is done"
  or "install main", and one bundle beside them, "it is done, release <version> and install it"; after a release is installed, "work on <n>" or "file an issue for …".
