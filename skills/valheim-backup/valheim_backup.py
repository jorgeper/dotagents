"""Back up the loaded Valheim world from a G-Portal server over FTP (download only).

Valheim 1.0 saves each world as a folder in worlds_local (_main.N.db2/.fwl2/.chunks/.ok plus
*.chunk files); that folder is saved as one dated .zip. Older worlds (<name>.db + <name>.fwl)
are saved as a dated .db/.fwl pair.

Standard library only. Settings come from the environment or daemon's .env:
VALHEIM_FTP_HOST, VALHEIM_FTP_PORT (default 21), VALHEIM_FTP_USER, VALHEIM_FTP_PASSWORD,
VALHEIM_BACKUP_DIR. Login details are never printed or logged.

Exit codes: 0 saved, 1 error, 2 login variables missing, 3 backup folder not set,
4 loaded world unclear (worlds listed), 5 no worlds found.
"""

import argparse
import collections
import datetime as dt
import ftplib
import os
import posixpath
import re
import shutil
import ssl
import sys
import unicodedata
import zipfile
from pathlib import Path

ENV_KEYS = ("VALHEIM_FTP_HOST", "VALHEIM_FTP_PORT", "VALHEIM_FTP_USER",
            "VALHEIM_FTP_PASSWORD", "VALHEIM_BACKUP_DIR")
REQUIRED = ("VALHEIM_FTP_HOST", "VALHEIM_FTP_USER", "VALHEIM_FTP_PASSWORD")

# G-Portal's wiki says .config/unity3d/IronGate/Valheim/save/worlds_local; on a real G-Portal
# server (Dec 2026) the worlds are in .config/unity3d/IronGate/Valheim/worlds_local, which is
# the same folder as save/worlds_local at the FTP root.
KNOWN_WORLD_DIRS = (
    ".config/unity3d/IronGate/Valheim/save/worlds_local",
    ".config/unity3d/IronGate/Valheim/worlds_local",
    "save/worlds_local",
    "worlds_local",
    ".config/unity3d/IronGate/Valheim/save/worlds",
    ".config/unity3d/IronGate/Valheim/worlds",
)
CONFIG_EXTS = (".cfg", ".ini", ".json", ".txt", ".sh", ".xml", ".yaml", ".yml", ".conf")
WORLD_PATTERNS = (
    re.compile(r'-world\s+"([^"]+)"', re.I),
    re.compile(r"-world\s+'([^']+)'", re.I),
    re.compile(r"-world\s+([^\s\"']+)", re.I),
    re.compile(r'"world(?:_?name)?"\s*:\s*"([^"]+)"', re.I),
    re.compile(r"^\s*world(?:_?name)?\s*=\s*\"?([^\"\r\n]+?)\"?\s*$", re.I | re.M),
)
# 1.0 logs "ZNet.LoadWorld: <name in .fwl2> (<folder>), save number N": the folder is what loads.
LOG_PATTERNS = (
    re.compile(r"LoadWorld:\s*[^\r\n]*?\(([^()\r\n]+)\)\s*,\s*save number", re.I),
    re.compile(r"Load world:?\s*([^\r\n]+?)\s*$", re.I | re.M),
)
MAIN_RE = re.compile(r"^_main\.(\d+)\.(db2|fwl2|chunks|ok)$")
BACKUP_RE = re.compile(r"_backup(_auto)?[-_]\d{8}", re.I)

# kind: "chunked" (1.0 folder <folder>/<name>/) or "pair" (<folder>/<name>.db + .fwl)
World = collections.namedtuple("World", "folder name kind")


def slugify(name):
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "world"


def dated_names(world, folder, day=None, exts=(".db", ".fwl")):
    """Return one name per ext not yet used in folder; all share one suffix."""
    day = day or dt.date.today()
    base = f"{day:%Y-%m-%d}-{slugify(world)}"
    folder = Path(folder)
    n = 1
    while True:
        stem = base if n == 1 else f"{base}-{n}"
        names = tuple(stem + e for e in exts)
        if not any((folder / x).exists() or (folder / (x + ".part")).exists() for x in names):
            return names
        n += 1


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def env_file():
    home = os.environ.get("DAEMON_HOME")
    return Path(home) / ".env" if home else Path.home() / ".daemon" / ".env"


def parse_env(text):
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[7:].strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        values[key] = val
    return values


def load_settings():
    """Environment first, then daemon's .env for anything not already set."""
    values = {k: os.environ.get(k, "").strip() for k in ENV_KEYS}
    path = env_file()
    if path.is_file():
        from_file = parse_env(path.read_text(encoding="utf-8", errors="replace"))
        for k in ENV_KEYS:
            if not values[k] and from_file.get(k):
                values[k] = from_file[k]
    return values


# ---------- FTP (read-only: LIST/MLSD/SIZE/MDTM/RETR only) ----------

def connect(settings):
    host = settings["VALHEIM_FTP_HOST"]
    try:
        port = int(settings.get("VALHEIM_FTP_PORT") or "21")
    except ValueError:
        raise SystemExit("VALHEIM_FTP_PORT in .env must be a number.")
    user, password = settings["VALHEIM_FTP_USER"], settings["VALHEIM_FTP_PASSWORD"]
    ftp = ftplib.FTP()
    try:
        ftp.connect(host, port, timeout=30)
        ftp.login(user, password)
        return ftp, "FTP"
    except ftplib.error_perm as e:
        # Some servers refuse plain logins and require explicit TLS.
        if not re.search(r"TLS|SSL|encrypt|^53[04]", str(e), re.I):
            raise SystemExit(f"FTP login refused ({str(e)[:3]}); check VALHEIM_FTP_USER and VALHEIM_FTP_PASSWORD.")
        try:
            ftp.close()
        except Exception:
            pass
    ftp = ftplib.FTP_TLS(context=ssl.create_default_context())
    ftp.connect(host, port, timeout=30)
    try:
        ftp.login(user, password)
    except ftplib.error_perm as e:
        raise SystemExit(f"FTPS login refused ({str(e)[:3]}); check VALHEIM_FTP_USER and VALHEIM_FTP_PASSWORD.")
    ftp.prot_p()
    return ftp, "FTPS"


def parse_list_lines(lines):
    entries = {}
    for line in lines:
        parts = line.split(None, 8)
        if len(parts) == 9 and parts[0][:1] in "d-l":
            name = parts[8]
            if parts[0].startswith("l") and " -> " in name:
                name = name.split(" -> ")[0]
            if name not in (".", ".."):
                entries[name] = parts[0].startswith("d")
    return entries


def list_dir(ftp, path):
    """Return {name: is_dir} for path, or None if it isn't a readable folder."""
    try:
        entries = {}
        for name, facts in ftp.mlsd(path, facts=["type"]):
            if name not in (".", ".."):
                entries[name] = facts.get("type", "").lower() in ("dir", "cdir", "pdir")
        return entries
    except ftplib.error_perm:
        pass
    lines = []
    try:
        ftp.retrlines("LIST " + path if path else "LIST", lines.append)
    except ftplib.error_perm:
        return None
    return parse_list_lines(lines)


def file_size(ftp, path):
    try:
        ftp.voidcmd("TYPE I")
        return ftp.size(path)
    except (ftplib.error_perm, ftplib.error_reply, ValueError):
        return None


def file_mtime(ftp, path):
    try:
        resp = ftp.voidcmd("MDTM " + path)
        return dt.datetime.strptime(resp[4:18], "%Y%m%d%H%M%S")
    except (ftplib.error_perm, ftplib.error_reply, ValueError):
        return None


def worlds_in(entries):
    files = {n for n, is_dir in entries.items() if not is_dir}
    return sorted(n[:-4] for n in files if n.endswith(".fwl") and n[:-4] + ".db" in files)


def latest_save(entries):
    """Highest save number N with _main.N.db2/.fwl2/.chunks/.ok all present, else None."""
    parts = collections.defaultdict(set)
    for name, is_dir in (entries or {}).items():
        m = MAIN_RE.match(name)
        if m and not is_dir:
            parts[int(m.group(1))].add(m.group(2))
    done = [n for n, exts in parts.items() if exts >= {"db2", "fwl2", "chunks", "ok"}]
    return max(done) if done else None


def is_backup(name):
    return bool(BACKUP_RE.search(name))


def worlds_at(ftp, folder, entries):
    """Worlds directly in folder: old .db/.fwl pairs plus 1.0 world subfolders."""
    found = [World(folder, w, "pair") for w in worlds_in(entries)]
    for name, is_dir in sorted(entries.items()):
        if is_dir and latest_save(list_dir(ftp, posixpath.join(folder, name))) is not None:
            found.append(World(folder, name, "chunked"))
    return found


def find_worlds(ftp, max_dirs=400, max_depth=8):
    """Return [World], preferring the known G-Portal/Valheim folders."""
    for folder in KNOWN_WORLD_DIRS:
        entries = list_dir(ftp, folder)
        if entries:
            found = worlds_at(ftp, folder, entries)
            if found:
                return found
    # Fallback: bounded walk from the FTP root.
    found, queue, seen = [], [("", 0)], 0
    while queue and seen < max_dirs:
        folder, depth = queue.pop(0)
        entries = list_dir(ftp, folder)
        seen += 1
        if not entries:
            continue
        found += [World(folder, w, "pair") for w in worlds_in(entries)]
        if latest_save(entries) is not None and folder:
            found.append(World(posixpath.dirname(folder), posixpath.basename(folder), "chunked"))
            continue
        if depth < max_depth:
            queue += [(posixpath.join(folder, n), depth + 1)
                      for n, is_dir in sorted(entries.items()) if is_dir]
    return found


def world_from_text(text):
    for pattern in WORLD_PATTERNS:
        m = pattern.search(text)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return None


def world_from_log(text):
    """Folder name of the last world the server loaded, from its log; None if not logged."""
    for pattern in LOG_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            name = matches[-1].strip()
            inner = re.search(r"\(([^()]+)\)\s*$", name)
            return (inner.group(1) if inner else name).strip() or None
    return None


def read_text(ftp, path, max_bytes):
    """Read a small remote file into memory (the tail if it is bigger than max_bytes)."""
    size = file_size(ftp, path)
    if size is None:
        return None
    rest = size - max_bytes if size > max_bytes else None
    chunks = []
    try:
        ftp.voidcmd("TYPE I")
        ftp.retrbinary("RETR " + path, chunks.append, rest=rest)
    except ftplib.all_errors:
        return None
    return b"".join(chunks).decode("utf-8", "replace")


def is_log(name):
    return bool(re.match(r"^log.*\.txt$", name, re.I))


def loaded_world_from_config(ftp, max_files=25, max_bytes=65536):
    """Look for -world / worldname in small config files at the root and one level down."""
    candidates, queue = [], [("", 0)]
    while queue:
        folder, depth = queue.pop(0)
        for name, is_dir in sorted((list_dir(ftp, folder) or {}).items()):
            path = posixpath.join(folder, name)
            if is_dir and depth < 1 and not name.startswith("."):
                queue.append((path, depth + 1))
            elif not is_dir and name.lower().endswith(CONFIG_EXTS) and not is_log(name):
                candidates.append(path)
    for path in candidates[:max_files]:
        size = file_size(ftp, path)
        if size is None or size > max_bytes:
            continue
        text = read_text(ftp, path, max_bytes)
        name = world_from_text(text) if text else None
        if name:
            return name, path
    return None, None


def loaded_world_from_log(ftp, max_bytes=4 << 20):
    """The server log at the FTP root (log.txt, then the newest log-*.txt) names the loaded world."""
    names = sorted((n for n, is_dir in (list_dir(ftp, "") or {}).items() if not is_dir and is_log(n)),
                   reverse=True)
    names.sort(key=lambda n: n.lower() != "log.txt")
    for name in names[:3]:
        text = read_text(ftp, name, max_bytes)
        world = world_from_log(text) if text else None
        if world:
            return world, name
    return None, None


class IncompleteDownload(SystemExit):
    pass


def download(ftp, remote, local, expected):
    part = Path(str(local) + ".part")
    try:
        ftp.voidcmd("TYPE I")
        with open(part, "wb") as fh:
            ftp.retrbinary("RETR " + remote, fh.write, blocksize=1 << 16)
        got = part.stat().st_size
        if expected is not None and got != expected:
            raise IncompleteDownload(f"Download of {posixpath.basename(remote)} was incomplete "
                                     f"({got} of {expected} bytes); nothing kept for it.")
        part.replace(local)
        return got
    except BaseException:
        part.unlink(missing_ok=True)
        raise


def folder_snapshot(ftp, path):
    """{file name: size} for the files in a remote folder."""
    entries = list_dir(ftp, path)
    if entries is None:
        raise SystemExit(f"Could not list the world folder {path}.")
    return {n: file_size(ftp, posixpath.join(path, n)) for n, is_dir in sorted(entries.items()) if not is_dir}


def backup_chunked(ftp, world, dest, attempts=3):
    """Download a 1.0 world folder and save it as one dated zip. Returns (zip name, size, files, save)."""
    remote = posixpath.join(world.folder, world.name)
    (zip_name,) = dated_names(world.name, dest, exts=(".zip",))
    staging = dest / (zip_name + ".files.part")
    zip_part = dest / (zip_name + ".part")
    try:
        for _ in range(attempts):
            shutil.rmtree(staging, ignore_errors=True)
            staging.mkdir(parents=True)
            before = folder_snapshot(ftp, remote)
            save = latest_save({n: False for n in before})
            if save is None:
                raise SystemExit(f'World folder "{world.name}" has no complete save (_main.N.ok missing).')
            try:
                for name, size in before.items():
                    download(ftp, posixpath.join(remote, name), staging / name, size)
            except (IncompleteDownload, ftplib.error_perm):
                continue  # a file changed or vanished mid-copy: the server was saving
            # A save during the copy would mix chunks from two saves: copy again if anything changed.
            if folder_snapshot(ftp, remote) == before:
                break
        else:
            raise SystemExit(f'World "{world.name}" kept changing while it was copied ({attempts} tries); '
                             "try again later or while the server is stopped.")
        with zipfile.ZipFile(zip_part, "w", zipfile.ZIP_DEFLATED) as zf:
            for name in before:
                zf.write(staging / name, f"{world.name}/{name}")
        with zipfile.ZipFile(zip_part) as zf:
            infos = {i.filename: i.file_size for i in zf.infolist()}
            want = {f"{world.name}/{n}": s for n, s in before.items()}
            if zf.testzip() is not None or set(infos) != set(want) or \
                    any(s is not None and infos[k] != s for k, s in want.items()):
                raise SystemExit("The zip did not check out against the server's file sizes; nothing kept.")
        zip_part.replace(dest / zip_name)
        return zip_name, (dest / zip_name).stat().st_size, len(before), save
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        zip_part.unlink(missing_ok=True)


def self_test():
    import tempfile
    assert slugify("My World") == "my-world"
    assert slugify("  Ragnarök__Base!! 2 ") == "ragnarok-base-2"
    assert slugify("***") == "world"
    with tempfile.TemporaryDirectory() as tmp:
        day = dt.date(2026, 12, 12)
        assert dated_names("My World", tmp, day) == ("2026-12-12-my-world.db", "2026-12-12-my-world.fwl")
        Path(tmp, "2026-12-12-my-world.fwl").write_bytes(b"x")
        assert dated_names("My World", tmp, day) == ("2026-12-12-my-world-2.db", "2026-12-12-my-world-2.fwl")
        Path(tmp, "2026-12-12-my-world-2.db").write_bytes(b"x")
        assert dated_names("My World", tmp, day)[0] == "2026-12-12-my-world-3.db"
        assert dated_names("run-3", tmp, day, exts=(".zip",)) == ("2026-12-12-run-3.zip",)
        Path(tmp, "2026-12-12-run-3.zip").write_bytes(b"x")
        assert dated_names("run-3", tmp, day, exts=(".zip",)) == ("2026-12-12-run-3-2.zip",)
    folder = {"_main.4392.db2": False, "_main.4392.fwl2": False, "_main.4392.chunks": False,
              "_main.4392.ok": False, "_main.4393.db2": False, "00_00__0_103.chunk": False}
    assert latest_save(folder) == 4392
    assert latest_save({"_main.1.db2": False, "_main.1.fwl2": False, "_main.1.chunks": False}) is None
    assert latest_save(None) is None
    assert is_backup("run-3_backup_auto-20261212-095544") and is_backup("run-3_backup_20261015-044352")
    assert not is_backup("run-3") and not is_backup("backup world")
    assert world_from_log("x\nZNet.LoadWorld: MyRun (tickserv), save number 8\n"
                          "ZNet.LoadWorld: Other (run-3), save number 9\n") == "run-3"
    assert world_from_log("12/12/2026 03:25:19: Load world: Dedicated\n") == "Dedicated"
    assert world_from_log("nothing loaded") is None
    assert worlds_in({"a.db": False, "a.fwl": False, "b.fwl": False, "c.db.old": False,
                      "d.db": True, "d.fwl": False}) == ["a"]
    assert parse_list_lines([
        "drwxr-xr-x 2 u g 4096 Dec 12 08:00 worlds_local",
        "-rw-r--r-- 1 u g 1234 Dec 12 08:00 My World.db",
        "drwxr-xr-x 2 u g 4096 Dec 12 08:00 .",
    ]) == {"worlds_local": True, "My World.db": False}
    for text, want in (('./valheim_server -name "X" -world "Dedicated Two" -port 2456', "Dedicated Two"),
                       ("-world MyWorld -public 1", "MyWorld"),
                       ('{"worldName": "Midgard"}', "Midgard"),
                       ("world=Asgard\nport=2456", "Asgard"),
                       ("nothing here", None)):
        assert world_from_text(text) == want, (text, world_from_text(text))
    env = parse_env('# c\nexport VALHEIM_FTP_HOST="h"\nVALHEIM_FTP_PORT=2121\nVALHEIM_BACKUP_DIR=\'D:\\V B\'\n')
    assert env == {"VALHEIM_FTP_HOST": "h", "VALHEIM_FTP_PORT": "2121", "VALHEIM_BACKUP_DIR": "D:\\V B"}
    print("Self-test passed.")


def main():
    ap = argparse.ArgumentParser(description="Back up the Valheim world from a G-Portal server (download only).")
    ap.add_argument("--world", help="world name to back up (skips detection)")
    ap.add_argument("--dest", help="local backup folder for this run (overrides VALHEIM_BACKUP_DIR)")
    ap.add_argument("--list", action="store_true", help="only list the worlds found on the server")
    ap.add_argument("--self-test", action="store_true", help="check the offline parts and exit")
    args = ap.parse_args()

    if args.self_test:
        self_test()
        return 0

    settings = load_settings()
    missing = [k for k in REQUIRED if not settings.get(k)]
    if missing:
        print(f"Missing FTP login settings. Add these to daemon's .env file ({env_file()}):")
        for k in missing:
            print(f"  {k}=...")
        if not settings.get("VALHEIM_FTP_PORT"):
            print("  VALHEIM_FTP_PORT=...   (optional, defaults to 21; G-Portal shows it with the FTP details)")
        return 2

    dest = None
    if not args.list:
        value = args.dest or settings.get("VALHEIM_BACKUP_DIR")
        if not value:
            print("No backup folder set. Ask which folder to use and pass it with --dest FOLDER; "
                  f"to keep it for next time, add VALHEIM_BACKUP_DIR=FOLDER to {env_file()}.")
            return 3
        dest = Path(os.path.expandvars(value)).expanduser()

    ftp, mode = connect(settings)
    try:
        worlds = find_worlds(ftp)
        if not worlds:
            print("No Valheim worlds were found on the server "
                  "(neither 1.0 world folders nor .db + .fwl pairs).")
            return 5
        # Chunked (1.0) first, so a world wins over an old pair of the same name.
        worlds.sort(key=lambda w: w.kind != "chunked")
        live = [w for w in worlds if not is_backup(w.name)]

        def pick(name, pool):
            return [w for w in pool if w.name == name] or [w for w in pool if w.name.lower() == name.lower()]

        chosen, source = None, None
        if args.world:
            matches = pick(args.world, worlds)
            if matches:
                chosen, source = matches[0], "name given"
            else:
                print(f'World "{args.world}" was not found on the server.')
        elif not args.list:
            for finder, label in ((loaded_world_from_config, "server config"),
                                  (loaded_world_from_log, "server log")):
                name, path = finder(ftp)
                matches = pick(name, live) if name else []
                if matches:
                    chosen, source = matches[0], f"{label} {path}"
                    break
            if not chosen and len({w.name for w in live}) == 1:
                chosen, source = live[0], "only world on the server"

        if not chosen:
            print("Worlds found on the server:" if args.list else
                  "Could not tell which world is loaded. Worlds found on the server:")
            for w in worlds:
                if w.kind == "chunked":
                    path = posixpath.join(w.folder, w.name)
                    save = latest_save(list_dir(ftp, path))
                    mtime = file_mtime(ftp, posixpath.join(path, f"_main.{save}.ok"))
                    extra = [f"save {save}"]
                else:
                    db = posixpath.join(w.folder, w.name + ".db")
                    size, mtime = file_size(ftp, db), file_mtime(ftp, db)
                    extra = ["old .db/.fwl format"] + ([human_size(size)] if size is not None else [])
                if mtime:
                    extra.append(f"saved {mtime:%Y-%m-%d %H:%M} UTC")
                if is_backup(w.name):
                    extra.append("Valheim's own backup copy")
                print(f"  - {w.name}  [{w.folder}]  ({', '.join(extra)})")
            if not args.list:
                print("Run again with --world NAME.")
            return 0 if args.list else 4

        world = chosen
        dest.mkdir(parents=True, exist_ok=True)
        saved, note = [], ""
        if world.kind == "chunked":
            zip_name, size, count, save = backup_chunked(ftp, world, dest)
            saved.append((zip_name, size))
            note = f"; the zip holds the world folder, {count} files from save {save}"
        else:
            for ext, local_name in zip((".db", ".fwl"), dated_names(world.name, dest)):
                remote = posixpath.join(world.folder, world.name + ext)
                saved.append((local_name, download(ftp, remote, dest / local_name, file_size(ftp, remote))))
    finally:
        try:
            ftp.quit()
        except Exception:
            ftp.close()

    print(f'Backed up world "{world.name}" (found by {source}, over {mode}{note}) to {dest.resolve()}:')
    for name, size in saved:
        print(f"  {name}  {human_size(size)}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ftplib.all_errors as e:
        # Server replies and socket errors never contain the password.
        print(f"FTP error: {type(e).__name__}: {e}")
        sys.exit(1)
