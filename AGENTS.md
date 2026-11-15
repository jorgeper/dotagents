# skills

Each top-level folder is one agent skill: a `SKILL.md` plus any references it points to. The folder name is the skill's `name`.

## Naming: group related skills with a prefix

Skills have no namespaces, so the name does the grouping. When a new skill belongs with others that work on the same thing, start its name with that thing, then a hyphen, then what it does:

- `brain-add`, `brain-ask` — the skills for the brain vault
- a third vault skill would be `brain-tidy`, not `tidy-brain` or `vault-cleanup`

Before naming a skill, list the folders here. If a prefix for its subject already exists, use it. If the skill starts a subject that will plausibly get more skills, give it a prefix from the start. A skill that stands alone needs no prefix.

Names are kebab-case.

## When adding or renaming a skill

- Add or update its row in the table in `README.md`.
- Keep per-machine details, such as local paths, out of the skill. Have the skill read them from an environment variable or a config file, as the `brain-*` skills do.
