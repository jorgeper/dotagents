"""Restore a Valheim world backup to a G-Portal server over FTP, without destroying anything.

Works with both kinds of backup in VALHEIM_BACKUP_DIR:
- a Valheim 1.0 world zip made by valheim-backup (one folder of _main.N.* and *.chunk files);
- a pre-1.0 pair, <name>.db + <name>.fwl (the server converts it on its first start).

Safe by default: the world is uploaded under a NEW world name that matches nothing on the server,
so nothing there is overwritten, deleted, renamed or moved. Replacing a world that keeps its name
(--replace) first makes a fresh, checked safety backup with valheim-backup, then moves the old
world aside (renames it) instead of deleting it.

Nothing changes on the server unless --apply gets the token that --plan printed for the very same
plan, plus --server-stopped. The backup folder is only read, except to add the safety backup.

Uses valheim-backup (installed next to this skill) for settings, FTP and the safety backup.

Exit codes: 0 done / listed, 1 error, 2 login variables missing, 3 backup folder not set,
6 plan shown: waiting for the person's yes, 7 not confirmed or plan changed since it was shown,
8 the backup or the world name can't be used.
"""

import argparse
import collections
import datetime as dt
import ftplib
import hashlib
import io
import json
import os
import posixpath
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "valheim-backup"))
try:
    import valheim_backup as vb
except ImportError:
    print("valheim-backup must be installed next to this skill (its valheim_backup.py is used here).")
    sys.exit(1)

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}-")

# kind: "chunked" (a zip holding one 1.0 world folder) or "pair" (<stem>.db + <stem>.fwl)
# world: the world name stored in the backup (the zip's folder, or the pair's file name)
# files: {file name: size}
Backup = collections.namedtuple("Backup", "kind paths world files save label")


class Refused(Exception):
    """The plan can't go ahead; the message says why. Exit 8."""


# ---------- local backups (read only) ----------

def read_zip_world(path, data=None):
    """Return (folder, {file: size}, save) for a valid 1.0 world zip, else raise Refused.
    data: the zip's bytes, when already read into memory."""
    try:
        with zipfile.ZipFile(io.BytesIO(data) if data is not None else path) as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            bad = zf.testzip()
    except (zipfile.BadZipFile, OSError) as e:
        raise Refused(f"{path.name} is not a readable zip ({e}).")
    if bad is not None:
        raise Refused(f"{path.name} is damaged (bad file inside: {bad}).")
    folders, files = set(), {}
    for i in infos:
        parts = i.filename.split("/")
        if len(parts) != 2 or not all(parts) or {".", ".."} & set(parts) \
                or "\\" in i.filename or ":" in i.filename:
            raise Refused(f"{path.name} is not one world folder (unexpected entry {i.filename!r}).")
        folders.add(parts[0])
        files[parts[1]] = i.file_size
    if len(folders) != 1:
        raise Refused(f"{path.name} should hold exactly one world folder; it holds {len(folders)}.")
    save = vb.latest_save({n: False for n in files})
    if save is None:
        raise Refused(f"{path.name} has no complete save (_main.N.db2/.fwl2/.chunks/.ok).")
    return folders.pop(), files, save


def scan_backups(folder):
    """Restorable backups in folder, sorted by name, plus notes on files that were skipped."""
    folder = Path(folder)
    if not folder.is_dir():
        raise Refused(f"The backup folder {folder} does not exist.")
    found, notes = [], []
    names = {p.name: p for p in folder.iterdir() if p.is_file() and not p.name.endswith(".part")}
    for name in sorted(names):
        p = names[name]
        low = name.lower()
        if low.endswith(".zip"):
            try:
                world, files, save = read_zip_world(p)
            except Refused as e:
                notes.append(str(e))
                continue
            found.append(Backup("chunked", (p,), world, files, save, name))
        elif low.endswith(".db"):
            stem = name[:-3]
            fwl = names.get(stem + ".fwl")
            if not fwl:
                continue
            sizes = {name: p.stat().st_size, fwl.name: fwl.stat().st_size}
            if not all(sizes.values()):
                notes.append(f"{stem}.db + .fwl: one of the two files is empty.")
                continue
            found.append(Backup("pair", (p, fwl), stem, sizes, None, f"{stem}.db + .fwl"))
    return found, notes


def pick_backup(backups, choice):
    """choice: the number from --list-backups, or a file name (or a pair's name)."""
    if choice.isdigit() and 1 <= int(choice) <= len(backups):
        return backups[int(choice) - 1]
    for b in backups:
        if choice in [p.name for p in b.paths] + [b.label, b.paths[0].stem]:
            return b
    raise Refused(f'No backup "{choice}" in the backup folder. Run --list-backups to see them.')


def backup_line(i, b):
    when = dt.datetime.fromtimestamp(b.paths[0].stat().st_mtime)
    if b.kind == "chunked":
        what = (f'Valheim 1.0 world "{b.world}", save {b.save}, {len(b.files)} files, '
                f"{vb.human_size(b.paths[0].stat().st_size)} zipped")
    else:
        what = f"pre-1.0 world (.db + .fwl), {vb.human_size(sum(b.files.values()))}"
    return f"  {i}. {b.label}  ({what}; file date {when:%Y-%m-%d %H:%M})"


def default_name(b):
    base = DATE_PREFIX.sub("", b.world)
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", base).strip("-_") or "world"
    return base[:30].strip("-_") + "-restored"


# ---------- server (read only until --apply) ----------

def worlds_dir(ftp):
    """The folder the server keeps worlds in, and its listing."""
    worlds = vb.find_worlds(ftp)
    candidates = [worlds[0].folder] if worlds else []
    candidates += [d for d in vb.KNOWN_WORLD_DIRS if d.endswith("worlds_local")]
    for d in candidates:
        entries = vb.list_dir(ftp, d)
        if entries is not None:
            return d, entries
    raise Refused("Could not find the server's worlds_local folder.")


def taken(entries, name):
    """Server entries a world called name would collide with (its folder, .db, .fwl, .db.old...)."""
    low = name.lower()
    return sorted(n for n in entries if n.lower() == low or n.lower().startswith(low + "."))


def free_name(entries, name):
    n, candidate = 1, name
    while taken(entries, candidate):
        n += 1
        candidate = f"{name}-{n}"
    return candidate


def remote_world(ftp, wdir, entries, name):
    """The server's world called name (exact case), as vb.World, or None."""
    if entries.get(name) and vb.latest_save(vb.list_dir(ftp, posixpath.join(wdir, name))) is not None:
        return vb.World(wdir, name, "chunked")
    if entries.get(name + ".db") is False and entries.get(name + ".fwl") is False:
        return vb.World(wdir, name, "pair")
    return None


def remote_files(ftp, world):
    """{remote path: size} of a server world's files."""
    if world.kind == "chunked":
        path = posixpath.join(world.folder, world.name)
        return {posixpath.join(path, n): s for n, s in vb.folder_snapshot(ftp, path).items()}
    paths = [posixpath.join(world.folder, world.name + e) for e in (".db", ".fwl")]
    return {p: vb.file_size(ftp, p) for p in paths}


def make_plan(ftp, backup, blobs, new_name=None, replace=None):
    """blobs: {local path: bytes} of the backup, read once; what is uploaded is exactly these bytes."""
    if backup.kind == "chunked":
        p = backup.paths[0]
        if read_zip_world(p, blobs[p]) != (backup.world, backup.files, backup.save):
            raise Refused(f"{p.name} changed while it was being read; run again.")
    elif any(len(blobs[p]) != backup.files[p.name] for p in backup.paths):
        raise Refused(f"{backup.label} changed while it was being read; run again.")
    wdir, entries = worlds_dir(ftp)
    plan = {"backup": [str(p) for p in backup.paths], "kind": backup.kind,
            "backup_sha256": {p.name: hashlib.sha256(blobs[p]).hexdigest() for p in backup.paths},
            "worlds_dir": wdir, "server_entries": sorted(entries), "rename": [], "safety_backup": None}
    if replace:
        if vb.is_backup(replace):
            raise Refused(f'"{replace}" is one of Valheim\'s own backup copies, not a live world.')
        target = remote_world(ftp, wdir, entries, replace)
        if not target:
            raise Refused(f'There is no world "{replace}" on the server to replace (names are case-sensitive).')
        name = target.name
        own = [name] if target.kind == "chunked" else [name + ".db", name + ".fwl"]
        others = [n for n in taken(entries, name) if n not in own]
        if others:
            raise Refused(f'Besides the world itself, the server also has {", ".join(others)} under the name '
                          f'"{name}"; restoring over it could load the wrong files. Restore under a new name instead.')
        files = remote_files(ftp, target)
        unsafe = [posixpath.basename(f) for f in files if not safe_local_name(posixpath.basename(f))]
        if unsafe:
            raise Refused(f"The server's {name} has files whose names can't be saved safely on Windows "
                          f"({', '.join(unsafe[:3])}); not replacing it. Restore under a new name instead.")
        if any(s is None for s in files.values()):
            raise Refused("The server won't report file sizes, so the safety backup couldn't be checked; "
                          "not replacing. Restore under a new name instead.")
        aside = free_name(entries, f"{name}_before_restore_{dt.date.today():%Y%m%d}")
        plan["safety_backup"] = {"world": name, "kind": target.kind, "files": files}
        plan["rename"] = [[posixpath.join(wdir, o), posixpath.join(wdir, aside + o[len(name):])] for o in own]
    else:
        name = new_name or free_name(entries, default_name(backup))
        if not NAME_RE.match(name):
            raise Refused(f'"{name}" can\'t be used as a world name: use 1-40 letters, digits, "-" or "_", '
                          "starting with a letter or digit.")
        if vb.is_backup(name):
            raise Refused(f'"{name}" looks like one of Valheim\'s backup names; pick another.')
        clash = taken(entries, name)
        if clash:
            raise Refused(f'The server already has {", ".join(clash)}; a world called "{name}" would '
                          "collide with it. Pick another name.")
    plan["world_name"] = name
    if backup.kind == "chunked":
        folder = posixpath.join(wdir, name)
        plan["mkdir"] = folder
        plan["upload"] = [[f"{backup.world}/{n}", posixpath.join(folder, n), s]
                          for n, s in sorted(backup.files.items())]
    else:
        db, fwl = backup.paths
        plan["mkdir"] = None
        plan["upload"] = [[str(db), posixpath.join(wdir, name + ".db"), backup.files[db.name]],
                          [str(fwl), posixpath.join(wdir, name + ".fwl"), backup.files[fwl.name]]]
    plan["token"] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:10]
    return plan


WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10))}


def safe_local_name(name):
    """A server file name that can only land inside the staging folder on Windows."""
    return bool(re.match(r"^[A-Za-z0-9_][A-Za-z0-9._-]*$", name)) and not name.endswith(".") \
        and name.split(".")[0].upper() not in WINDOWS_RESERVED


def read_backup(backup):
    return {p: p.read_bytes() for p in backup.paths}


def print_plan(plan, backup):
    name = plan["world_name"]
    print(f"Restore plan (confirmation token {plan['token']}):")
    print(f"  Backup: {backup.label}" + (f' (world "{backup.world}", save {backup.save})' if backup.save else
                                         " (pre-1.0 world: the server converts it on its first start)"))
    print(f"  Server folder: {plan['worlds_dir']}")
    step = 1
    if plan["safety_backup"]:
        sb = plan["safety_backup"]
        print(f'  {step}. Back up the server\'s current "{sb["world"]}" ({len(sb["files"])} files) into the '
              "backup folder with valheim-backup, and check it. If that fails, nothing else happens.")
        step += 1
        for src, dst in plan["rename"]:
            print(f"  {step}. Move the current world aside (a rename; nothing is deleted): {src} -> {dst}")
            step += 1
    if plan["mkdir"]:
        print(f"  {step}. Create the new folder {plan['mkdir']}")
        step += 1
    print(f"  {step}. Upload {len(plan['upload'])} files, each to a path that doesn't exist yet:")
    for _, dst, size in plan["upload"]:
        print(f"       {dst}  ({size} bytes)")
    if plan["rename"]:
        print("  Overwritten: nothing. Deleted: nothing. Renamed: only the move-aside above.")
    else:
        print("  Overwritten: nothing. Deleted: nothing. Renamed or moved: nothing.")
    print(f'  Afterwards, in G-Portal\'s panel, the World Name must be "{name}" (exactly; case matters).')


# ---------- applying ----------

def upload(ftp, fh, remote, size):
    """Upload fh to remote, which must not exist; refuses if the folder can't be listed."""
    parent, base = posixpath.split(remote)
    entries = vb.list_dir(ftp, parent)
    if entries is None:
        raise SystemExit(f"Could not list {parent} to check {base} isn't there; stopped without uploading it.")
    if base in entries:
        raise SystemExit(f"{remote} appeared on the server meanwhile; stopped without overwriting it.")
    ftp.voidcmd("TYPE I")
    ftp.storbinary("STOR " + remote, fh, blocksize=1 << 16)
    got = vb.file_size(ftp, remote)
    if got != size:
        raise SystemExit(f"{remote} arrived with {got} of {size} bytes. Nothing was removed; "
                         "the file is still on the server.")


def safety_backup(ftp, plan, dest):
    sb = plan["safety_backup"]
    world = vb.World(plan["worlds_dir"], sb["world"], sb["kind"])
    now = remote_files(ftp, world)
    if now != sb["files"]:
        raise SystemExit(f'"{world.name}" changed since the plan was shown (is the server still running?). '
                         "Nothing was changed; make a new plan.")
    dest.mkdir(parents=True, exist_ok=True)
    if world.kind == "chunked":
        # valheim-backup stages in <zip>.files.part and clears it; never let it touch a folder already there.
        (zip_name,) = vb.dated_names(world.name, dest, exts=(".zip",))
        if (dest / (zip_name + ".files.part")).exists():
            raise SystemExit(f"{zip_name}.files.part is already in the backup folder; not touching it. "
                             "Nothing was changed on the server.")
    if world.kind == "chunked":
        name, size, count, save = vb.backup_chunked(ftp, world, dest)
        prefix = posixpath.join(world.folder, world.name) + "/"
        with zipfile.ZipFile(dest / name) as zf:
            got = {f"{prefix}{i.filename.split('/', 1)[1]}": i.file_size for i in zf.infolist() if not i.is_dir()}
            if zf.testzip() is not None or got != now:
                raise SystemExit(f"The safety backup {name} did not check out; nothing was changed on the server.")
        return [(name, size)]
    saved = []
    for ext, local in zip((".db", ".fwl"), vb.dated_names(world.name, dest)):
        remote = posixpath.join(world.folder, world.name + ext)
        saved.append((local, vb.download(ftp, remote, dest / local, now[remote])))
    return saved


def apply_plan(ftp, plan, backup, blobs, dest):
    done = []
    try:
        if plan["safety_backup"]:
            for name, size in safety_backup(ftp, plan, dest):
                print(f"Safety backup saved and checked: {name}  {vb.human_size(size)} in {dest}")
            for src, dst in plan["rename"]:
                ftp.rename(src, dst)
                done.append(f"moved {src} -> {dst}")
        if plan["mkdir"]:
            ftp.mkd(plan["mkdir"])
            done.append(f"created {plan['mkdir']}")
        if backup.kind == "chunked":
            with zipfile.ZipFile(io.BytesIO(blobs[backup.paths[0]])) as zf:
                for member, remote, size in plan["upload"]:
                    with zf.open(member) as fh:
                        upload(ftp, fh, remote, size)
                    done.append(f"uploaded {remote}")
        else:
            for local, remote, size in plan["upload"]:
                upload(ftp, io.BytesIO(blobs[Path(local)]), remote, size)
                done.append(f"uploaded {remote}")
        wrong = [f"{remote}: {got} bytes on the server, {size} in the backup"
                 for _, remote, size in plan["upload"]
                 for got in [vb.file_size(ftp, remote)] if got != size]
        if wrong:
            print("Uploaded, but these files don't match the backup:")
            for w in wrong:
                print("  " + w)
            raise SystemExit("Upload check failed; nothing was removed.")
    except BaseException:
        if done:
            print("Stopped partway. Done so far (nothing was deleted):")
            for d in done:
                print("  " + d)
        raise


# ---------- self-test ----------

def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        with zipfile.ZipFile(tmp / "2026-12-12-run-3.zip", "w") as zf:
            for n in ("_main.7.db2", "_main.7.fwl2", "_main.7.chunks", "_main.7.ok", "00_00__0_1.chunk"):
                zf.writestr(f"run-3/{n}", b"x" * 10)
        with zipfile.ZipFile(tmp / "evil.zip", "w") as zf:
            zf.writestr("../run-3/_main.1.ok", b"x")
        with zipfile.ZipFile(tmp / "incomplete.zip", "w") as zf:
            zf.writestr("w/_main.1.db2", b"x")
        (tmp / "Midgard.db").write_bytes(b"d" * 100)
        (tmp / "Midgard.fwl").write_bytes(b"f" * 49)
        (tmp / "lonely.db").write_bytes(b"d")
        (tmp / "empty.db").write_bytes(b"")
        (tmp / "empty.fwl").write_bytes(b"f")
        (tmp / "half.zip.part").write_bytes(b"")
        found, notes = scan_backups(tmp)
        assert [(b.kind, b.world, b.label) for b in found] == [
            ("chunked", "run-3", "2026-12-12-run-3.zip"), ("pair", "Midgard", "Midgard.db + .fwl")], found
        assert len(notes) == 3, notes
        assert pick_backup(found, "2").world == "Midgard" and pick_backup(found, "Midgard").kind == "pair"
        assert default_name(found[0]) == "run-3-restored" and default_name(found[1]) == "Midgard-restored"
        assert default_name(found[1]._replace(world="2021-03-01-My World!")) == "My-World-restored"
    entries = {"run-3": True, "world": True, "Old.db": False, "Old.fwl": False, "Old.db.old": False}
    assert taken(entries, "RUN-3") == ["run-3"] and taken(entries, "old") == ["Old.db", "Old.db.old", "Old.fwl"]
    assert free_name(entries, "run-3") == "run-3-2" and free_name(entries, "new") == "new"
    assert NAME_RE.match("run-3-restored") and not NAME_RE.match("../x") and not NAME_RE.match("a b")
    assert safe_local_name("_main.4392.db2") and safe_local_name("1e_1e__1_39.chunk")
    assert not any(safe_local_name(n) for n in ("..", "..\\x.zip", "a:b", "CON", "nul.txt", "x.", "a/b", ""))
    print("Self-test passed.")


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description="Restore a Valheim world backup to a G-Portal server, safely.")
    ap.add_argument("--list-backups", action="store_true", help="list the backups in the backup folder")
    ap.add_argument("--backup", help="backup to restore: its number from --list-backups, or its file name")
    ap.add_argument("--as", dest="new_name", help="world name to upload as (must be unused on the server)")
    ap.add_argument("--replace", metavar="WORLD", help="restore over this server world (moved aside, not deleted)")
    ap.add_argument("--plan", action="store_true", help="show exactly what would happen; change nothing")
    ap.add_argument("--apply", action="store_true", help="carry out the plan (needs --confirm and --server-stopped)")
    ap.add_argument("--confirm", metavar="TOKEN", help="the token --plan printed, once the person typed yes")
    ap.add_argument("--server-stopped", action="store_true", help="the person said the server is stopped")
    ap.add_argument("--dest", help="backup folder for this run (overrides VALHEIM_BACKUP_DIR)")
    ap.add_argument("--self-test", action="store_true", help="check the offline parts and exit")
    args = ap.parse_args()

    if args.self_test:
        self_test()
        return 0

    settings = vb.load_settings()
    value = args.dest or settings.get("VALHEIM_BACKUP_DIR")
    if not value:
        print("No backup folder set. Ask which folder holds the backups and pass it with --dest FOLDER; "
              f"to keep it for next time, add VALHEIM_BACKUP_DIR=FOLDER to {vb.env_file()}.")
        return 3
    folder = Path(os.path.expandvars(value)).expanduser()
    try:
        backups, notes = scan_backups(folder)
    except Refused as e:
        print(e)
        return 8

    if args.list_backups or not args.backup:
        if backups:
            print(f"Backups in {folder}:")
            for i, b in enumerate(backups, 1):
                print(backup_line(i, b))
        else:
            print(f"No restorable backups in {folder}.")
        for n in notes:
            print(f"  (skipped: {n})")
        if backups and not args.list_backups:
            print("Pick one and run again with --backup NUMBER --plan.")
        return 0
    if args.new_name and args.replace:
        print("Use either --as NAME (upload as a new world) or --replace WORLD, not both.")
        return 8
    if not (args.plan or args.apply):
        print("Add --plan to see what would happen, or --apply with the confirmed token.")
        return 8

    missing = [k for k in vb.REQUIRED if not settings.get(k)]
    if missing:
        print(f"Missing FTP login settings. Add these to daemon's .env file ({vb.env_file()}):")
        for k in missing:
            print(f"  {k}=...")
        return 2
    try:
        backup = pick_backup(backups, args.backup)
        blobs = read_backup(backup)
    except (Refused, OSError) as e:
        print(e)
        return 8

    ftp, mode = vb.connect(settings)
    try:
        try:
            plan = make_plan(ftp, backup, blobs, args.new_name, args.replace)
        except Refused as e:
            print(e)
            return 8
        if not args.apply:
            print_plan(plan, backup)
            print("Nothing was changed. Show this plan to the person word for word. Only after they type yes "
                  f"and say the server is stopped, run again with --apply --confirm {plan['token']} "
                  "--server-stopped and the same --backup/--as/--replace.")
            return 6
        if not args.server_stopped:
            print("Not applied: the server must be stopped first (in G-Portal's panel); then add --server-stopped.")
            return 7
        if args.confirm != plan["token"]:
            print("Not applied: the confirmation token doesn't match the current plan (the plan or the "
                  "server changed since it was shown). Show the person this current plan instead:")
            print_plan(plan, backup)
            return 7
        apply_plan(ftp, plan, backup, blobs, folder)
    finally:
        try:
            ftp.quit()
        except Exception:
            ftp.close()

    name = plan["world_name"]
    print(f'Restored {backup.label} to the server as world "{name}" (over {mode}); '
          f"all {len(plan['upload'])} uploaded files match the backup's sizes.")
    print(f'Next: in G-Portal\'s panel, set World Name to "{name}" (exactly), then start the server.')
    if backup.kind == "pair":
        print("On its first start the server converts this pre-1.0 world to the 1.0 folder format and keeps "
              f"the original as {name}_backup_<time>.db/.fwl; a large world can take a few minutes.")
    print(f'To check it loaded this world and didn\'t make a new one: log.txt should show '
          f'"ZNet.LoadWorld: ... ({name})" and no "Done generating locations".')
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ftplib.all_errors as e:
        print(f"FTP error: {type(e).__name__}: {e}")
        sys.exit(1)
