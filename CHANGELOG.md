# Changelog

What changed for the people who use dotagents, newest first.

## Unreleased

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
