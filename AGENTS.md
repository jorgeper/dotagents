# dotagents

dotagents is the person's global agent setup: the rules every agent follows on every machine, and the skills available everywhere. This file is for agents working on this repo. The rules agents follow everywhere else are in `global/AGENTS.md`.

## Layout

- `instructions/AGENTS.md` — the global rules, installed for every agent on every machine. Not the same as this file, which is only for work on this repo. `install.sh` copies it to each agent's global instructions path.
- `skills/` — one folder per skill, each with a `SKILL.md`. `install.sh` copies each one into the agents' skill folders.
- `statusline/` — `statusline.py`, the status line Claude Code and Copilot CLI run, copied to each. `configure.py` turns it on in each agent's own settings file and picks Codex's footer items to match; `install.sh` runs it, and it is not copied to a machine.
- `install.sh` — makes every copy, and remembers what it copied. The README lists what goes where.

## Installing it on a machine, and after every change

The agents do not read this clone. They read copies that `install.sh` makes, so:

- Asked to install dotagents on a machine: clone it to `~/src/dotagents` if it is not there, then `bash install.sh --release` (in Git Bash on Windows), which installs the newest release. Report each line it prints.
- Edit here, never in the copies (`~/.claude/skills`, `~/.agents/skills`, `~/.claude/CLAUDE.md` and the others). A machine gets releases (`vX.Y.Z` tags), not `main`: a change reaches the machines once it is landed, released and refreshed there. To try a change before that, `bash install.sh` in its worktree installs what the worktree holds on this machine.
- A line starting `EDITED` means a copy was changed on this machine. Never run `--force` unasked: show the difference and ask, as the `dotagents-refresh` skill says.
- After a successful install run `bash install.sh --release --doctor` for the same release. Offer to install missing review plugins as `dotagents-refresh` says; never install them silently. From Windows PowerShell follow that skill's Git Bash instructions.

## Changing the global rules

- There is one rules file for every agent. Edit `instructions/AGENTS.md`; never create a second copy for one tool.
- A rule that applies to a single agent goes in its own section, with the agent named in the heading and a first line saying other agents skip it.
- Every agent loads this file in every session, so each line costs context everywhere. Add a rule only when it should change behavior in every project, and keep it short.

## Skills

Skills have no namespaces, so the name does the grouping. When a new skill belongs with others that work on the same thing, start its name with that thing, then a hyphen, then what it does:

- `brain-add`, `brain-ask` — the skills for the brain vault
- `spacemonkey-start`, `spacemonkey-done` — the skills for how work is done in every project
- `dotagents-refresh` — the skills for this repo itself
- `ai-game-cozy-assets`, `ai-game-photo-prep` — the skills for making AI game assets
- a third vault skill would be `brain-tidy`, not `tidy-brain` or `vault-cleanup`

Before naming a skill, list `skills/`. If a prefix for its subject already exists, use it. If the skill starts a subject that will plausibly get more skills, give it a prefix from the start. A skill that stands alone needs no prefix. Names are kebab-case, and the folder name is the skill's `name`.

When adding or renaming a skill:

- Add or update its row in the skills table in `README.md`.
- To try it, run `bash install.sh` in the worktree, so the new folder is copied into place on this machine.
- Keep per-machine details, such as local paths, out of the skill. Have it read them from an environment variable or a config file, as the `brain-*` skills do.

## The status line

- `statusline.py` runs on every machine, on Python 3.7, with nothing to install: only the standard library, and nothing that is missing on Windows (`fcntl`, `termios`, `/dev/tty` without a fallback).
- It reads and writes bytes as UTF-8 itself. A Windows pipe is in the system code page, where printing an emoji fails.
- An agent's settings file is the person's: `configure.py` sets the keys in `wanted()` and nothing else, and refuses a file it cannot change safely. A new key is tried on a file with other settings, with comments, and with the key already set to something else.

## Keeping the repo safe

- This repo is public. Files and commit messages may name and link to private repositories. Keep private contents, credentials and personal data out. Configuration that needs a token reads it from the environment.
- When `install.sh` gains or loses a destination, update the tables in `README.md` to match.

## How work is done here

This project follows the `spacemonkey-*` skills (spacemonkey-start, spacemonkey-review, spacemonkey-address, spacemonkey-done, spacemonkey-issues, spacemonkey-release, spacemonkey-deploy).
They read this table. `spacemonkey-setup` wrote it; change a row by hand when it is wrong.

| | |
|---|---|
| Kind | client app: it is installed on each machine, not served |
| Worktrees | `../dotagents-work/<slug>` (beside the main checkout), on the branch `work/<slug>` |
| Check before landing | `bash -n install.sh`, then a whole install into a throwaway home: `HOME="$(mktemp -d)" bash install.sh` must end with status 0 |
| Try a change | `bash install.sh` in the worktree: this machine's agents then have the worktree's rules and skills, in sessions started after it. When the try is over, `bash install.sh --release` in the main checkout puts the newest release back |
| Channels | candidate, stable. A machine takes a stable release with "refresh dotagents"; a candidate reaches a machine only when it is asked for by name (`bash install.sh --release v0.2.0-rc.1`) |
| Version is kept in | the tag |
| Release | push the tag, then make the GitHub release for it with that version's section of `CHANGELOG.md` as its notes (`gh release create <tag> --title "dotagents <version>" --notes-file <the section>`). Nothing is built; the release has no files |
| Deploy | none: each machine takes a release with "refresh dotagents" (the `dotagents-refresh` skill) |

The people who use dotagents are the person, on each of their machines, and the agents that read it. A line in `CHANGELOG.md` says what an agent now does differently, or what the person can now ask for.
