# Changing a bundled mod: the inner loop

## Where to edit

- Edit the live files: `$H/mods/<mod>/` and `$H/layouts/<name>.json` (`H=${HERDR_APP_HOME:-~/.config/herdr-app}`).
  Never the repo clone (it's overwritten on every push), never through symlinks: a symlinked mod
  folder does not hot-reload, and `layout.set` writes through a symlinked layout file.
- Herdr hot-reloads on save. A broken save keeps the old version running; the error shows in
  `herdr-app status` (`errors`) and in a `<name>.error` file next to it.

## Check every change

- `herdr-app check "$H/mods/<mod>"` after each edit (it takes a folder path;
  a bare name fails with "does not exist"). Not done until it passes and `herdr-app status`
  shows `"errors": []`.
- A mod can only import files inside its own folder.
- Keep pure logic in a module with no `herdr` / `gpui-*` imports and test it with Node:
  `node --test "$H"/mods/<mod>/tests/*.test.js` (Node 22 doesn't accept a bare
  directory). Write the failing test first.
- Code that reads files or runs programs (`exec`, `readTextFile`) can be run under Node too,
  with small stand-ins for the `herdr` module registered through `node --import` hooks. That
  avoids opening anything in the person's window.

## Look at it without disturbing the person

The person is usually working in that same window. Dialogs take the keyboard, and a key they
press elsewhere closes a dialog.

- Prefer reading code and Node runs. Open things in the window only when the look is what's
  being checked, and keep it short.
- Before the first dialog pops up, tell the person it's about to (a few seconds, their keys
  may close it). If they're mid-task, ask them to try it themselves instead.
- `herdr-app do mod.open --name <mod>` opens a mod as an overlay; running it again closes it
  (it toggles). `herdr-app do overlay.close` closes the top one.
- A mod opened with `props` (e.g. a detail dialog) can't be opened from the CLI: write a
  throwaway mod (`mods/<mod>-check/` with `mod.json` `{"place":"none"}`) whose `init` calls
  `openOverlay(...)` inside `cx.spawn` and then `closeOverlay(props().overlay)`. Open it with
  `mod.open`. Delete the folder afterwards, and the `data/<name>/` folder Herdr makes for it.
  Use a new name for each try: reopening a name Herdr still thinks is open closes it instead.
- `herdr-app shot <file.png>` saves the last frame drawn. Always pass a path in a temp folder:
  without one it saves into the current folder, which may be a repo that auto-commits. It is
  stale when the window isn't redrawing; compare with a second shot if the image doesn't show your change. It shows
  everything on screen: never publish one without the person approving that image.
- Close everything you opened, and say in your report that dialogs popped up.
- Never start a second Herdr on another `HERDR_APP_HOME`.

## Done with a change

Tests and `herdr-app check` pass, the person has tried it in their window, then
"update <layout> on GitHub" (the Push steps in SKILL.md).
