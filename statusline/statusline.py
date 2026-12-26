#!/usr/bin/env python3
# Status line for Claude Code and GitHub Copilot CLI:
#   📂 folder  🌱 branch●  │  🤖 model effort  │  🧠 context %  │  ⏳ usage limits
#   📍 where the work stands: an item's issues, commits and landed or not; or what main holds and which worktrees are open
#   🐒 in a Space Monkey app: what is installed on this machine and whether it is up
# The agent passes its session as JSON on stdin. A part is shown only when the agent reports it,
# so the same script serves both: Copilot CLI reports no usage limits, and shows its own.
# One line when it fits the terminal; otherwise it breaks at a │ onto a second line.
# Needs Python 3.7 or newer and nothing else, on macOS, Linux and Windows.
import json, os, re, struct, subprocess, sys, time, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
HIDE_FLAG = os.path.join(HERE, "statusline-issues-hidden")
CACHE = os.path.join(HERE, "cache", "statusline-issues.json")

if "--toggle-issues" in sys.argv:
    if os.path.exists(HIDE_FLAG):
        os.remove(HIDE_FLAG)
        print("status line: issues shown")
    else:
        open(HIDE_FLAG, "w").close()
        print("status line: issues hidden")
    sys.exit(0)

try:
    # Bytes, not sys.stdin: on Windows a pipe is read in the system code page, and this is UTF-8.
    d = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    if not isinstance(d, dict):
        d = {}
except Exception:
    d = {}
READ_AT = time.time()

R = "\033[0m"; DIM = "\033[2m"; BOLD = "\033[1m"
GREEN = "\033[32m"; YELLOW = "\033[33m"; RED = "\033[31m"
CYAN = "\033[36m"; MAGENTA = "\033[35m"; BLUE = "\033[34m"
SEP = f" {DIM}│{R} "


def obj(v):
    return v if isinstance(v, dict) else {}


def number(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def level(p):
    return GREEN if p < 50 else YELLOW if p < 80 else RED


def bar(p):
    # Eight cells, filled in the colour of the level, then the figure.
    full = max(0, min(8, int(round(p / 100 * 8))))
    c = level(p)
    return f"{c}{'█' * full}{R}{DIM}{'░' * (8 - full)}{R} {c}{p:.0f}%{R}"


def git(d_, *args):
    try:
        return subprocess.run(["git", "-C", d_, "--no-optional-locks", *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2)
    except Exception:
        return None


parts = []
branch_name = ""
repo = ""          # the repo's shared .git folder: the same for the main checkout and its worktrees
top = ""           # the folder of this checkout
worktree = False

# Folder and branch
cwd = obj(d.get("workspace")).get("current_dir") or d.get("cwd") or "."
name = re.split(r"[\\/]", cwd.rstrip("\\/"))[-1] or cwd
loc = f"{BLUE}📂 {BOLD}{name}{R}"
r = git(cwd, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--show-toplevel", "--abbrev-ref", "HEAD")
if r and r.returncode == 0:
    lines = r.stdout.split("\n")
    gitdir, common, top, branch = (lines + ["", "", "", ""])[:4]
    if branch in ("HEAD", ""):
        s = git(cwd, "rev-parse", "--short", "HEAD")
        branch = s.stdout.strip() if s else "?"
    dq = git(cwd, "diff", "--quiet", "HEAD", "--")
    dirty = f"{YELLOW}●{R}" if dq and dq.returncode != 0 else ""
    branch_name = branch
    repo = common
    worktree = gitdir != common
    loc += f"  {MAGENTA}🌱 {branch}{R}{dirty}"
    if worktree:
        loc += f" {YELLOW}🌿 worktree{R}"
parts.append(loc)

# Model. Claude Code reports the effort by itself; Copilot CLI puts it in the name: "GPT-5 (medium)".
model = obj(d.get("model")).get("display_name") or obj(d.get("model")).get("id") or "?"
effort = obj(d.get("effort")).get("level")
if not effort:
    in_name = re.match(r"^(.+?)\s*\(([^()]+)\)$", str(model))
    if in_name:
        model, effort = in_name.group(1), in_name.group(2)
m = f"🤖 {CYAN}{model}{R}"
if effort:
    m += f" {DIM}{effort}{R}"
parts.append(m)

# Context. Copilot CLI has a second figure, the one its own /context shows; prefer it.
cw = obj(d.get("context_window"))
pct = number(cw.get("current_context_used_percentage"))
if pct is None:
    pct = number(cw.get("used_percentage"))
if pct is not None:
    parts.append(f"🧠 {bar(pct)}")


# Usage limits: whatever the agent reports (Claude Code: 5-hour, week, per-model weeks).
def label(key):
    if key == "five_hour":
        return "5h"
    if key == "seven_day":
        return "week"
    if key.startswith("seven_day_"):
        return key[len("seven_day_"):].replace("_", " ").title() + " wk"
    return key.replace("_", " ")


def until(ts):
    ts = number(ts)
    if not ts:
        return ""
    left = ts - time.time()
    if left <= 0:
        return ""
    if left < 3600:
        return f"{int(left // 60)}m"
    if left < 86400:
        return f"{int(left // 3600)}h"
    return time.strftime("%a", time.localtime(ts))


limits = []
order = {"five_hour": 0, "seven_day": 1}
for key, v in sorted(obj(d.get("rate_limits")).items(), key=lambda kv: (order.get(kv[0], 2), kv[0])):
    p = number(obj(v).get("used_percentage"))
    if p is None:
        continue
    reset = until(v.get("resets_at"))
    s = f"{DIM}{label(key)}{R} {bar(p)}"
    if reset:
        s += f" {DIM}↻{reset}{R}"
    limits.append(s)
if limits:
    parts.append("⏳ " + "  ".join(limits))


def windows_console_width():
    # stdout is a pipe, so ask the console this process is attached to.
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = wintypes.HANDLE
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                              wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    k.GetConsoleScreenBufferInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    h = k.CreateFileW("CONOUT$", 0xC0000000, 3, None, 3, 0, None)   # read and write, shared, must exist
    if not h or h == wintypes.HANDLE(-1).value:
        return 0
    try:
        info = ctypes.create_string_buffer(22)                       # CONSOLE_SCREEN_BUFFER_INFO
        if not k.GetConsoleScreenBufferInfo(h, info):
            return 0
        left, _top, right, _bottom = struct.unpack("hhhhHhhhhhh", info.raw)[5:9]
        return right - left + 1
    finally:
        k.CloseHandle(h)


def term_width():
    # stdout is a pipe, so ask the controlling terminal, then fall back to $COLUMNS.
    try:
        if os.name == "nt":
            cols = windows_console_width()
        else:
            fd = os.open("/dev/tty", os.O_RDONLY | getattr(os, "O_NOCTTY", 0))
            try:
                cols = os.get_terminal_size(fd).columns
            finally:
                os.close(fd)
        if cols and cols > 0:
            return cols
    except Exception:
        pass
    try:
        return int(os.environ.get("COLUMNS", ""))
    except ValueError:
        return 80


def width(s):
    s = re.sub(r"\033\[[0-9;]*m", "", s)
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


# Claude Code indents the status line and truncates with "…" instead of wrapping.
avail = term_width() - 6
rows, cur = [], ""
for part in parts:
    joined = cur + SEP + part if cur else part
    if cur and width(joined) > avail:
        rows.append(cur)
        cur = part
    else:
        cur = joined
rows.append(cur)


# Where the work stands, under the first line. `statusline.py --toggle-issues` hides or shows all of it.
# In an item's worktree: its issues (branch work/<numbers>-<words>), one line each, with the titles from
# GitHub once a day and cached, then how many commits it holds. An item of a goal with a branch of its own is
# built on that branch and lands there: git has its name (dev-dispatch, branches.py). In the main checkout of
# a project set up for the dev skills: what main holds since the newest release, and what is not pushed.
def issue_numbers(b):
    m_ = re.match(r"^work/((?:\d+-)+)", b)
    return re.findall(r"\d+", m_.group(1)) if m_ else []


def issue_title(cwd_, n):
    try:
        with open(CACHE, encoding="utf-8") as f:
            cache = json.load(f)
    except Exception:
        cache = {}
    key = f"{repo}#{n}"
    hit = cache.get(key)
    if hit and time.time() - hit["at"] < 86400:
        return hit["title"]
    r_ = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{n}", "--jq", ".title"],
                        cwd=cwd_, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
    title = r_.stdout.strip() if r_.returncode == 0 else (hit["title"] if hit else "")
    if title:
        cache[key] = {"title": title, "at": time.time()}
        try:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            with open(CACHE, "w", encoding="utf-8") as f:
                json.dump(cache, f)
        except Exception:
            pass
    return title


def clip(text, room):
    out, w = "", 0
    for c in text:
        cw_ = 2 if unicodedata.east_asian_width(c) in "WF" else 1
        if w + cw_ > room - 1:
            return out.rstrip() + "…"
        out, w = out + c, w + cw_
    return text


DOT = f" {DIM}·{R} "


def count(*args):
    r_ = git(cwd, "rev-list", "--count", *args)
    try:
        return int(r_.stdout.strip()) if r_ and r_.returncode == 0 else None
    except ValueError:
        return None


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def others():
    # The folders of the repo's other checkouts.
    r_ = git(cwd, "worktree", "list", "--porcelain")
    paths = re.findall(r"^worktree (.+)$", r_.stdout, re.M) if r_ and r_.returncode == 0 else []
    return paths[1:]


def item_rows():
    # An item's worktree: its issues, then how far it is.
    nums = issue_numbers(branch_name)
    told = git(cwd, "config", "--get", f"branch.{branch_name}.dev-base")
    base = told.stdout.strip() if told and told.returncode == 0 else ""
    n = count(f"refs/heads/{base}..HEAD") if base else None
    if n is None:
        base, n = "main", count("main..HEAD")
    state = f"{YELLOW}not landed{'' if base == 'main' else ' on ' + base}{R}" if n else f"{DIM}no commits yet{R}"
    if n:
        state = plural(n, "commit") + DOT + state
    if not nums:
        return [f"📍 {state}"]
    out = []
    for i, num in enumerate(nums):
        try:
            t = issue_title(cwd, num)
        except Exception:
            t = ""
        tail = DOT + state if i == len(nums) - 1 else ""
        head = f"📍 {CYAN}#{num}{R}"
        out.append(f"{head} {clip(t, avail - width(head) - width(tail) - 1)}{tail}" if t else head + tail)
    return out


def open_names(names, room):
    # "open: a, b, +2": as many of the names as fit in `room`, then how many more. One name always shows,
    # cut short when even it does not fit.
    def text(shown):
        more = len(names) - len(shown)
        return "open: " + ", ".join(shown) + (f", +{more}" if more else "")
    count_ = len(names)
    while count_ > 1 and width(text(names[:count_])) > room:
        count_ -= 1
    if width(text(names[:count_])) <= room:
        return text(names[:count_])
    over = width(text(names[:1])) - room
    return text([clip(names[0], max(2, width(names[0]) - over))])


def main_rows():
    # The main checkout: what it holds since the newest release, what is not pushed, what else is open.
    if "## How work is done here" not in read(os.path.join(top, "AGENTS.md")):
        return []
    bits = [f"{MAGENTA}{branch_name}{R}"]
    t = git(cwd, "describe", "--tags", "--abbrev=0")
    tag = t.stdout.strip() if t and t.returncode == 0 else ""
    m_ = re.search(r"^## Unreleased[^\n]*\n(.*?)(?=^## |\Z)", read(os.path.join(top, "CHANGELOG.md")), re.M | re.S)
    if m_ and tag:
        n = len(re.findall(r"^- ", m_.group(1), re.M))
        bits.append(f"{plural(n, 'change')} since {CYAN}{tag}{R}" if n else f"{GREEN}nothing since {tag}{R}")
    n = count("@{upstream}..HEAD")
    if n is not None:
        bits.append(f"{YELLOW}{plural(n, 'commit')} not pushed{R}" if n else f"{GREEN}all pushed{R}")
    line = "📍 " + DOT.join(bits)
    names = [os.path.basename(p.rstrip("/\\")) for p in others()]
    if names:
        line += DOT + f"{YELLOW}{open_names(names, avail - width(line + DOT))}{R}"
    return [line]


def alive(pid):
    # Never os.kill(pid, 0) on Windows: signal 0 there is Ctrl+C, sent to the process.
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)                       # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except Exception:
        return False


REACHED = {"local": "this computer only", "tailscale": "Tailscale", "dev-tunnel": "Dev Tunnel"}


def app_rows():
    # A Space Monkey app: what is installed in its home on this machine. Files are read; nothing is run.
    try:
        pkg = json.loads(read(os.path.join(top, "package.json")) or "{}")
        kit = obj(pkg.get("dependencies")).get("spacemonkey")
        app = pkg.get("name")
    except Exception:
        return []
    if not isinstance(kit, str) or not isinstance(app, str) or not re.match(r"^[a-z0-9][a-z0-9-]*$", app):
        return []
    home = os.path.join(os.path.expanduser("~"), "." + app)
    try:
        build = obj(json.loads(read(os.path.join(home, "install.json"))).get("build"))
    except Exception:
        build = {}
    kind = build.get("kind")
    bits = [f"{BOLD}{app}{R}"]
    if kind == "release":
        bits = [f"{BOLD}{app}{R} {build.get('version', '')}", f"{GREEN}running the release{R}"]
    elif kind == "main":
        bits.append("running main")
    elif kind == "worktree":
        wt = str(build.get("name", ""))
        here = worktree and os.path.basename(top) == wt
        gone = not here and wt not in [os.path.basename(p.rstrip("/\\")) for p in others()]
        bits.append(f"{YELLOW}running {'this worktree' if here else 'a worktree that is gone' if gone else 'the worktree ' + wt}{R}")
    else:
        return [f"🐒 {BOLD}{app}{R}{DOT}{DIM}not installed here{R}"]
    try:
        up = alive(int(read(os.path.join(home, "state", "core.lock")).split("\n")[0].strip()))
    except Exception:
        up = False
    bits.append(f"{GREEN}● up{R}" if up else f"{RED}○ stopped{R}")
    m_ = re.search(r"^\[network\][^\[]*?^mode\s*=\s*\"([a-z-]+)\"", read(os.path.join(home, "config.toml")), re.M | re.S)
    bits.append(REACHED.get(m_.group(1) if m_ else "local", "this computer only"))
    v = re.search(r"#v?(\d+\.\d+\.\d+)$", kit)
    if v:
        bits.append(f"{DIM}kit {v.group(1)}{R}")
    return ["🐒 " + DOT.join(bits)]


more = []
if top:
    for rows_of in ((item_rows if worktree and branch_name.startswith("work/") else main_rows if not worktree else None), app_rows):
        try:
            more += rows_of() if rows_of else []
        except Exception:
            pass
if more and os.path.exists(HIDE_FLAG):
    more = [f"{DIM}📍 hidden{R}"]
rows += more

# Bytes again: on Windows a pipe would be written in the system code page, which has no emoji.
sys.stdout.buffer.write(("\n".join(rows) + "\n").encode("utf-8"))

# Last of all: tell the terminal how this session is opened again after a restart. Only Claude Code's copy has
# the file for it. After the line, since on Windows it leaves the console that git above runs in.
sys.stdout.flush()
try:
    sys.dont_write_bytecode = True      # no __pycache__ in the agent's own folder
    import statusline_resume
    statusline_resume.report(d, READ_AT)
except Exception:
    pass
