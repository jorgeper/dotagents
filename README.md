# skills

Agent skills I use with Claude Code and Codex. Each folder is one skill: a `SKILL.md` an agent
reads when the task matches its description, plus any references it points to.

| Skill | What it does |
|---|---|
| [`herdr-update`](herdr-update/SKILL.md) | Updates a [Herdr](https://herdr.dev) layout's GitHub repo from the layout and mods you develop locally, or publishes it the first time. It finds the repo from the mods' `source` field, copies only the layout's own files, scans for secrets and personal data, and asks before committing. It also pulls a layout's repo into a Mac's Herdr (backing up first), and describes the safe edit-and-test loop for Herdr mods. |
| [`tripo-game`](tripo-game/SKILL.md) | Turns toy or object photos into cute, softly faceted game-asset turnaround images for Tripo.ai, using bundled visual references for a consistent look. |

## Use a skill

Link its folder where your agents look for skills, for example:

```bash
git clone https://github.com/jorgeper/skills ~/src/skills
ln -s ~/src/skills/herdr-update ~/.agents/skills/herdr-update       # Codex and other agents
ln -s ~/.agents/skills/herdr-update ~/.claude/skills/herdr-update   # Claude Code
```

New sessions pick it up; `git -C ~/src/skills pull` updates it.

## License

MIT ([LICENSE](LICENSE)).
