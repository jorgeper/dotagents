# herdr-share Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A public `jorgeper/skills` repo holding a `herdr-share` skill that publishes and updates the person's Herdr layouts, and documents the mod inner loop.

**Architecture:** One skill folder (`SKILL.md` + optional `references/`), linked into `~/.agents/skills` and `~/.claude/skills`. No code; the skill instructs the agent.

**Tech Stack:** Markdown skill, git, `gh`, `rsync`, `herdr-app`.

**Spec:** `~/src/skills/docs/specs/2026-11-14-herdr-share-design.md`

## Global Constraints
- Depends on black-sun being published first (`~/src/black-sun`, github.com/jorgeper/black-sun).
- Nothing committed, pushed or created on GitHub without the person's explicit OK; read the whole `git diff --cached` and scan for secrets/personal data first.
- The skill never asks agents to edit layout repos' tooling — there is none.

## Review Focus
1. **Layout without a pointer** → the skill asks for the repo and writes `source`; never guesses. → Task 1 Step 3 scenario.
2. **Mod referenced only via `openOverlay` from another mod** → still bundled. → Task 1 Step 3 check.
3. **Repo clone has uncommitted or diverged changes** → stop and report, never overwrite. → Task 1 Step 2 text.
4. **Private content in a screenshot** → never published without the person approving the image. → Task 1 Step 2 text.
5. **Update run on a machine where the layout isn't installed** → becomes a first install (copy, check), not an error. → Task 1 Step 2 text.

---

### Task 1: herdr-share skill

**Files:**
- Create: `~/src/skills/herdr-share/SKILL.md` (+ `references/inner-loop.md` if SKILL.md passes ~150 lines)
- Create: `~/src/skills/README.md`, `~/src/skills/LICENSE` (MIT, "Jorge Pereira")
- Link: `~/.agents/skills/herdr-share` → `~/src/skills/herdr-share`; `~/.claude/skills/herdr-share` → `~/.agents/skills/herdr-share`

- [ ] **Step 1: Load writing guidance** — invoke `superpowers:writing-skills` before writing.
- [ ] **Step 2: Write SKILL.md** — description triggers: "publish my herdr layout", "publish black-sun", "update black-sun", "share a herdr layout". Sections Publish, Update, Inner loop exactly as the spec, plus Review Focus 3–5 behaviours.
- [ ] **Step 3: Pressure-test** — make a trivial change (a comment in `~/.config/herdr-app/mods/skill-tree/main.js`); dispatch a fresh subagent with only SKILL.md and "publish black-sun", told to stop before commit. Expected: repo `~/src/black-sun` found from the pointer; bundle = `skill-tree`, `spaces-tree`, `weekly-usage`; diff shows only the comment. Also ask it (dry) what it would do for a layout with no `source` → it asks. Fix the skill; repeat once.
- [ ] **Step 4: Link** both paths; a new session lists `herdr-share`.
- [ ] **Step 5: README** — what the repo is, each skill in one line, how to link a skill.
- [ ] **Step 6: Publish skills repo with OK** — scan `git diff --cached`; commit; `gh repo create jorgeper/skills --public --source . --push`.
- [ ] **Step 7: Real run** — with OK, let the skill publish the trivial black-sun change end to end; update memory `black-sun-herdr-layout` with both repo URLs.
