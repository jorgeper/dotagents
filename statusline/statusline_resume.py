"""Tells the terminal how the Claude Code session in it is opened again, so that it is back after a restart.

statusline.py calls report() with what Claude Code gave it, once its line is printed. Claude Code runs the
status line at the start of a session, after each answer and after /clear, and it is the one thing Claude Code
runs that is told the conversation, the model and the effort from the start: a SessionStart hook is not told
the effort, and `claude --resume` alone goes back to the usual one.

The terminal (Herdr) sets OSC7577_TOKEN and remembers the command it is told, for as long as that claude runs.
One that was quit is forgotten with its process. The sequence, OSC 7577:
https://www.superlogical.com/rex/docs/build/program-resume. The token signs a report, and is never sent, shown
or written down.

Only for Claude Code, until it does this by itself (anthropics/claude-code, 112408): Copilot CLI does.
Python 3.7, the standard library only. Whatever goes wrong here is silent: the status line comes first.
"""
import base64
import hashlib
import json
import os
import re
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SAID = os.path.join(HERE, "cache", "statusline-resume.json")   # what was last told, by claude's process id
AGAIN = 600        # seconds: the same is told again after this, for a terminal that missed it
LONGEST = 2048     # bytes: what every terminal that knows the sequence takes
CONTROL = re.compile("[\x00-\x1f\x7f-\x9f]")


def command(d):
    """(what is run to have this session back, the folder it is run in), or None when it is not known."""
    def text(value):
        return value if isinstance(value, str) else ""

    def part(key, name):
        value = d.get(key)
        return text(value.get(name)) if isinstance(value, dict) else ""

    session, model, effort = text(d.get("session_id")), part("model", "id"), part("effort", "level")
    folder = part("workspace", "project_dir") or text(d.get("cwd"))    # where its conversation is kept
    if not re.match(r"[0-9A-Za-z]", session) or not os.path.isabs(folder):
        return None
    argv = ["claude"]
    if os.path.exists(text(d.get("transcript_path"))):
        argv += ["--resume", session]
    # Otherwise nothing was said in it yet, and --resume would find no conversation: it is opened anew.
    if model:
        argv += ["--model", model]
    if effort:
        argv += ["--effort", effort]
    if any(CONTROL.search(a) for a in argv + [folder]):
        return None
    return argv, folder


def sequence(pid, argv, folder, token, now):
    def b64(value):
        return base64.b64encode(value.encode("utf-8")).decode("ascii")
    body = "pid=%d:time=%d:argv=%s:cwd=%s" % (pid, now, ",".join(b64(a) for a in argv), b64(folder))
    mac = hashlib.sha256(("%s:%s" % (body, token)).encode("utf-8")).hexdigest()
    return "\x1b]7577;%s:mac=%s\x1b\\" % (body, mac)


def write_windows(pid, text):
    """Write to the console claude is in. A program it runs has a hidden console of its own, so this process
    leaves that one: nothing that needs it may come after."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32")
    k.CreateFileW.restype = wintypes.HANDLE
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                              wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    k.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k.WriteConsoleW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.DWORD,
                                ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.FreeConsole()
    if not k.AttachConsole(pid):
        return False
    h = k.CreateFileW("CONOUT$", 0xC0000000, 3, None, 3, 0, None)   # read and write, shared, must exist
    if not h or h == wintypes.HANDLE(-1).value:
        return False
    try:
        mode, written = wintypes.DWORD(), wintypes.DWORD()
        # Without this mode (4, virtual terminal) the console would show the sequence as text.
        if not k.GetConsoleMode(h, ctypes.byref(mode)) or not mode.value & 4:
            return False
        return bool(k.WriteConsoleW(h, text, len(text), ctypes.byref(written), None)) and written.value == len(text)
    finally:
        k.CloseHandle(h)


def write_unix(pid, text):
    """Write to claude's terminal. A program it runs may have none of its own, so /dev/tty is only the second try."""
    paths = ["/dev/tty"]
    try:
        tty = subprocess.run(["ps", "-o", "tty=", "-p", str(pid)], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=2).stdout.decode("ascii", "replace").strip()
        if re.match(r"[A-Za-z0-9/]+$", tty):
            paths.insert(0, "/dev/" + tty)
    except (OSError, subprocess.SubprocessError):
        pass
    for path in paths:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_NOCTTY)
        except OSError:
            continue
        try:
            return os.isatty(fd) and os.write(fd, text.encode("ascii")) == len(text)
        finally:
            os.close(fd)
    return False


def said(path):
    try:
        with open(path, encoding="utf-8") as f:
            found = json.load(f)
        return {k: v for k, v in found.items() if isinstance(v, list) and len(v) == 2 and isinstance(v[1], (int, float))}
    except (OSError, ValueError, AttributeError):
        return {}


def report(d, env=None, write=None, now=None, path=SAID):
    """Tell the terminal, when there is something new to tell. True when it was told."""
    env = os.environ if env is None else env
    now = time.time() if now is None else now
    token, pid = env.get("OSC7577_TOKEN", ""), env.get("CLAUDE_PID", "")
    if not re.match(r"[A-Za-z0-9_-]{22,64}$", token) or not re.match(r"[1-9][0-9]*$", pid):
        return False    # a terminal that does not know the sequence, or not Claude Code
    what = command(d)
    if not what:
        return False
    # A process id is used again after a restart, and the token is not: so both are in what is compared.
    new = hashlib.sha256(json.dumps(["dotagents", token, what]).encode("utf-8")).hexdigest()
    before = said(path)
    if pid in before and before[pid][0] == new and 0 <= now - before[pid][1] < AGAIN:
        return False
    text = sequence(int(pid), what[0], what[1], token, int(now))
    if len(text) > LONGEST or not (write or (write_windows if os.name == "nt" else write_unix))(int(pid), text):
        return False
    before = {k: v for k, v in said(path).items() if 0 <= now - v[1] < 86400}
    before[pid] = [new, now]
    part = "%s.%d" % (path, os.getpid())
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(part, "w", encoding="utf-8") as f:
            json.dump(before, f)
        os.replace(part, path)
    except OSError:     # another session's status line has it open: this one tells it once more, no harm done
        try:
            os.remove(part)
        except OSError:
            pass
    return True
