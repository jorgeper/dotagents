# dotagents

My global agent setup, in one place: how my AI agents behave on every machine and in every project, and the skills they have everywhere.

It covers Claude Code, Codex and GitHub Copilot CLI.

| Part | What it is |
|---|---|
| [`global/AGENTS.md`](global/AGENTS.md) | The global rules every agent reads in every session: keeping secrets on the machine, checking before large uploads, and how I work on a project. |
| [`skills/`](skills) | Skills available in every project. |
| [`install.sh`](install.sh) | Copies both to the places each agent looks. |
| [`AGENTS.md`](AGENTS.md) | Instructions for agents working on this repo itself. |

Global MCP servers will live here too. There are none yet.

## Set up a machine

Open any agent on the new machine and tell it: "here is my dotagents, github.com/jorgeper/dotagents, install it". Or by hand:

```bash
git clone https://github.com/jorgeper/dotagents ~/src/dotagents
bash ~/src/dotagents/install.sh --release
```

That installs the newest release. The repo is private, so sign in to GitHub first (`gh auth login`). On Windows, run both lines in Git Bash, which comes with Git for Windows.

New agent sessions pick everything up.

### What the script copies

It copies; it does not link, so it works the same on macOS, Linux and Windows.

The global rules are one file. Each agent reads it under a different name:

| Agent | Global rules path |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| GitHub Copilot CLI | `~/.copilot/copilot-instructions.md` |

Each skill folder is copied into two places:

| Agent | Skills folder |
|---|---|
| Codex and GitHub Copilot CLI | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |

The script remembers what it copied in `~/.config/dotagents/installed`, and where the clone is in `~/.config/dotagents/source`. With those it can tell three things apart:

| It prints | Meaning |
|---|---|
| `install`, `update`, `remove` | a copy that was added, brought up to date, or taken away because the skill is no longer here |
| `replace` | a link left by the old installer, now a copy |
| `EDITED` | a copy that was changed on this machine since it was installed. It is left alone, and the script ends with status 2 |

Add `--check` to see what would change and change nothing, and `--force` to also replace the edited copies.

### Releases, and trying a change

A machine gets releases, not `main`. A release is a tag `vX.Y.Z`, cut with the `spacemonkey-release` skill, and `CHANGELOG.md` says what each one holds.

| Command | Installs |
|---|---|
| `bash install.sh --release` | the newest release this clone knows of (`git fetch --tags` first) |
| `bash install.sh --release v0.3.0` | that release |
| `bash install.sh` | what the checkout holds right now, committed or not: for trying a change on the machine where dotagents is worked on |

A release is read from its tag, so installing one changes nothing in the clone's folder. `~/.config/dotagents/version` says what a machine has.

### Extra setup for the `brain-*` skills

They need to know where the brain vault is on this machine. Either set `BRAIN_VAULT` to its folder, or put the path in a one-line file:

```bash
mkdir -p ~/.config/brain
echo "$HOME/path/to/vault" > ~/.config/brain/vault
```

## Update

The copies do not follow the clone by themselves. Tell an agent "refresh dotagents" (the `dotagents-refresh` skill), or:

```bash
git -C ~/src/dotagents fetch --tags origin
bash ~/src/dotagents/install.sh --release
```

| What you do | What's needed |
|---|---|
| Edit a skill or the global rules | Edit in a worktree of the clone, never in the copies. `bash install.sh` there tries it on this machine. |
| Add, rename or remove a skill | The same. Copies of a skill that is gone are removed. |
| Get those changes onto every machine | Land it, cut a release ("cut a release"), then "refresh dotagents" on each machine. |

## Skills

| Skill | What it does |
|---|---|
| [`ai-game-cozy-assets`](skills/ai-game-cozy-assets/SKILL.md) | Writes image prompts and generates front, back, left and right views of cozy stylized 3D game assets that match a bundled tree reference. Saves each asset's images and prompts in its own folder under the project's `assets/`. |
| [`ai-game-photo-prep`](skills/ai-game-photo-prep/SKILL.md) | Prepares four photos of an object for Tripo.ai: removes backgrounds, crops, and exports reasonably sized PNGs named front, left, back and right. Accepts HEIC and other common formats. |
| [`ai-game-photo-restyle`](skills/ai-game-photo-restyle/SKILL.md) | Turns toy or object photos into cute, softly faceted game-asset turnaround images for Tripo.ai, using bundled visual references for a consistent look. |
| [`ascii-3d`](skills/ascii-3d/SKILL.md) | Builds animated, surface-lit 3D ASCII screensavers and previews, with a self-contained HTML starter. |
| [`brain-add`](skills/brain-add/SKILL.md) | Saves or changes a note in my Obsidian brain vault the way the vault's own `AGENTS.md` says to: picks the category and topics, starts from the matching template, sets the created date and time, adds subject tags and a `github` link to the note itself, and checks for an existing note first. |
| [`brain-ask`](skills/brain-ask/SKILL.md) | Answers questions from the brain vault without loading all of it: searches by category, topic, date, name and text, reads the matching notes, and says which notes the answer came from. Read-only. |
| [`dotagents-refresh`](skills/dotagents-refresh/SKILL.md) | Brings this machine up to date with this repo: pulls the clone, copies the rules and skills again, and says what changed. Stops and asks when a copy was edited on the machine. |
| [`diagram-design`](skills/diagram-design/SKILL.md) | Draws diagrams as self-contained HTML with inline SVG in an editorial style, and exports them to SVG. Not mine: a pinned copy of someone else's skill, see below. |
| [`herdr-update`](skills/herdr-update/SKILL.md) | Updates a [Herdr](https://herdr.dev) layout's GitHub repo from the layout and mods I develop locally, or publishes it the first time. It also pulls a layout's repo into a Mac's Herdr, and describes the safe edit-and-test loop for Herdr mods. |
| [`spacemonkey-deploy`](skills/spacemonkey-deploy/SKILL.md) | Installs a released version where a server app's `AGENTS.md` says, lists what is deployed, rolls back, and runs a project's way to try work in progress. Says so when a client app has nothing to deploy. |
| [`spacemonkey-done`](skills/spacemonkey-done/SKILL.md) | Finishes an item: checks it, puts its commits on the local `main`, comments on its issues and marks them "waits for confirmation", and removes the worktree. Also drops an item, and closes the issues I confirm. |
| [`spacemonkey-issues`](skills/spacemonkey-issues/SKILL.md) | Shows a repo's GitHub issues as one compact table with a link, a line saying what each is, and where it stands. Read-only. |
| [`spacemonkey-release`](skills/spacemonkey-release/SKILL.md) | Cuts a version from `main` under the channel I name (alpha, beta, stable for a client app; candidate, release for a server app): changelog, tag, push, and a check that the release landed. |
| [`spacemonkey-setup`](skills/spacemonkey-setup/SKILL.md) | Sets a repo up for the `spacemonkey-*` skills: writes the "How work is done here" section of its `AGENTS.md` with the project's own commands, and adds a changelog and the issue label. |
| [`spacemonkey-start`](skills/spacemonkey-start/SKILL.md) | Starts work on an issue, or several, in a git worktree of its own, or adds an issue to the worktree the session is in. Says what is in progress. |

### Skills copied from elsewhere

These are pinned copies, so they stay as they were when I read them and do not update themselves.

| Skill | Source | Pinned at |
|---|---|---|
| `diagram-design` | The `skills/diagram-design` folder of <https://github.com/cathrynlavery/diagram-design> | Commit `d74d8c2`, copied 2026-11-21 |

To refresh one, replace its folder with the same folder from a newer commit, read what changed, and update
the commit and date in this table:

```bash
git clone --depth 1 https://github.com/cathrynlavery/diagram-design /tmp/diagram-design
rm -rf ~/src/dotagents/skills/diagram-design
cp -R /tmp/diagram-design/skills/diagram-design ~/src/dotagents/skills/diagram-design
git -C /tmp/diagram-design rev-parse --short HEAD   # the new commit for the table
```

