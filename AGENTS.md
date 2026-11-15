# brain-os

brain-os is the person's global agent setup: the rules every agent follows on every machine, and the skills available everywhere. This file is for agents working on this repo. The rules agents follow everywhere else are in `global/AGENTS.md`.

## Layout

- `global/AGENTS.md` — the global rules. `install.sh` links it to each agent's global instructions path.
- `skills/` — one folder per skill, each with a `SKILL.md`. `install.sh` links each one into the agents' skill folders.
- `install.sh` — creates every link. The README lists what it links and where.

## Changing the global rules

- There is one rules file for every agent. Edit `global/AGENTS.md`; never create a second copy for one tool.
- A rule that applies to a single agent goes in its own section, with the agent named in the heading and a first line saying other agents skip it.
- Every agent loads this file in every session, so each line costs context everywhere. Add a rule only when it should change behavior in every project, and keep it short.

## Skills

Skills have no namespaces, so the name does the grouping. When a new skill belongs with others that work on the same thing, start its name with that thing, then a hyphen, then what it does:

- `brain-add`, `brain-ask` — the skills for the brain vault
- `ai-game-cozy-assets`, `ai-game-photo-prep` — the skills for making AI game assets
- a third vault skill would be `brain-tidy`, not `tidy-brain` or `vault-cleanup`

Before naming a skill, list `skills/`. If a prefix for its subject already exists, use it. If the skill starts a subject that will plausibly get more skills, give it a prefix from the start. A skill that stands alone needs no prefix. Names are kebab-case, and the folder name is the skill's `name`.

When adding or renaming a skill:

- Add or update its row in the skills table in `README.md`.
- Run `./install.sh` so the new folder is linked on this machine.
- Keep per-machine details, such as local paths, out of the skill. Have it read them from an environment variable or a config file, as the `brain-*` skills do.

## Keeping the repo safe

- No credentials in this repo, even though it is private. Configuration that needs a token reads it from the environment.
- When `install.sh` gains or loses a link, update the tables in `README.md` to match.
