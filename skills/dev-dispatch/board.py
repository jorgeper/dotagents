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
    python board.py pick <number> <words>         a lane on offer becomes a picked one, in one
                                                  change: <words> is what the person said
    python board.py write                         the whole file, read from the input
    python board.py fields                        what the file may hold

A path is names with dots between them: lanes.2.steps.0.done. In lanes and in offers a number is the
lane with that number. In any other list it counts from 0, and anything else is the item with that
id or terminal. A value is JSON when it reads as JSON (true, 3, {"number": 3, ...}) and plain text
when it does not (ended), so a lane given as a value is its number alone (3). A value of - is
read from the input, and @<file> from a file: the way to give anything with quotes in it. A value
that starts with = is the text after it, whatever it reads as: =12 is the text 12, not a number.

A lane's state set to another one drops what only the old one had (waits_for, needs): give the new
one's in the same set, as in  set lanes.2.state stopped lanes.2.needs "at the review: a finding".

A file of version 1, whose lanes have letters, is read as version 2, with numbers in their place.
The first change writes it so.

The file is $DEV_BOARD when that is set, for a try that must not touch the real one.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import json
import os
import re
import sys
import tempfile
import time

VERSION = 2
STATES = ("running", "waiting", "stopped", "ended")
BY = ("session", "releaser", "runner", "planner")
# So many lanes are on the board at most, the ones on offer included. More are there only when the
# person started them by name.
MOST_LANES = 5
# The field only one state has, which says what the lane waits for or needs.
STATE_FIELD = (("waits_for", "waiting"), ("needs", "stopped"))
# What an item of a list is found by in a path, and called in a message.
NAMED_BY = ("id", "terminal")
PARTS = ("lanes", "offers", "asks", "waits", "notes", "could", "told", "issues", "plan")
# The fields of each part, and of its steps, whose words may name a lane ("lane 2"). The plan is lines.
WORDS = (("lanes", ("waits_for", "needs", "note", "after")), ("offers", ("why", "after")),
         ("asks", ("story", "ask", "say")), ("waits", ("story", "ask")), ("notes", ("text",)),
         ("could", ("about", "text", "say")), ("plan", ()))
LANE_IN_WORDS = re.compile(r"\b[Ll]ane (\d+)\b")

FIELDS = """\
version   2. Written by this script.
written   when the file was last written, UTC. Written by this script.
planner   the planner's terminal ($HC_TERMINAL_ID), or null. Written by this script.

A lane is named by its number, and nothing else on the board has one. Where a field names a lane it
holds the number alone (2). In words it is always "lane 2", also in a list ("lane 2 and lane 3").

lanes     the lanes the person picked. Each:
  number    2. The lowest number no other lane has, among lanes and offers: the line this script
            prints after a change says which that is. The file has them in this order.
  repo      "street", or "all apps".
  title     a few words for the item, with no issue number.
  issues    [{"repo": "street", "number": 12}]. May be empty: an install has none.
  picked    the pick it came from:
    at        when, in this machine's time: "2026-12-22 21:40".
    words     what the person said: "1 and 2".
  steps     in the order they run, at least one. Each:
    name      "review", "fix", "land", "release 0.34.0", "install main: pasta", "stop for you".
    done      true once it was checked. Never because a report says so.
    by        "session", "releaser", "runner" or "planner": who runs it.
    given     true once it was sent to its session, its releaser or its runner. Left out before.
    after     what it waits for: a lane's number (1), or a few words. Left out when nothing.
  state     "running", "waiting", "stopped" or "ended".
  waits_for with "waiting": a lane's number, or a few words.
  needs     with "stopped": at what, and what it needs.
  note      a few words more, when there are any ("landed on the person's word").
  terminal  its session's address, when it has one.

offers    the lanes on offer and not picked. Each has number, repo, title, issues and steps as a
          lane has them, a step with its name, and by and after when they are known, and:
  why       one short sentence: why now.
  recommended  true or false.

asks      the planner's own questions, not answered yet. Each:
  id        a word of its own ("street-install").
  story     where things stand. Left out when there is no story to tell.
  ask       the decision.
  say       one or two answers, the likelier first, each a whole answer by itself.
  lanes     the numbers of the lanes that wait for the answer. May be empty.

waits     the sessions that wait on the person. Each:
  terminal  its address ("t7").
  space     the space its tab is in, as herdr-app ls has it.
  tab       its tab's name: where the person goes.
  lane      its lane's number. Left out for a session in no lane.
  issues    as for a lane.
  holds     what it holds, in a few words, for a session in no lane.
  story     where its item stands.
  ask       what it asks, one sentence, as the session asks it.

notes     what happened in a session and is only to know: nothing is asked and nothing could be
          said to the planner about it. Each:
  id        a word of its own ("count-port").
  text      what happened, one sentence.
  terminal, space, tab, lane, issues, holds
            which session it is about, as for waits. The first three are there together, or not at
            all once the session is gone: then its issues or holds say what it was.

could     what else the planner could be told to do: an offer that is no lane, an issue to file, one
          to start when five lanes are there.
          Each:
  id        a word of its own.
  about     what it is about, in a few words.
  text      what was noticed, or what is offered. Put an issue it names ("pasta #18") in issues
            too: this script does not check that one.
  say       the words that act on it: one. With none to give, it is no line of this part.

told      what the person was told that waits for their "got it". Each:
  id        a word of its own ("street-12").
  title     the item in a few words.
  issue     {"repo": "street", "number": 12}: where it is written.
  decided   how many things were decided on the way.
  left      how many of the review's findings were left alone. One of the two is more than 0.
  at        when it was first told, in this machine's time.

issues    every issue another part names, each once. One that is named and not here is refused. Each:
  repo      "street".
  number    12.
  title     the few words the issue has everywhere.

plan      what the planner means to offer or start next, and why: a list of sentences.
"""


def board_path():
    given = os.environ.get("DEV_BOARD")
    if given:
        return given
    return os.path.join(os.path.expanduser("~"), ".config", "dev", "board.json")


def empty():
    board = {"version": VERSION}
    board.update((part, []) for part in PARTS)
    return board


def load(path):
    """The board in the file, or an empty one when there is no file."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return empty()
    except OSError as e:
        raise Refused(["%s cannot be read: %s" % (path, e)])
    try:
        board = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e:
        raise Refused(["%s is not JSON: %s" % (path, e)])
    if not isinstance(board, dict):
        raise Refused(["%s does not hold an object" % path])
    return board


def each_text(board, change):
    """Put change(where, text) in the place of every text that may name a lane."""
    def one(at, k, where):
        if isinstance(at[k], str):
            at[k] = change(where, at[k])

    for part, keys in WORDS:
        items = board.get(part)
        for i, item in enumerate(items if isinstance(items, list) else []):
            if not isinstance(item, dict):
                one(items, i, "%s.%d" % (part, i))
                continue
            where = "%s.%s" % (part, _name(item, i))
            steps = item.get("steps")
            inside = [(item, where)] + [(step, "%s.steps.%d" % (where, n)) for n, step
                                        in enumerate(steps if isinstance(steps, list) else []) if isinstance(step, dict)]
            for at, w in inside:
                for k in keys:
                    if isinstance(at.get(k), list):
                        for n in range(len(at[k])):
                            one(at[k], n, "%s.%s.%d" % (w, k, n))
                    elif k in at:
                        one(at, k, "%s.%s" % (w, k))


# ---- a file from before lanes had numbers ----

OLD_LANE = re.compile(r"\b([Ll]ane) ([A-Z]{1,2})\b")
TO_SORT = "To sort: "


def upgrade(board):
    """A board of version 1 made one of version 2, in place. Gives the lanes' numbers by the letters
    they had, or None for a board that is not of version 1.

    The lanes that were picked get theirs first, then the ones on offer, each in its order."""
    if board.get("version") != 1:
        return None

    def items(at, key):
        v = at.get(key) if isinstance(at, dict) else None
        return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []

    now = {}
    every = items(board, "lanes") + items(board, "offers")
    for lane in every:
        if isinstance(lane.get("letter"), str):
            now.setdefault(lane["letter"], len(now) + 1)

    def number(v):
        return now.get(v, v) if isinstance(v, str) else v

    for lane in every:
        if "letter" in lane:
            # The number stands first, where the letter did.
            rest = dict(lane)
            lane.clear()
            lane["number"] = number(rest.pop("letter"))
            lane.update(rest)
        lane.pop("from", None)
        for at in [lane] + items(lane, "steps"):
            for k in ("waits_for", "after"):
                if k in at:
                    at[k] = number(at[k])
    for ask in items(board, "asks"):
        if isinstance(ask.get("lanes"), list):
            ask["lanes"] = [number(v) for v in ask["lanes"]]
    for wait in items(board, "waits"):
        if "lane" in wait:
            wait["lane"] = number(wait["lane"])
    for told in items(board, "told"):
        told.pop("lane", None)
    # With no words to act on it a line is no offer any more. Only the planner can tell whether it is a
    # session's: it is kept in the plan, and renumbered says to sort it.
    for offer in items(board, "could"):
        if "say" not in offer and isinstance(board.get("plan"), list):
            board["could"].remove(offer)
            board["plan"].append("%s%s: %s" % (TO_SORT, offer.get("about"), offer.get("text")))
    each_text(board, lambda where, text: OLD_LANE.sub(
        lambda m: "%s %s" % (m.group(1), now.get(m.group(2), m.group(2))), text))
    # An issue that only the goals named is named by nothing now.
    goals = [_issue_key(goal.get("issue")) for goal in items(board, "goals")]
    for gone in ("goals", "last_letter"):
        board.pop(gone, None)
    board.setdefault("notes", [])
    named = [_issue_key(issue) for _, issue in _named_issues(board)]
    for issue in items(board, "issues"):
        if _issue_key(issue) in goals and _issue_key(issue) not in named:
            board["issues"].remove(issue)
    board["version"] = VERSION
    return now


def renumbered(now, board):
    """What to say of a file whose lanes had letters."""
    lines = ["Its lanes had letters, and have numbers now: %s. Tell the person once. Where its words "
             "still name a lane by its letter, put them right, but for what the person said (picked)."
             % (", ".join("%s is lane %d" % pair for pair in now.items()) or "it held none")]
    left = sum(line.startswith(TO_SORT) for line in board["plan"])
    if left:
        lines.append('Lines of plan that start with "%s": %d. They were noticed and had no words to act on '
                     "them. Make each a note of its session, or an offer in could with its words, and take "
                     "it out of plan, before the answer." % (TO_SORT.strip(), left))
    return "\n".join(lines)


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


def _whole(v, least):
    # bool is an int in Python, and true is no number.
    return isinstance(v, int) and not isinstance(v, bool) and v >= least


def _count(errs, where, v):
    if not _whole(v, 0):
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
    if "number" in v and not _whole(v["number"], 1):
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


def _lane_or_words(errs, where, v):
    # A number is a lane. The same number as text would be drawn as words, and followed by nobody.
    if not _whole(v, 1) and (not isinstance(v, str) or not v.strip() or v.strip().isdigit()):
        errs.append("%s: must be a lane's number (2, not \"2\"), or a few words" % where)


def _lane_number(errs, where, v, known):
    if not _whole(v, 1):
        errs.append("%s: must be a lane's number" % where)
    known(where, v)


def _session(errs, where, d, known):
    """What says which session an entry is about."""
    for k in ("terminal", "space", "tab", "holds"):
        if k in d:
            _text(errs, "%s.%s" % (where, k), d[k])
    if "issues" in d:
        _issues(errs, where + ".issues", d["issues"])
    if "lane" in d:
        _lane_number(errs, where + ".lane", d["lane"], known)


def _lane(errs, where, lane, offered):
    needed = ("number", "repo", "title", "issues", "steps")
    if offered:
        needed += ("why", "recommended")
        optional = ()
    else:
        needed += ("picked", "state")
        optional = ("waits_for", "needs", "note", "terminal")
    if not _keys(errs, where, lane, needed, optional):
        return
    if "number" in lane and not _whole(lane["number"], 1):
        errs.append("%s.number: must be a lane's number, 1 or more" % where)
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
            _lane_or_words(errs, w + ".after", step["after"])
    if offered:
        _text(errs, where + ".why", lane.get("why"), optional="why" not in lane)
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
    for k, when in STATE_FIELD:
        if k in lane:
            (_lane_or_words if k == "waits_for" else _text)(errs, "%s.%s" % (where, k), lane[k])
            if state in STATES and state != when:
                errs.append("%s.%s: is for a lane that is %s, and this one is %s" % (where, k, when, state))
        elif state == when:
            errs.append("%s: a lane that is %s says %s" % (where, when, k))
    for k in ("note", "terminal"):
        if k in lane:
            _text(errs, "%s.%s" % (where, k), lane[k])


def check(board):
    """Every reason the board is not in order, as lines. An empty list when it is."""
    errs = []
    if not _keys(errs, "the board", board, ("version",) + PARTS, ("written", "planner")):
        return errs
    if board.get("version") != VERSION:
        errs.append("version: must be %d" % VERSION)
    got = {k: _list(errs, k, board.get(k, [])) for k in PARTS}

    for i, lane in enumerate(got["lanes"]):
        _lane(errs, "lanes.%s" % _name(lane, i), lane, offered=False)
    for i, lane in enumerate(got["offers"]):
        _lane(errs, "offers.%s" % _name(lane, i), lane, offered=True)
    numbers = set()
    for number in _numbers(board):
        if number in numbers:
            errs.append("lanes and offers: number %d is there twice" % number)
        numbers.add(number)

    def known(where, number):
        if _whole(number, 1) and number not in numbers:
            errs.append("%s: there is no lane %d" % (where, number))

    for part in ("lanes", "offers"):
        for i, lane in enumerate(got[part]):
            if not isinstance(lane, dict):
                continue
            w = "%s.%s" % (part, _name(lane, i))
            steps = lane.get("steps") if isinstance(lane.get("steps"), list) else []
            for where, v in [(w + ".waits_for", lane.get("waits_for"))] + [
                    ("%s.steps.%d.after" % (w, n), step.get("after")) for n, step in enumerate(steps) if isinstance(step, dict)]:
                known(where, v)
                if _whole(v, 1) and v == lane.get("number"):
                    errs.append("%s: a lane does not wait for itself" % where)

    # A number is used again: words that still said it would then be about another lane.
    def named(where, text):
        for number in LANE_IN_WORDS.findall(text):
            if int(number) not in numbers:
                errs.append("%s: says lane %s, which is not there. Name its item, or take the line out" % (where, number))
        return text

    each_text(board, named)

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
        for number in _list(errs, w + ".lanes", ask.get("lanes", [])):
            _lane_number(errs, w + ".lanes", number, known)
    _ids(errs, "asks", got["asks"], "id")

    for i, wait in enumerate(got["waits"]):
        w = "waits.%s" % _name(wait, i)
        if not _keys(errs, w, wait, ("terminal", "space", "tab", "issues", "story", "ask"), ("lane", "holds")):
            continue
        for k in ("story", "ask"):
            if k in wait:
                _text(errs, "%s.%s" % (w, k), wait[k])
        _session(errs, w, wait, known)
    _ids(errs, "waits", got["waits"], "terminal")

    for i, note in enumerate(got["notes"]):
        w = "notes.%s" % _name(note, i)
        if not _keys(errs, w, note, ("id", "text"), ("terminal", "space", "tab", "lane", "issues", "holds")):
            continue
        for k in ("id", "text"):
            if k in note:
                _text(errs, "%s.%s" % (w, k), note[k])
        _session(errs, w, note, known)
        if 0 < sum(k in note for k in ("terminal", "space", "tab")) < 3:
            errs.append("%s: terminal, space and tab are there together, or not at all" % w)
        if not (note.get("terminal") or note.get("issues") or note.get("holds")):
            errs.append("%s: says of no session: give its terminal, space and tab, or its issues or holds once it is gone" % w)
    _ids(errs, "notes", got["notes"], "id")

    for i, offer in enumerate(got["could"]):
        w = "could.%s" % _name(offer, i)
        if not _keys(errs, w, offer, ("id", "about", "text", "say")):
            continue
        for k in ("id", "about", "text"):
            if k in offer:
                _text(errs, "%s.%s" % (w, k), offer[k])
        if "say" in offer:
            _say(errs, w + ".say", offer["say"], 1)
    _ids(errs, "could", got["could"], "id")

    for i, told in enumerate(got["told"]):
        w = "told.%s" % _name(told, i)
        if not _keys(errs, w, told, ("id", "title", "issue", "decided", "left", "at")):
            continue
        for k in ("id", "title", "at"):
            if k in told:
                _text(errs, "%s.%s" % (w, k), told[k])
        if "issue" in told:
            _issue(errs, w + ".issue", told["issue"])
        counts = [_count(errs, "%s.%s" % (w, k), told[k]) for k in ("decided", "left") if k in told]
        if len(counts) == 2 and all(counts) and told["decided"] + told["left"] == 0:
            errs.append("%s: nothing was decided and nothing left alone, so there is nothing to tell" % w)
    _ids(errs, "told", got["told"], "id")

    seen = set()
    for i, issue in enumerate(got["issues"]):
        w = "issues.%d" % i
        if not _keys(errs, w, issue, ("repo", "number", "title")):
            continue
        _issue(errs, w, {k: issue[k] for k in ("repo", "number") if k in issue})
        _text(errs, w + ".title", issue.get("title"), optional="title" not in issue)
        key = _issue_key(issue)
        if key in seen:
            errs.append("issues: %s #%s is there twice" % key)
        if key:
            seen.add(key)
    for where, issue in _named_issues(got):
        key = _issue_key(issue)
        if key and key not in seen:
            errs.append("%s: names %s #%d, which is not in issues. Add it there first, with its title" % ((where,) + key))

    for i, line in enumerate(got["plan"]):
        _text(errs, "plan.%d" % i, line)
    for k in ("written", "planner"):
        if board.get(k) is not None:
            _text(errs, k, board[k])
    return errs


def _numbers(board):
    """The number of every lane on the board, picked or on offer."""
    found = []
    for part in ("lanes", "offers"):
        items = board.get(part)
        found += [item.get("number") for item in items if isinstance(item, dict)] if isinstance(items, list) else []
    return [n for n in found if _whole(n, 1)]


def next_number(board):
    """The lowest number no lane has."""
    taken = set(_numbers(board))
    n = 1
    while n in taken:
        n += 1
    return n


def _issue_key(issue):
    """An issue as (repo, number), or None when it is not a whole one."""
    if isinstance(issue, dict) and isinstance(issue.get("repo"), str) and _whole(issue.get("number"), 1):
        return (issue["repo"], issue["number"])
    return None


def _named_issues(got):
    """Every issue a part other than issues names, with where."""
    def part_of(part):
        return enumerate(got[part] if isinstance(got.get(part), list) else [])

    for part in ("lanes", "offers", "waits", "notes"):
        for i, item in part_of(part):
            if isinstance(item, dict) and isinstance(item.get("issues"), list):
                for issue in item["issues"]:
                    yield "%s.%s" % (part, _name(item, i)), issue
    for i, item in part_of("told"):
        if isinstance(item, dict):
            yield "told.%s" % _name(item, i), item.get("issue")


def _name(item, i):
    """What an item is called in a message: its number, id or terminal, else its place."""
    if isinstance(item, dict):
        if _whole(item.get("number"), 1):
            return str(item["number"])
        for key in NAMED_BY:
            if isinstance(item.get(key), str) and item[key]:
                return item[key]
    return str(i)


# ---- paths ----

def _numbered(items, number):
    """Where in a list of lanes the ones with that number are."""
    return [i for i, item in enumerate(items) if isinstance(item, dict) and str(item.get("number")) == str(number)]


def _index(items, seg, path, lanes):
    """Where in a list the item is that a path names. `lanes`: the list is one of lanes."""
    if lanes:
        hits = _numbered(items, seg)
        if len(hits) != 1:
            raise Refused(["%s: there is %s %s there. A lane is found by its number" % (path, "no lane" if not hits else "more than one lane", seg)])
        return hits[0]
    if re.match(r"^\d+$", seg):
        i = int(seg)
        if i >= len(items):
            raise Refused(["%s: there is no %s in a list of %d (counted from 0)" % (path, seg, len(items))])
        return i
    hits = [i for i, item in enumerate(items)
            if isinstance(item, dict) and any(item.get(k) == seg for k in NAMED_BY)]
    if len(hits) != 1:
        raise Refused(["%s: %s there is called %s" % (path, "nothing" if not hits else "more than one thing", seg)])
    return hits[0]


def _of_lanes(board, at):
    return at is board.get("lanes") or at is board.get("offers")


def _walk(board, segs, path):
    at = board
    for seg in segs:
        if isinstance(at, list):
            at = at[_index(at, seg, path, _of_lanes(board, at))]
        elif isinstance(at, dict):
            if seg not in at:
                raise Refused(["%s: there is no %s" % (path, seg)])
            at = at[seg]
        else:
            raise Refused(["%s: %s is inside a plain value" % (path, seg)])
    return at


def _split(path):
    segs = path.split(".")
    if not path or any(not s for s in segs):
        raise Refused(["'%s' is no path: names with dots between them, as in lanes.2.state" % path])
    return segs


def get(board, path):
    return _walk(board, _split(path), path)


def put(board, path, value):
    segs = _split(path)
    parent = _walk(board, segs[:-1], path)
    last = segs[-1]
    if isinstance(parent, list):
        parent[_index(parent, last, path, _of_lanes(board, parent))] = value
    elif isinstance(parent, dict):
        parent[last] = value
        if last == "state":
            for k, when in STATE_FIELD:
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
        del parent[_index(parent, last, path, _of_lanes(board, parent))]
    elif isinstance(parent, dict):
        if last not in parent:
            raise Refused(["%s: there is no %s" % (path, last)])
        del parent[last]
    else:
        raise Refused(["%s: %s is inside a plain value" % (path, last)])


def pick(board, number, words, at):
    """The lane on offer with that number becomes a picked one, with the person's words."""
    offers = board.get("offers")
    hits = _numbered(offers, number) if isinstance(offers, list) else []
    if len(hits) != 1 or not isinstance(board.get("lanes"), list):
        raise Refused(["there is no lane %s on offer" % number])
    offer = offers.pop(hits[0])
    lane = {k: offer[k] for k in ("number", "repo", "title", "issues") if k in offer}
    lane["picked"] = {"at": at, "words": words}
    lane["steps"] = []
    for step in offer.get("steps") or []:
        if isinstance(step, dict):
            new = {"name": step.get("name"), "done": False, "by": step.get("by", "session")}
            if "after" in step:
                new["after"] = step["after"]
            lane["steps"].append(new)
    lane["state"] = "running"
    board["lanes"].append(lane)


# ---- reading and writing ----

def value_of(arg, stdin):
    """A value from the command line: JSON when it reads as JSON, else the text itself."""
    if arg.startswith("="):
        return arg[1:]
    read = arg == "-" or arg.startswith("@")
    if arg == "-":
        arg = stdin()
    elif read:
        try:
            with open(arg[1:], "rb") as f:
                arg = f.read().decode("utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            raise Refused(["%s cannot be read: %s" % (arg[1:], e),
                           "For text that starts with @, put = before it: =%s" % arg])
    try:
        return json.loads(arg)
    except ValueError as e:
        # From the input or a file, something that starts as JSON and is not is a mistake, not text.
        if read and arg.lstrip()[:1] in ("{", "["):
            raise Refused(["the value is not JSON: %s" % e])
        return arg.strip() if read else arg


def save(board, path):
    """Check, stamp and write the board, whole or not at all."""
    board["version"] = VERSION
    board["written"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    board["planner"] = os.environ.get("HC_TERMINAL_ID") or None
    errs = check(board)
    if errs:
        raise Refused(errs)
    for part in ("lanes", "offers"):
        board[part].sort(key=lambda lane: lane["number"])
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    raw = (json.dumps(board, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    # A reader never sees half a file: written beside it, then put in its place in one step.
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".board-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        _replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _replace(tmp, path, tries=20, wait=0.1):
    """Put the new file in place. On Windows that fails while a reader has the old one open: try
    again for a couple of seconds, then refuse."""
    for left in range(tries - 1, -1, -1):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as e:
            if not left:
                raise Refused(["%s could not be written, something holds it open: %s" % (path, e)])
            time.sleep(wait)


def summary(board):
    """One line that counts what the board holds: what the answer's last line says too."""
    def many(n, one, more):
        return "%d %s" % (n, one if n == 1 else more)

    lanes = ["%d %s" % (l["number"], l["state"]) for l in board["lanes"]]
    parts = [many(len(lanes), "lane", "lanes") + (": " + ", ".join(lanes) if lanes else "")]
    offers = [str(l["number"]) for l in board["offers"]]
    parts.append("%d on offer" % len(offers) + (": " + ", ".join(offers) if offers else ""))
    parts.append(many(len(board["asks"]), "question", "questions") + " of the planner's")
    waits = ["lane %d" % w["lane"] if "lane" in w else ("%s #%d" % (w["issues"][0]["repo"], w["issues"][0]["number"]) if w["issues"] else w["tab"])
             for w in board["waits"]]
    parts.append(many(len(waits), "session waits", "sessions wait") + (": " + ", ".join(waits) if waits else ""))
    if board["could"]:
        parts.append(many(len(board["could"]), "other offer", "other offers"))
    if board["told"]:
        parts.append('%d told, waiting for "got it"' % len(board["told"]))
    if board["notes"]:
        parts.append("%d only to know" % len(board["notes"]))
    parts.append("the next lane is %d" % next_number(board))
    if len(lanes) + len(offers) >= MOST_LANES:
        parts.append("offer no more lanes: %d are on the board" % (len(lanes) + len(offers)))
    return " · ".join(parts)


def said(done, board, now):
    """What a command says at its end. `now`: upgrade's, for a file whose lanes had letters."""
    out(done + ": " + summary(board))
    if now is not None:
        out(renumbered(now, board))


def out(text):
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def main(argv, stdin=None):
    stdin = stdin or (lambda: sys.stdin.buffer.read().decode("utf-8-sig"))
    path = board_path()
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    takes = {"check": (0, 0), "get": (0, 1), "set": (2, None), "add": (2, 2), "del": (1, 1), "pick": (2, 2),
             "write": (0, 0), "fields": (0, 0)}
    if cmd in ("-h", "--help", "help", ""):
        out(__doc__.strip())
        return 0 if cmd else 2
    least, most = takes.get(cmd, (0, 0))
    if cmd not in takes or len(args) < least or (most is not None and len(args) > most) or (cmd == "set" and len(args) % 2):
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
            now = upgrade(board)
            for k, v in empty().items():
                board.setdefault(k, v)
            save(board, path)
            said("Written", board, now)
            return 0
        board = load(path)
        now = upgrade(board)
        if cmd == "check":
            if not os.path.exists(path):
                out("There is no board: %s is not there." % path)
                return 0
            errs = check(board)
            if errs:
                raise Refused(errs)
            said("In order", board, now)
            return 0
        if cmd == "get":
            part = get(board, args[0]) if args else board
            out(json.dumps(part, ensure_ascii=False, indent=2))
            return 0
        if cmd == "del":
            take(board, args[0])
        elif cmd == "pick":
            pick(board, args[0], args[1], time.strftime("%Y-%m-%d %H:%M"))
        elif cmd == "add":
            add(board, args[0], value_of(args[1], stdin))
        else:
            for where, arg in zip(args[0::2], args[1::2]):
                put(board, where, value_of(arg, stdin))
        save(board, path)
        said("Written", board, now)
        return 0
    except Refused as e:
        out("Refused, and the file is as it was:")
        for line in e.lines:
            out("  " + line)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
