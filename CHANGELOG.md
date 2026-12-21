# Changelog

What changed for the people who use dotagents, newest first.

## Unreleased

### Added

- Ask for an app icon in the Space Monkey family, with a quiet color design for the home screen and a simplified monochrome version for the tray or menu bar. When adding the icon to an app, the agent centers it below the README title.
- Every machine gets the `stock-quote`, `valheim-backup` and `valheim-restore` skills: ask for a stock price, or to back up or restore the Valheim world. The Valheim skills read the FTP login and backup folder from the environment or daemon's `.env`.
- Ask to save an HTML or Markdown artifact to Home or Work, list recent artifacts or find a private link. The two skills can use your local MCP server name.

## 0.8.0 - 2026-12-19

### Added

- Say "check my agents" to see whether Claude Code, Codex and Copilot CLI can find your skills. After a refresh the agent offers to install Matt Pocock's review plugin wherever it is missing.

### Fixed

- On Windows, a refresh from PowerShell now uses Git Bash even when another Bash comes first on the path.

## 0.7.0 - 2026-12-06

### Added

- Every machine now gets the status line under the prompt when dotagents is installed or refreshed: folder, branch, model and effort, context used and usage limits. Claude Code shows all of it. Copilot CLI shows the same line with its own quota figure beside it, and Codex shows the same things with its own footer items. It works on Windows as well as macOS and Linux, and needs Python on the machine.
- A status line that was set by hand on a machine is left alone and reported, like an edited skill.

## 0.6.0 - 2026-12-05

### Added

- After an item is done, the agent ends by saying how many commits on `main` are not pushed yet, and offers to push them. It still pushes only when asked.

## 0.5.0 - 2026-12-05

### Changed

- "It is done", "land it" and "complete it" now mean the same, and do all of it in one go: the item's commits go on the local `main`, its worktree is removed, and its issues are closed with a comment. There is no longer a second step of confirming that it works, and no "waits for confirmation" label. "#21 is still broken" reopens an issue.

## 0.4.0 - 2026-12-05

### Added

- "Review this" in an item's worktree reviews its commits against the issue and the project's written rules, shows the findings as a short numbered list, and writes them on the issue. The reviewing is done by Matt Pocock's `code-review` skill: when it is not installed, the agent says so and how to install it, and reviews nothing in its place.
- "Address" deals with the newest review: the agent checks each finding, fixes the real ones in the worktree, leaves alone the ones that are wrong and says why, and asks only about a fix that would change what the project does or is much larger than the finding. "Address 1 and 3" and "leave 2 alone" work. What became of each finding is written on the issue.

### Changed

- "It is done" now says first whether the item was reviewed and which findings are still open, and asks once whether to land it anyway. It never keeps an item from landing.

### Fixed

- Installing dotagents on a new machine no longer asks for a GitHub sign-in first: the repo is public.

## 0.3.0 - 2026-12-05

### Removed

- The `tools/` folder, with the script that made the Desktop and Dropbox folder links. It was never installed on a machine, so nothing changes there; the repo now holds only the instructions, the skills and the installer.

## 0.2.0 - 2026-12-05

### Changed

- In the repo, the rules installed for every agent are now in `instructions/AGENTS.md` (the folder was `global/`), so they are not taken for a copy of the repo's own `AGENTS.md`. Nothing changes on a machine.
- A release is installed by its own copy of the installer, so an older or a newer release can be put on a machine whatever the clone holds.

### Removed

- The `docs/` folder of old design notes.

## 0.2.0-rc.1 - 2026-12-05

### Removed

- The `diagram-design` skill is gone. Asking for a diagram no longer loads its editorial HTML and SVG style.

## 0.1.0 - 2026-12-05

### Added

- The Space Monkey skills: one way of working in every project. Say "set this project up", "let's work on issue 22", "it is done", "show me the issues", "cut a release" or "deploy it", and the agent follows the same steps everywhere, with each project's own commands read from its `AGENTS.md`.
- "Refresh dotagents" brings a machine up to the newest release and says what changed. A machine gets releases only: what is landed on `main` and not released yet reaches no machine. "What version of dotagents is installed" has an answer.
- "My GitHub" means the account `jorgeper`.

### Changed

- This repo is now called dotagents. It was brain-os.
- The rules and skills are copied to where each agent looks, not linked, so a machine with Windows can have them too. A copy that was edited on a machine is reported and left alone.
