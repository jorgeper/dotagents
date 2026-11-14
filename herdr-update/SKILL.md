---
name: herdr-update
description: Use when pushing local changes to a Herdr layout up to its GitHub repo, publishing a Herdr layout for the first time, pulling a layout's GitHub repo into this Mac's Herdr, or changing a mod that a published layout bundles (e.g. "update black-sun on GitHub", "push my herdr changes", "publish black-sun", "pull black-sun here").
---

# herdr-update

Update a Herdr layout's GitHub repo from the layout and mods you develop locally (or publish
it for the first time), pull that repo into a Mac's Herdr, and change bundled mods safely.
The layout repos are plain Herdr shares (see "Layouts and mods other people made" in
`$H/AGENTS.md`); nothing about this skill goes into them.

`H=${HERDR_APP_HOME:-~/.config/herdr-app}` — the Herdr home. Its live files are the source of
truth: `$H/layouts/<name>.json` and `$H/mods/<mod>/`. A repo clone is only a copy.

## The pointer

Each mod a layout bundles has `"source": "<repo URL>"` in its `mod.json`. That is the only link
between a layout and its repo. (Not the layout file: Herdr rewrites layout files on
`layout.set` and drops fields it doesn't know.)

- Every bundled mod that has one agrees → that is the repo.
- None has one, or two disagree → **ask the person** for the repo URL. Never guess one from the
  layout's name or the person's GitHub account.
- Write `source` into a mod's `mod.json` only after the person has confirmed both the URL and
  the bundle (Push step 1), into the live `$H/mods/<mod>/mod.json`, then
  `herdr-app check "$H/mods/<mod>"`.

## Which mods are bundled

1. Every `"mod": "<name>"` in `$H/layouts/<name>.json`, at any depth.
2. Plus every mod those mods open: `grep -rnE "openOverlay|mod\.open" "$H/mods/<mod>"` and
   read each hit — the name may be a string or a variable (`mod: DETAIL` with
   `const DETAIL = "tide-detail"`). Repeat for each new mod until nothing new.
3. Minus mods Herdr ships: the top-level keys of `$H/installed.json` that don't start with
   `layout:` (e.g. `agents`, `tabs`, `workspace-chrome`, `menu`). Those stay out, and the search
   doesn't go into them. If the layout relies on changes the person made to a shipped mod,
   say so: that change can't be published; it needs a clone (`mod.clone`) under a new name.

## Push local changes to GitHub ("update <layout> on GitHub", first publish too)

1. **Find the repo** from the pointer. The clone lives at `~/src/<repo name>`.
   - Clone exists: `git -C <clone> fetch`, then `git -C <clone> status -sb`. Uncommitted
     changes, or ahead/behind the remote → **stop and report**; never stash, reset, pull or
     overwrite.
   - No clone but the repo exists: `gh repo clone <owner>/<repo> ~/src/<repo>`. Local-only
     files (notes, specs) are not protected there; staging named paths (step 6) still is.
   - Repo doesn't exist (`gh repo view <owner>/<repo>` fails; first publish): check
     `gh auth status`; create the folder `~/src/<repo>` with `git init -b main`, and a
     `.gitignore` with `jsconfig.json`, `*.d.ts`, `.DS_Store` and secret files (`.env*`, `*.pem`, `*.key`, `credentials*`, `secrets*`).
     The GitHub repo is created only in step 7, after the person's yes.
   - First publish, or the bundle differs from the clone's `mods/` folders → tell the person
     the bundle, the repo (and that it will be public), and on a first publish ask which license;
     wait for a yes before copying. Then write any missing `source` (see The pointer).
2. **Copy** the bundle into the clone:
   ```bash
   mkdir -p <clone>/layouts <clone>/mods
   cp "$H/layouts/<name>.json" <clone>/layouts/
   rsync -a --delete --exclude jsconfig.json --exclude '*.d.ts' --exclude .DS_Store \
     "$H/mods/<mod>/" <clone>/mods/<mod>/      # once per bundled mod
   ```
3. **Licenses.** `cloned_from` (in a mod's `mod.json`, or at the root of the layout file) marks
   a modified copy of Herdr's own mod or layout, which is Apache 2.0: the repo needs
   `LICENSE-herdr` (a copy of `/Applications/Herdr.app/Contents/Resources/LICENSE`) and a
   README line naming the modified copies. The rest takes the repo's `LICENSE` (ask which
   license on a first publish).
4. **Docs match the code.** Update `RECIPE.md` (Herdr's recipe format, in AGENTS.md; leave its
   `![Name](preview.png)` line out while there's no `preview.png`) and
   `README.md` for what changed that a person would see or care about: behavior, files read,
   programs run, network calls. Remove what the code no longer does. A change nobody sees
   (a comment, a refactor) needs no doc change.
5. **Preview.** Only when the look changed and the person asks for one. `herdr-app shot <file>`
   captures everything on screen: conversations, paths, names. Always give it a path in a temp
   folder (your scratchpad or `mktemp -d`), never a folder inside a git repo or a synced
   vault — without a path it saves into the current folder, which may auto-commit. Look at it
   yourself first. If anything private is in it, don't show it: say what kind of thing is there
   without repeating it ("an email draft with a phone number"), delete the file, and ask the
   person to clear the screen before a retake. Commit a `preview.png` only after the
   person approves that exact image.
6. **Stage named paths only**, never `git add -A` or `git add .`:
   ```bash
   git -C <clone> add layouts/<name>.json mods/<mod1> mods/<mod2> RECIPE.md README.md .gitignore LICENSE [LICENSE-herdr] [preview.png]
   git -C <clone> status --short     # untracked leftovers: say so, don't add them
   git -C <clone> diff --cached
   git -C <clone> diff --cached --stat | tail -1; du -ch $(git -C <clone> diff --cached --name-only | sed "s|^|<clone>/|") | tail -1
   ```
   Read **all** of the staged diff, new files included. Scan for:
   - secrets: API keys, tokens, passwords, private keys, connection strings, cookies;
   - personal data: emails, phone numbers, addresses; home paths (`/Users/<name>`,
     `/home/<name>`), machine and host names, anything from the person's own sessions or
     projects (test fixtures included: use placeholders like `/Users/me/...`);
   - leftovers: `TODO remove`, "remove me", debug output, test markers.

   Any secret or personal hit → **stop**: report file and line, leave the index as is, and
   suggest the fix in the live file (then re-run its tests and `herdr-app check`, copy, stage
   and read the diff again). Leftovers → ask. Over 100 MB
   in total or a file over 25 MB → tell the person before going on.
7. **Ask.** Show the person: the repo, the bundle, the staged files, what changed in a few
   lines, and the commit message (`<mod or layout>: <what changed>`; end it with the
   attribution line your instructions give, if any). Wait for an explicit yes, even if they
   said they're in a hurry. Then commit and push. First publish: `gh repo create
   <owner>/<repo> --public --source <clone> --push`, then
   `gh repo edit <owner>/<repo> --add-topic herdr-layout --add-topic herdr`.
8. **Report** the commit, the repo URL, and anything left (preview, docs).

## Pull from GitHub into this Mac ("pull <layout> here")

1. Find the repo from the pointer in the installed mods, or ask if the layout isn't installed
   here. Clone it, or for an existing clone `git fetch` + `git status -sb` first (dirty or
   ahead → stop and report), then `git pull --ff-only`. The repo's `layouts/` and `mods/`
   are the bundle.
2. Not installed here → a first install: follow AGENTS.md's install steps (read every file,
   tell the person what reaches the network, runs programs or reads files outside its folder,
   never overwrite a taken name), and wait for their yes before copying anything in.
3. Installed → show what will change (`diff -r` of repo vs live, ignoring `jsconfig.json`,
   `*.d.ts`, `.DS_Store`): files added or removed, mods new to this machine (a name already
   taken by another mod → rename as AGENTS.md says), and any new network calls, programs run
   or files read. Get a yes, back up, then replace:
   ```bash
   B="$H/backups/<layout>-$(date +%Y-%m-%d-%H%M)"; mkdir -p "$B/mods"
   cp "$H/layouts/<layout>.json" "$B/"; cp -R "$H/mods/<mod>" "$B/mods/"   # each bundled mod
   cp <clone>/layouts/<layout>.json "$H/layouts/"
   rsync -a --delete --exclude jsconfig.json --exclude '*.d.ts' --exclude .DS_Store \
     <clone>/mods/<mod>/ "$H/mods/<mod>/"
   ```
4. `herdr-app check "$H/mods/<mod>"` for each (a folder path, not a name); `herdr-app status`
   shows `"errors": []`. A failure → copy the backup back, check again, and report. Otherwise
   report what changed and where the backup is.

## Changing a bundled mod

Read [references/inner-loop.md](references/inner-loop.md) before editing a mod or layout:
where to edit, how to test, and how to look at it without disturbing the person.

## Red flags — stop

| Thought | Do instead |
|---|---|
| "`git add -A` is quicker" | Stage the named paths. |
| "The repo is probably github.com/<user>/<layout>" | Ask; then write `source` into the mods. |
| "I'll stash/reset/pull the clone so the copy applies" | Stop and report the clone's state. |
| "This screenshot looks fine" | The person approves the exact image, or there's no preview. |
| "The diff is long, I'll skim it" | Read all of it before asking to commit. |
| "They're in a hurry, so push" | Show repo, bundle, files, summary, message; wait for yes. |
| "I'll edit the clone, it's the same code" | Edit live files in the Herdr home, then copy. |
| "It's only a test fixture path" | Fixtures are published too: placeholder, or stop. |
