# skills

Agent skills I use with Claude Code, Codex and GitHub Copilot CLI. Each folder is one skill: a `SKILL.md` an agent
reads when the task matches its description, plus any references it points to.

| Skill | What it does |
|---|---|
| [`herdr-update`](herdr-update/SKILL.md) | Updates a [Herdr](https://herdr.dev) layout's GitHub repo from the layout and mods you develop locally, or publishes it the first time. It finds the repo from the mods' `source` field, copies only the layout's own files, scans for secrets and personal data, and asks before committing. It also pulls a layout's repo into a Mac's Herdr (backing up first), and describes the safe edit-and-test loop for Herdr mods. |
| [`tripo-game`](tripo-game/SKILL.md) | Turns toy or object photos into cute, softly faceted game-asset turnaround images for Tripo.ai, using bundled visual references for a consistent look. |
| [`brain-add`](brain-add/SKILL.md) | Saves or changes a note in my Obsidian brain vault the way the vault's own readme says to: picks the category and topics, starts from the matching template, sets the created date, and checks for an existing note first. |
| [`brain-ask`](brain-ask/SKILL.md) | Answers questions from the brain vault without loading all of it: searches by category, topic, date, name and text, reads the matching notes, and says which notes the answer came from. Read-only. |

## Install

Clone the repo once, then link each skill's folder into the places agents look for skills:

| Agent | Reads skills from |
|---|---|
| Codex | `~/.agents/skills` |
| GitHub Copilot CLI | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |

```bash
git clone https://github.com/jorgeper/skills ~/src/skills
mkdir -p ~/.agents/skills ~/.claude/skills

# link every skill in the repo for all three agents
for d in ~/src/skills/*/; do
  s=$(basename "$d")
  [ -f "$d/SKILL.md" ] || continue
  [ -e ~/.agents/skills/"$s" ] || ln -s "${d%/}" ~/.agents/skills/"$s"   # Codex and Copilot CLI
  [ -e ~/.claude/skills/"$s" ] || ln -s "${d%/}" ~/.claude/skills/"$s"   # Claude Code
done
```

To install only one skill, run the two `ln -s` lines with its name in place of `$s`.

New sessions pick the skills up. In a running Copilot CLI session, `/skills reload` does the same.

### Update

```bash
git -C ~/src/skills pull
```

The links point at the clone, so a pull updates every agent at once. Run the install loop again after a pull that adds a new skill.

### Extra setup for the `brain-*` skills

They need to know where the brain vault is on this machine. Either set `BRAIN_VAULT` to its folder, or put the path in a one-line file:

```bash
mkdir -p ~/.config/brain
echo "$HOME/path/to/vault" > ~/.config/brain/vault
```

## License

MIT ([LICENSE](LICENSE)).
