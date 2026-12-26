#!/usr/bin/env python3
"""What a restart of this computer cut off: which sessions came back, which did not, and which were in the
middle of something.

    python after.py          since the restart that was last told of. One line when there is nothing new
    python after.py --all    of every terminal that was brought back, told of or not

It looks at the terminals Herdr brought back: the program in one began long after the terminal was made. So a
crash of Herdr itself counts as well, and closing Herdr's window does not.

A session was cut off when the last turn in the file Claude Code keeps of it has no end. That is Claude Code's
own form and may change. Its status is no help, since it is gone after a restart.

It only reads, as restart.py does, which it imports. That a restart was told of is kept as the label
dev.restart on the terminal of the session that told it. The last line says what to run for that.

Python 3.7, the standard library only. Written as UTF-8 bytes, whatever the code page.
"""
import calendar
import collections
import glob
import json
import os
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # no __pycache__ in the installed skill's folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restart  # noqa: E402

LATER = 60    # seconds a program begins after its terminal was made, for the terminal to be one that was brought back
SETTLE = 45   # seconds in which Herdr may still be opening the sessions again
# What a session of each kind is told first (releaser.md, runner.md, reviewer.md, thinker.md, guide.md and
# walkthrough.md of dev-dispatch). A tester's first words are in reviewer.md too. A walkthrough at the end of a
# run is opened by swarm.py, with the words of walkthrough.md.
KIND = re.compile(r"\s*You are (?:a (releaser|runner|reviewer|tester|thinker)\b|a goal's (guide)\b|the (walkthrough) of\b)")
LOCAL = ("<command-name>", "<local-command", "<bash-")   # what the person typed that starts no turn

ENDED, CUT, UNKNOWN, AGAIN = "had stopped", "cut off in the middle", "not known", "at work again"

# One terminal that was brought back. back: a program of an agent is in it. how: ENDED, CUT, UNKNOWN or AGAIN.
# typed: what opens its conversation again, "" when that is not known. over: there is nothing to have back, since
# its worktree is gone or its run had ended.
Lost = collections.namedtuple("Lost", "address where holds folder began back state how typed note over")
# The conversation that was in a terminal. path: its file, or None. note: how sure that is. since: a session
# worked here after the terminal was brought back, so there is nothing to have back.
Found = collections.namedtuple("Found", "path note since")


# ---- when a terminal was brought back ----

def began_windows(pid):
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    h = k.OpenProcess(0x1000, False, pid)   # only what may be asked of any process
    if not h:
        return None
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not k.GetProcessTimes(h, *[ctypes.byref(t) for t in times]):
            return None
        return ((times[0].dwHighDateTime << 32) + times[0].dwLowDateTime) / 1e7 - 11644473600   # from 1601 to 1970
    finally:
        k.CloseHandle(h)


def began_unix(pid):
    try:
        said = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=5, env=dict(os.environ, LC_ALL="C", TZ="UTC")).stdout.decode("ascii", "replace")
        return calendar.timegm(time.strptime(" ".join(said.split()), "%a %b %d %H:%M:%S %Y"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def began(pid):
    """When a process began, in seconds since 1970, or None."""
    if not isinstance(pid, int) or pid <= 0:
        return None
    return began_windows(pid) if os.name == "nt" else began_unix(pid)


# ---- the conversations ----

def words(entry):
    """What a user's entry says, without what tools gave back."""
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    return "".join(str(b.get("text") or "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def entries(lines):
    for line in lines:
        try:
            entry = json.loads(line.decode("utf-8", "replace"))
        except ValueError:
            continue   # a line cut off by the loss, or the first one of a part
        if isinstance(entry, dict) and not entry.get("isSidechain"):
            yield entry


def turn(path):
    """ENDED, CUT, or UNKNOWN, by the last entry that says something of a turn. That a conversation was made shorter
    says nothing: Claude Code does it to one that is idle as well."""
    for entry in entries(reversed(restart.last_lines(path))):
        kind, message = entry.get("type"), entry.get("message") or {}
        if kind == "system" and entry.get("subtype") == "turn_duration":
            return ENDED
        if kind == "assistant":
            if entry.get("isApiErrorMessage"):
                return ENDED
            if message.get("model") == "<synthetic>":
                continue
            return CUT if message.get("stop_reason") in (None, "tool_use", "pause_turn") else ENDED
        if kind == "user" and not entry.get("isMeta") and not entry.get("isCompactSummary"):
            said = words(entry)
            if said.startswith("[Request interrupted by user"):
                return ENDED
            if not said.startswith(LOCAL):
                return CUT   # a prompt with no answer, or what a tool gave back
    return UNKNOWN


def first(path):
    """(the kind of session its first words make it, or "", the folder it was opened in, when it began)"""
    folder, when = "", 0
    try:
        with open(path, "rb") as f:
            for entry in entries(f):
                folder, when = folder or str(entry.get("cwd") or ""), when or seconds(entry.get("timestamp"))
                if entry.get("type") == "user" and not entry.get("isMeta") and not words(entry).startswith(LOCAL):
                    found = KIND.match(words(entry))
                    return next(kind for kind in found.groups() if kind) if found else "", folder, when
    except OSError:
        pass
    return "", folder, when


def seconds(stamp):
    """2026-12-25T22:45:31.120Z in seconds since 1970, or 0."""
    try:
        return calendar.timegm(time.strptime(str(stamp)[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return 0


def kind_of(labels):
    """The kinds of first words that a session with these labels may have had, the likelier first."""
    if labels.get("dev.review"):
        return ("reviewer",)
    if labels.get("dev.try"):
        return ("tester",)
    if labels.get("dev.think"):
        # A goal's guide is a thinker by that label, and has the label of its goal too (guide.md). But a thinker may be
        # attached to a goal, and a guide taken off its own (thinker.md, "Its goal"): its first words stay.
        return ("guide", "thinker") if labels.get("dev.goal") else ("thinker", "guide")
    if labels.get("dev.walk"):
        return ("walkthrough",)
    return ("releaser", "runner") if labels.get("dev.run") else ("",)


def recorded():
    """{terminal: (when, conversation)}: what the status line told last in each, while a session was in it."""
    found = {}
    for path in glob.glob(os.path.join(glob.escape(restart.told_folder()), "*")):
        try:
            with open(path, encoding="utf-8") as f:
                _, when, terminal, session = f.read().split()[:4]
            if terminal != "-" and float(when) > found.get(terminal, (0,))[0]:
                found[terminal] = float(when), session
        except (OSError, ValueError):
            continue   # one from before the conversation was written there
    return found


def modified(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0


def in_folder(folder, kinds):
    """The files of the conversations of these kinds that were opened in a folder, the newest first."""
    name = re.sub(r"[^A-Za-z0-9]", "-", os.path.normpath(folder)) if folder else ""
    found = restart.records(glob.escape(name), "*") if name else []
    return [p for p in sorted(found, key=modified, reverse=True) if first(p)[0] in kinds]


# ---- what became of each terminal ----

def holds(labels):
    """What the labels say the session was at."""
    return (labels.get("dev.item") or labels.get("dev.items") or labels.get("dev.run") or labels.get("dev.review")
            or labels.get("dev.try") or labels.get("dev.think") or labels.get("dev.walk") or "")


def session_id(path):
    return os.path.basename(path)[:-len(".jsonl")]


def found_in(terminal, when, kept, listed, others):
    """The Found, of a terminal that came back as a shell at when. others: how many more were lost in its folder."""
    said = kept.get(terminal["address"])
    if said:
        paths = restart.records("*", glob.escape(said[1]))
        if said[0] > when:
            return Found(None, "", True)
        if paths:
            return Found(paths[0], "", False)
    labels = terminal.get("labels") or {}
    if not holds(labels):
        return Found(None, "", False)
    open_now = {e.get("sessionId") for e in listed if e.get("pid")}
    paths = in_folder(terminal.get("cwd"), kind_of(labels))
    # Not one that came back in another tab: this one was lost all the same.
    if (labels.get("dev.item") or labels.get("dev.items")) and any(
            modified(p) > when and (session_id(p) not in open_now or first(p)[2] > when) for p in paths):
        return Found(None, "", True)
    # What it did last is from after the terminal was made, and from before it was lost.
    paths = [p for p in paths if (terminal.get("created_ms") or 0) / 1000 <= modified(p) <= when
             and session_id(p) not in open_now]
    if paths and others:
        return Found(None, "one of %d conversations of its folder, where %d tabs were lost" % (len(paths), others + 1), False)
    note = "the newest of %d conversations of its folder" % len(paths) if len(paths) > 1 else ""
    if labels.get("dev.think"):
        # A guide's words for one that has a goal, and a thinker's for one that has none, before the newest.
        kinds = [first(p)[0] for p in paths]
        if len(set(kinds)) > 1:
            paths, note = [paths[kinds.index(kind_of(labels)[0])]], "a guess: %d conversations of its folder may be its own" % len(paths)
    return Found(paths[0] if paths else None, note, False)


def worktree_gone(labels, folder):
    """Whether the worktree of a dispatched item is no longer there. The folder may be one inside it."""
    slug, tree = str(labels.get("dev.item") or "").split("/")[-1], folder
    if not slug:
        return False
    while os.path.basename(tree) != slug and os.path.dirname(tree) != tree:
        tree = os.path.dirname(tree)
    # With no folder of that name above it, the session was in another place, and nothing is known of the worktree.
    return os.path.basename(tree) == slug and not os.path.exists(os.path.join(tree, ".git"))


def line_for(path, folder):
    """What is typed in a shell in this folder to have a conversation back."""
    typed = restart.resume({"sessionId": session_id(path)})
    opened = first(path)[1]
    # A conversation is only found from the folder it was opened in.
    return typed if not opened or restart.same(opened, folder) else "cd '%s'; %s" % (restart.slashes(opened), typed)


def brought_back(terminals, since, me, when_began=began):
    """[(terminal, when)], of every one brought back after since, but the one that asks."""
    timed = [(t, when_began(t.get("pid"))) for t in terminals if t["address"] != me]
    return [(t, when) for t, when in timed
            if when and when > since and when - (t.get("created_ms") or 0) / 1000 > LATER]


def lost(again, terminals, listed, kept):
    """The Lost, of what brought_back() gave."""
    kinds = collections.Counter(place(t) for t, _ in again if not restart.harness(t) and t["address"] not in kept
                                and holds(t.get("labels") or {}))
    agents = collections.Counter(restart.slashes(t.get("cwd")).lower() for t in terminals if restart.harness(t) == "claude")
    result = []
    for t, when in again:
        labels, harness = t.get("labels") or {}, restart.harness(t)
        state = (t.get("status") or {}).get("state") if harness else None
        folder, how, typed, note = restart.slashes(t.get("cwd")), UNKNOWN, "", ""
        ran = bool(labels.get("dev.ran"))
        over = not harness and (ran or worktree_gone(labels, folder))
        if state == restart.WORKING:
            how = AGAIN   # it was set going already
        elif harness and ran:
            how = ENDED
        elif harness == "claude":
            entry = restart.entry_of(t, listed, agents[folder.lower()] == 1)
            name = entry["sessionId"] if entry else kept.get(t["address"], (0, ""))[1]
            paths = restart.records("*", glob.escape(name)) if name else []
            how = turn(paths[0]) if paths else UNKNOWN
        elif harness:
            note = restart.NAMES.get(harness, harness)
        elif not over:
            found = found_in(t, when, kept, listed, kinds[place(t)] - 1)
            if found.since or not (found.path or holds(labels)):
                continue   # a session was here since, or nothing says that there ever was one
            note = found.note
            if found.path:
                how, typed = turn(found.path), line_for(found.path, folder)
        result.append(Lost(t["address"], labels.get("where") or t.get("title") or "?",
                           labels.get("dev.ran") or holds(labels), folder, when, bool(harness), state, how, typed, note, over))
    return result


def place(terminal):
    """What two that were lost have the same of when the conversation of one may be the other's."""
    return restart.slashes(terminal.get("cwd")).lower(), tuple(sorted(kind_of(terminal.get("labels") or {})))


# ---- what is said ----

def clock(when):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(when))


def lines(some, now, me, since=0):
    if not some:
        yield "Nothing was cut off%s." % (" since %s, which was told" % clock(since) if since else "")
        return
    newest = max(s.began for s in some)
    yield "Brought back at %s:" % clock(newest)
    if now - newest < SETTLE:
        yield "TOO EARLY: sessions may still be coming back. Run this again in %d seconds, and go by that." % SETTLE

    def part(title, chosen, more=lambda s: ""):
        return ["", title] + ["- %s (%s)%s%s" % (s.where, s.address, ", " + s.holds if s.holds else "", more(s))
                              for s in chosen] if chosen else []

    def typed(s):
        note = " (%s)" % s.note if s.note else ""
        return ": in its tab type  %s%s" % (s.typed, note) if s.typed else ": its conversation is not known%s" % note
    wanted = [s for s in some if not s.over]
    back, away = [s for s in wanted if s.back], [s for s in wanted if not s.back]
    yield from part("Back, and cut off in the middle of something:", [s for s in back if s.how == CUT],
                    lambda s: ", stands at a question for the person" if s.state == restart.BLOCKED else "")
    yield from part("Not back, and cut off in the middle of something:", [s for s in away if s.how == CUT], typed)
    yield from part("Not back, and had stopped, or was quit by the person:", [s for s in away if s.how == ENDED], typed)
    yield from part("Not back, and nothing says what it was at:", [s for s in away if s.how == UNKNOWN], typed)
    if any(not s.typed for s in away):
        yield "  A list to pick from, typed in its tab: %s, or %s" % (restart.PICK["claude"], restart.PICK["codex"])
    yield from part("Back, and its screen has to say whether it was cut off:", [s for s in back if s.how == UNKNOWN],
                    lambda s: ", " + s.note if s.note else "")
    yield from part("Back, with nothing cut off, or at work again:", [s for s in back if s.how in (ENDED, AGAIN)])
    yield from part("Nothing to have back, its worktree is gone or its run had ended. Its tab can be closed:",
                    [s for s in some if s.over])
    if me:
        # Up, so that the next look leaves out what was just told.
        yield ""
        yield "Once the person was told:  hc label %s dev.restart=%d" % (me, int(newest) + 1)


def main():
    if len(sys.argv) > 1 and sys.argv[1:] != ["--all"]:
        sys.stdout.buffer.write(__doc__.encode("utf-8"))
        return 0 if sys.argv[1] in ("-h", "--help") else 2
    me = os.environ.get("HC_TERMINAL_ID")
    try:
        found = restart.terminals()
        mine = next((t.get("labels") or {} for t in found if t["address"] == me), {})
        since = float(mine.get("dev.restart") or 0) if len(sys.argv) == 1 else 0
        again = brought_back(found, since, me)
        some = lost(again, found, listed(), recorded()) if again else []
        said, status = list(lines(some, time.time(), me, since)), 0
    except (restart.Failed, ValueError) as e:
        said, status = ["Cannot tell what was cut off: %s" % str(e)[:300]], 1
    sys.stdout.buffer.write(("\n".join(said) + "\n").encode("utf-8"))
    return status


def listed():
    try:
        return restart.claudes_own()
    except restart.Failed:
        return []   # without it, a session is known by what the status line kept


if __name__ == "__main__":
    sys.exit(main())
