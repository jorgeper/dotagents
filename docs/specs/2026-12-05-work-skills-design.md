# spacemonkey-* skills: one inner loop for every project — design (2026-12-05)

## Why

The person works the same way in every project: file issues, work on them in worktrees, land them on
`main`, cut a release, and deploy it when the project is a server app. Today that way of working is
written out separately in `kourier` and `daemon` (four skills each, plus sections of `AGENTS.md`) and
in `packrat` (`cut-release`). The copies have drifted, and a new project such as `doc` has none of it.

The process should be written once, in `dotagents`, and each project should hold only what is its own.

## Goals

- Six global skills in `dotagents/skills`, available in every project and to every agent the person
  uses (Claude Code, Codex, GitHub Copilot CLI).
- The same words mean the same thing everywhere: "let's work on #22", "foo is done", "show me the
  issues", "cut an alpha", "cut a candidate", "deploy it", "what is in progress".
- A project says what is its own in one short section of its `AGENTS.md`. A skill never guesses a
  project's commands.
- A project that was never set up is noticed, and setting it up is one request.
- Client apps release through the channels alpha, beta and stable. Server apps keep candidate, then
  release.

## Non-goals (this round)

- Moving `kourier`, `daemon` or `packrat` onto the global skills, and setting up `doc`. Each is a
  later step of its own, when the person asks. Until then a project's own skills keep working
  exactly as now (see "Projects that have their own skills").
- A shared release script. Each project keeps or names its own way to cut a release; a project with
  none uses the steps written in `spacemonkey-release`.
- Cloud sessions, where `dotagents` is not installed. The project's `AGENTS.md` section is still read
  there, but the skills are not present.

## Anti-goals

- A skill that carries one project's names, ports, paths or commands.
- A second copy of the process text in each project (that is how the drift happened).
- Anything pushed, tagged, released, installed, or an issue closed, without the person asking for
  that, that time.

## Approaches considered

1. **Global skills hold the process; each repo's `AGENTS.md` holds a short table of its own facts
   (chosen).** One place to change the process, and it reaches every project at once. The table is
   plain words the person can read and edit, and every agent already loads `AGENTS.md`.
2. **A template that copies the skills into each repo.** Each project can then change anything, but
   this is what `kourier` and `daemon` are today, and the copies drifted within weeks.
3. **Global skills plus one shared release script that every project adopts.** The most uniform, but
   it forces `kourier`'s and `daemon`'s working release scripts to be replaced, and a Swift app, a
   Bun server and a Python tool do not version or build the same way.

The person chose 1, with "same words, own machinery" for releases.

## The parts

| Part | Where | What it is |
|---|---|---|
| Six skills | `dotagents/skills/work-*` | The process. Linked by `install.sh` as every other skill. |
| A short section | `dotagents/global/AGENTS.md` | The few rules that must hold before any skill is loaded. |
| The project's section | `<repo>/AGENTS.md`, heading `## How work is done here` | The project's own facts. Written by `spacemonkey-setup`. |

Names follow the repo's rule for skills on one subject: the prefix `work-`.

| Skill | Said | Does |
|---|---|---|
| `spacemonkey-setup` | "set this project up", "update this project's setup" | Writes or updates the project's section and what it needs. |
| `spacemonkey-start` | "let's work on #22", "work on #21 and #22", "go back to foo", "what is in progress" | Makes a worktree and a branch, or adds an issue to the one the session is in. |
| `spacemonkey-done` | "foo is done", "land this", "drop foo" | Checks, puts the commits on local `main`, comments on the issues, removes the worktree. |
| `spacemonkey-issues` | "show me the issues", "what's waiting for me", "show me issue 19" | The compact table of issues. Read-only. |
| `spacemonkey-release` | "cut an alpha", "cut a beta", "cut a stable release", "cut a candidate", "accept it", "what is released" | Cuts a version from `main`: changelog, tag, push, and checks the release landed. |
| `spacemonkey-deploy` | "deploy it", "deploy v0.3.0", "roll back", "what is deployed", "try it", "deploy this worktree" | Installs a version where the project says, or runs the project's way to try a change. |

The text of each skill starts from `kourier`'s (`spacemonkey-start`, `spacemonkey-done`, `issues`, `deploy` in
`~/src/kourier/.claude/skills`), with everything that is Kourier's replaced by a reference to a row
of the project's section. `daemon`'s copies (`~/src/daemon/.claude/skills`) show which parts differ
between two real projects.

## The project's section

A heading and a table in the repo's `AGENTS.md`. For `doc` it would read:

```markdown
## How work is done here

This project follows the `spacemonkey-*` skills (spacemonkey-start, spacemonkey-done, spacemonkey-issues, spacemonkey-release,
spacemonkey-deploy). They read this table. `spacemonkey-setup` wrote it; change a row by hand when it is wrong.

| | |
|---|---|
| Kind | client app |
| Worktrees | `../doc-work/<slug>` (beside the main checkout), on the branch `work/<slug>` |
| After making a worktree | `bun install --frozen-lockfile` |
| Check a change | `bun run typecheck`, then the nearest test file |
| Check before landing | `bun run typecheck`, then `bun test` |
| Try a change | `mac/build.sh`, then `open build/doc.app` |
| Channels | alpha, beta, stable |
| Version is kept in | the tag, `package.json` and `mac/Info.plist` |
| Release | push the tag; the `build` workflow makes the GitHub release with `doc.dmg` and `SHA256SUMS.txt` |
| Deploy | none |
```

Rows and what they mean:

| Row | Meaning | When absent |
|---|---|---|
| Kind | `client app` or `server app`. Decides the default channels and whether there is a deploy. | setup is not finished: ask |
| Worktrees | Folder and branch pattern, written from the main checkout. | `../<repo's folder>-work/<slug>`, branch `work/<slug>` |
| After making a worktree | Commands that make a fresh worktree usable. | nothing is run |
| Check a change | The quick check while working. | the same as "Check before landing" |
| Check before landing | The whole check `spacemonkey-done` and `spacemonkey-release` run. | ask, and offer to add the row |
| Try a change | How work in progress is run, on this machine only. May name ports never to use. | say there is no way written down |
| Channels | The names a version may be cut under. | client: alpha, beta, stable. server: candidate, release |
| Version is kept in | Files that hold the version number besides the tag. | the tag only |
| Release | Either the project's own command (`bun scripts/release.ts candidate`) or `push the tag`, plus what must exist afterwards (the release's files). | the steps in `spacemonkey-release`, tag only |
| Deploy | `none`, or the commands for install, list and roll back, and who they reach. | `none` |
| More | A pointer to a longer manual (`RELEASE.md`). | |

A row may hold a sentence where a command is not enough. Rules that no row can express (Kourier's
roles, its MCP question) stay as ordinary sections of that project's `AGENTS.md`; the skills follow
them because `AGENTS.md` is already loaded, and `spacemonkey-done` checks the item against them before
landing.

The main checkout is not a row: it is the first entry of `git worktree list`.

## Setting a project up (`spacemonkey-setup`)

1. **Read the repo**: `AGENTS.md` if there is one, the README, `package.json` / `pyproject.toml` /
   `Package.swift` and so on, `scripts/`, `.github/workflows/`, the tags and the GitHub releases.
   From these, fill in every row it can.
2. **Ask only what cannot be seen**, one question at a time: client or server; the channels when the
   default is wrong; where a deploy goes for a server app.
3. **Show the section** it would write and what else it would add, and write on a yes.
4. **Write**: the section in `AGENTS.md` (made when missing, with `CLAUDE.md` as a link to it when
   that is missing too); a `CHANGELOG.md` with `## Unreleased` when there is none; the GitHub label
   "waits for confirmation"; `.gitignore` lines for secrets when missing, as the global rules say.
5. **Ask to commit what it wrote**, on `main` in the main checkout, as its last step. Setting a
   project up is the one piece of work done there and not in a worktree: every worktree is made from
   the committed `main`, so the section reaches a worktree only once it is committed. On a no, say
   that the other skills will not find the section until it is.
6. **Say what it did not do**: it does not push, it does not change the release workflow, and it
   lists what it could not work out.

Run again ("update this project's setup"), it compares the section with the repo and with the
current list of rows, and proposes changes; it never rewrites a row the person changed without
showing the difference.

**A project that was never set up.** Every other skill first looks for the heading
`## How work is done here` in the `AGENTS.md` of the checkout it is in. When it is missing there
but written and not committed in the main checkout, it says that and offers to commit it. When it is
missing altogether, the skill says so in one
line and offers to run `spacemonkey-setup` first; on a no it stops, except `spacemonkey-issues`, which needs
nothing from the section and works anywhere there is a GitHub repo.

## Projects that have their own skills

Until a project is moved, its own skills must keep working exactly as now.

`kourier` and `daemon` carry skills named `spacemonkey-start`, `spacemonkey-done`, `deploy` and `issues` in
`.claude/skills`. A global skill with the same name or the same trigger words must not take over
there. So each global skill's first step is: when the repo has a skill of its own for this
(`.claude/skills/<name>` or `.agents/skills/<name>`, under the global skill's name or the old names
`deploy` and `issues`), follow that one and stop. The builder checks how each agent resolves two
skills of one name and makes sure this step is reached either way.

## The rules that are always on

A short section in `dotagents/global/AGENTS.md`, since these must hold before any skill is loaded.
It applies only in a repo whose `AGENTS.md` has the heading `## How work is done here`:

- Work never starts in the main checkout: a worktree first (`spacemonkey-start`), whatever the words were.
- Commits name the issue with `Refs #n`, never `Fixes` or `Closes`. An issue is closed only when the
  person confirms it works, in that conversation.
- Each answer that names an issue ends with a few words saying what each one is.
- A change a person using the project would notice gets a line under `## Unreleased` in
  `CHANGELOG.md`, in the same commit.
- A bug the person mentions in passing: offer to file an issue, and recommend where to work on it
  (the table is in `spacemonkey-start`). Ask once.
- Pushing, tagging, releasing, deploying and landing happen only when asked, each time.

Kept to about ten lines: every agent loads this file in every session. The detail behind each line
(the changelog's wording rules, the table for a bug in passing, the "waits for confirmation" label)
lives in the skill that uses it.

## Releases (`spacemonkey-release`)

Always cut in the main checkout, on `main`, with nothing uncommitted, after reading what would leave
the machine (`git log origin/main..main` and its diff) for secrets and size, as the global rules say.
Only when asked, each time; the person names the channel, the skill never picks it.

**When the Release row names the project's own command**, the skill runs it and reports what it
said. It never works around a refusal and never adds a flag that skips a check.

**When the row says `push the tag`**, the skill does the steps itself:

A cut is one of two things, and the skill says which before it does anything:

- **A new cut**: there are lines under `## Unreleased`. It makes one commit and tags it.
- **A promotion**: nothing is under `## Unreleased` and the newest commit on `main` already carries
  a tag of an earlier channel (an alpha asked to be a beta, a beta or an alpha asked to be stable, a
  candidate accepted as the release). It makes no commit: the same commit gets a second tag. The
  changelog and the version files are left as they are. This is what Kourier's `accept` does.

Nothing under `## Unreleased` and no earlier tag on that commit: refuse, there is nothing to release.

1. **Work out the version.** Tags are `vX.Y.Z-alpha.N`, `vX.Y.Z-beta.N` and `vX.Y.Z` for a client
   app; `vX.Y.Z-rc.N` and `vX.Y.Z` for a server app. The next number in a channel is one more than
   its newest tag for that `X.Y.Z`. `X.Y.Z` itself is the one in progress (the newest pre-release's),
   or after a stable release the semver bump that what is under `## Unreleased` calls for (fixes only: patch; added or changed: minor; breaking: major, or minor before `1.0.0`), unless the person names one. Say the version, and
   whether it is a new cut or a promotion, and wait for a yes before anything is written.
2. **Run "Check before landing"**, for a new cut. A failure stops the release. A promotion runs
   nothing: that commit passed when it was first cut.
3. **For a new cut, one commit** (`Release vX.Y.Z-alpha.N`): the lines under `## Unreleased` are
   filed under a heading for the version, with the date, and the files of "Version is kept in" get
   `X.Y.Z` when they do not have it already. Those files hold `X.Y.Z` only, never the channel: the
   same commit may later be tagged as the beta or the stable release.
4. **Tag** the commit, push `main` and the tag.
5. **When the row names a workflow**, watch its run (`gh run watch --exit-status`) and check the
   release has the files the row lists. Report the link. When the run fails, say what failed and
   what the choices are (fix and cut the next number; delete the tag and the release); do neither
   unasked.

A stable release reached by promotion has no heading of its own in `CHANGELOG.md`: what it holds is
the sections of its alphas and betas. The GitHub release for it says so, listing those versions.

"What is released": the newest tag of each channel, and what is on `main` since.

## Deploys and tries (`spacemonkey-deploy`)

- **Deploy is `none`** (a client app): "deploy it" has nothing to install. Say so, and say what the
  person may have meant: cutting a release (`spacemonkey-release`) or trying the change (below).
- **Deploy has commands**: run the one for what was asked (install the newest, install a tag, list,
  roll back), only when asked, each time. Report what it said, word for word where it matters. Before
  a roll back, say what is lost and wait for a yes. Never deploy a branch to what other people use
  unless the person asks for exactly that.
- **"Try it", "deploy this worktree"**: the "Try a change" row, in that worktree. It reaches nobody,
  so it needs no asking. Anything started for a try gets a port and a folder of its own, and is
  stopped when the try is over.

## Every agent

- **No skill depends on a tool only one agent has.** Kourier's skills move the session into a
  worktree with Claude Code's `EnterWorktree` tool. The global skills state what must be true
  instead: from here on, every command runs in the worktree's folder and every file edited is under
  it. Then how, in order: a tool the agent has for moving the session (in Claude Code,
  `EnterWorktree` with `path`, and `ExitWorktree` with `keep` to leave); without one, every command
  is given the folder (`git -C <folder>`, `cd <folder> && ...`) and every edit uses the full path;
  and the skill always prints the line to start a new session there (`cd <folder>`, then the
  agent), for the person who would rather do that. Each later skill works out where it is from
  `git rev-parse --show-toplevel` and `git worktree list`, never from what an earlier tool call did.
- **Tried in each agent.** Start, done and issues are run once in Claude Code, Codex and Copilot
  CLI on a throwaway repo before `doc` is set up. What one of them cannot do is written in the
  skill, not left to be found.
- Throwaway files go under the session's scratch folder when the agent has one, otherwise a folder
  made with `mktemp -d`.
- The skills need `git` and `gh`, signed in. Nothing else.
- Per-machine paths are not written into a skill (the repo's rule): the main checkout comes from
  `git worktree list`, the worktrees' folder from the project's section.

## Changes in dotagents

- `skills/spacemonkey-setup`, `spacemonkey-start`, `spacemonkey-done`, `spacemonkey-issues`, `spacemonkey-release`, `spacemonkey-deploy`, each
  a `SKILL.md`, written with the skill-writing guidance.
- `global/AGENTS.md`: the section above.
- `README.md`: six rows in the skills table.
- `./install.sh` run once, so the new folders are linked on this machine.

## How it is checked

- Each skill is tried in a throwaway git repo with a GitHub remote the person agrees to, or with the
  GitHub steps read but not run: setup writes a sensible section; start makes the worktree; done
  lands it and removes it; release refuses with nothing under `## Unreleased`.
- In `kourier`, "let's work on #n" still follows Kourier's own skill.
- Then `doc` is set up with the person, which is the real test.

## Left to the builder

- The exact wording of each skill, and which detail goes in a reference file beside `SKILL.md`.
- How `spacemonkey-setup` detects each ecosystem's commands.
- Whether "what is released" lives in `spacemonkey-release` or `spacemonkey-issues`.

## Calls made by the writer, not the person

- The rules that are always on go in the global rules file, not in each project.
- `spacemonkey-issues` works without setup; the others ask for setup first.
- No shared release script; the skill's own steps cover a project with none.
- When a project with deploy rules of its own is moved, its table and rules go in that project's
  `RELEASE.md` or `AGENTS.md`, and the Deploy and More rows point at it.
- Each new cut files the `## Unreleased` lines under that version's heading, pre-releases included.
- A promotion tags the same commit again and leaves the changelog alone. **To confirm with the person.**
- `spacemonkey-setup` asks to commit what it wrote, in the main checkout, as the one exception to "a
  worktree first".
