#!/usr/bin/env python3
"""The planner's board, as data: ~/.config/dev/board.json.

The planner changes the file through this script and never by hand, so that what a panel draws from
it is always whole and always in the one form: every change is checked before it is written, and a
change that fails the check leaves the file as it was.

    python board.py check                         is the file in order
    python board.py get [<path>]                  print the file, or one part of it
    python board.py set <path> <value> [<path> <value> ...]
                                                  put a value at a path. Several are one change:
                                                  all of them are written, or none
    python board.py add <path> <value>            add a value to the list at a path
    python board.py del <path>                    take away what is at a path
    python board.py write                         the whole file, read from the input
    python board.py fields                        what the file may hold

A path is names with dots between them: lanes.A.steps.0.done. In a list, a number counts from 0,
and anything else is the item with that letter, id, terminal or name. A value is JSON when it reads
as JSON (true, 3, {"letter": "C", ...}) and plain text when it does not (ended). A value of - is
read from the input, and @<file> from a file: the way to give anything with quotes in it.

A lane's state set to another one drops what only the old one had (waits_for, needs): give the new
one's in the same set, as in  set lanes.A.state stopped lanes.A.needs "at the review: a finding".

The file is $DEV_BOARD when that is set, for a try that must not touch the real one.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import json
import os
import re
import sys
import tempfile
import time

VERSION = 1
STATES = ("running", "waiting", "stopped", "ended")
BY = ("session", "releaser", "planner")
LETTER = re.compile(r"^[A-Z]{1,2}$")

FIELDS = """\
version   1. Written by this script.
written   when the file was last written, UTC. Written by this script.
planner   the planner's terminal ($HC_TERMINAL_ID), or null. Written by this script.

lanes     the lanes the person picked, in the order of their letters. Each:
  letter    "A". One or two capitals, used once among lanes and offers.
  repo      "street", or "all apps".
  title     a few words for the item, with no issue number.
  issues    [{"repo": "street", "number": 12}]. May be empty: an install has none.
  picked    {"at": "2026-12-22 21:40", "words": "A and B"}: the person's words for it.
  steps     in the order they run, at least one. Each:
    name      "review", "fix", "land", "release 0.34.0", "install main: pasta", "stop for you".
    done      true once it was checked. Never because a report says so.
    by        "session", "releaser" or "planner": who runs it.
    given     true once it was sent to its session or its releaser. Left out before.
    after     what it waits for: a lane's letter ("A"), or a few words. Left out when nothing.
  state     "running", "waiting", "stopped" or "ended".
  waits_for with "waiting": a lane's letter, or a few words.
  needs     with "stopped": at what, and what it needs.
  note      a few words more, when there are any ("landed on the person's word").
  terminal  its session's address, when it has one.

offers    the lanes on offer and not picked. As a lane, with no picked, state, done or given, and:
  from      a few words on where it comes from, beside its issues. Left out when the issues say it.
  why       one short sentence: why now.
  recommended  true or false.

asks      the planner's own questions, not answered yet. Each:
  id        a word of its own ("street-install").
  story     where things stand. Left out when there is no story to tell.
  ask       the decision.
  say       one or two answers, the likelier first, each a whole answer by itself.
  lanes     the letters of the lanes that wait for the answer. May be empty.

waits     the sessions that wait on the person. Each:
  terminal  its address ("t7").
  space, tab  where the person goes, as herdr-app ls has them.
  lane      its lane's letter. Left out for a session in no lane.
  issues    as for a lane.
  holds     what it holds, in a few words, for a session in no lane.
  story     where its item stands.
  ask       what it asks, one sentence, as the session asks it.

could     what else the planner offers, or noticed and did not file. Each:
  id        a word of its own.
  about     what it is about, in a few words.
  text      what was noticed, or what is offered.
  say       the words that act on it. One, or left out.

told      what the person was told that waits for their "got it". Each:
  id        a word of its own ("street-12").
  title     the item in a few words.
  issue     {"repo": "street", "number": 12}: where it is written.
  lane      the letter of the lane that landed it.
  decided   how many things were decided on the way.
  left      how many of the review's findings were left alone. One of the two is more than 0.
  at        when it was first told.

goals     the open goals. Each: name, issue, done, total, and note when something moves under it.
issues    every issue the file names, each once: repo, number, title (the few words it has everywhere).
plan      what the planner means to offer or start next, and why: a list of sentences.
"""


def board_path():
    given = os.environ.get("DEV_BOARD")
    if given:
        return given
    return os.path.join(os.path.expanduser("~"), ".config", "dev", "board.json")


def empty():
    return {"version": VERSION, "lanes": [], "offers": [], "asks": [], "waits": [], "could": [],
            "told": [], "goals": [], "issues": [], "plan": []}


def load(path):
    """The board in the file, or an empty one when there is no file."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return empty()
    try:
        board = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e:
        raise Refused(["%s is not JSON: %s" % (path, e)])
    if not isinstance(board, dict):
        raise Refused(["%s does not hold an object" % path])
    return board


class Refused(Exception):
    def __init__(self, lines):
        Exception.__init__(self, "\n".join(lines))
        self.lines = lines


# ---- the check ----

def _text(errs, where, v, optional=False):
    if v is None and optional:
        return
    if not isinstance(v, str) or not v.strip():
        errs.append("%s: must be text, and not empty" % where)


def _count(errs, where, v):
    # bool is an int in Python, and true is no count.
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        errs.append("%s: must be a whole number, 0 or more" % where)
        return False
    return True


def _keys(errs, where, d, needed, optional=()):
    """True when d is an object. Says every key that is missing or not known."""
    if not isinstance(d, dict):
        errs.append("%s: must be an object" % where)
        return False
    for k in needed:
        if k not in d:
            errs.append("%s: %s is missing" % (where, k))
    for k in d:
        if k not in needed and k not in optional:
            errs.append("%s: %s is not a field here (python board.py fields)" % (where, k))
    return True


def _list(errs, where, v):
    if not isinstance(v, list):
        errs.append("%s: must be a list" % where)
        return []
    return v


def _issue(errs, where, v):
    if not _keys(errs, where, v, ("repo", "number")):
        return
    _text(errs, where + ".repo", v.get("repo"))
    n = v.get("number")
    if "number" in v and (isinstance(n, bool) or not isinstance(n, int) or n < 1):
        errs.append("%s.number: must be an issue's number" % where)


def _issues(errs, where, v):
    for i, issue in enumerate(_list(errs, where, v)):
        _issue(errs, "%s.%d" % (where, i), issue)


def _say(errs, where, v, most):
    say = _list(errs, where, v)
    if not 1 <= len(say) <= most:
        errs.append("%s: must hold %s" % (where, "one answer" if most == 1 else "one or two answers"))
    for i, words in enumerate(say):
        _text(errs, "%s.%d" % (where, i), words)


def _ids(errs, where, items, key):
    seen = set()
    for item in items:
        v = item.get(key) if isinstance(item, dict) else None
        if isinstance(v, str):
            if v in seen:
                errs.append("%s: %s %s is there twice" % (where, key, v))
            seen.add(v)
    return seen


def _lane(errs, where, lane, offered):
    needed = ("letter", "repo", "title", "issues", "steps")
    if offered:
        needed += ("why", "recommended")
        optional = ("from",)
    else:
        needed += ("picked", "state")
        optional = ("waits_for", "needs", "note", "terminal")
    if not _keys(errs, where, lane, needed, optional):
        return
    letter = lane.get("letter")
    if "letter" in lane and not (isinstance(letter, str) and LETTER.match(letter)):
        errs.append("%s.letter: must be one or two capitals" % where)
    for k in ("repo", "title"):
        if k in lane:
            _text(errs, "%s.%s" % (where, k), lane[k])
    if "issues" in lane:
        _issues(errs, where + ".issues", lane["issues"])
    steps = _list(errs, where + ".steps", lane.get("steps", []))
    if "steps" in lane and not steps:
        errs.append("%s.steps: a lane has at least one step" % where)
    for i, step in enumerate(steps):
        w = "%s.steps.%d" % (where, i)
        if offered:
            ok = _keys(errs, w, step, ("name",), ("by", "after"))
        else:
            ok = _keys(errs, w, step, ("name", "done", "by"), ("given", "after"))
        if not ok:
            continue
        if "name" in step:
            _text(errs, w + ".name", step["name"])
        for k in ("done", "given"):
            if k in step and not isinstance(step[k], bool):
                errs.append("%s.%s: must be true or false" % (w, k))
        if "by" in step and step["by"] not in BY:
            errs.append("%s.by: must be one of %s" % (w, ", ".join(BY)))
        if "after" in step:
            _text(errs, w + ".after", step["after"])
    if offered:
        _text(errs, where + ".why", lane.get("why"), optional="why" not in lane)
        if "from" in lane:
            _text(errs, where + ".from", lane["from"])
        if "recommended" in lane and not isinstance(lane["recommended"], bool):
            errs.append("%s.recommended: must be true or false" % where)
        return
    picked = lane.get("picked")
    if "picked" in lane and _keys(errs, where + ".picked", picked, ("at", "words")):
        for k in ("at", "words"):
            if k in picked:
                _text(errs, "%s.picked.%s" % (where, k), picked[k])
    state = lane.get("state")
    if "state" in lane and state not in STATES:
        errs.append("%s.state: must be one of %s" % (where, ", ".join(STATES)))
    for k, when in (("waits_for", "waiting"), ("needs", "stopped")):
        if k in lane:
            _text(errs, "%s.%s" % (where, k), lane[k])
            if state in STATES and state != when:
                errs.append("%s.%s: is for a lane that is %s, and this one is %s" % (where, k, when, state))
        elif state == when:
            errs.append("%s: a lane that is %s says %s" % (where, when, k))
    for k in ("note", "terminal"):
        if k in lane:
            _text(errs, "%s.%s" % (where, k), lane[k])
    if state == "ended" and any(isinstance(s, dict) and s.get("after") for s in steps):
        errs.append("%s: has ended, and a step of it still waits (after)" % where)


def check(board):
    """Every reason the board is not in order, as lines. An empty list when it is."""
    errs = []
    lists = ("lanes", "offers", "asks", "waits", "could", "told", "goals", "issues", "plan")
    if not _keys(errs, "the board", board, ("version",) + lists, ("written", "planner")):
        return errs
    if board.get("version") != VERSION:
        errs.append("version: must be %d" % VERSION)
    got = {k: _list(errs, k, board.get(k, [])) for k in lists}

    for i, lane in enumerate(got["lanes"]):
        _lane(errs, "lanes.%s" % _name(lane, i), lane, offered=False)
    for i, lane in enumerate(got["offers"]):
        _lane(errs, "offers.%s" % _name(lane, i), lane, offered=True)
    letters = _ids(errs, "lanes and offers", got["lanes"] + got["offers"], "letter")

    def known(where, letter):
        if isinstance(letter, str) and LETTER.match(letter) and letter not in letters:
            errs.append("%s: there is no lane %s" % (where, letter))

    for lane in got["lanes"]:
        if isinstance(lane, dict):
            w = "lanes.%s" % lane.get("letter")
            known(w + ".waits_for", lane.get("waits_for"))
            if lane.get("waits_for") == lane.get("letter") and lane.get("letter"):
                errs.append("%s.waits_for: a lane does not wait for itself" % w)
            for i, step in enumerate(lane.get("steps") or []):
                if isinstance(step, dict):
                    known("%s.steps.%d.after" % (w, i), step.get("after"))

    for i, ask in enumerate(got["asks"]):
        w = "asks.%s" % _name(ask, i)
        if not _keys(errs, w, ask, ("id", "ask", "say", "lanes"), ("story",)):
            continue
        for k in ("id", "ask"):
            if k in ask:
                _text(errs, "%s.%s" % (w, k), ask[k])
        if "story" in ask:
            _text(errs, w + ".story", ask["story"])
        if "say" in ask:
            _say(errs, w + ".say", ask["say"], 2)
        for letter in _list(errs, w + ".lanes", ask.get("lanes", [])):
            if not (isinstance(letter, str) and LETTER.match(letter)):
                errs.append("%s.lanes: holds lanes' letters" % w)
            known(w + ".lanes", letter)
    _ids(errs, "asks", got["asks"], "id")

    for i, wait in enumerate(got["waits"]):
        w = "waits.%s" % _name(wait, i)
        if not _keys(errs, w, wait, ("terminal", "space", "tab", "issues", "story", "ask"), ("lane", "holds")):
            continue
        for k in ("terminal", "space", "tab", "story", "ask", "holds"):
            if k in wait:
                _text(errs, "%s.%s" % (w, k), wait[k])
        if "issues" in wait:
            _issues(errs, w + ".issues", wait["issues"])
        if "lane" in wait:
            if not (isinstance(wait["lane"], str) and LETTER.match(wait["lane"])):
                errs.append("%s.lane: must be a lane's letter" % w)
            known(w + ".lane", wait["lane"])
    _ids(errs, "waits", got["waits"], "terminal")

    for i, offer in enumerate(got["could"]):
        w = "could.%s" % _name(offer, i)
        if not _keys(errs, w, offer, ("id", "about", "text"), ("say",)):
            continue
        for k in ("id", "about", "text"):
            if k in offer:
                _text(errs, "%s.%s" % (w, k), offer[k])
        if "say" in offer:
            _say(errs, w + ".say", offer["say"], 1)
    _ids(errs, "could", got["could"], "id")

    for i, told in enumerate(got["told"]):
        w = "told.%s" % _name(told, i)
        if not _keys(errs, w, told, ("id", "title", "issue", "decided", "left", "at"), ("lane",)):
            continue
        for k in ("id", "title", "at"):
            if k in told:
                _text(errs, "%s.%s" % (w, k), told[k])
        if "issue" in told:
            _issue(errs, w + ".issue", told["issue"])
        counts = [_count(errs, "%s.%s" % (w, k), told[k]) for k in ("decided", "left") if k in told]
        if len(counts) == 2 and all(counts) and told["decided"] + told["left"] == 0:
            errs.append("%s: nothing was decided and nothing left alone, so there is nothing to tell" % w)
        if "lane" in told and not (isinstance(told["lane"], str) and LETTER.match(told["lane"])):
            errs.append("%s.lane: must be a lane's letter" % w)
    _ids(errs, "told", got["told"], "id")

    for i, goal in enumerate(got["goals"]):
        w = "goals.%s" % _name(goal, i)
        if not _keys(errs, w, goal, ("name", "issue", "done", "total"), ("note",)):
            continue
        _text(errs, w + ".name", goal.get("name"), optional="name" not in goal)
        if "issue" in goal:
            _issue(errs, w + ".issue", goal["issue"])
        counts = [_count(errs, "%s.%s" % (w, k), goal[k]) for k in ("done", "total") if k in goal]
        if len(counts) == 2 and all(counts) and goal["done"] > goal["total"]:
            errs.append("%s: more done than there are" % w)
        if "note" in goal:
            _text(errs, w + ".note", goal["note"])
    _ids(errs, "goals", got["goals"], "name")

    seen = set()
    for i, issue in enumerate(got["issues"]):
        w = "issues.%d" % i
        if not _keys(errs, w, issue, ("repo", "number", "title")):
            continue
        _issue(errs, w, {k: issue[k] for k in ("repo", "number") if k in issue})
        _text(errs, w + ".title", issue.get("title"), optional="title" not in issue)
        key = (issue.get("repo"), issue.get("number"))
        if key in seen:
            errs.append("issues: %s #%s is there twice" % key)
        seen.add(key)

    for i, line in enumerate(got["plan"]):
        _text(errs, "plan.%d" % i, line)
    for k in ("written", "planner"):
        if board.get(k) is not None:
            _text(errs, k, board[k])
    return errs


def _name(item, i):
    """What an item is called in a message: its letter, id, terminal or name, else its place."""
    if isinstance(item, dict):
        for key in KEYS:
            if isinstance(item.get(key), str) and item[key]:
                return item[key]
    return str(i)


# ---- paths ----

KEYS = ("letter", "id", "terminal", "name")


def _index(items, seg, path):
    if re.match(r"^\d+$", seg):
        i = int(seg)
        if i >= len(items):
            raise Refused(["%s: there is no %s in a list of %d (counted from 0)" % (path, seg, len(items))])
        return i
    hits = [i for i, item in enumerate(items)
            if isinstance(item, dict) and any(item.get(k) == seg for k in KEYS)]
    if len(hits) != 1:
        raise Refused(["%s: %s there is called %s" % (path, "nothing" if not hits else "more than one thing", seg)])
    return hits[0]


def _walk(board, segs, path):
    at = board
    for seg in segs:
        if isinstance(at, list):
            at = at[_index(at, seg, path)]
        elif isinstance(at, dict):
            if seg not in at:
                raise Refused(["%s: there is no %s" % (path, seg)])
            at = at[seg]
        else:
            raise Refused(["%s: %s is inside a plain value" % (path, seg)])
    return at


def _split(path):
    segs = [s for s in path.split(".")]
    if not path or any(not s for s in segs):
        raise Refused(["'%s' is no path: names with dots between them, as in lanes.A.state" % path])
    return segs


def get(board, path):
    return _walk(board, _split(path), path)


def put(board, path, value):
    segs = _split(path)
    parent = _walk(board, segs[:-1], path)
    last = segs[-1]
    if isinstance(parent, list):
        parent[_index(parent, last, path)] = value
    elif isinstance(parent, dict):
        parent[last] = value
        if last == "state":
            for k, when in (("waits_for", "waiting"), ("needs", "stopped")):
                if value != when:
                    parent.pop(k, None)
    else:
        raise Refused(["%s: %s is inside a plain value" % (path, last)])


def add(board, path, value):
    at = _walk(board, _split(path), path)
    if not isinstance(at, list):
        raise Refused(["%s: is no list, so nothing is added to it. Use set" % path])
    at.append(value)


def take(board, path):
    segs = _split(path)
    parent = _walk(board, segs[:-1], path)
    last = segs[-1]
    if isinstance(parent, list):
        del parent[_index(parent, last, path)]
    elif isinstance(parent, dict):
        if last not in parent:
            raise Refused(["%s: there is no %s" % (path, last)])
        del parent[last]
    else:
        raise Refused(["%s: %s is inside a plain value" % (path, last)])


# ---- reading and writing ----

def value_of(arg, stdin):
    """A value from the command line: JSON when it reads as JSON, else the text itself."""
    if arg == "-":
        arg = stdin()
        whole = True
    elif arg.startswith("@"):
        with open(arg[1:], "rb") as f:
            arg = f.read().decode("utf-8-sig")
        whole = True
    else:
        whole = False
    try:
        return json.loads(arg)
    except ValueError as e:
        # From the input or a file, something that starts as JSON and is not is a mistake, not text.
        if whole and arg.lstrip()[:1] in ("{", "["):
            raise Refused(["the value is not JSON: %s" % e])
        return arg.strip() if whole else arg


def save(board, path):
    """Check, stamp and write the board, whole or not at all."""
    board["version"] = VERSION
    board["written"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    board["planner"] = os.environ.get("HC_TERMINAL_ID") or None
    errs = check(board)
    if errs:
        raise Refused(errs)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    raw = (json.dumps(board, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    # A reader never sees half a file: written beside it, then put in its place in one step.
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".board-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def summary(board):
    """One line that counts what the board holds: what the answer's last line says too."""
    def many(n, one, more):
        return "%d %s" % (n, one if n == 1 else more)

    lanes = ["%s %s" % (l["letter"], l["state"]) for l in board["lanes"]]
    parts = [many(len(lanes), "lane", "lanes") + (": " + ", ".join(lanes) if lanes else "")]
    offers = [l["letter"] for l in board["offers"]]
    parts.append("%d on offer" % len(offers) + (": " + ", ".join(offers) if offers else ""))
    parts.append(many(len(board["asks"]), "question", "questions") + " of the planner's")
    waits = [w.get("lane") or w["tab"] for w in board["waits"]]
    parts.append(many(len(waits), "session waits", "sessions wait") + (": " + ", ".join(waits) if waits else ""))
    if board["could"]:
        parts.append(many(len(board["could"]), "other offer", "other offers"))
    if board["told"]:
        parts.append('%d told, waiting for "got it"' % len(board["told"]))
    return " · ".join(parts)


def out(text):
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def main(argv, stdin=None):
    stdin = stdin or (lambda: sys.stdin.buffer.read().decode("utf-8-sig"))
    path = board_path()
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    takes = {"check": (0, 0), "get": (0, 1), "set": (2, 99), "add": (2, 2), "del": (1, 1),
             "write": (0, 0), "fields": (0, 0)}
    if cmd in ("-h", "--help", "help", ""):
        out(__doc__.strip())
        return 0 if cmd else 2
    if cmd not in takes or not takes[cmd][0] <= len(args) <= takes[cmd][1] or (cmd == "set" and len(args) % 2):
        out("Not a command of board.py: %s\n\n%s" % (" ".join(argv), __doc__.strip()))
        return 2
    try:
        if cmd == "fields":
            out(FIELDS.rstrip())
            return 0
        if cmd == "write":
            board = value_of("-", stdin)
            if not isinstance(board, dict):
                raise Refused(["the input does not hold an object"])
            for k, v in empty().items():
                board.setdefault(k, v)
            save(board, path)
            out("Written: " + summary(board))
            return 0
        board = load(path)
        if cmd == "check":
            if not os.path.exists(path):
                out("There is no board: %s is not there." % path)
                return 0
            errs = check(board)
            if errs:
                raise Refused(errs)
            out("In order: " + summary(board))
            return 0
        if cmd == "get":
            part = get(board, args[0]) if args else board
            out(json.dumps(part, ensure_ascii=False, indent=2))
            return 0
        if cmd == "del":
            take(board, args[0])
        elif cmd == "add":
            add(board, args[0], value_of(args[1], stdin))
        else:
            for where, arg in zip(args[0::2], args[1::2]):
                put(board, where, value_of(arg, stdin))
        save(board, path)
        out("Written: " + summary(board))
        return 0
    except Refused as e:
        out("Refused, and the file is as it was:")
        for line in e.lines:
            out("  " + line)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
