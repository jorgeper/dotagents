# dotagents

My global agent setup, in one place: how my AI agents behave on every machine and in every project, and the skills they have everywhere.

It covers Claude Code, Codex and GitHub Copilot CLI.

| Part | What it is |
|---|---|
| [`instructions/global-rules.md`](instructions/global-rules.md) | The global rules every agent reads in every session, one file copied under the name each agent looks for: keeping secrets on the machine, checking before large uploads, and how I work on a project. |
| [`skills/`](skills) | Skills available in every project. |
| [`statusline/`](statusline) | The status line under the prompt: folder, branch, model, context used and usage limits. |
| [`install.sh`](install.sh) | Copies them to the places each agent looks, and turns the status line on. |
| [`AGENTS.md`](AGENTS.md) | Instructions for agents working on this repo itself. |

## Set up a machine

Open any agent on the new machine and tell it: "here is my dotagents, github.com/jorgeper/dotagents, install it". Or by hand:

```bash
git clone https://github.com/jorgeper/dotagents ~/src/dotagents
bash ~/src/dotagents/install.sh --release
```

That installs the newest release. The repo is public, so no sign-in is needed to install it. On Windows, run both lines in Git Bash, which comes with Git for Windows.

New agent sessions pick everything up.

### Check the agents

Say "check my agents" or run `bash install.sh --release --doctor` in the clone. On Windows use
**Git Bash**, not WSL. From PowerShell, with a standard Git for Windows installation:

```powershell
$bash = Join-Path (Split-Path (Split-Path (Get-Command git.exe).Source)) 'bin\bash.exe'
$clone = & $bash -c 'cygpath -w -f ~/.config/dotagents/source'
& $bash "$clone\install.sh" --release --doctor
```

The doctor compares the copies and settings like `--check`, then asks each CLI on PATH for its
skills, including Matt Pocock's `code-review` for Space Monkey. It starts local CLI sessions without
sending a prompt. It checks the global rules on disk for all three and also checks Copilot's instruction
list. It does not prove that a model followed the rules. The CLI checks need Python 3.7 or newer.

`skip` means the CLI wasn't found. `UNKNOWN` means the check failed, not that the plugin is missing.
The doctor exits with 1 for differences or failed checks, 2 for edited copies. It never installs a
plugin. When a plugin is missing, it prints the commands; on a refresh the agent offers to run them.
Start fresh sessions after installation.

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

Add `--plan` to see what would change and change nothing, and `--force` to also replace the edited copies.

### The status line

Each agent shows the same things under the prompt, as far as it allows:

| Agent | What the script does | What shows |
|---|---|---|
| Claude Code | Copies `statusline.py` and `statusline_resume.py` to `~/.claude` and sets `statusLine` in `~/.claude/settings.json`. | Folder, branch, model and effort, context used and usage limits, each figure with a small bar. Under it, where the work stands: in an item's worktree, each issue it holds with its title, how many commits, and that it is not landed; in the main checkout, what `main` holds since the newest release, what is not pushed and which worktrees are open, by name. In a Space Monkey app, one more line: what is installed on this machine, whether it is up, and how its page is reached. |
| GitHub Copilot CLI | Copies the same script to `~/.copilot` and sets `statusLine`, `footer.showCustom` and `footer.showQuota` in `~/.copilot/settings.json`. | The same line without usage limits: Copilot does not tell a script what is left of the plan, so its own quota item is turned on beside it. Needs Copilot CLI 1.0.52 or newer. |
| Codex | Sets `tui.status_line` in `~/.codex/config.toml`. | Codex cannot run a script, so the line is made of its own items: folder, branch, model and effort, context used, the 5-hour and weekly limits. Codex draws them its own way, without the emoji. |

The script needs Python 3.7 or newer and nothing else, on macOS, Linux and Windows. A machine without Python gets a `skip` line and no status line.

Only those keys are set, and the rest of each settings file stays as it is. `~/.config/dotagents/settings` remembers what was set, so a key that was set differently on a machine is reported as `EDITED` and left alone, like an edited copy. So is a settings file the script cannot change safely, such as one with comments in it. The two `footer` switches are only a starting choice: turned off in Copilot's `/statusline`, they stay off.

### Sessions that are back after a restart

After the computer restarts and Herdr is opened, each Claude Code session is back in its own tab, with its conversation, on the model and the effort it had. One that was cut off in the middle of its work does not go on until you say so, and one you quit does not come back.

Claude Code does not tell the terminal yet how a session is opened again, so the status line does: after its line is printed, `~/.claude/statusline_resume.py` tells it, with the sequence OSC 7577. It does so at the start of a session, when the conversation, the model or the effort is another one, and now and then again. Any terminal that knows the sequence can use it; in one that does not, nothing happens.

- A session that was open before this was installed is known from its next answer on. "Can I restart now?" says which ones are not known yet.
- With the status line off, or in a folder Claude Code does not trust, nothing is told, and the tab comes back as a shell.
- A task a session had scheduled, such as a `/loop`, goes on when the session is back, as it does after `claude --resume` typed by hand.
- The planner's first answer after a restart says which sessions were cut off in the middle of something and which are not back. "Set them going again" is one yes for all of them. Without a planner, ask any session "what did the restart cut off?".
- What a session was started with besides model and effort (`--mcp-config`, `--settings`, `--add-dir`) is not given again.
- On Windows, Herdr opens a session again only through PowerShell, and not when it runs as administrator.
- Copilot CLI tells the terminal by itself, once something was said in the session. Codex does on macOS and Linux, and not yet on Windows (openai/codex, 68099).

### Releases, and trying a change

A machine gets releases, not `main`. A release is a tag `vX.Y.Z`, cut with the `dev-release` skill, and `CHANGELOG.md` says what each one holds.

| Command | Installs |
|---|---|
| `bash install.sh --release` | the newest release this clone knows of (`git fetch --tags` first) |
| `bash install.sh --release v0.3.0` | that release |
| `bash install.sh --main` | what is on the clone's `main` branch |
| `bash install.sh` | what the checkout holds right now, committed or not: for trying a change on the machine where dotagents is worked on |
| `bash install.sh --rollback` | what was installed before the last install |

A release, `main` and a roll back are read from git, so installing one changes nothing in the clone's folder. Add `--plan` to any of them to see what would change first.

A session that is open goes by the rules and skills it read before an install. The script's last line names what changed under such sessions, and `~/.config/dotagents/reread` holds the same names, one on each line: tell a session "read your rules again", or start it again.

`bash install.sh --installed` says what a machine has and what a roll back would put back. It reads `~/.config/dotagents/install.json`, where the script writes the source, the version, the commit and whether the checkout had changes not committed. Installing the same checkout twice is one try: a roll back still goes to what was there before it. A checkout that had changes not committed cannot be put back.

In the clone, an agent does all of this when told "install the release", "install main", "try it", "roll back" or "what is installed" (the `dev-install` skill).

### Extra setup for the `brain-*` skills

They need to know where the brain vault is on this machine. Either set `BRAIN_VAULT` to its folder, or put the path in a one-line file:

```bash
mkdir -p ~/.config/brain
echo "$HOME/path/to/vault" > ~/.config/brain/vault
```

### Extra setup for the `dev-*` skills

Say where your clones live on this machine, so an agent warns you before working in a clone anywhere else:

```sh
mkdir -p ~/.config/dev
echo "$HOME/src" > ~/.config/dev/home
```

### Extra setup for the `street-*` skills

Connect each CLI to the `street` MCP server using **Manage apps > Copy MCP configuration**
in Street. Authorize `artifact_list` and/or `artifact_add` for the intended space.
Installing the skills doesn't grant access.

### Extra setup for the `librarian-*` skills

Claude Code reaches [Librarian](https://github.com/jorgeper/librarian) through an MCP connection
named `librarian`. With Librarian installed and running on the machine, say "connect Librarian" in
Claude Code, or run:

```bash
python ~/.claude/skills/librarian-connect/connect.py setup
```

It makes an access token in Librarian, keeps it in the `.env` of Librarian's home (`~/.librarian`)
and adds the connection to Claude Code for every project. Claude Code's settings hold no token.
Sessions started after it have Librarian's tools. `connect.py check` says which part is missing when
they do not. Each machine makes its own token. Installing the skills doesn't grant access.

## Update

The copies do not follow the clone by themselves. Tell an agent "refresh dotagents" (the `dotagents-refresh` skill), or:

```bash
git -C ~/src/dotagents fetch --tags origin
bash ~/src/dotagents/install.sh --release
```

| What you do | What's needed |
|---|---|
| Edit a skill or the global rules | Edit in a worktree of the clone, never in the copies. `bash install.sh` there tries it on this machine, and `bash install.sh --rollback` ends the try. |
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
| [`dev-address`](skills/dev-address/SKILL.md) | Deals with a review: reads the newest one on the item's issue, checks each finding, fixes the real ones in the worktree, asks me only about choices that are mine, and answers on the issue. What a tester could not make work is dealt with in the same way. |
| [`dev-dispatch`](skills/dev-dispatch/SKILL.md) | Gives an item a session of its own ("start gargoyle 5"): makes its worktree and, with [Herdr](https://herdr.dev), opens a tab there running Claude Code, Codex or Copilot CLI with the issue as its first message, without taking the screen. Holds the rules of the planner, the one session that starts items, says which sessions wait on me, passes my words on and steers by the goals I am on: it shows all that is left in them as a board of lanes, and starts as many side by side as I say ("three at once"), on my "go" (the board is kept as data in `~/.config/dev/board.json`, written only through the skill's `board.py`, which checks every change and works out which lanes can start: the goals I am on, all that is left in them and why some of it has to wait, how many lanes run at once, what I picked, what the planner asks, which sessions wait, what there is to know of the others, what a lane decided without me until I say "got it", and the planner's plan, so that a planner I clear loses nothing and the terminal app's panel draws from the file and not from the planner's text), of a dispatched session, which ends when its item lands, of a releaser, the session the planner opens in a repo to cut a release or install it, of a runner, the same for a cleanup or for setting a repo up ("clean up jackrabbit", "set street up"), of a reviewer and a tester, the session an item's session opens to have its work reviewed or used by one that did not write it ("review it with codex", "have a session try it"), and of a thinker, a session to brainstorm with or ask about a repo ("brainstorm jackrabbit", "what next in jackrabbit"), which changes no project's files, and may file issues, make goals and work out their plans with me. The planner names its lanes by number ("2, it is done"), offers from the goals that are now, the first before the second, says why a lane has to wait, runs one that would collide on "run it anyway", puts one that waits for me on hold so that its place is free ("put lane 4 on hold", "take lane 4 up again"), and leads me to the next goal when one runs out. "Show me the whole plan" gives all of it. Each lane says what it will run on and why before I say "go", picked from how hard its issue says the work is, and I change it for one lane with "crank lane 2 up" or "lane 2 on Fable". Every session it opens in Claude Code runs on the model and effort I chose for its kind, kept in `~/.config/dev/models.json` and changed in words ("releasers are always Sonnet", "workers are picked for me", "what runs on what"). A goal can be run by a swarm ("run the search goal"): once its checklist has no open line and I answered what I want to see of it, its lanes start by themselves in places of the swarm's own, beside mine ("two for the swarm"), and land without me up to the stops I asked for ("show me each item", "only the end"), with a line on the week past which nothing new starts ("stop at 80%"). The skill's `swarm.py` is the program that fills those places, in a tab of its own: a script and no session, so a run goes on while the planner is at its limit. "Hold search" and "take search back" are mine at any moment, my own work wins over a swarm's lane, and a run ends with a walkthrough, a session that uses the whole thing on `main` and asks me whether the goal is reached ("walk me through the search goal" for any goal). A fixes goal, which has no end, can be run for one night ("run the fixes goal tonight"): I see the light issues it would take and strike what I don't want, and in the morning each waits for me, built, reviewed and tried, with nothing landed. |
| [`dev-done`](skills/dev-done/SKILL.md) | Finishes an item on one ask: checks it, puts its commits on `main`, pushes `main`, closes its issues with a comment, and removes the worktree and branch. An item of a goal that has a branch of its own lands there, and its issue stays open as `built`, until I say "land the search goal". Stops where something fails. Says how far a goal is when an item under it lands. The comment says what the item ran on, how hard its work was said to be, and when I cranked it up or named the model. Also drops an item, and reopens an issue I say does not work after all. |
| [`dev-goals`](skills/dev-goals/SKILL.md) | Keeps my goals: what I am after, above the issues. Makes one with me ("make a goal: ..."), as an issue with the label `goal` that holds what I am after, a "done when" list I can check by using the thing, what is not included and a short name. Each goal is now (as many as I want, in order), next or later, as a label on its issue, and I say which ("count now", "icon first", "fixes later"). Works a goal out with me into a plan, a section of its issue: its lanes in order, what needs what, and what would collide. Says my goals and how far each is, puts what I ask for under the goal it fits or its app's fixes goal, and closes a goal when I say it is reached. I can also press that in jackrabbit's list. A goal can have a branch of its own, so that half of it never gets into a release: its items land there, I see how many are built and how many are on `main`, and "land the search goal" puts all of it on `main` at once, in each repo it touches. A goal says whether it is manual or meant for a swarm, and "interview me on the search goal" asks me ahead what a swarm would otherwise stop to ask, one question at a time, and writes it on the goal. A checklist of seven lines, worked out each time and never written, says whether the goal is ready. Whoever makes a goal with me leads me through its stages, from what I am after to the hand-over to the planner, and says at every stop where the goal stands and what each thing I could say would do. |
| [`dev-install`](skills/dev-install/SKILL.md) | Puts a release, `main` or an item's worktree of a project on this machine, with the project's own install command from the Install row of its table: says what is installed and what would be before anything changes, rolls back only on a yes, and says what is installed. Hands a Space Monkey app to `spacemonkey-install`. |
| [`dev-issues`](skills/dev-issues/SKILL.md) | Shows a repo's GitHub issues as one compact table with a link, a line saying what each is, and where it stands. Files a new issue when asked, under the goal it fits or its app's fixes goal, and asks first only when it is big and new. Each new one says whether its work is light, usual or hard, and I can say otherwise ("18 is light"). |
| [`dev-mock`](skills/dev-mock/SKILL.md) | Shows a mock I am to pick from: one HTML file, kept in the repo, and in Claude Code published from there as a private Claude artifact, so that the answer has a link to press. Every round has the same link. Reads what would leave the machine first, and gives the file's path when it holds something private, and in Codex and Copilot CLI. |
| [`dev-prove`](skills/dev-prove/SKILL.md) | Shows that an item works, by a tester: a second session, which did not build the item, uses it with the issue alone to go by, the way I would (the page in a browser, the command, an install into a throwaway home, a fresh session for a skill), in a copy of its own where nothing I use is touched, and writes what it saw and what it could not try on the item's issue, as a comment headed "Tried by another session". The session that built an item never does this itself: it runs the checks, says that nobody has used the item yet, and offers the tester. I ask for one with "have a session try it", and every item that a swarm's run starts gets one. "Try it" alone is still my own try. Pictures stay on the machine, in `~/.config/dev/tried/`. |
| [`dev-release`](skills/dev-release/SKILL.md) | Cuts a version from `main`: works out the next `X.Y.Z` from the changelog, makes the release commit, tags, pushes, and makes the GitHub release with that version's notes. One kind of release. |
| [`dev-restart`](skills/dev-restart/SKILL.md) | Answers "can I restart now?", asked of any session: yes, or what to wait for. Says which sessions are at work and at what, and says no while a release or an install runs. Names the checkouts with changes not committed, which stay on disk, the sessions that do not come back by themselves with what to type for each, and what to do after the restart. Asked after one ("what did the restart cut off?"), it says which sessions are back, which are not, and which were in the middle of something. Read-only: it stops nothing and restarts nothing. |
| [`dev-review`](skills/dev-review/SKILL.md) | Reviews an item's commits against its issue and the project's written rules, with Matt Pocock's `code-review` skill, which must be installed. Shows the numbered findings and writes them on the issue. "Review it with codex" or "have another session review it" has a reviewer do it: a session of its own in the item's worktree, on the harness named, that did not write the code and changes nothing. In a lane's step "review by another", and when I ask ("try and review it with codex"), that reviewer uses the item before it reads the code, in a copy of its own, and what it could not make work is a finding. |
| [`dev-setup`](skills/dev-setup/SKILL.md) | Sets a repo up for the `dev-*` skills: writes the "How work is done here" section of its `AGENTS.md` with the project's own commands, its install command among them, and adds a changelog. |
| [`dev-start`](skills/dev-start/SKILL.md) | Starts work on an issue, or several, in a git worktree of its own, or adds an issue to the worktree the session is in. Says so when the clone is not where my clones normally live. |
| [`dev-status`](skills/dev-status/SKILL.md) | Says where a repo stands, or every clone when asked ("what did I forget"): the goals that are now and next and how far each is, what is in progress, what was left lying (a `main` not pushed, a landed worktree still there, an issue still open), what is released, and the one next step. Read-only unless I ask for a cleanup. |
| [`dotagents-refresh`](skills/dotagents-refresh/SKILL.md) | Brings this machine up to date with this repo: pulls the clone, copies the rules and skills again, and says what changed. Stops and asks when a copy was edited on the machine. |
| [`herdr-update`](skills/herdr-update/SKILL.md) | Updates a [Herdr](https://herdr.dev) layout's GitHub repo from the layout and mods I develop locally, or publishes it the first time. It also pulls a layout's repo into a Mac's Herdr, and describes the safe edit-and-test loop for Herdr mods. |
| [`librarian-add`](skills/librarian-add/SKILL.md) | Saves a chart in Librarian, on the dashboard named if one is, or makes a whole dashboard under a title: it looks at what the sources hold, picks the charts, runs each query before saving it, and says what it put there and why. Says so, and names the tables there are, when the data asked for is not held. Deletes nothing and changes no source. |
| [`librarian-ask`](skills/librarian-ask/SKILL.md) | Answers from Librarian, my dashboards app, in Claude Code: the dashboards, charts and sources by name, a source's tables, and a simple question of the data, with the query that ran. Says so when the data asked for is not there, and names the tables that are. Read-only. |
| [`librarian-connect`](skills/librarian-connect/SKILL.md) | Connects Claude Code to Librarian, my dashboards app, over its MCP: says which part is missing (Librarian not running, no access token, a token it refuses, no connection in Claude Code) and makes it, with the token kept in Librarian's own `.env` and never in Claude Code's settings. |
| [`spacemonkey-doctor`](skills/spacemonkey-doctor/SKILL.md) | Checks this machine and its Space Monkey apps without changing anything: the tools, whether each installed app runs and can be reached, and where an app's code departs from the standard. |
| [`spacemonkey-iconography`](skills/spacemonkey-iconography/SKILL.md) | Designs app icons from the approved color and monochrome sheets. Keeps the same character recognizable on the home screen and in the tray or menu bar. |
| [`spacemonkey-install`](skills/spacemonkey-install/SKILL.md) | Runs a Space Monkey app's own commands for how it runs on a machine: the first install, a worktree, `main` or a release, roll back, the network, start at sign-in, and what is running. Asks only what the person alone can answer. |
| [`spacemonkey-new`](skills/spacemonkey-new/SKILL.md) | Makes a new Space Monkey app from the kit's template, checks it, asks before making its repo, and offers the icon and the first install. |
| [`stock-quote`](skills/stock-quote/SKILL.md) | Reports the latest price of a stock (Microsoft by default): price, change, previous close, day range, pre-market and after-hours moves, the week so far with daily closes, and whether the market is open. Checks a second source. |
| [`street-add`](skills/street-add/SKILL.md) | Saves a generated document or an HTML or Markdown file to Street in Home or Work and returns its private link. |
| [`street-ask`](skills/street-ask/SKILL.md) | Lists or finds Street artifacts by name, format or date and returns their private links. Read-only. |
| [`valheim-backup`](skills/valheim-backup/SKILL.md) | Backs up the loaded Valheim world from a G-Portal server over FTP into a local folder as a dated zip (or a dated `.db`/`.fwl` pair for an old world). Read-only on the server. FTP login and folder come from the environment or daemon's `.env`. |
| [`valheim-restore`](skills/valheim-restore/SKILL.md) | Restores a Valheim backup to the G-Portal server, by default as a new world name that overwrites nothing, and only after I type yes to an exact plan. Needs `valheim-backup` next to it. |
