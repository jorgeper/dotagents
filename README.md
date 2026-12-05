# brain-os

My global agent setup, in one place: how my AI agents behave on every machine and in every project, and the skills they have everywhere.

It covers Claude Code, Codex and GitHub Copilot CLI.

| Part | What it is |
|---|---|
| [`global/AGENTS.md`](global/AGENTS.md) | The global rules every agent reads in every session: keeping secrets on the machine, checking before large uploads, and how I work on a project. |
| [`skills/`](skills) | Skills available in every project. |
| [`install.sh`](install.sh) | Links both into the places each agent looks. |
| [`AGENTS.md`](AGENTS.md) | Instructions for agents working on this repo itself. |

Global MCP servers will live here too. There are none yet.

## Set up a machine

```bash
git clone https://github.com/jorgeper/brain-os ~/src/brain-os
~/src/brain-os/install.sh
```

The repo is private, so sign in to GitHub first (`gh auth login`).

New agent sessions pick everything up. The script is safe to run again, and it leaves alone any real file or folder already sitting where a link would go.

### What the script links

The global rules are one file. Each agent reads it under a different name:

| Agent | Global rules path |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| GitHub Copilot CLI | `~/.copilot/copilot-instructions.md` |

Each skill folder is linked into two places:

| Agent | Skills folder |
|---|---|
| Codex and GitHub Copilot CLI | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |

### Extra setup for the `brain-*` skills

They need to know where the brain vault is on this machine. Either set `BRAIN_VAULT` to its folder, or put the path in a one-line file:

```bash
mkdir -p ~/.config/brain
echo "$HOME/path/to/vault" > ~/.config/brain/vault
```

## Update

Cloning is not enough by itself: a machine needs the clone plus one run of `install.sh`. After that, the agents read straight from the clone.

| What you do | What's needed |
|---|---|
| Edit an existing skill, or the global rules, on this machine | Nothing. The next agent session has the change. |
| Add a new skill on this machine | Run `~/src/brain-os/install.sh` once, so the new folder gets linked. |
| Get those changes onto another machine | Commit and push here, then `git -C ~/src/brain-os pull` there. If the pull brought a new skill, run `install.sh` there too. |

The script is safe to run at any time, so when in doubt, run it.

## Skills

| Skill | What it does |
|---|---|
| [`ai-game-cozy-assets`](skills/ai-game-cozy-assets/SKILL.md) | Writes image prompts and generates front, back, left and right views of cozy stylized 3D game assets that match a bundled tree reference. Saves each asset's images and prompts in its own folder under the project's `assets/`. |
| [`ai-game-photo-prep`](skills/ai-game-photo-prep/SKILL.md) | Prepares four photos of an object for Tripo.ai: removes backgrounds, crops, and exports reasonably sized PNGs named front, left, back and right. Accepts HEIC and other common formats. |
| [`ai-game-photo-restyle`](skills/ai-game-photo-restyle/SKILL.md) | Turns toy or object photos into cute, softly faceted game-asset turnaround images for Tripo.ai, using bundled visual references for a consistent look. |
| [`ascii-3d`](skills/ascii-3d/SKILL.md) | Builds animated, surface-lit 3D ASCII screensavers and previews, with a self-contained HTML starter. |
| [`brain-add`](skills/brain-add/SKILL.md) | Saves or changes a note in my Obsidian brain vault the way the vault's own `AGENTS.md` says to: picks the category and topics, starts from the matching template, sets the created date and time, adds subject tags and a `github` link to the note itself, and checks for an existing note first. |
| [`brain-ask`](skills/brain-ask/SKILL.md) | Answers questions from the brain vault without loading all of it: searches by category, topic, date, name and text, reads the matching notes, and says which notes the answer came from. Read-only. |
| [`diagram-design`](skills/diagram-design/SKILL.md) | Draws diagrams as self-contained HTML with inline SVG in an editorial style, and exports them to SVG. Not mine: a pinned copy of someone else's skill, see below. |
| [`herdr-update`](skills/herdr-update/SKILL.md) | Updates a [Herdr](https://herdr.dev) layout's GitHub repo from the layout and mods I develop locally, or publishes it the first time. It also pulls a layout's repo into a Mac's Herdr, and describes the safe edit-and-test loop for Herdr mods. |
| [`work-deploy`](skills/work-deploy/SKILL.md) | Installs a released version where a server app's `AGENTS.md` says, lists what is deployed, rolls back, and runs a project's way to try work in progress. Says so when a client app has nothing to deploy. |
| [`work-done`](skills/work-done/SKILL.md) | Finishes an item: checks it, puts its commits on the local `main`, comments on its issues and marks them "waits for confirmation", and removes the worktree. Also drops an item, and closes the issues I confirm. |
| [`work-issues`](skills/work-issues/SKILL.md) | Shows a repo's GitHub issues as one compact table with a link, a line saying what each is, and where it stands. Read-only. |
| [`work-release`](skills/work-release/SKILL.md) | Cuts a version from `main` under the channel I name (alpha, beta, stable for a client app; candidate, release for a server app): changelog, tag, push, and a check that the release landed. |
| [`work-setup`](skills/work-setup/SKILL.md) | Sets a repo up for the `work-*` skills: writes the "How work is done here" section of its `AGENTS.md` with the project's own commands, and adds a changelog and the issue label. |
| [`work-start`](skills/work-start/SKILL.md) | Starts work on an issue, or several, in a git worktree of its own, or adds an issue to the worktree the session is in. Says what is in progress. |

### Skills copied from elsewhere

These are pinned copies, so they stay as they were when I read them and do not update themselves.

| Skill | Source | Pinned at |
|---|---|---|
| `diagram-design` | The `skills/diagram-design` folder of <https://github.com/cathrynlavery/diagram-design> | Commit `d74d8c2`, copied 2026-11-21 |

To refresh one, replace its folder with the same folder from a newer commit, read what changed, and update
the commit and date in this table:

```bash
git clone --depth 1 https://github.com/cathrynlavery/diagram-design /tmp/diagram-design
rm -rf ~/src/brain-os/skills/diagram-design
cp -R /tmp/diagram-design/skills/diagram-design ~/src/brain-os/skills/diagram-design
git -C /tmp/diagram-design rev-parse --short HEAD   # the new commit for the table
```

