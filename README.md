# hiro

My global agent setup, in one place: how my AI agents behave on every machine and in every project, and the skills they have everywhere. Named for Hiro Protagonist of *Snow Crash*.

It covers Claude Code, Codex and GitHub Copilot CLI.

| Part | What it is |
|---|---|
| [`global/AGENTS.md`](global/AGENTS.md) | The global rules every agent reads in every session: keeping secrets on the machine, checking before large uploads. |
| [`skills/`](skills) | Skills available in every project. |
| [`install.sh`](install.sh) | Links both into the places each agent looks. |
| [`AGENTS.md`](AGENTS.md) | Instructions for agents working on this repo itself. |

Global MCP servers will live here too. There are none yet.

## Set up a machine

```bash
git clone https://github.com/jorgeper/hiro ~/src/hiro
~/src/hiro/install.sh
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

```bash
git -C ~/src/hiro pull
```

Everything is linked to the clone, so a pull updates every agent at once. Run `install.sh` again after a pull that adds a new skill.

## Skills

| Skill | What it does |
|---|---|
| [`brain-add`](skills/brain-add/SKILL.md) | Saves or changes a note in my Obsidian brain vault the way the vault's own readme says to: picks the category and topics, starts from the matching template, sets the created date, and checks for an existing note first. |
| [`brain-ask`](skills/brain-ask/SKILL.md) | Answers questions from the brain vault without loading all of it: searches by category, topic, date, name and text, reads the matching notes, and says which notes the answer came from. Read-only. |
| [`herdr-update`](skills/herdr-update/SKILL.md) | Updates a [Herdr](https://herdr.dev) layout's GitHub repo from the layout and mods I develop locally, or publishes it the first time. It also pulls a layout's repo into a Mac's Herdr, and describes the safe edit-and-test loop for Herdr mods. |
| [`tripo-game`](skills/tripo-game/SKILL.md) | Turns toy or object photos into cute, softly faceted game-asset turnaround images for Tripo.ai, using bundled visual references for a consistent look. |
| [`tripo-ready`](skills/tripo-ready/SKILL.md) | Prepares four photos of an object for Tripo.ai: removes backgrounds, crops, and exports reasonably sized PNGs named front, left, back and right. Accepts HEIC and other common formats. |
