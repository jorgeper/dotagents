#!/usr/bin/env python3
# Status line for Claude Code and GitHub Copilot CLI:
#   📂 folder  🌱 branch●  │  🤖 model effort  │  🧠 context %  │  ⏳ usage limits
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


def git(d_, *args):
    try:
        return subprocess.run(["git", "-C", d_, "--no-optional-locks", *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2)
    except Exception:
        return None


parts = []
branch_name = ""
repo = ""          # the repo's shared .git folder: the same for the main checkout and its worktrees
worktree = False

# Folder and branch
cwd = obj(d.get("workspace")).get("current_dir") or d.get("cwd") or "."
name = re.split(r"[\\/]", cwd.rstrip("\\/"))[-1] or cwd
loc = f"{BLUE}📂 {BOLD}{name}{R}"
r = git(cwd, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--abbrev-ref", "HEAD")
if r and r.returncode == 0:
    lines = r.stdout.split("\n")
    gitdir, common, branch = (lines + ["", "", ""])[:3]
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
    parts.append(f"🧠 {level(pct)}{pct:.0f}%{R}")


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
    s = f"{DIM}{label(key)}{R} {level(p)}{p:.0f}%{R}"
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


# The issues an item's worktree is working on (branch work/<numbers>-<words>), one line each.
# Titles come from GitHub once a day and are cached; `statusline.py --toggle-issues` hides or shows them.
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


nums = issue_numbers(branch_name) if worktree else []
if nums:
    if os.path.exists(HIDE_FLAG):
        rows.append(f"{DIM}😈 {len(nums)} issue{'s' if len(nums) != 1 else ''} hidden{R}")
    else:
        for n in nums:
            try:
                t = issue_title(cwd, n)
            except Exception:
                t = ""
            rows.append(f"{CYAN}😈 #{n:<4}{R} {clip(t, avail - 9)}" if t else f"{CYAN}😈 #{n}{R}")

# Bytes again: on Windows a pipe would be written in the system code page, which has no emoji.
sys.stdout.buffer.write(("\n".join(rows) + "\n").encode("utf-8"))
