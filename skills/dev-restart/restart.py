#!/usr/bin/env python3
"""Whether this computer can be restarted now, and what that would cut off.

    python restart.py

It prints the answer first: "no" while a release or an install is under way, "wait" while anything else is at
work, "yes", or "cannot tell" when the sessions could not be read. Under it, each part that has something to
say. The session that asks is left out of what is cut off.

It only reads: Herdr's list of terminals (hc), Claude Code's list of sessions (claude agents --json), the
effort in a session's own file, and git. It starts nothing, not even a Herdr core that is stopped, and
writes nothing, not even git's index. It shows no command line of a program, which may hold a secret.

Python 3.7, the standard library only. Written as UTF-8 bytes, whatever the code page.
"""
import collections
import concurrent.futures
import glob
import json
import os
import re
import shutil
import subprocess
import sys

BY_HAND, UNTRIED, BY_ITSELF = "by hand", "should, and has not been tried", "by itself"
# THE ONE PLACE that says what comes back by itself after a restart, once Herdr is open again. The words of
# the answer follow from it, and SKILL.md does not repeat it.
#   Claude Code: one that the terminal was told of, by the status line (statusline_resume.py): see told().
#   Copilot CLI: tells the terminal itself, seen with 1.0.129. Codex: not on Windows (openai/codex, 68099), and
#   elsewhere it should.
# What to type is said for UNTRIED too.
COMES_BACK = {"claude": BY_ITSELF, "copilot": BY_ITSELF, "codex": BY_HAND if os.name == "nt" else UNTRIED}

NAMES = {"claude": "Claude Code", "copilot": "Copilot CLI", "codex": "Codex"}
# What is typed when nothing more is known: the last conversation of the folder, or a list to pick from.
LAST = {"claude": "claude --continue", "copilot": "copilot --continue", "codex": "codex --no-daemon resume --last"}
PICK = {"claude": "claude --resume", "copilot": "copilot --resume", "codex": "codex --no-daemon resume"}

SHELLS = ("powershell", "pwsh", "cmd", "bash", "zsh", "sh", "dash", "fish", "nu")
# The chores of a runner that may be cut off as any other work may. Every other dev.run is a release, an
# install or a roll back (runner.md and releaser.md of dev-dispatch).
CHORES = ("cleanup", "setup")
TIMEOUT = 60
FILE = re.compile(r"^[\w.-]+\.(sh|bash|zsh|fish|ps1|cmd|bat)$")

NO, WAIT, YES, UNKNOWN = "no", "wait", "yes", "cannot tell"
# The two states in which a turn is not over. Any other is a session that has stopped.
WORKING, BLOCKED = "working", "blocked"
# What this cannot see on any computer.
NEVER_SEEN = "Codex, Copilot CLI or an installer outside Herdr, and a script that PowerShell itself runs in a tab"

# One agent's session. state: WORKING, BLOCKED, or anything else for one that has
# stopped. run: what its label dev.run says. ran: what dev.ran says, of a releaser or another runner that has
# ended. resume: what is typed to have it back. told: whether the terminal knows how to open it again. me: the session that asks. herdr: whether it is in a Herdr
# terminal.
Session = collections.namedtuple("Session", "where harness state doing run ran folder resume told me herdr")
# What was read. programs: (where, name). changes: (folder, how many). unseen: what could not be read.
# blind: the sessions themselves could not be read, so there is no yes.
Facts = collections.namedtuple("Facts", "sessions programs shells changes unseen blind")


class Failed(Exception):
    """A command that could not be run, or did not do it."""


def run(*argv):
    """What a command prints."""
    program = shutil.which(argv[0])
    if not program:
        raise Failed("%s is not installed" % argv[0])
    try:
        done = subprocess.run([program] + list(argv[1:]), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Failed("%s: %s" % (argv[0], e))
    if done.returncode:
        raise Failed((done.stderr or done.stdout).decode("utf-8", "replace").strip() or "status %d" % done.returncode)
    return done.stdout.decode("utf-8", "replace")


def data(*argv):
    try:
        return json.loads(run(*argv))
    except ValueError:
        raise Failed("%s did not answer with JSON" % " ".join(argv[:2]))


def many(do, things):
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return list(pool.map(do, things))


def slashes(folder):
    return str(folder or "").replace("\\", "/")


def same(a, b):
    return os.path.normcase(os.path.normpath(a or "")) == os.path.normcase(os.path.normpath(b or ""))


# ---- the sessions ----

def terminals():
    """Herdr's live terminals on this computer. One on another machine goes on without this one."""
    run("hc", "server", "status")  # fails on a core that is stopped, where "hc ls" would start it
    here = [t["address"] for t in data("hc", "ls", "--json")["terminals"] if "/" not in t["address"]]

    def get(address):
        try:
            return data("hc", "get", address, "--json")
        except Failed as e:
            if "not_found" in str(e):
                return None  # closed since the list was made
            raise
    return [t for t in many(get, here) if t and t.get("state") == "live"]


def program(terminal):
    """The name of the program in front, without its folder and its .exe. "" when it is not known."""
    def plain(name):
        name = slashes(name).split("/")[-1].lower()
        return (name[:-4] if name.endswith(".exe") else name).lstrip("-")
    front = terminal.get("foreground") or {}
    name = plain(front.get("name"))
    # The bash of Windows itself is there as wsl, and was started as bash.
    return plain((front.get("argv") or [name])[0]) if name == "wsl" else name


def script(terminal):
    """What a shell in front is running, "bash install.sh", or None for one that waits at its prompt."""
    arguments = [str(a) for a in ((terminal.get("foreground") or {}).get("argv") or [])[1:]]
    if any(a.lower() == "-noexit" for a in arguments):
        return None  # how Herdr opens a PowerShell
    switches = "/-" if program(terminal) == "cmd" else "-"
    first = next((a for a in arguments if a[0:1] not in tuple(switches)), None)
    if first is None:
        return None
    name = slashes(first).split("/")[-1]
    # Only the name of a file is shown: anything else may be a whole command, with a secret in it.
    return "%s %s" % (program(terminal), name if FILE.match(name) and not re.search(r"\s", first) else "with a command")


def harness(terminal):
    """claude, codex, copilot, another agent's own name, or None for a shell or a plain program."""
    app = str((terminal.get("status") or {}).get("app") or "").lower()
    if not app or program(terminal) in SHELLS:
        return None  # an agent that ended leaves its last status behind on Windows
    return next((name for name in NAMES if name in app), app)


def records(folder, name):
    """The files Claude Code keeps of conversations: folder and name as glob patterns."""
    root = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return glob.glob(os.path.join(glob.escape(root), "projects", folder, name + ".jsonl"))


def last_lines(path):
    """The last 2 MB of a conversation's file, as lines. The first of them may be cut."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - 2000000))
            return f.read().splitlines()
    except OSError:
        return []


def effort(session):
    """The effort of a Claude session's last answer. A resumed one keeps its model; of the effort nothing says so."""
    for path in records("*", glob.escape(session)):
        lines = last_lines(path)
        for line in reversed(lines):
            if b'"assistant"' not in line:
                continue
            try:
                entry = json.loads(line.decode("utf-8", "replace"))
            except ValueError:
                continue
            if isinstance(entry, dict) and entry.get("type") == "assistant" and entry.get("effort"):
                return str(entry["effort"])
    return None


def resume(session):
    """What is typed to have one Claude session back, whose entry of "claude agents" is given."""
    known = effort(session["sessionId"])
    return "claude --resume %s%s" % (session["sessionId"], " --effort %s" % known if known else "")


def claudes_own():
    """Claude Code's own list of its sessions."""
    return [e for e in data("claude", "agents", "--json") if isinstance(e, dict) and e.get("sessionId")]


def told_folder():
    return os.path.join(os.path.expanduser("~"), ".claude", "cache", "statusline-resume")


def told(entry):
    """The terminal that was told how this Claude session is opened again ("-" for one that is not Herdr's), or
    None. The status line leaves a file for each process it told of (statusline_resume.py). One from before the
    session began was of another process with the same number."""
    path = os.path.join(told_folder(), str(entry.get("pid")))
    try:
        if os.path.getmtime(path) < (entry.get("startedAt") or 0) / 1000:
            return None
        with open(path, encoding="utf-8") as f:
            return (f.read().split()[2:] or ["-"])[0]
    except (OSError, ValueError):
        return None


def claude_state(entry):
    """busy, waiting and idle are what is known. Any other word is taken for work, so that it is never missed."""
    word = entry.get("status") or entry.get("state") or "idle"
    return {"busy": WORKING, "waiting": BLOCKED, "idle": "idle", "blocked": BLOCKED, "done": "idle"}.get(word, WORKING)


def entry_of(terminal, listed, lone):
    """What Claude Code's own list says of the session in this terminal, or None. lone: no other one is in its folder."""
    pid = (terminal.get("foreground") or {}).get("pid")
    # One that Herdr opened again has a program of Herdr's in front: what the terminal was told says which it is.
    entry = next((e for e in listed if e.get("pid") and (e["pid"] == pid or told(e) == terminal["address"])), None)
    beside = [e for e in listed if e.get("pid") and same(e.get("cwd"), terminal.get("cwd"))]
    if not entry and lone and len(beside) == 1:
        return beside[0]  # started through another program, which is then the one in front
    return entry


def sessions(found, listed, me, my_session):
    """The Sessions, from Herdr's terminals and Claude Code's own list. A session in both is one."""
    result, left = [], list(listed)
    agents = [(t, harness(t)) for t in found if harness(t)]
    places = collections.Counter((kind, slashes(t.get("cwd")).lower()) for t, kind in agents)
    for t, kind in agents:
        status, labels = t.get("status") or {}, t.get("labels") or {}
        state, folder = status.get("state"), t.get("cwd")
        lone = places[kind, slashes(folder).lower()] == 1
        typed, known = (LAST if lone else PICK).get(kind, ""), kind != "claude"
        if kind == "claude":
            entry = entry_of(t, left, lone)
            if entry:
                left.remove(entry)
                typed, folder, known = resume(entry), entry.get("cwd") or folder, told(entry) is not None
                if state not in (WORKING, BLOCKED):
                    state = claude_state(entry)
        result.append(Session("%s (%s)" % (labels.get("where") or t.get("title") or "?", t["address"]), kind, state,
                              status.get("msg") or "", labels.get("dev.run") or "", labels.get("dev.ran") or "",
                              slashes(folder), typed, known, t["address"] == me, True))
    for entry in left:
        if not entry.get("pid"):
            continue  # a background session with no program running: nothing to cut off
        result.append(Session("%s, not in Herdr" % (entry.get("name") or "a session"), "claude", claude_state(entry),
                              "", "", "",
                              slashes(entry.get("cwd")), resume(entry), False, entry["sessionId"] == my_session, False))
    return result


# ---- what is not committed ----

def git(folder, *args):
    # Without the locks git status writes nothing: it would refresh the index otherwise.
    return run("git", "--no-optional-locks", "-C", folder, *args)


def checkouts(home, folders):
    """Every clone in the clones folder and every repo a session is in, each with its worktrees."""
    starts = [f for f in folders if f and os.path.isdir(f)]
    if home:
        starts += [os.path.join(home, name) for name in sorted(os.listdir(home))
                   if os.path.isdir(os.path.join(home, name, ".git"))]

    def trees(folder):
        try:
            return [line[9:] for line in git(folder, "worktree", "list", "--porcelain").splitlines()
                    if line.startswith("worktree ")]
        except Failed:
            return []  # no repo there
    found = {}
    for tree in [t for some in many(trees, starts) for t in some]:
        if os.path.isdir(tree):
            found.setdefault(os.path.normcase(os.path.normpath(tree)), tree)
    return [found[key] for key in sorted(found)]


def changes(trees):
    """([(folder, how many files)], [the folders git could not read])"""
    def count(tree):
        try:
            return len(git(tree, "status", "--porcelain").splitlines())
        except Failed:
            return None
    counted = list(zip(trees, many(count, trees)))
    return [(slashes(t), n) for t, n in counted if n], [slashes(t) for t, n in counted if n is None]


# ---- all of it ----

def clones_home():
    try:
        with open(os.path.join(os.path.expanduser("~"), ".config", "dev", "home"), "rb") as f:
            home = f.read().decode("utf-8", "replace").strip()
    except OSError:
        return None
    return home if os.path.isdir(home) else None


def read():
    unseen, blind, found, listed = [], False, [], []
    try:
        found = terminals()
    except Failed as e:
        if not shutil.which("hc"):
            unseen.append("Herdr is not on this computer: only Claude Code's own sessions were seen, "
                          "and no releaser is known by its label")
        elif "unavailable" in str(e) and not os.environ.get("HC_TERMINAL_ID"):
            unseen.append("Herdr is not running: only Claude Code's own sessions were seen")
        else:
            unseen.append("Herdr did not say which sessions there are: %s" % str(e)[:300])
            blind = True
    try:
        listed = claudes_own()
    except Failed as e:
        if shutil.which("claude"):
            unseen.append("Claude Code did not say which sessions it has, so one outside Herdr "
                          "is not known: %s" % str(e)[:300])
            blind = blind or not found
    all_of_them = sessions(found, listed, os.environ.get("HC_TERMINAL_ID"), os.environ.get("CLAUDE_CODE_SESSION_ID"))
    plain = [t for t in found if not harness(t)]
    running = [(t, script(t) if program(t) in SHELLS else program(t)) for t in plain]
    programs = [("%s (%s)" % ((t.get("labels") or {}).get("where") or "a terminal", t["address"]), name)
                for t, name in running if name]
    home = clones_home()
    if not home:
        unseen.append("the clones folder is not known here (~/.config/dev/home): "
                      "only the repos the sessions are in were looked at")
    changed, unread = changes(checkouts(home, [s.folder for s in all_of_them]))
    unseen += ["git could not read %s" % tree for tree in unread]
    return Facts(all_of_them, programs, len(plain) - len(programs), changed, unseen, blind)


def never_cut(session):
    """A release, an install or a roll back."""
    return bool(session.run) and session.run.split("/")[-1] not in CHORES


def answer(facts):
    """(the answer, the sessions a restart would cut off)"""
    cut = [s for s in facts.sessions if not s.me and s.state in (WORKING, BLOCKED)]
    if any(never_cut(s) for s in cut):
        return NO, cut
    if cut:
        return WAIT, cut
    return (UNKNOWN if facts.blind else YES), cut


def lines(facts):
    said, cut = answer(facts)
    yield "Restart now: %s" % said

    def part(title, some):
        some = list(some)
        return ["", title] + ["- " + line for line in some] if some else []

    def at(s):
        what = "%s, " % s.run if s.run else ""
        if s.state == BLOCKED:
            return "%s: %sstands at a question for the person" % (s.where, what)
        return "%s: %sworking%s" % (s.where, what, ", now: %s" % s.doing if s.doing else "")
    yield from part("A release or an install under way, never to be cut off:", (at(s) for s in cut if never_cut(s)))
    yield from part("Would be cut off:", (at(s) for s in cut if not never_cut(s)))
    yield from part("The session that was asked has steps of its own. Half way in one is a no, and only it knows:",
                    ("%s: %s" % (s.where, s.run) for s in facts.sessions if s.run and s.me))
    yield from part("Stopped with steps left, nothing to cut off:",
                    ("%s: %s" % (s.where, s.run) for s in facts.sessions if s.run and s not in cut and not s.me))
    yield from part("Other programs that would end, and are not started again:", ("%s: %s" % p for p in facts.programs))
    yield from part("Not committed. It stays on disk, and is no reason to wait:",
                    ("%s: %d change%s" % (folder, n, "" if n == 1 else "s") for folder, n in facts.changes))

    def typed(s):
        note = ", the session that was asked" if s.me else ", which has ended and is not needed again" if s.ran else ""
        if s.herdr and not s.told:
            note += ", which should once it has answered something more"
        return "%s%s: in %s type  %s" % (s.where, note, s.folder, s.resume or "what opens %s again" % s.harness)
    # Outside Herdr nothing comes back by itself, whatever the harness.
    by_itself = [(s, COMES_BACK.get(s.harness, BY_HAND) if s.herdr and s.told else BY_HAND) for s in facts.sessions]
    yield from part("Does not come back by itself:", (typed(s) for s, back in by_itself if back == BY_HAND))
    yield from part("Should come back by itself, which has not been tried. If not:",
                    (typed(s) for s, back in by_itself if back == UNTRIED))
    yield from part("Not seen:", facts.unseen + [NEVER_SEEN])
    yield from part("After the restart:", after(facts, [s for s, back in by_itself if back != BY_HAND]))


def after(facts, returning):
    herdr = facts.shells or facts.programs or any(s.herdr for s in facts.sessions)
    if herdr:
        yield "Open Herdr: it does not start by itself. Its tabs are there again, each in its folder."
        gone = sorted({NAMES.get(s.harness, s.harness) for s in facts.sessions if s.herdr and s not in returning})
        if gone:
            yield ("The tabs of %s listed above hold a plain shell: type there the line for each one wanted back."
                   % " and ".join(gone))
        if returning:
            yield "%s of %s should be there with its conversation." % (
                "Every other session" if gone else "Every session",
                " and ".join(sorted({NAMES[s.harness] for s in returning})))
    if any(not s.herdr for s in facts.sessions):
        yield "A session that is not in Herdr: open a terminal in its folder, and type its line there."


def main():
    if len(sys.argv) > 1:
        sys.stdout.buffer.write(__doc__.encode("utf-8"))
        return 0 if sys.argv[1] in ("-h", "--help") else 2
    sys.stdout.buffer.write(("\n".join(lines(read())) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
