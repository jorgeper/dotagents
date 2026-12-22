---
name: spacemonkey-doctor
description: Use when the person asks whether this machine and its Space Monkey apps are in order ("check my apps", "spacemonkey doctor", "is everything running", "why can't I reach photos", "has pasta drifted", "which apps are behind"). Checks the tools, each installed app, and where an app's code departs from the standard. Read-only. Not for installing or changing how an app runs (spacemonkey-install), and not for a repo's work in progress (dev-status).
---

# Checking a machine and its Space Monkey apps

Three questions, answered by looking only: are the tools here, is each installed app running and reachable,
and has any app's code drifted from the standard. Nothing is installed, restarted or changed. What would
put a thing right is said, with what to say for it.

When the person names one app, check the tools and that app alone.

## The tools

| Tool | Look with | Needed for |
|---|---|---|
| Bun | `bun --version` | everything |
| Git | `git --version` | installing |
| GitHub CLI | `gh auth status` | releases, and a repo that is private |
| Tailscale | `tailscale version` | only when an app's network is Tailscale |
| Dev Tunnel | `devtunnel --version`, `devtunnel user show` | only when an app's network is a Dev Tunnel |

A tool no app here needs is not a fault: leave it out. Never print a token `gh` or `devtunnel` shows.

## Each installed app

An installed app is a folder `~/.<app>` with an `install.json`. For each:

| Look at | With | A fault when |
|---|---|---|
| The build | `build` in `~/.<app>/install.json` | it is a worktree, or has uncommitted changes: a try left running |
| Running | `<app> about --json` | it does not answer. `~/.<app>/logs/serve.log` says why: give its last lines, with nothing secret |
| The network | `<app> network` | it says the page cannot be reached |
| Reachable | ask the address `<app> network` gave, for any answer at all (`curl -s -o /dev/null -w "%{http_code}"`) | nothing answers |
| Start at sign-in | `<app> startup` | never a fault: say which |
| The command | `command -v <app>` | it is not on the PATH |

An app whose command is missing or older than these commands is said to be from before the standard
install: it is one of the apps still to be moved.

## Drift

For each app whose source folder is on this machine (`source` in its `install.json`, or the folder the
person names):

```sh
bunx github:jorgeper/spacemonkey check <the source folder> --json
```

It reads the folder and runs none of it. Exit 0 is no findings, 1 is findings, 2 is a folder that is not
a Space Monkey app. Each finding has `says` and `fix`: give both. `kit.pinned` against `kit.current`, and
the same for `look`, say how far behind the app is. When `bunx` cannot fetch the kit, run the app's own
`bun run standard` in that folder instead, and say that it checks against the kit the app pins, not the
newest.

## The answer

Short, worst first:

1. One line for the tools, naming only what is missing or not signed in.
2. A table, one row per app: its build, running or not, how it is reached, and how many findings.
3. Under it, each fault and each finding with what puts it right, and what to say for it: "install main"
   (`spacemonkey-install`), "work on …" for a finding that is a change to the app (`dev-start`).

With nothing wrong, say so in one line per app. End in the form the global rules give (🚧 what is still open, 👉 numbered options and a recommendation, 🏷️ the issues named), the
option for the worst fault first.
