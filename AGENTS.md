# dotagents

dotagents is the person's global agent setup: the rules every agent follows on every machine, and the skills available everywhere. This file is for agents working on this repo. The rules agents follow everywhere else are in `instructions/global-rules.md`.

## Layout

- `instructions/global-rules.md` — the global rules, installed for every agent on every machine. `install.sh` copies it to each agent's global instructions path: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` and `~/.copilot/copilot-instructions.md`.
- `skills/` — one folder per skill, each with a `SKILL.md`. `install.sh` copies each one into the agents' skill folders.
- `statusline/` — `statusline.py`, the status line Claude Code and Copilot CLI run, copied to each. `configure.py` turns it on in each agent's own settings file and picks Codex's footer items to match; `install.sh` runs it, and it is not copied to a machine.
- `statusline/statusline_resume.py` — tells the terminal how a Claude Code session is opened again after a restart, with OSC 7577. `statusline.py` runs it last, and it is copied for Claude Code only. It follows the status line's rules, and goes once Claude Code does this by itself (anthropics/claude-code, 112408). The token it signs with is never printed, sent or written down, not in a test either. It is tried on a Herdr core of its own (`HC_SESSION`), never on the one in use. `test_resume.py` tests it.
- `install.sh` — makes every copy, and remembers what it copied and what it installed. The README lists what goes where. `test_install.sh` tests its sources, its plan, its record and its roll back, in a throwaway clone and home.
- `check_skills.py` — checks that every skill's frontmatter is YAML each agent reads, without a YAML parser, and that its name and description are short enough for each agent to load. `test_skills.py` tests it.
- `doctor.py` — asks each installed agent which skills it sees; `install.sh --doctor` runs it. `test_doctor.py` tests it.
- `skills/dev-dispatch/board.py` — keeps the planner's board as data in `~/.config/dev/board.json`: it checks every change and writes the file whole. It is installed with its skill, so it follows the status line's rules: Python 3.7, the standard library only, UTF-8 bytes. The terminal app's panel (jackrabbit) reads the file: a field that is added, renamed or dropped changes `FIELDS` in the script, the example in `board.md`, and the panel. One that is renamed or dropped also raises `VERSION`, and `upgrade` in the script carries a file of the form before. What follows from the file (which lanes can start, their numbers, what "go" starts) is worked out in `work_out` and `settle` and nowhere else, and the panel has the same rule: `test_board_cases.json` holds both to the same cases, taken from the mock in jackrabbit (`mocks/planner-goals.html`), but for the ones under `on_hold`, `swarm` and `night`, which were worked out by hand. A change of the rule, or of the words a page sends (`read_go`), changes `board.md`, the cases and the panel. What a lane runs on is worked out in `by_rule` and `follow`, with the rules and the settings of `models.py`, which it imports. `test_board.py` tests it.
- `skills/dev-dispatch/swarm.py` — the program that fills the places of a goal that a swarm runs: `watch` does a round every minute in a tab of its own, and `tick` is one round, which the planner does when the program does not run. It follows the same rules as `board.py`, and imports it and `models.py`. It decides nothing: it reads the terminals (`hc`, `herdr-app`), git and the board, and writes the board through `board.py` only, under that script's lock, each change of a lane as a `set --if` on what the round saw. A terminal is gone only when `hc` says so (`not_found`): when `hc` or git does not answer, the lane is left as it is. What a run starts by itself is the board's rule (`auto` in `work_out`, `fill`), never this script's. It also says where a goal stands on the way from an idea to the planner (`stages`, by the stages of `skills/dev-goals/stages.md`): `STAGES` in it, that file's table and the panel name the same seven, and `test_stage_cases.json` holds the script and the panel to the same cases. A stage that the goal's issue names in its line `Open again:` is open whatever else shows (`OPEN_AGAIN`, `open_again`): `skills/dev-goals/stages.md` ("Going back to a stage") tells a guide how the line is written, and the panel reads it by the same rule, so a change of its form changes all three and the cases. That part of `stages.md` also has the one sentence the panel's "Change this" sends a guide (`changeWords` in the panel's `guide.js`): a change of the words changes both. And it says whether a goal is ready for a swarm (`ready`), from the goal's issue: the seven lines are named in `LINES` in `board.py`, and stand in `skills/dev-goals/SKILL.md` ("How a goal is run") and in the panel. That an agent can use a repo holds, there and in `stages`, only when the repo's **Prove a change** row ends with `Tried on` and the day (`TRIED`): `skills/dev-setup/SKILL.md` ("Try the Prove a change row once") writes those words, and the panel reads them from each repo's `AGENTS.md` too, so a change of their form changes all three. What it tells a session (`first_message`, `go_on`) names parts of `dispatched.md` and `walkthrough.md` by their headings: a heading that changes there changes here. `SHELLS` in it repeats the one in `skills/dev-restart/restart.py`. `test_swarm.py` tests it, with made-up terminals and a real git in a throwaway home, and that the two are the same. The swarm's cases in `test_board_cases.json` (the lists `swarm` and `night`) are the panel's too. A night on a goal with no end (`tonight`, `night`) is kept as `night` on the goal, beside no `run`: what it starts is worked out in `board.py` like the rest, and only `fill` ends a night by the clock.
- `skills/dev-dispatch/models.py` — keeps what each kind of agent runs on in `~/.config/dev/models.json`, and gives what a session is opened with. It follows the same rules as `board.py`. `START` in it is what the file starts with, and is changed when a newer model comes, together with the last lists in `skills/dev-dispatch/SKILL.md` ("What jackrabbit still reads here"), which repeat it for now: a file that is there gets the new names and ids by itself, and keeps the person's settings. The settings page in jackrabbit reads and writes the file: a field that is added, renamed or dropped changes `FIELDS` and that page. `test_models.py` tests it, and that those lists say what `START` says.
- `skills/dev-dispatch/ran.py` — makes the line that says what an item ran on, for the comment its issue is closed with. It follows the same rules, and imports `models.py`. It reads the files Claude Code keeps of its sessions, whose form is Claude Code's own and may change: then it finds no session, and the line is missing. The two sentences in `BY_PERSON` stand in `skills/dev-dispatch/SKILL.md` too. `test_ran.py` tests it, and that they are the same.
- `skills/dev-restart/restart.py` — says whether the computer can be restarted now, and what that would cut off. It is installed with its skill, so it follows the status line's rules too. It only reads, and must stay so. What comes back by itself after a restart is in `COMES_BACK` at its top and nowhere else: the answer's words follow from it. Of a Claude session it also holds that the terminal was told of it, which `told` reads from what `statusline_resume.py` leaves in `~/.claude/cache/statusline-resume`: a mark, when, the terminal and the conversation, with a space between them. The effort of a session is read from the file Claude Code keeps of it, whose form is Claude Code's own and may change: then the line to type is without it. `test_restart.py` tests it.
- `skills/dev-restart/after.py` — says what a restart cut off: which sessions Herdr brought back, which not, and which were in the middle of something. It imports `restart.py`, follows the same rules, and only reads too: that the person was told is a label the planner writes. Whether a turn had an end is worked out in `turn` from the file Claude Code keeps, whose form is Claude Code's own and may change: then it says that it is not known. What kind of session one was is read from its labels and its first words (`KIND`), which for a walkthrough and a goal's guide stand in `walkthrough.md` and `guide.md` of `skills/dev-dispatch`: a change of those words changes `KIND`. `test_after.py` tests it.
- `skills/librarian-connect/connect.py` — looks at Claude Code's connection to Librarian and makes what is missing. It is installed with its skill, so it follows the status line's rules too. It never prints the access token. `test_connect.py` tests it.

## Installing it on a machine, and after every change

The agents do not read this clone. They read copies that `install.sh` makes, so:

- Asked to install dotagents on a machine: clone it into the folder named in `~/.config/dev/home` (`~/src` when there is no such file) if it is not there, then `bash install.sh --release` (in Git Bash on Windows), which installs the newest release. Report each line it prints.
- Edit here, never in the copies (`~/.claude/skills`, `~/.agents/skills`, `~/.claude/CLAUDE.md` and the others). A machine gets releases (`vX.Y.Z` tags), not `main`: a change reaches the machines once it is landed, released and refreshed there. To try a change before that, `bash install.sh` in its worktree installs what the worktree holds on this machine.
- A session that is open goes by what it read before an install. The script's last line names what changed under such sessions (the rules, and each skill that was there before and is now another), and `~/.config/dotagents/reread` holds the names. Tell the planner, as the `dotagents-refresh` skill says: it reads its rules again and passes it on.
- A line starting `EDITED` means a copy was changed on this machine. Never run `--force` unasked: show the difference and ask, as the `dotagents-refresh` skill says.
- After a successful install run `bash install.sh --release --doctor` for the same release. Offer to install missing review plugins as `dotagents-refresh` says; never install them silently. From Windows PowerShell follow that skill's Git Bash instructions.

## Changing the global rules

- There is one rules file for every agent. Edit `instructions/global-rules.md`; never create a second copy for one tool.
- A rule that applies to a single agent goes in its own section, with the agent named in the heading and a first line saying other agents skip it.
- Every agent loads this file in every session, so each line costs context everywhere. Add a rule only when it should change behavior in every project, and keep it short.

## Skills

Skills have no namespaces, so the name does the grouping. When a new skill belongs with others that work on the same thing, start its name with that thing, then a hyphen, then what it does:

- `brain-add`, `brain-ask` — the skills for the brain vault
- `dev-start`, `dev-done` — the skills for how work is done in every project
- `spacemonkey-new`, `spacemonkey-install` — the skills that only make sense for a Space Monkey app
- `librarian-connect`, `librarian-ask`, `librarian-add` — the skills for Librarian, the dashboards app, which work through its MCP connection
- `dotagents-refresh` — the skills for this repo itself
- `ai-game-cozy-assets`, `ai-game-photo-prep` — the skills for making AI game assets
- a third vault skill would be `brain-tidy`, not `tidy-brain` or `vault-cleanup`

Before naming a skill, list `skills/`. If a prefix for its subject already exists, use it. If the skill starts a subject that will plausibly get more skills, give it a prefix from the start. A skill that stands alone needs no prefix. Names are kebab-case, and the folder name is the skill's `name`.

When adding or renaming a skill:

- Add or update its row in the skills table in `README.md`.
- Its frontmatter is one `key: value` line for each key, with nothing else between the two `---`. A value YAML would not read as that text is put in single quotes whole, with a `'` inside it written `''`: one that holds a colon followed by a space or a space followed by `#`, ends with a colon, starts with a mark such as `[`, `>` or `"`, or is a number or a word like `yes`. Copilot CLI drops a skill whose frontmatter is not valid YAML, and the other agents do not. `python check_skills.py` says which value and why.
- Its description is 1024 characters at most, and its name 64. Copilot CLI drops a skill over either, and Codex one whose name is longer. The same check says by how many it is over. A description that covers more kinds of session loses an example, not a kind.
- To try it, run `bash install.sh` in the worktree, so the new folder is copied into place on this machine.
- Keep per-machine details, such as local paths, out of the skill. Have it read them from an environment variable or a config file, as the `brain-*` skills do.

## The status line

- `statusline.py` runs on every machine, on Python 3.7, with nothing to install: only the standard library, and nothing that is missing on Windows (`fcntl`, `termios`, `/dev/tty` without a fallback).
- It reads and writes bytes as UTF-8 itself. A Windows pipe is in the system code page, where printing an emoji fails.
- An agent's settings file is the person's: `configure.py` sets the keys in `wanted()` and nothing else, and refuses a file it cannot change safely. A new key is tried on a file with other settings, with comments, and with the key already set to something else.

## Keeping the repo safe

- This repo is public. Files and commit messages may name and link to private repositories. Keep private contents, credentials and personal data out. Configuration that needs a token reads it from the environment.
- When `install.sh` gains or loses a destination, update the tables in `README.md` to match.

## How work is done here

This project follows the `dev-*` skills (dev-start, dev-dispatch, dev-review, dev-address, dev-prove, dev-done, dev-issues, dev-status, dev-release, dev-install).
They read this table. `dev-setup` wrote it; change a row by hand when it is wrong.

| | |
|---|---|
| Worktrees | `../dotagents-work/<slug>` (beside the main checkout), on the branch `work/<slug>` |
| Check before landing | `python check_skills.py`, then `python -m unittest`, then `bash -n install.sh`, then `bash test_install.sh`, then a whole install into a throwaway home: `HOME="$(mktemp -d)" bash install.sh` must end with status 0 |
| Try a change | `bash install.sh --plan` in the worktree, then `bash install.sh`: this machine's agents then have the worktree's rules and skills, in sessions started after it. When the try is over, `bash install.sh --rollback` in the main checkout puts back what was installed before it, and `--release` the newest release |
| Prove a change | `HOME="$(mktemp -d)" bash install.sh` in the worktree, then look at what is in that home: the rules file at each agent's path, the changed skill's folder, the status line. A changed skill or rule is also followed once, by a session that has not seen the work, given the file from the worktree and a situation the change is about, in a throwaway repo. A changed status line is run on a made-up session (`python statusline/statusline.py`, with the JSON an agent gives it on its input) |
| Install | `bash install.sh --release` for the newest release, `--release <version>` for one, `--main` for `main`, no flag for the checkout it is run in. `--plan` with any of them shows what would change and changes nothing. `--installed` says what is installed, from `~/.config/dotagents/install.json`. `--rollback` puts back what was installed before the last install. In Git Bash on Windows. What comes after an install is in "Installing it on a machine, and after every change" |
| Version is kept in | the tag |
| Release | push the tag, then make the GitHub release for it with that version's section of `CHANGELOG.md` as its notes (`gh release create <tag> --title "dotagents <version>" --notes-file <the section>`). Nothing is built; the release has no files |

The people who use dotagents are the person, on each of their machines, and the agents that read it. A line in `CHANGELOG.md` says what an agent now does differently, or what the person can now ask for.
