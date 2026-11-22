# herdr-share skill — design (2026-11-14)

## Why
Publishing a Herdr layout (and the mods it bundles) to GitHub, and updating an installed copy,
are repetitive multi-step chores with real risks (secrets, personal paths, private screenshots).
A skill lets any agent (Claude Code, Codex) do them the same careful way, while the layout repos
themselves stay plain, standard Herdr shares that know nothing about this tooling.

## Goals
- **Publish** a Herdr layout + its non-shipped mods to the repo the layout points at.
- **Update** an installed layout from its repo (the standard install line can't: it never overwrites).
- **Document the inner loop** for changing mods, so agents follow it.
- Generic: any of the person's Herdr layouts, not one in particular.

## Non-goals
- Anything inside the layout repos (no scripts, hooks, AGENTS.md about this skill).
- Publishing standalone mod shares (later, if wanted).
- Other machines' Herdr homes.

## Approaches considered
Publishing know-how in each layout repo's `AGENTS.md` (couples the repo to tooling) vs a skill
in the person's skillshare source (skillshare removed 2026-11-14) vs **a skill in its own public
repo `jorgeper/skills` (chosen)** — layout repos stay standard and decoupled.

## Where it lives
- Repo `~/src/skills` → `github.com/jorgeper/skills` (public), good `README.md`, MIT licence.
- Skill folder `herdr-share/`, linked: `~/.agents/skills/herdr-share` → `~/src/skills/herdr-share`
  and `~/.claude/skills/herdr-share` → `~/.agents/skills/herdr-share` (the machine's convention).
- Written with the skill-writing guidance; SKILL.md short, details in `references/` if needed.

## The contract with layouts (the only coupling)
Each mod a layout bundles carries `"source": "<git URL>"` in its `mod.json` — plain provenance,
like Herdr's own `cloned_from`. (A field at the layout root was tested 2026-11-14 and does not
survive: `layout.set` rewrites the layout file and drops unknown fields.) The skill reads the
`source` of the layout's bundled mods; if they disagree or none has one, it asks.

## Publish ("publish black-sun")
1. Ask which layout if not named; read `source` from its bundled mods' `mod.json`.
   Missing → ask for the repo URL and write it into each bundled mod's `mod.json`.
2. Bundle = `layouts/<name>.json` + every mod it references (`"mod": "<name>"`, recursively
   through mods that `openOverlay({ mod })` others) that Herdr doesn't ship (shipped = top-level
   names in `~/.config/herdr-app/installed.json`).
3. Clone (or pull) the repo to `~/src/<repo>`; rsync the bundle in, excluding `jsconfig.json`,
   `*.d.ts`, `.DS_Store`.
4. Update `RECIPE.md` to match the code (Herdr's recipe format) and, when the look changed,
   `preview.png` via `herdr-app shot` — only with nothing private on screen, approved by the person.
5. `git add -A; git diff --cached` — read all of it; scan for secrets, tokens, keys, personal paths
   (`/Users/…`), emails, hostnames/machine names. Any hit → stop and report.
6. Show the diff summary; commit (+ attribution line) and push only on the person's yes.

## Update ("update black-sun here")
Pull the repo; back up each installed folder/file to
`~/.config/herdr-app/backups/<name>-<YYYY-MM-DD-HHMM>/`; replace them from the repo;
`herdr-app check` each mod; report.

## Inner loop (documented in the skill; skill-tree as worked example)
1. Edit the live files in `~/.config/herdr-app/mods/<mod>/` (or `layouts/<name>.json`) — never
   the repo clone, never via symlinks (tested 2026-11-14: a symlinked mod folder does not
   hot-reload; a symlinked layout does, and `layout.set` writes through it).
2. Herdr hot-reloads on save; a broken save keeps the old version and shows in
   `herdr-app status` (errors) and `<name>.error` files.
3. `herdr-app check ~/.config/herdr-app/mods/<mod>` after every change; never done without a pass.
   Pure logic in a module without Herdr imports can be unit-tested with `node --test`.
4. Try it in the window; `herdr-app shot <file>` to look (it captures whatever terminals show —
   never publish one with private content).
5. skill-tree specifically: open the dialog, switch agent ↔ Global, Reveal in Finder, Esc; test
   with at least two Claude agents, one in a project folder.
6. When happy: "publish <layout>".
Test dialogs while the person isn't typing in another pane (their keys close dialogs). Never
start a Herdr window on another `HERDR_APP_HOME`.

## Done when
- A fresh agent given only the skill and "publish black-sun" (after a trivial change) finds the
  repo from the pointer, bundles exactly that layout's own mods, shows a diff with only that
  change, and stops for approval.
- The skill appears in a new Claude Code session's skill list; `~/src/skills` is on GitHub with
  a README, after the person's OK.

## Depends on
The black-sun layout existing and published first (its own repo, spec and plan).
