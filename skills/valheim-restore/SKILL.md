---
name: valheim-restore
description: Restore a Valheim world backup (a Valheim 1.0 world zip from valheim-backup, or a pre-1.0 .db + .fwl pair) to the person's G-Portal server over FTP, safely - by default as a new world name that overwrites nothing, and only after they type yes to an exact plan. Use when they ask to restore, roll back, bring back or upload a Valheim world or backup.
---

# Valheim restore

This skill puts a Valheim world from the person's backup folder back on their G-Portal server.
It is built so that nothing is lost: **nothing on the server or in the backup folder is
overwritten, deleted, renamed or moved without the person's typed yes to an exact plan**, and
by default nothing is replaced at all.

It needs the valheim-backup skill installed next to it: it uses its `valheim_backup.py` for the
settings, the FTP connection and the safety backup. Run it with:

```
python "<this skill's folder>\valheim_restore.py" ...
```

## Settings

The same as valheim-backup, read from the environment or daemon's `.env` by the script:
`VALHEIM_FTP_HOST`, `VALHEIM_FTP_PORT`, `VALHEIM_FTP_USER`, `VALHEIM_FTP_PASSWORD` and
`VALHEIM_BACKUP_DIR` (the folder the backups are in). Never read, print or ask for these in
chat, and never open `.env` yourself.

## What a world looks like, and how the server loads it

- **Valheim 1.0 world** (a zip from valheim-backup): a folder named after the world, holding
  `_main.N.db2`, `.fwl2`, `.chunks`, `.ok` and the `*.chunk` files. It is uploaded as a folder
  into the server's `worlds_local` (on G-Portal,
  `.config/unity3d/IronGate/Valheim/worlds_local`).
- **Pre-1.0 world** (`<name>.db` + `<name>.fwl`): the two files are uploaded directly into
  `worlds_local`, not into a folder. On its first start the 1.0 server converts it to the folder
  format and keeps the original pair as `<name>_backup_<time>.db/.fwl`.
- **Which world loads** is the **World Name** in the basic settings of G-Portal's panel (the
  `-world` start setting). It must match the folder (or the pair's file name) exactly, case
  included. If no world by that name exists, the server makes a brand-new world under it.
  If a folder and a pair share a name, the folder wins.

## Steps

Talk the person through it one step at a time. Never skip the plan or the yes.

1. **List the backups.** Run with `--list-backups`. Show the numbered list and ask which one to
   restore. Zips that aren't a complete world are listed as skipped.
2. **Choose how.** The safe default is a **new world name** that matches nothing on the
   server: the current world stays exactly as it is, and switching back is just changing the
   World Name in the panel again. The script proposes `<world>-restored` (or `-restored-2`…);
   the person may pick another with `--as NAME` (letters, digits, `-` or `_`, up to 40).
   Only if the person explicitly wants the restored world to keep the current world's name, use
   `--replace WORLD` (see "Replacing a world" below).
3. **Stop the server.** Ask the person to stop the server in G-Portal's panel and to tell you
   when it is stopped. Wait for them. (A running server can save over the world, and the World
   Name can only be changed while it is stopped.)
4. **Show the plan.** Run with `--backup <number> --plan` (plus `--as` or `--replace` if chosen).
   It changes nothing and prints the plan: every folder it would create, every file it would
   upload with its size, what it would move aside, and "Overwritten: nothing. Deleted:
   nothing." It ends with a confirmation token. Show the plan to the person **word for word**
   (as a file if it is long) and ask them to type yes.
5. **Apply, only after a typed yes.** Run again with the same `--backup`/`--as`/`--replace`
   plus `--apply --confirm <token> --server-stopped`. If the person said anything other than a
   clear yes, don't run it. If the server or the backup changed since the plan was shown, the
   token no longer matches: the script changes nothing and prints the new plan; show that and
   ask again.
6. **Tell them what to do next**, from the script's closing lines: set World Name in G-Portal's
   panel to the restored name, start the server, and check `log.txt` shows
   `ZNet.LoadWorld: ... (<name>)` (and no `Done generating locations`, which would mean a new
   world was made). A pre-1.0 world is converted on that first start and can take minutes.

Exit codes: **0** done (or listed), **6** plan shown and waiting for the yes, **7** not applied
(server not confirmed stopped, or the plan changed: show the new plan), **8** the backup or the
name can't be used (it says why), **2** FTP settings missing (as in valheim-backup), **3** no
backup folder set, **1** an error: report its line.

## Replacing a world (only when asked)

`--replace WORLD` restores the backup under the name of a world already on the server. The plan
then shows, in this order:

1. A fresh backup of that world into the backup folder, made with valheim-backup's own code
   (a dated zip, or a dated .db/.fwl pair) and checked. If it fails, nothing else happens.
2. Moving the world aside by renaming it to `<WORLD>_before_restore_<yyyymmdd>`. Nothing is
   deleted; it can be renamed back.
3. Uploading the backup under `<WORLD>`.

Still only after the typed yes. The World Name in the panel doesn't change. Note that the
moved-aside folder is not named like Valheim's own backups, so valheim-backup will list it as a
world of its own.

## What it never does

- Never deletes, overwrites or renames anything on the server, except the move-aside of
  `--replace` that the person said yes to. Before each upload it checks the path is still free,
  and if it can't list the folder to check, it doesn't upload.
- The confirmation token covers the backup's exact contents (SHA-256), every path, and the
  server's current listing; what gets uploaded is the very bytes that were checked.
- `--replace` is refused if the server won't report file sizes (the safety backup couldn't be
  checked) or if a server file name couldn't be saved safely on Windows.
- Never writes to the backup folder except to add the safety backup of `--replace`.
- Never changes the World Name or starts or stops the server: the person does that in
  G-Portal's panel.
- If an upload stops partway, it says what was done so far and leaves it; it doesn't clean up
  by deleting. A half-uploaded world under a new name is harmless while the World Name doesn't
  point at it.
- `--self-test` checks the offline parts (reading backups, naming, collision checks).
