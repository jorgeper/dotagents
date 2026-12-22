---
name: valheim-backup
description: Back up the person's Valheim world from their G-Portal game server over FTP to a local folder, as the world's folder as one dated .zip (Valheim 1.0 format), or the .db and .fwl files with dated names for an old-format world. Read-only on the server. Use when they ask to back up, save or snapshot their Valheim world or server.
---

# Valheim backup

This skill downloads the currently loaded Valheim world from the person's G-Portal server. It
never uploads, renames or deletes anything on the server.

Since Valheim 1.0 a world is a **folder** named after the world, holding `_main.N.db2`,
`_main.N.fwl2`, `_main.N.chunks`, `_main.N.ok` (N goes up with every save) and many `*.chunk`
files. The whole folder is the world, so it is saved as one file, `yyyy-mm-dd-world-name.zip`,
with the folder inside it. An old-format world (`<name>.db` and `<name>.fwl`) is saved as
`yyyy-mm-dd-world-name.db` and `yyyy-mm-dd-world-name.fwl`.

All the work is done by `valheim_backup.py` in this skill's folder (Python 3.8+, standard
library only). Run it with:

```
python "<this skill's folder>\valheim_backup.py"
```

## Settings

Everything is read from the environment or, failing that, from daemon's `.env` file
(`%USERPROFILE%\.daemon\.env`, or `$DAEMON_HOME\.env`):

| Variable | Meaning |
|---|---|
| `VALHEIM_FTP_HOST` | FTP host shown in G-Portal's server panel |
| `VALHEIM_FTP_PORT` | FTP port (optional, defaults to 21) |
| `VALHEIM_FTP_USER` | FTP user name |
| `VALHEIM_FTP_PASSWORD` | FTP password |
| `VALHEIM_BACKUP_DIR` | local folder the backups go to |

Never read, print, log or ask for the FTP values in chat, and never open `.env` yourself: the
script reads it. If the person offers a password in chat, tell them to put it in `.env` instead.

## Steps

1. Run the script. Its exit code says what happened:
   - **0**: saved. Report its closing lines to the person: the world name, each file name with
     its size (for a 1.0 world, the zip and how many files it holds), and the folder.
   - **2**: FTP settings missing. Tell the person which variable names the script listed, to add
     to daemon's `.env` (they can copy the values from the FTP section of G-Portal's server
     panel), then restart daemon. Don't ask for the values.
   - **3**: `VALHEIM_BACKUP_DIR` isn't set. Ask the person which local folder to save to, run
     again with `--dest "<folder>"`, and tell them to add `VALHEIM_BACKUP_DIR=<folder>` to
     `.env` so it's used next time.
   - **4**: it found several worlds and couldn't tell which one is loaded. Show the person the
     list it printed and ask which one; run again with `--world "<name>"`. Folders marked as
     Valheim's own backup copies (`<world>_backup_...`) are rolling backups, not the live world.
   - **5**: no worlds were found on the server. Say so.
   - **1** or anything else: report the error line it printed.
2. Other options: `--list` only lists the worlds on the server; `--self-test` checks the
   offline parts (naming, parsing) without connecting.

## How it finds the world

- Where worlds are: G-Portal's wiki says `.config/unity3d/IronGate/Valheim/save/worlds_local`,
  but on the person's server (checked December 2026) they are in
  `.config/unity3d/IronGate/Valheim/worlds_local`, the same folder as `save/worlds_local` at the
  FTP root. The script checks those and similar folders first, for 1.0 world folders (a
  subfolder with a complete `_main.N` save) and old `.db` + `.fwl` pairs; if none hold a world,
  it walks the FTP tree (bounded).
- Which world is loaded: G-Portal sets it in the panel's basic settings (the `-world` start
  parameter). The script looks for `-world <name>` or a `world`/`worldname` setting in small
  config files at the FTP root and one folder down, then in the server log at the FTP root
  (`log.txt`, then the newest `log-*.txt`) for `ZNet.LoadWorld: <name> (<folder>)`: the folder
  in brackets is what the server loaded. Valheim's own backup copies are never picked this way.
  If that finds nothing and there is only one live world, it uses that one; otherwise it lists
  them (exit 4).
- A 1.0 world must be copied whole from a single save: chunks from two saves won't load
  together. The script notes every file and its size, downloads them, then lists the folder
  again; if anything changed (the server saved meanwhile), it copies again, up to three times,
  then stops with an error. The zip is checked against the server's sizes before it is kept.
- The world name in the local file name is slugified: lower case, accents dropped, every run of
  other characters becomes one hyphen (`My World!` becomes `my-world`).
- If a backup with that name already exists for the day, it adds `-2`, `-3`, … to the name
  instead of overwriting. Downloads go to a `.part` file first and are checked against the
  server's size, so a broken download never leaves a half file under the final name.
- It tries plain FTP first and switches to FTPS (explicit TLS) if the server demands it.
