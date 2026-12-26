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
    python board.py set --if <path>=<value> ... --del <path> ... [<path> <value> ...]
                                                  before the paths of a set: --if makes the change only
                                                  when that value is at the path now (<path>= when nothing
                                                  is to be there). Else nothing is changed, and the status
                                                  is 3. --del takes away what is at a path, in the same
                                                  change
    python board.py add <path> <value>            add a value to the list at a path
    python board.py del <path>                    take away what is at a path
    python board.py left                          all that is left, in order: what "go" starts, what
                                                  else can start, and why the others have to wait
    python board.py go <words>                    what the person picked, in the words a page sends
                                                  or they type, as one change: the lanes start
    python board.py pick <lane> <words>           one lane that is left starts, by its number or its
                                                  id: <words> is what the person said
    python board.py runs <lane> <words>           what one lane runs on, as the person said it: "up" for
                                                  "crank it up", "on Fable", "at extra high", "on Fable
                                                  at high", "light", "usual" or "hard", and "as the
                                                  rule says", which takes back what they said before
    python board.py runs                          every lane that is left is put in line with what the
                                                  person set for each kind of agent (models.py)
    python board.py argv <lane>                   what Claude Code is started with for a lane's session
    python board.py would <goal> [<words>]        what a run of a goal would be, and what is missing for
                                                  one. It changes nothing
    python board.py run <goal> <words>            a swarm runs the goal from now on, as the person said it:
                                                  "the end", "each item", "the end, and at match marks",
                                                  "releases included". Said of a goal that runs, it changes
                                                  what the lanes that start after it do
    python board.py hold <goal>                   nothing new starts for a goal that runs
    python board.py on <goal>                     it is filled again
    python board.py back <goal>                   the goal is manual again: each free place waits for "go"
    python board.py night <goal> <lanes> <until>  these lanes of a goal, by their ids with commas between
                                                  them, start by themselves until then ("2026-03-10 07:00"),
                                                  and each stops for the person. swarm.py night does it, which
                                                  also looks at the goal and the repos. back ends it
    python board.py in <lane>                     a lane that came under a goal after its run began is in
                                                  the run from now on
    python board.py over <lane>                   a lane of a run whose session is gone or stuck gets a new
                                                  one in its worktree, at the program's next round
    python board.py fill [--week <percent>]       every lane that a run starts by itself starts. --week: how
                                                  much of the week's limit is used, and past the line
                                                  nothing starts. would takes it too. A goal of which
                                                  one cannot start is left out and said, with why
    python board.py write                         the whole file, read from the input
    python board.py fields                        what the file may hold

<goal> is a goal's short name, always in quotes, since it may have two words: board.py hold "match day"

The words of go:  go  ·  go 1 and 3  ·  three at once  ·  go: rows, views anyway. Three at once.
Two more turn what a swarm may take:  two for the swarm  ·  stop at 80%
The last is what a page sends: the lanes by their ids, and the dial beside them. "anyway" is the
person's word for a lane that would collide. Any other words are the planner's to take up, with set
and pick.

A path is names with dots between them: lanes.2.steps.0.done. In lanes and in left a number is the
lane with that number, and a word the lane with that id. In any other list a number counts from 0,
and anything else is the item with that id, terminal or name. A value is JSON when it reads as JSON (true, 3, {"number": 3, ...}) and plain text
when it does not (ended), so a lane given as a value is its number alone (3). A value of - is
read from the input, and @<file> from a file: the way to give anything with quotes in it. A value
that starts with = is the text after it, whatever it reads as: =12 is the text 12, not a number.

A lane's state set to another one drops what only the old one had (waits_for, needs): give the new
one's in the same set, as in  set lanes.2.state stopped lanes.2.needs "at the review: a finding".
Any state but stopped takes a lane off hold as well.

What follows from the plan is worked out here and nowhere else: what can start, how many places are
free and which lanes are up to the cut-off (work_out), and every lane's number (settle). So is what
each lane runs on (by_rule), from the settings that models.py keeps, which stands beside this script.

A goal that a swarm runs has places of its own (dial.swarm), beside the ones that wait for the person's
"go" (dial.lanes). What a run starts by itself is worked out in work_out too (auto), and fill starts it.
The program that fills a run's places (swarm.py, beside this script) writes the file as well, so a change
is made under a lock: the file beside it that ends in .lock. What the program decides, it decides from what
it read before, so each of its changes is a set with --if: a lane that someone changed in between is left
as they wrote it.

A file of version 1 or 2 is read as version 3. The first change writes it so.

The file is $DEV_BOARD when that is set, for a try that must not touch the real one.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import json
import os
import re
import sys
import tempfile
import time

# branches.py and models.py stand beside this script, in a folder that is installed as it is: nothing is written there.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branches  # noqa: E402
import models  # noqa: E402

VERSION = 3
STATES = ("running", "waiting", "stopped", "ended")
BY = ("session", "releaser", "runner", "planner", "walker")
# How many lanes run at once: the least, the usual and the most the dial takes.
LEAST, USUAL, MOST = 1, 3, 8
AT_ONCE = ("one", "two", "three", "four", "five", "six", "seven", "eight")
# What the swarms may take when the person has not said: so many lanes at once, and nothing new once so
# many percent of the week's limit are used.
USUAL_SWARM, USUAL_WEEK = 2, 70
# What the person sees of a goal that a swarm runs before an item lands, and what a run does besides landing.
STOPS = ("each item", "the end")
INCLUDED = ("landing only", "releases", "releases and installs")
# The lines of the checklist that says whether a goal is ready for a swarm, in their order. The last is
# said when the run is started, and the script writes it.
LINES = ("after", "done-when", "not-included", "decided", "plan", "proven", "how")
LINE_SAYS = {"after": "What I am after", "done-when": "Done when", "not-included": "Not included", "decided": "Decided ahead",
             "plan": "The plan", "proven": "An agent can use it", "how": "How it runs"}
# The steps of an item's lane in a run: with a stop at each item, and with only the end.
EACH_ITEM = ("start", "review", "fix", "stop for you")
THE_END = ("start", "review by another", "fix", "land")
# The fields of a goal that only one a swarm runs has.
OF_A_RUN = ("stops", "stops_at", "included", "held", "since", "walked")
# What started a lane that the person did not pick: a goal's run, or a night on a goal.
BY_ITSELF = ("run", "night")
# A time of a night, in this machine's time: two of them are compared as text.
A_TIME = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01]) (?:[01]\d|2[0-3]):[0-5]\d$")
# So many answers a question of the planner's offers at most: as many as there are goals to suggest.
MOST_ANSWERS = 3
# Who says what a lane runs on: the rule of its kind of agent, or the person for this lane alone.
BY_RULE = ("picked", "always")
BY_PERSON = ("named", "cranked")
# The field only one state has, which says what the lane waits for or needs.
STATE_FIELD = (("waits_for", "waiting"), ("needs", "stopped"))
# What an item of a list is found by in a path, and called in a message.
NAMED_BY = ("id", "terminal", "name")
PARTS = ("goals", "lanes", "left", "asks", "waits", "notes", "could", "told", "issues", "plan")
# What a lane is called when it has no number: one word, not a number, and none that means something
# in the words of go.
LANE_ID = re.compile(r"^(?!(?:all|and|anyway)$)(?=[a-z0-9-]*[a-z])[a-z0-9][a-z0-9-]*$")
# The lists of a lane whose entries name other lanes.
TIES = ("needs_first", "collides_with")
# The fields of each part, of its steps and of its ties, whose words may name a lane ("lane 2"). The
# plan is lines. "offers" is what a file of an older form has in the place of left (upgrade).
WORDS = (("lanes", ("waits_for", "needs", "note", "after", "both")), ("left", ("after", "why", "what", "both")), ("offers", ("after",)),
         ("asks", ("story", "ask", "say")), ("waits", ("story", "ask")), ("notes", ("text",)),
         ("could", ("about", "text", "say")), ("plan", ()))
LANE_IN_WORDS = re.compile(r"\b[Ll]ane (\d+)\b")

FIELDS = """\
version   3. Written by this script.
written   when the file was last written, UTC. Written by this script.
planner   the planner's terminal ($HC_TERMINAL_ID), or null. Written by this script.

A lane that was picked is named by its number, and nothing but a lane has one. Where a field names such
a lane it holds the number alone (2). In words it is always "lane 2", also in a list ("lane
2 and lane 3"). A lane that is left is named by its id where a field takes one, and in words by what it
is: its number is not its own until it starts.

dial      how much may run at once. An object, so that a limit of another kind can stand beside:
  lanes     how many lanes wait for the person's "go" at once: 1 to 8. 3 is the usual one.
  swarm     how many lanes the swarms run at once, beside those: 1 to 8. Left out: 2.
  week      the line on the week: a swarm starts nothing new once so many percent of the week's limit
            are used. 1 to 100. Left out: 70.

goals     the goals that are now, in their order, as many as there are. Each:
  name      its short name ("search").
  issue     {"repo": "pasta", "number": 12}. How far it is stands on GitHub, and not here.
  ready     the checklist that says whether it is ready for a swarm: a line each, in this order. Left
            out until someone looked. Each:
    line      "after", "done-when", "not-included", "decided", "plan", "proven" or "how".
    holds     true or false.
    says      what is there, or what is missing, in a few words.
  run       "swarm" once a swarm runs it: its free places are filled with no "go". Left out for a manual
            goal. Written by this script (run, back), with the five that follow.
  stops     with run: what the person sees before an item lands, "each item" or "the end".
  stops_at  with "the end": the ids of the lanes that stop for the person all the same. Left out when none.
  included  with run: what the run does besides landing: "landing only", "releases" or "releases and installs".
  held      true while the person holds the run: nothing new starts for it. Left out otherwise.
  since     with run: when the run began, in this machine's time.
  walked    true once the walkthrough of the run was started: all of its plan was done. Written by this
            script (fill), and taken off when a lane is taken in after it, so that another one follows.
  night     while a goal is run for one night, with no run beside it. Written by this script (night), and taken
            off (fill) once none of the lanes it names is left, or its time is over, or by back. It holds:
    lanes     the ids of the lanes it starts by itself, and of no other: the list the person said yes to.
    until     nothing of it starts from then on, in this machine's time: "2026-03-10 07:00".
    since     when it began.
  landed    the issues that the run landed without the person, each as in issues. Left out when none.

lanes     the lanes the person picked. Each:
  number    2. Its own from its start to its end: this script gives it. The file has them in this order.
  id        a word of its own, which it keeps ("rows"): small letters, digits and hyphens. A walkthrough's
            is walk- and its goal's name in small letters, with a hyphen for what is no letter from a to z
            and no digit ("walk-match-day"), or the number of the goal's issue when nothing is left of the
            name. When that one is taken, a number follows ("walk-search-2"). Written by this script (fill).
  goal      the short name of the goal it serves. Left out when it serves none. One that is not in
            goals is outside what the person is on.
  repo      "street", or "all apps".
  title     a few words for the item, with no issue number.
  issues    [{"repo": "street", "number": 12}]. May be empty: an install has none. An issue stands in one
            lane at a time, of those that have not ended: only the walkthrough's has the goal's own.
  how_hard  how hard its issue says the work is (dev-issues, "How hard it is"). Left out when it does not
            say: the work is then usual. Of several issues the hardest, with one that does not say as usual.
    how       "light", "usual" or "hard".
    why       the issue's reason, in its words ("nobody knows the cause yet"). Left out, or null, when it has none.
  runs      what its session runs on. Written by this script. Once the lane is picked it stays as it is:
            its session is opened on it. Left out for a lane that the planner does itself, and for a picked
            one whose session was there already or is not Claude Code's.
    model     by its word in models.json ("opus"), or the whole id of one that is not listed there.
    effort    "low", "medium", "high", "xhigh" or "max".
    by        who says so: "picked", from how hard the work is; "always", its kind of agent is fixed on it;
              "named", the person said it for this lane; "cranked", they said "crank it up".
  collides_with
            the lanes the person ran it beside anyway, as for a lane that is left. Left out when none.
  picked    the pick it came from:
    at        when, in this machine's time: "2026-12-22 21:40".
    words     what the person said: "1 and 2". For one a run started, their word for the run.
    by        "run" for a lane that a run started by itself: it takes one of the swarm's places, also once
              its goal is manual again. "night" for one that a night started: the same, but it takes no
              place while it is "stopped". Left out for one the person picked.
  steps     in the order they run, at least one. Each:
    name      "review", "fix", "land", "release 0.34.0", "install main: pasta", "stop for you".
    done      true once it was checked. Never because a report says so.
    by        "session", "releaser", "runner" or "planner": who runs it. "walker" for the walkthrough
              at the end of a run, whose lane this script makes (fill).
    given     true once it was sent to its session, its releaser or its runner. Left out before.
    after     what it waits for: a lane's number (1), or a few words. Left out when nothing.
  state     "running", "waiting", "stopped" or "ended". All but "ended" are under way, and take a place,
            but for one that is on hold, and one a night started that is "stopped".
  waits_for with "waiting": a lane's number, or a few words.
  needs     with "stopped": at what, and what it needs.
  on_hold   true once the person put a lane that is "stopped" on hold: it takes no place, and its session
            is not counted among those that wait, nor a question in asks that names no other lane.
            All else of it stays, its entry in waits too, and other lanes still wait for it. Left out
            otherwise.
  note      a few words more, when there are any ("landed on the person's word").
  terminal  its session's address, when it has one. No other lane that has not ended has the same.
  again     how often its session was started over, after it ended without a word. Left
            out before. After one such time the lane stops for the person.

left      all that is left to do in the goals that are now, and not picked, in order: goal after goal,
          and in a goal as its plan has them. Each has id, goal, repo, title, issues, how_hard, runs and
          steps as a lane has them, a step with its name, and by and after when they are known, and:
  goal      one of goals. Left out for a lane that serves none of them: it comes after the others.
  number    written by this script, for a lane up to the cut-off and for no other: "go" starts it.
  later     true for a lane that came under a goal after its run began: the run does not start it until
            the person says to take it in. Left out otherwise, and it means nothing in a manual goal.
  needs_first
            what has to land or happen before it, which nobody can overrule. Left out when nothing. Each
            has one of these two:
    lane      a lane's id. One that needs all above it in the plan has an entry for each.
    what      a few words, for what is no lane here ("the release of Tofu 0.35.0"). Taken out once it
              happened. "the search goal is on main" holds a release or an install of a goal that is
              on a branch of its own: swarm.py writes and takes it out for a goal that runs.
    why       a few words on why, when they help ("its date box is new in that release").
  collides_with
            the lanes it would collide with, which the person may overrule. Left out when none. Each:
    lane      a lane's id. Of two that collide, the later one says it, and the other does not. When the
              later one is started first, this script turns that around.
    both      what both change: "both change the shell".
    anyway    true once the person said to run it anyway. Left out before.

asks      the planner's own questions, not answered yet. Each:
  id        a word of its own ("street-install").
  story     where things stand. Left out when there is no story to tell.
  ask       the decision.
  say       one to three answers, the likelier first, each a whole answer by itself.
  lanes     the lanes that wait for the answer: the number of one that was picked, the id of one
            that is left. May be empty.

waits     the sessions that wait on the person, and those of the lanes on hold, which are not counted. Each:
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

could     what else the planner could be told to do: an offer that is no lane, an issue to file.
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

plan      what the planner means to do next that no other part says, and what the person said about
          it ("no goal today"): a list of sentences.
"""


def board_path():
    given = os.environ.get("DEV_BOARD")
    if given:
        return given
    return os.path.join(os.path.expanduser("~"), ".config", "dev", "board.json")


def empty():
    board = {"version": VERSION, "dial": {"lanes": USUAL}}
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
        listed = board.get(part)
        for i, item in enumerate(listed if isinstance(listed, list) else []):
            if not isinstance(item, dict):
                one(listed, i, "%s.%d" % (part, i))
                continue
            where = "%s.%s" % (part, _name(item, i))
            inside = [(item, where)]
            for key in ("steps",) + TIES:
                inside += [(x, "%s.%s.%d" % (where, key, n)) for n, x
                           in enumerate(item[key] if isinstance(item.get(key), list) else []) if isinstance(x, dict)]
            for at, w in inside:
                for k in keys:
                    if isinstance(at.get(k), list):
                        for n in range(len(at[k])):
                            one(at[k], n, "%s.%s.%d" % (w, k, n))
                    elif k in at:
                        one(at, k, "%s.%s" % (w, k))


# ---- a file of an older form ----

OLD_LANE = re.compile(r"\b([Ll]ane) ([A-Z]{1,2})\b")
TO_SORT = "To sort: "


def _objects(at, key):
    """The objects in a list, whatever else stands there."""
    v = at.get(key) if isinstance(at, dict) else None
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def upgrade(board):
    """A board of version 1 or 2 made one of version 3, in place. Gives what its lanes were called, and
    which ones "go" started then, or None for a board of any other version:
    {"picked": {letter: number}, "left": {id: number or letter}, "go": [id]}."""
    if board.get("version") not in (1, 2):
        return None
    recommended = [lane for lane in _objects(board, "offers") if lane.get("recommended") is True]
    letters = _numbers_for_letters(board) if board["version"] == 1 else {}
    was = {number: letter for letter, number in letters.items()}
    offered = _all_that_is_left(board)
    return {"picked": {letter: n for letter, n in letters.items() if n not in offered.values()},
            "left": {lane: was.get(n, n) for lane, n in offered.items()},
            "go": [lane["id"] for lane in recommended]}


def _numbers_for_letters(board):
    """Version 1 made version 2: a number for each lane's letter. Gives which is which.

    The lanes that were picked get theirs first, then the ones on offer, each in its order."""
    now = {}
    every = _objects(board, "lanes") + _objects(board, "offers")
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
        for at in [lane] + _objects(lane, "steps"):
            for k in ("waits_for", "after"):
                if k in at:
                    at[k] = number(at[k])
    for ask in _objects(board, "asks"):
        if isinstance(ask.get("lanes"), list):
            ask["lanes"] = [number(v) for v in ask["lanes"]]
    for wait in _objects(board, "waits"):
        if "lane" in wait:
            wait["lane"] = number(wait["lane"])
    for told in _objects(board, "told"):
        told.pop("lane", None)
    # With no words to act on it a line is no offer any more. Only the planner can tell whether it is a
    # session's: it is kept in the plan, and renumbered says to sort it.
    for offer in _objects(board, "could"):
        if "say" not in offer and isinstance(board.get("plan"), list):
            board["could"].remove(offer)
            board["plan"].append("%s%s: %s" % (TO_SORT, offer.get("about"), offer.get("text")))
    each_text(board, lambda where, text: OLD_LANE.sub(
        lambda m: "%s %s" % (m.group(1), now.get(m.group(2), m.group(2))), text))
    # An issue that only the goals named is named by nothing now.
    goals = [_issue_key(goal.get("issue")) for goal in _objects(board, "goals")]
    for gone in ("goals", "last_letter"):
        board.pop(gone, None)
    board.setdefault("notes", [])
    named = [_issue_key(issue) for _, issue in _named_issues(board)]
    for issue in _objects(board, "issues"):
        if _issue_key(issue) in goals and _issue_key(issue) not in named:
            board["issues"].remove(issue)
    board["version"] = 2
    return now


def _all_that_is_left(board):
    """Version 2 made version 3: every lane gets an id, the lanes on offer are what is left, and the
    dial is the usual one. Gives the number each lane on offer had, by its id.

    A lane on offer has no number of its own any more, so what named it by that names it by its id, or
    in words by its title. Which goals are now is not in the file: the planner puts them in."""
    ids, offered = {}, {}
    for part in ("lanes", "offers"):
        for lane in _objects(board, part):
            issues = [key for key in map(_issue_key, _objects(lane, "issues")) if key]
            new = _word("%s %d" % issues[0] if issues else lane.get("title"), ids.values())
            ids[id(lane)] = new
            if part == "offers" and _whole(lane.get("number"), 1):
                offered[new] = lane["number"]
            rest = {k: v for k, v in lane.items() if k not in ("why", "recommended")}
            lane.clear()
            if part == "lanes" and "number" in rest:
                lane["number"] = rest["number"]
            rest.pop("number", None)
            lane["id"] = new
            lane.update(rest)
    by_number = {lane["number"]: lane["id"] for lane in _objects(board, "lanes") if _whole(lane.get("number"), 1)}
    titles = {}
    for lane in _objects(board, "offers"):
        if lane["id"] in offered:
            by_number[offered[lane["id"]]] = lane["id"]
            titles[offered[lane["id"]]] = 'the lane "%s"' % lane.get("title")

    def words(v):
        return titles.get(v, v) if _whole(v, 1) else v

    for lane in _objects(board, "offers"):
        # What its first step waited for, the whole lane waits for.
        for step in _objects(lane, "steps")[:1]:
            if "after" in step:
                after = step.pop("after")
                tie = {"lane": by_number[after]} if _whole(after, 1) and after in by_number else {"what": after}
                lane["needs_first"] = [tie]
    for lane in _objects(board, "lanes") + _objects(board, "offers"):
        for at in [lane] + _objects(lane, "steps"):
            for k in ("waits_for", "after"):
                if k in at:
                    at[k] = words(at[k])
    for ask in _objects(board, "asks"):
        if isinstance(ask.get("lanes"), list):
            ask["lanes"] = [by_number[v] if _whole(v, 1) and v in titles else v for v in ask["lanes"]]
    for part in ("waits", "notes"):
        for item in _objects(board, part):
            if _whole(item.get("lane"), 1) and item["lane"] in titles:
                del item["lane"]

    def named(m):
        title = titles.get(int(m.group(1)))
        return m.group(0) if title is None else ("T" if m.group(0)[0] == "L" else "t") + title[1:]

    if "offers" in board:
        board["left"] = board.pop("offers")
    each_text(board, lambda where, text: LANE_IN_WORDS.sub(named, text))
    board.setdefault("goals", [])
    board.setdefault("dial", {"lanes": USUAL})
    board["version"] = VERSION
    return offered


def _word(text, taken):
    """A lane's id made of a few words, and one that is not taken."""
    word = "-".join(re.findall(r"[a-z0-9]+", str(text).lower())[:4]) or "lane"
    if not LANE_ID.match(word):
        word = "lane-" + word
    new, n = word, 1
    while new in taken:
        n += 1
        new = "%s-%d" % (word, n)
    return new


def renumbered(was, board):
    """What to say of a file of an older form. `was`: what upgrade gave."""
    lines = []
    if was["picked"]:
        lines.append("Its lanes had letters, and have numbers now: %s. Where its words still name a lane by its "
                     "letter, put them right, but for what the person said (picked)."
                     % ", ".join("%s is lane %d" % pair for pair in was["picked"].items()))
    now = {lane["id"]: lane.get("number") for lane in board["left"]}
    moved = [(old, lane, now.get(lane)) for lane, old in was["left"].items() if old != now.get(lane)]
    if moved:
        lines.append("The lanes on offer are what is left now, and have a number up to the cut-off only: %s."
                     % ", ".join("%s is %s" % (old, "lane %d" % n if n else "%s, with no number" % lane) for old, lane, n in moved))
    if lines:
        lines.append("Tell the person once.")
    lines.append("It holds the goals that are now, a dial and all that is left in those goals since version 3 "
                 "(board.md, \"The file\"): put in the goals and what is left in them.")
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


class Moved(Exception):
    """What a change was to depend on (set --if) is not so any more: nothing is changed."""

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
        errs.append("%s: must hold %s" % (where, "one answer" if most == 1 else "1 to %d answers" % most))
    for i, words in enumerate(say):
        _text(errs, "%s.%d" % (where, i), words)


def _ids(errs, where, listed, key):
    seen = set()
    for item in listed:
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


def _ties(errs, where, lane, left):
    """What a lane needs first, and what it would collide with. `left`: the lane is not picked."""
    for key in TIES:
        if key not in lane:
            continue
        ties = _list(errs, "%s.%s" % (where, key), lane[key])
        if ties == [] and lane[key] == []:
            errs.append("%s.%s: is empty: leave it out" % (where, key))
        for i, tie in enumerate(ties):
            w = "%s.%s.%d" % (where, key, i)
            needs = key == "needs_first"
            if not _keys(errs, w, tie, () if needs else ("lane", "both"), ("lane", "what", "why") if needs else ("anyway",)):
                continue
            if needs and ("lane" in tie) == ("what" in tie):
                errs.append("%s: has a lane, or what else it needs in a few words, and not both" % w)
            for k in ("what", "why", "both"):
                if k in tie:
                    _text(errs, "%s.%s" % (w, k), tie[k])
            if "anyway" in tie and not isinstance(tie["anyway"], bool):
                errs.append("%s.anyway: must be true or false" % w)
            elif not needs and not left and not _ran_anyway(tie):
                errs.append("%s: a lane that was picked says only which ones it was run beside anyway" % w)


def _lane(errs, where, lane, left):
    needed = ("id", "repo", "title", "issues", "steps")
    if left:
        optional = ("number", "goal", "how_hard", "runs", "later") + TIES
    else:
        needed += ("number", "picked", "state")
        optional = ("goal", "how_hard", "runs", "collides_with", "waits_for", "needs", "on_hold", "note", "terminal", "again")
    if not _keys(errs, where, lane, needed, optional):
        return
    if "number" in lane and not _whole(lane["number"], 1):
        errs.append("%s.number: must be a lane's number, 1 or more" % where)
    if "id" in lane and not (isinstance(lane["id"], str) and LANE_ID.match(lane["id"])):
        errs.append("%s.id: must be a word of small letters, digits and hyphens, with a letter in it, and not "
                    "all, and or anyway" % where)
    for k in ("repo", "title", "goal"):
        if k in lane:
            _text(errs, "%s.%s" % (where, k), lane[k])
    _ties(errs, where, lane, left)
    if "how_hard" in lane and _keys(errs, where + ".how_hard", lane["how_hard"], ("how",), ("why",)):
        if lane["how_hard"].get("how", "usual") not in models.LEVELS:
            errs.append("%s.how_hard.how: must be one of %s" % (where, ", ".join(models.LEVELS)))
        if "why" in lane["how_hard"]:
            # Null is what the command that reads an issue gives for one without a reason.
            _text(errs, where + ".how_hard.why", lane["how_hard"]["why"], optional=True)
    if "runs" in lane and _keys(errs, where + ".runs", lane["runs"], ("model", "effort", "by")):
        for k in ("model", "effort"):
            if k in lane["runs"]:
                _text(errs, "%s.runs.%s" % (where, k), lane["runs"][k])
        if lane["runs"].get("by", "picked") not in BY_RULE + BY_PERSON:
            errs.append("%s.runs.by: must be one of %s" % (where, ", ".join(BY_RULE + BY_PERSON)))
    if "issues" in lane:
        _issues(errs, where + ".issues", lane["issues"])
    steps = _list(errs, where + ".steps", lane.get("steps", []))
    if "steps" in lane and not steps:
        errs.append("%s.steps: a lane has at least one step" % where)
    for i, step in enumerate(steps):
        w = "%s.steps.%d" % (where, i)
        if left:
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
            if left and i == 0:
                errs.append("%s.after: the whole lane waits for it, so it is said in needs_first" % w)
    if left:
        if "later" in lane and lane["later"] is not True:
            errs.append("%s.later: is true, or left out" % where)
        return
    picked = lane.get("picked")
    if "picked" in lane and _keys(errs, where + ".picked", picked, ("at", "words"), ("by",)):
        for k in ("at", "words"):
            if k in picked:
                _text(errs, "%s.picked.%s" % (where, k), picked[k])
        if "by" in picked and picked["by"] not in BY_ITSELF:
            errs.append("%s.picked.by: must be one of %s, or left out" % (where, ", ".join(BY_ITSELF)))
    if "again" in lane and not _whole(lane["again"], 1):
        errs.append("%s.again: must be a whole number, 1 or more" % where)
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
    if "on_hold" in lane:
        if lane["on_hold"] is not True:
            errs.append("%s.on_hold: is true, or left out" % where)
        if state in STATES and state != "stopped":
            errs.append("%s.on_hold: only a lane that waits for the person (stopped) can be on hold, and this one is %s" % (where, state))
    for k in ("note", "terminal"):
        if k in lane:
            _text(errs, "%s.%s" % (where, k), lane[k])


def _goal_run(errs, w, goal):
    """What a goal says of its checklist and of its run."""
    if "ready" in goal:
        seen = []
        for n, line in enumerate(_list(errs, w + ".ready", goal["ready"])):
            at = "%s.ready.%d" % (w, n)
            if not _keys(errs, at, line, ("line", "holds", "says")):
                continue
            if line.get("line") not in LINES:
                errs.append("%s.line: must be one of %s" % (at, ", ".join(LINES)))
            elif line["line"] in seen:
                errs.append("%s.line: %s is there twice" % (at, line["line"]))
            seen.append(line.get("line"))
            if "holds" in line and not isinstance(line["holds"], bool):
                errs.append("%s.holds: must be true or false" % at)
            if "says" in line:
                _text(errs, at + ".says", line["says"])
    if "run" in goal and goal["run"] != "swarm":
        errs.append("%s.run: is \"swarm\", or left out for a manual goal" % w)
    runs = goal.get("run") == "swarm"
    for k in OF_A_RUN:
        if k in goal and not runs:
            errs.append("%s.%s: is for a goal that a swarm runs, and this one is manual" % (w, k))
    for k, values in (("stops", STOPS), ("included", INCLUDED)):
        if runs and k not in goal:
            errs.append("%s: a goal that a swarm runs says %s" % (w, k))
        elif k in goal and goal[k] not in values:
            errs.append("%s.%s: must be one of %s" % (w, k, ", ".join(values)))
    if "stops_at" in goal:
        at = _list(errs, w + ".stops_at", goal["stops_at"])
        if not at and goal["stops_at"] == []:
            errs.append("%s.stops_at: is empty: leave it out" % w)
        for n, word in enumerate(at):
            if not (isinstance(word, str) and LANE_ID.match(word)):
                errs.append("%s.stops_at.%d: must be a lane's id" % (w, n))
    for k in ("held", "walked"):
        if k in goal and goal[k] is not True:
            errs.append("%s.%s: is true, or left out" % (w, k))
    if "since" in goal:
        _text(errs, w + ".since", goal["since"])
    if "night" in goal:
        night = goal["night"]
        if "run" in goal:
            errs.append("%s.night: a goal that a swarm runs has no night beside it" % w)
        if _keys(errs, w + ".night", night, ("lanes", "until", "since")):
            words = _list(errs, w + ".night.lanes", night.get("lanes", []))
            if "lanes" in night and not words:
                errs.append("%s.night.lanes: names no lane: a night with none is over" % w)
            for n, word in enumerate(words):
                if not (isinstance(word, str) and LANE_ID.match(word)):
                    errs.append("%s.night.lanes.%d: must be a lane's id" % (w, n))
            if "until" in night and not (isinstance(night["until"], str) and A_TIME.match(night["until"])):
                errs.append("%s.night.until: must be a time like 2026-03-10 07:00" % w)
            if "since" in night:
                _text(errs, w + ".night.since", night["since"])
    if "landed" in goal:
        landed = _list(errs, w + ".landed", goal["landed"])
        if not landed and goal["landed"] == []:
            errs.append("%s.landed: is empty: leave it out" % w)
        for n, issue in enumerate(landed):
            _issue(errs, "%s.landed.%d" % (w, n), issue)


def check(board, numbered=True):
    """Every reason the board is not in order, as lines. An empty list when it is. `numbered`: the lanes
    that are left have their numbers already, and stand in their order."""
    errs = []
    if not _keys(errs, "the board", board, ("version", "dial") + PARTS, ("written", "planner")):
        return errs
    if board.get("version") != VERSION:
        errs.append("version: must be %d" % VERSION)
    got = {k: _list(errs, k, board.get(k, [])) for k in PARTS}

    dial = board.get("dial")
    if "dial" in board and _keys(errs, "dial", dial, ("lanes",), ("swarm", "week")):
        for k in ("lanes", "swarm"):
            if k in dial and not (_whole(dial[k], LEAST) and dial[k] <= MOST):
                errs.append("dial.%s: must be a whole number from %d to %d" % (k, LEAST, MOST))
        if "week" in dial and not (_whole(dial["week"], 1) and dial["week"] <= 100):
            errs.append("dial.week: must be a whole number from 1 to 100: so many percent of the week's limit")
    for i, goal in enumerate(got["goals"]):
        w = "goals.%s" % _name(goal, i)
        if _keys(errs, w, goal, ("name", "issue"), ("ready", "run", "night", "landed") + OF_A_RUN):
            _text(errs, w + ".name", goal.get("name"), optional="name" not in goal)
            if "issue" in goal:
                _issue(errs, w + ".issue", goal["issue"])
            _goal_run(errs, w, goal)
    goals = _ids(errs, "goals", got["goals"], "name")

    for part in ("lanes", "left"):
        for i, lane in enumerate(got[part]):
            _lane(errs, "%s.%s" % (part, _name(lane, i)), lane, left=part == "left")
    numbers = set()
    for number in _numbers(board):
        if number in numbers:
            errs.append("lanes: number %d is there twice" % number)
        numbers.add(number)
    ids, every = set(), {lane["id"] for lane in _objects(board, "lanes") if isinstance(lane.get("id"), str)}
    for lane in open_lanes(board):
        word = lane.get("id")
        if isinstance(word, str):
            if word in ids:
                errs.append("lanes and left: id %s is there twice" % word)
            ids.add(word)
    every |= ids
    errs += _twice(board)

    def known(where, number):
        if _whole(number, 1) and number not in numbers:
            errs.append("%s: there is no lane %d under way. One that is left has no number of its own" % (where, number))

    for part in ("lanes", "left"):
        for i, lane in enumerate(got[part]):
            if not isinstance(lane, dict):
                continue
            w = "%s.%s" % (part, _name(lane, i))
            for where, v in [(w + ".waits_for", lane.get("waits_for"))] + [
                    ("%s.steps.%d.after" % (w, n), step.get("after")) for n, step in enumerate(_objects(lane, "steps"))]:
                known(where, v)
                if _whole(v, 1) and part == "lanes" and v == lane.get("number"):
                    errs.append("%s: a lane does not wait for itself" % where)
            for key in TIES:
                for n, tie in enumerate(_objects(lane, key)):
                    word, where = tie.get("lane"), "%s.%s.%d.lane" % (w, key, n)
                    if "lane" not in tie:
                        continue
                    if not isinstance(word, str) or word not in every:
                        errs.append("%s: names %s, which is neither under way nor left. Landed: take the entry out. "
                                    "No lane of this file: say it in what" % (where, word))
                    elif word == lane.get("id"):
                        errs.append("%s: a lane does not wait for itself" % where)
            if part == "left" and isinstance(lane.get("goal"), str) and lane["goal"] not in goals:
                errs.append("%s.goal: %s is not in goals. Put the goal in first, or take its lanes out with it" % (w, lane["goal"]))
    ring = _ring(board)
    if ring:
        errs.append("left: %s wait for each other, so none of them could ever start. Of two that collide only the "
                    "later one says it" % " and ".join(ring))

    # A number is used again: words that still said it would then be about another lane.
    def named(where, text):
        for number in LANE_IN_WORDS.findall(text):
            if int(number) not in numbers:
                errs.append("%s: says lane %s, and no lane with that number was picked. Name its item, or take the line out" % (where, number))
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
            _say(errs, w + ".say", ask["say"], MOST_ANSWERS)
        for lane in _list(errs, w + ".lanes", ask.get("lanes", [])):
            if not isinstance(lane, str):
                _lane_number(errs, w + ".lanes", lane, known)
            elif lane not in [x.get("id") for x in _objects(board, "left")]:
                errs.append("%s.lanes: %s is no lane that is left. One that was picked is named by its number, and no text" % (w, lane))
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
    if numbered and not errs:
        want = json.loads(json.dumps(board))
        settle(want)
        if [(lane["id"], lane.get("number")) for lane in board["left"]] != [(lane["id"], lane.get("number")) for lane in want["left"]]:
            errs.append("left: is not in the order or has not the numbers this script gives. Any change made with it puts that right")
    return errs


def _numbers(board):
    """The number of every lane that was picked, also of one that ended and is still in the file."""
    return [lane["number"] for lane in _objects(board, "lanes") if _whole(lane.get("number"), 1)]


def _twice(board):
    """An issue, or a session, that stands in two lanes that have not ended: the second session would be opened in
    the first one's worktree. The walkthrough's lane has the goal's own issue, and works on none."""
    errs, issues, terminals = [], {}, {}
    for part, lanes in (("lanes", under_way(board)), ("left", _objects(board, "left"))):
        for i, lane in enumerate(lanes):
            # By its id where it is left: its number there is not its own.
            w = "%s.%s" % (part, _name(lane if part == "lanes" else {"id": lane.get("id")}, i))
            walk = str(lane.get("id", "")).startswith(WALK)
            for key in sorted(set(key for key in map(_issue_key, [] if walk else _objects(lane, "issues")) if key)):
                same = (key[0].lower(), key[1])
                if same in issues:
                    errs.append("%s and %s both have %s #%d: an issue is worked on in one lane. Take it out of one of them" % ((issues[same], w) + key))
                issues.setdefault(same, w)
            address = lane.get("terminal")
            if isinstance(address, str):
                if address in terminals:
                    errs.append("%s and %s both have the terminal %s: a session works on one lane" % (terminals[address], w, address))
                terminals.setdefault(address, w)
    return errs


def _lowest(taken):
    """The lowest number that is not taken, and it is taken now."""
    n = 1
    while n in taken:
        n += 1
    taken.add(n)
    return n


# ---- what follows from the plan ----

def under_way(board):
    """Every lane that was picked and has not ended, also one on hold."""
    return [lane for lane in _objects(board, "lanes") if lane.get("state") != "ended"]


def is_on_hold(lane):
    """Whether the person put a lane on hold: it takes no place, and what waits for it still does."""
    return lane.get("on_hold") is True


def _ran_anyway(tie):
    """Whether the person said to run a lane beside the one that this entry of collides_with names."""
    return tie.get("anyway") is True


def open_lanes(board):
    """Every lane that is under way or left: what another one may have to wait for."""
    return under_way(board) + _objects(board, "left")


def _is_open(board, tie):
    """Whether the lane that an entry of needs_first or collides_with names is still to be waited for."""
    return "lane" in tie and any(lane.get("id") == tie["lane"] for lane in open_lanes(board))


def held(board, lane):
    """What a lane has to wait for: the entries of needs_first that hold it, or with none those of
    collides_with, as (key, entries). (None, []) for one that can start."""
    first = [tie for tie in _objects(lane, "needs_first") if "what" in tie or _is_open(board, tie)]
    if first:
        return "needs_first", first
    beside = [tie for tie in _objects(lane, "collides_with") if not _ran_anyway(tie) and _is_open(board, tie)]
    return ("collides_with", beside) if beside else (None, [])


def by_run(lane):
    """Whether a run or a night started a lane that was picked: it then takes one of the swarm's places."""
    return isinstance(lane.get("picked"), dict) and lane["picked"].get("by") in BY_ITSELF


def by_night(lane):
    """Whether a night on a goal started a lane."""
    return by_run(lane) and lane["picked"]["by"] == "night"


def takes_a_place(lane):
    """Whether a lane that is under way takes a place. One on hold takes none, and neither does one that a
    night started once it waits for the person: the next one of the night starts."""
    return not is_on_hold(lane) and not (by_night(lane) and lane.get("state") == "stopped")


def goal_of(board, lane):
    """The goal a lane serves, as the file has it, or None for one that serves none that is now."""
    for goal in _objects(board, "goals"):
        if "goal" in lane and goal.get("name") == lane["goal"]:
            return goal
    return None


def is_run(goal):
    """Whether a swarm runs a goal."""
    return bool(goal) and goal.get("run") == "swarm"


def is_night(goal):
    """Whether a goal is run for one night: the lanes the person said yes to start by themselves."""
    return bool(goal) and "night" in goal


def starts_by_itself(goal):
    """Whether anything of a goal starts with no "go": a swarm runs it, or it has a night."""
    return is_run(goal) or is_night(goal)


def stops_here(goal, lane):
    """Whether a lane of a goal that runs stops for the person before its item lands."""
    return goal.get("stops") != "the end" or lane.get("id") in goal.get("stops_at", [])


def of_run(board, lane):
    """Whether a run would start a lane that is left by itself, were a place free: its goal runs, it was in
    the plan when the run began, and each of its steps that is no item's own is included. A release or an
    install that is not included waits for the person's "go", as in a manual goal, and so does a cleanup.
    A night starts the lanes it names, and no other."""
    goal = goal_of(board, lane)
    if is_night(goal):
        return lane.get("id") in goal["night"]["lanes"]
    if not is_run(goal) or lane.get("later") is True:
        return False
    for step in _objects(lane, "steps"):
        by, name = step.get("by", "session"), str(step.get("name", "")).lower()
        if by in ("session", "planner"):
            continue
        if by == "releaser" and name.startswith("release") and goal.get("included") in INCLUDED[1:]:
            continue
        if by == "releaser" and name.startswith("install") and goal.get("included") == INCLUDED[2]:
            continue
        return False
    return True


def came_later(board, lane):
    """Whether a lane came under a goal after its run began, and nobody said to take it in. It is no part of
    the plan the person said "go" to, so neither the run nor a plain "go" starts it."""
    return lane.get("later") is True and is_run(goal_of(board, lane))


def work_out(board, left_out=()):
    """What follows from the plan, by the one rule there is. The terminal app's page has the same one.

    under_way   the lanes that take a place: every one that was picked and has not ended, also one that
                waits for the person, and one outside the goals that are now, but none that is on hold, and
                none that a night started and that waits for the person
    free        how many places are free for the person's "go": the dial less the lanes under way that no
                run started
    can         the lanes that are left and wait for nothing, in order
    wait        the others that are left, in order
    go          the first of can that no run starts, as many as there are free places: up to the cut-off
    swarm       how many lanes the swarms run at once, or 0 when no goal runs or has a night
    free_swarm  how many of those places are free: that count less the lanes under way that a run started
    auto        the first of can that a run starts by itself, as many as there are free places of the
                swarm. None of a goal that is held, nor of one named in `left_out`, which fill could not go on with"""
    busy = [lane for lane in under_way(board) if takes_a_place(lane)]
    theirs = [lane for lane in busy if by_run(lane)]
    free = max(0, board["dial"]["lanes"] - (len(busy) - len(theirs)))
    can = [lane for lane in board["left"] if not held(board, lane)[1]]
    swarm = board["dial"].get("swarm", USUAL_SWARM) if any(starts_by_itself(goal) for goal in board["goals"]) else 0
    free_swarm = max(0, swarm - len(theirs))
    own = [lane for lane in can if of_run(board, lane)]
    return {"under_way": busy, "free": free, "can": can,
            "wait": [lane for lane in board["left"] if held(board, lane)[1]],
            "go": [lane for lane in can if lane not in own and not came_later(board, lane)][:free],
            "swarm": swarm, "free_swarm": free_swarm,
            "auto": [lane for lane in own if goal_of(board, lane).get("held") is not True and lane["goal"] not in left_out][:free_swarm]}


def _number(lane, number):
    """Give a lane its number, which stands first in it."""
    rest = dict(lane)
    lane.clear()
    lane["number"] = number
    lane.update((k, v) for k, v in rest.items() if k != "number")


def settle(board):
    """Put the lanes in their order, and give the ones up to the cut-off their numbers: the lowest that
    no picked lane has, in their order. A lane that ended has its number for as long as it is here."""
    _turn_around(board)
    board["lanes"].sort(key=lambda lane: lane["number"])
    goals = [goal["name"] for goal in board["goals"]]
    board["left"].sort(key=lambda lane: goals.index(lane["goal"]) if "goal" in lane else len(goals))
    for lane in board["left"]:
        lane.pop("number", None)
    taken = set(_numbers(board))
    for lane in work_out(board)["go"]:
        _number(lane, _lowest(taken))


# ---- what a lane runs on ----

def settings_now():
    """(what the person set for each kind of agent, ""), or (None, why it cannot be read)."""
    try:
        return models.load(models.models_path())[0], ""
    except (models.Refused, OSError) as e:
        return None, str(e)


def kind_of(lane):
    """The kind of agent a lane's session is: a worker as soon as one step is the item's session's, else
    the releaser, which stands for the other runners. None for a lane that the planner does itself."""
    by = [step.get("by", "session") for step in _objects(lane, "steps")]
    if "session" in by:
        return "worker"
    # The walkthrough takes reading and using, as a review does, so it runs on what a reviewer runs on.
    return "reviewer" if "walker" in by else "releaser" if "releaser" in by or "runner" in by else None


def by_rule(settings, lane):
    """What a lane runs on when the person said nothing for it, or None when it has no session."""
    kind = kind_of(lane)
    if kind is None:
        return None
    how = lane.get("how_hard", {}).get("how") if kind == "worker" else None
    return dict(models.rule(settings, kind, how), by="picked" if settings["kinds"][kind] == models.PICKED else "always")


def follow(board, settings, before=()):
    """Work out what the lanes that are left run on. What the person said for one stays. `before`: these
    lanes as they were read. One whose runs, how_hard and kind are still the same keeps what its row said,
    also when the settings have changed since. With none given, all are put in line with the settings."""
    def row(lane):
        return lane.get("runs"), lane.get("how_hard"), kind_of(lane)

    was = {lane.get("id"): row(lane) for lane in before if "runs" in lane}
    for lane in board["left"]:
        now = by_rule(settings, lane)
        if now is None:
            lane.pop("runs", None)
        elif lane.get("runs", {}).get("by") not in BY_PERSON and was.get(lane["id"]) != row(lane):
            lane["runs"] = now


def behind(board, settings):
    """The ids of the lanes that are left whose runs is not what follow would give them."""
    want = json.loads(json.dumps(board))
    follow(want, settings)
    return [lane["id"] for lane, new in zip(board["left"], want["left"]) if lane.get("runs") != new.get("runs")]


def model_of(lane):
    """The model and the effort a lane runs on, in few words: "Opus high"."""
    model = lane["runs"]["model"]
    return "%s %s" % (model.capitalize() if model.isalpha() else model, models.in_words(lane["runs"]["effort"]))


def because(lane):
    """Why a lane runs on that, in the words of its row."""
    by = lane["runs"]["by"]
    if by != "picked":
        return {"always": "always", "named": "you said so", "cranked": "cranked up by you"}[by]
    if "how_hard" in lane:
        return lane["how_hard"]["how"]
    if not lane["issues"]:
        return "usual"
    return "usual: its issue%s not say" % (" does" if len(lane["issues"]) == 1 else "s do")


def runs_on(lane):
    """What a lane runs on and why, as its row has it: "Opus high, hard"."""
    return "%s, %s" % (model_of(lane), because(lane))


def read_runs(words):
    """What the person said a lane is to run on, as (what, model, effort): what is "up", "rule", "one" or
    how hard the work is. The model and the effort are there with "one", at least one of them."""
    low = " ".join(words.split()).rstrip(".!").lower()
    if re.match(r"^(crank it )?up( again)?$", low):
        return "up", None, None
    if low in ("rule", "as the rule says"):
        return "rule", None, None
    if low in models.LEVELS:
        return low, None, None
    m = re.match(r"^(?:(?:on|with) (?P<model>.+?))?(?:(?:^| )at (?P<effort>.+))?$", low)
    if not low or not m:
        raise Refused(["not the words of runs: %s" % words, "They are in python board.py --help"])
    return "one", m.group("model"), m.group("effort")


def change_runs(board, settings, name, words, was=None):
    """What one lane runs on, as the person said it. Gives what to say of it. `was`: as for _left."""
    what, model, effort = read_runs(words)
    picked = _called(under_way(board), name)
    lane = under_way(board)[picked[0]] if picked else _left(board, name, was)
    # One whose first step was given has its session, or is about to.
    if picked and ("terminal" in lane or any(step.get("given") for step in lane["steps"])):
        raise Refused(["lane %s is under way, and a session that is open is not changed" % lane["number"]])
    rule = by_rule(settings, lane)
    if rule is None:
        raise Refused(["the planner does %s itself: no session is opened for it" % lane["id"]])
    now = lane.setdefault("runs", rule)
    setting = models.on(now["model"], now["effort"])
    note = "Only this one."
    if what == "up":
        setting, why_not = models.cranked(settings, setting)
        if why_not:
            note = "Nothing changed: " + why_not
        else:
            lane["runs"] = dict(setting, by="cranked")
    elif what == "one":
        lane["runs"] = dict(models.for_one(settings, setting, model, effort), by="named")
    elif what == "rule":
        lane["runs"] = rule
    else:
        if kind_of(lane) != "worker":
            raise Refused(["%s does not go by how hard it is: only an item's session does" % lane["id"]])
        lane["how_hard"] = {"how": what, "why": "the person said so"}
        lane["runs"] = by_rule(settings, lane)
        if lane["runs"]["by"] == "always":
            note += " The workers are fixed on one model, so how hard it is changes nothing now."
    return "%s: %s. %s" % (lane["id"], runs_on(lane), note)


def argv_of(board, settings, name):
    """What Claude Code is started with for a lane's session."""
    lanes = under_way(board) + board["left"]
    hits = _called(lanes, name)
    if len(hits) != 1:
        raise Refused(["there is no lane %s" % name])
    lane = lanes[hits[0]]
    if "runs" not in lane:
        raise Refused(["%s has no runs: no session of Claude Code is opened for it" % lane["id"]])
    return models.opened_on(settings, lane["runs"])


def _ring(board):
    """The ids of lanes that wait for each other in a ring, or None."""
    lanes = {lane["id"]: lane for lane in _objects(board, "left") if isinstance(lane.get("id"), str)}
    after = {}
    for word, lane in lanes.items():
        ties = _objects(lane, "needs_first") + [tie for tie in _objects(lane, "collides_with") if not _ran_anyway(tie)]
        after[word] = [tie["lane"] for tie in ties if isinstance(tie.get("lane"), str) and tie["lane"] in lanes]
    done = set()

    def walk(word, path):
        if word in path:
            return path[path.index(word):]
        if word in done:
            return None
        for x in after[word]:
            ring = walk(x, path + [word])
            if ring:
                return ring
        done.add(word)
        return None

    for word in after:
        ring = walk(word, [])
        if ring:
            return ring
    return None


def why(board, lane):
    """Why a lane has to wait, in words. Empty for one that can start."""
    key, ties = held(board, lane)
    if key == "collides_with":
        return "would collide with " + _and("%s: %s" % (tie["lane"], tie["both"]) for tie in ties)
    others = [x["id"] for x in open_lanes(board) if x is not lane and "goal" in lane and x.get("goal") == lane["goal"]]
    if len(ties) > 2 and sorted(tie.get("lane", "") for tie in ties) == sorted(others):
        return "needs the rest of its goal first"
    return "needs %s first" % _and((tie.get("lane") or tie["what"]) + (" (%s)" % tie["why"] if "why" in tie else "") for tie in ties) if ties else ""


def _and(words):
    words = list(words)
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def _issue_key(issue):
    """An issue as (repo, number), or None when it is not a whole one."""
    if isinstance(issue, dict) and isinstance(issue.get("repo"), str) and _whole(issue.get("number"), 1):
        return (issue["repo"], issue["number"])
    return None


def _named_issues(got):
    """Every issue a part other than issues names, with where."""
    def part_of(part):
        return enumerate(got[part] if isinstance(got.get(part), list) else [])

    # "offers" is what a file of an older form has in the place of left (upgrade).
    for part in ("lanes", "left", "offers", "waits", "notes"):
        for i, item in part_of(part):
            if isinstance(item, dict) and isinstance(item.get("issues"), list):
                for issue in item["issues"]:
                    yield "%s.%s" % (part, _name(item, i)), issue
    for part in ("goals", "told"):
        for i, item in part_of(part):
            if isinstance(item, dict):
                yield "%s.%s" % (part, _name(item, i)), item.get("issue")
                for issue in item["landed"] if isinstance(item.get("landed"), list) else []:
                    yield "%s.%s.landed" % (part, _name(item, i)), issue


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

def _called(lanes, name):
    """Where in a list of lanes the ones are with that number, or that id."""
    key = "number" if re.match(r"^\d+$", str(name)) else "id"
    return [i for i, lane in enumerate(lanes) if isinstance(lane, dict) and str(lane.get(key)) == str(name)]


def _index(listed, seg, path, lanes):
    """Where in a list the item is that a path names. `lanes`: the list is one of lanes."""
    if lanes:
        hits = _called(listed, seg)
        if len(hits) != 1:
            raise Refused(["%s: there is %s %s there. A lane is found by its number or its id" % (path, "no lane" if not hits else "more than one lane", seg)])
        return hits[0]
    if re.match(r"^\d+$", seg):
        i = int(seg)
        if i >= len(listed):
            raise Refused(["%s: there is no %s in a list of %d (counted from 0)" % (path, seg, len(listed))])
        return i
    hits = [i for i, item in enumerate(listed)
            if isinstance(item, dict) and any(item.get(k) == seg for k in NAMED_BY)]
    if len(hits) != 1:
        raise Refused(["%s: %s there is called %s" % (path, "nothing" if not hits else "more than one thing", seg)])
    return hits[0]


def _of_lanes(board, at):
    return at is board.get("lanes") or at is board.get("left")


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
        if last == "number" and any(parent is lane for lane in _objects(board, "lanes")) and value != parent.get(last):
            raise Refused(["%s: a lane that was picked keeps its number" % path])
        parent[last] = value
        if last == "state":
            for k, when in STATE_FIELD:
                if value != when:
                    parent.pop(k, None)
            if value != "stopped":
                parent.pop("on_hold", None)
    else:
        raise Refused(["%s: %s is inside a plain value" % (path, last)])


def as_it_was(board, said, stdin):
    """What a set depends on (--if <path>=<value>): Moved when that value is not at the path now. With
    nothing after the =, nothing is to be at the path."""
    path, sign, value = said.partition("=")
    if not sign or not path:
        raise Refused(["--if %s: say it as <path>=<value>, or <path>= when nothing is to be at the path" % said])
    try:
        there, found = get(board, path), True
    except Refused:
        there, found = None, False

    def shown(v):
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    if not value:
        if found:
            raise Moved(["%s is %s, and nothing was to be there" % (path, shown(there))])
        return
    want = value_of(value, stdin)
    if not found:
        raise Moved(["there is nothing at %s, not %s" % (path, shown(want))])
    if there != want:
        raise Moved(["%s is %s, not %s" % (path, shown(there), shown(want))])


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
        gone = parent.pop(_index(parent, last, path, _of_lanes(board, parent)))
        if parent is board.get("lanes"):
            _untie(board, gone)
        if not parent and len(segs) > 2 and segs[-2] in TIES:
            del _walk(board, segs[:-2], path)[segs[-2]]
    elif isinstance(parent, dict):
        if last not in parent:
            raise Refused(["%s: there is no %s" % (path, last)])
        del parent[last]
    else:
        raise Refused(["%s: %s is inside a plain value" % (path, last)])


def _untie(board, gone):
    """A lane that ended is out of the file: nothing waits for it any more. One that is left has its id
    when it was given up and its item is still to be done, and then what waits, waits for that one."""
    if not isinstance(gone, dict) or gone.get("state") != "ended":
        return
    lanes = _objects(board, "lanes") + _objects(board, "left")
    if gone.get("id") in [lane.get("id") for lane in lanes]:
        return
    for lane in lanes:
        for key in TIES:
            if isinstance(lane.get(key), list):
                lane[key] = [tie for tie in lane[key] if not (isinstance(tie, dict) and tie.get("lane") == gone.get("id"))]
                if not lane[key]:
                    del lane[key]


# ---- what the person picked ----

def _start(board, lane, number, words, at, by=None):
    """A lane that is left becomes a picked one, with its number and the person's words. `by`: "run" for
    one that a run starts by itself, "night" for one of a night."""
    key, ties = held(board, lane)
    if key == "needs_first":
        raise Refused(["%s %s. That cannot be overruled" % (lane["id"], why(board, lane))])
    if key:
        raise Refused(["%s %s. It starts once the person says to run it anyway: put true in %s"
                       % (lane["id"], why(board, lane), " and ".join(
                           "left.%s.collides_with.%d.anyway" % (lane["id"], lane["collides_with"].index(tie)) for tie in ties))])
    board["left"].remove(lane)
    new = {"number": number}
    new.update((k, lane[k]) for k in ("id", "goal", "repo", "title", "issues", "how_hard", "runs") if k in lane)
    beside = [tie for tie in lane.get("collides_with", []) if _is_open(board, tie)]
    # One that has not started is the later of the two from now on. The person said to run the two side by
    # side, so it goes on saying that, and can still start.
    left = {x["id"]: x for x in board["left"]}
    for tie in [tie for tie in beside if tie["lane"] in left]:
        beside.remove(tie)
        ties = left[tie["lane"]].setdefault("collides_with", [])
        ties[:] = [x for x in ties if x["lane"] != lane["id"]] + [{"lane": lane["id"], "both": tie["both"], "anyway": True}]
    if beside:
        new["collides_with"] = beside
    new["picked"] = dict({"at": at, "words": words}, **({"by": by} if by else {}))
    new["steps"] = []
    for step in lane["steps"]:
        got = {"name": step["name"], "done": False, "by": step.get("by", "session")}
        if "after" in step:
            got["after"] = step["after"]
        new["steps"].append(got)
    new["state"] = "running"
    board["lanes"].append(new)
    for ask in board["asks"]:
        ask["lanes"] = [number if x == lane["id"] else x for x in ask["lanes"]]


def _turn_around(board):
    """A lane is under way and one it was run beside is left again: that one was given up and put back. It
    is now the later of the two, so it is the one that waits, or is run anyway in its turn."""
    left = {lane["id"]: lane for lane in board["left"]}
    for lane in under_way(board):
        for tie in [tie for tie in lane.get("collides_with", []) if tie["lane"] in left]:
            lane["collides_with"].remove(tie)
            ties = left[tie["lane"]].setdefault("collides_with", [])
            if lane["id"] not in [x["lane"] for x in ties]:
                ties.append({"lane": lane["id"], "both": tie["both"]})
        if lane.get("collides_with") == []:
            del lane["collides_with"]


def _left(board, name, was=None):
    """The lane that is left with that number or id. `was`: upgrade's, for a file of an older form. The
    person then read what its lanes on offer were called there, and that is what they mean."""
    if was is not None:
        name = {str(old).lower(): lane for lane, old in was["left"].items()}.get(name.lower(), name)
        if name.isdigit():
            raise Refused(["no lane on offer had the number %s" % name])
    hits = _called(board["left"], name)
    if len(hits) == 1:
        return board["left"][hits[0]]
    there = _called([lane for lane in board["lanes"] if lane["state"] != "ended"], name)
    lines = ["%s is under way already" % name if there else "%s is no lane that is left%s"
             % (name, ", with a number" if str(name).isdigit() else "")]
    if not there and name.isdigit() and LEAST <= int(name) <= MOST:
        lines.append('A number is a lane. How many run at once is said "%s at once"' % AT_ONCE[int(name) - 1])
    raise Refused(lines)


def pick(board, name, words, at, was=None):
    """One lane that is left starts, whether a place is free or not: the person asked for it. It keeps
    the number it was offered with, or takes the lowest that no picked lane has."""
    lane = _left(board, name, was)
    _start(board, lane, int(name) if name.isdigit() else lane.get("number") or _lowest(set(_numbers(board))), words, at)


def read_go(words):
    """What the person said, as (lanes, dial): the lanes as [(number or id, anyway)], [] for all that
    are up to the cut-off, None when nothing starts; the dial, or None."""
    lanes = dial = None
    sentences = [x.strip() for x in words.lower().split(".") if x.strip()]
    for part in sentences:
        m = re.match(r"^(\w+) at once$", part)
        if m and dial is None:
            dial = AT_ONCE.index(m.group(1)) + 1 if m.group(1) in AT_ONCE else int(m.group(1)) if re.match(r"^\d+$", m.group(1)) else 0
            if not LEAST <= dial <= MOST:
                raise Refused(["%s: the dial is from %s to %s" % (part, AT_ONCE[LEAST - 1], AT_ONCE[MOST - 1])])
            continue
        m = re.match(r"^go\b:?\s*(.*)$", part)
        names = m.group(1) if m else part
        if m and names == "all":
            names = ""
        got = [re.match(r"^([a-z0-9-]+)( anyway)?$", x) for x in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", names)] if names else []
        # Without "go" before them only numbers are lanes: anything else may be the person talking.
        if lanes is not None or not all(got) or not (m or all(x.group(1).isdigit() for x in got)):
            raise Refused(["not the words of go: %s" % part, "Take them up with set and pick. The words are in python board.py --help"])
        lanes = [(x.group(1), bool(x.group(2))) for x in got]
    if not sentences:
        raise Refused(["there are no words"])
    return lanes, dial


FOR_THE_SWARM = re.compile(r"^(\w+) for the swarm$")
THE_LINE = re.compile(r"^(?:stop|nothing new)(?: at| past)? (\d+) ?%$")


def read_limits(words):
    """What the person said of what a swarm may take, as (the other words, swarm, week): how many lanes
    the swarms run at once, and the line on the week, each None when not said."""
    rest, swarm, week = [], None, None
    for part in [x.strip() for x in words.split(".") if x.strip()]:
        low = part.lower()
        m = FOR_THE_SWARM.match(low)
        if m and swarm is None:
            swarm = AT_ONCE.index(m.group(1)) + 1 if m.group(1) in AT_ONCE else int(m.group(1)) if m.group(1).isdigit() else 0
            if not LEAST <= swarm <= MOST:
                raise Refused(["%s: a swarm runs from %s to %s lanes at once" % (part, AT_ONCE[LEAST - 1], AT_ONCE[MOST - 1])])
            continue
        m = THE_LINE.match(low)
        if m and week is None:
            week = int(m.group(1))
            if not 1 <= week <= 100:
                raise Refused(["%s: the line on the week is from 1%% to 100%%" % part])
            continue
        rest.append(part)
    return ". ".join(rest), swarm, week


def go(board, words, at, was=None):
    """What the person picked starts, all of it or nothing.

    Lanes named by number keep it: the person read it on the board. Lanes named by id get theirs here,
    the lowest that are free, in the plan's order. That is what the page showed them with, whatever was
    ticked there. `was`: as for _left."""
    rest, swarm, week = read_limits(words)
    if swarm:
        board["dial"]["swarm"] = swarm
    if week:
        board["dial"]["week"] = week
    if swarm or week:
        if not rest:
            return
        words = rest
    names, dial = read_go(words)
    lanes, kept, anyway = [], {}, []
    for name, beside in names or []:
        lane = _left(board, name, was)
        if lane in lanes:
            raise Refused(["%s is named twice" % lane["id"]])
        lanes.append(lane)
        if name.isdigit():
            kept[lane["id"]] = int(name)
        if beside:
            anyway += [tie for tie in lane.get("collides_with", []) if _is_open(board, tie)]
    if dial:
        board["dial"]["lanes"] = dial
    if names is None:
        return
    plan = work_out(board)
    if not lanes:
        lanes = plan["go"]
        if was is not None:
            lanes = [lane for lane in board["left"] if lane["id"] in was["go"]]
            kept = {lane["id"]: was["left"][lane["id"]] for lane in lanes if _whole(was["left"].get(lane["id"]), 1)}
        if not lanes:
            raise Refused(["nothing can start: " + _plan_line(board)])
    # What was read in a file of an older form was offered with no dial.
    if was is None and len(lanes) > plan["free"]:
        raise Refused(["%s, and %s free with the dial at %d" % (
            _many(len(lanes), "lane", "lanes"), _many(plan["free"], "place is", "places are"), board["dial"]["lanes"])])
    for tie in anyway:
        tie["anyway"] = True
    taken = set(_numbers(board)) | set(kept.values())
    for lane in [lane for lane in board["left"] if lane in lanes]:
        _start(board, lane, kept.get(lane["id"]) or _lowest(taken), words, at)


# ---- a goal that a swarm runs ----

def _goal(board, name):
    """The goal with that short name, among those that are now. Capitals count only where two names differ in
    nothing else."""
    def low(text):
        return " ".join(text.lower().split())

    hits = [goal for goal in board["goals"] if goal["name"] == name] or [goal for goal in board["goals"] if low(goal["name"]) == low(name)]
    if len(hits) == 1:
        return hits[0]
    if hits:
        raise Refused(["%s is more than one goal: %s. Say it as it is written" % (name, ", ".join(goal["name"] for goal in hits))])
    raise Refused(["%s is no goal that is now: %s" % (name, ", ".join(goal["name"] for goal in board["goals"]) or "none is")])


def open_lines(goal, but=("how",)):
    """The lines of a goal's checklist that are open, as words. All of them for one nobody looked at."""
    ready = {line["line"]: line for line in goal.get("ready", [])}
    return ["%s: %s" % (LINE_SAYS[line], ready[line]["says"] if line in ready else "nobody has looked")
            for line in LINES if line not in but and not ready.get(line, {}).get("holds")]


def read_run(board, goal, words):
    """What the person said of a run, as (stops, stops_at, included), each None when not said."""
    stops = included = None
    at = []
    lanes = {lane["id"]: lane for lane in open_lanes(board) if lane.get("goal") == goal["name"]}
    for part in [x.strip() for x in re.split(r"[.,;]", words.lower()) if x.strip()]:
        if re.match(r"^run\b", part) or part in ("go", "from now on"):
            continue
        part = re.sub(r" from now on$", "", part)
        m = re.match(r"^(?:and )?(?:stop |a stop )?at (?:the )?(.+)$", part)
        if re.match(r"^(?:show me )?(?:each|every) item$", part):
            stops = STOPS[0]
        elif re.match(r"^(?:only |show me only )?the end$", part):
            stops = STOPS[1]
        elif part == INCLUDED[0]:
            included = INCLUDED[0]
        elif re.match(r"^(?:with )?(?:the |its )?releases? and (?:the |its )?installs?(?: included)?$", part):
            included = INCLUDED[2]
        elif re.match(r"^(?:with )?(?:the |its )?releases?(?: included)?$", part):
            included = INCLUDED[1]
        elif m:
            # A lane is named by its id, by its title, or by words that only its title has.
            said = m.group(1)
            hits = [word for word in lanes if word == "-".join(said.split())] or [
                word for word, lane in lanes.items() if str(lane.get("title", "")).lower() == said] or [
                word for word, lane in lanes.items() if said in str(lane.get("title", "")).lower()]
            if len(hits) != 1:
                raise Refused(["%s is %s of the %s goal: %s" % (said, "more than one lane" if hits else "no lane", goal["name"], ", ".join(lanes) or "it has none left")])
            at.append(hits[0])
        else:
            raise Refused(["not the words of run: %s" % part, "They are in python board.py --help"])
    return stops, at, included


def start_run(board, name, words, at):
    """A swarm runs a goal from now on, or one that runs is changed. Gives what to say of it."""
    goal = _goal(board, name)
    stops, stops_at, included = read_run(board, goal, words)
    new = not is_run(goal)
    no_night_yet(goal)
    if new:
        missing = open_lines(goal)
        if missing:
            raise Refused(["the %s goal is not ready for a swarm. Open on its checklist:" % goal["name"]] + ["  " + line for line in missing]
                          + ["Once something changed there, look again: swarm.py ready \"%s\"" % goal["name"]])
        if stops is None:
            raise Refused(["the person has not said what they see of the %s goal: each item, or only the end" % goal["name"]])
        goal.update(run="swarm", included=included or INCLUDED[0], since=at)
    elif stops is None and not stops_at and included is None:
        raise Refused(["the %s goal runs already, since %s. Say what is to change: each item, the end, what is included" % (goal["name"], goal["since"])])
    if stops:
        goal["stops"] = stops
        goal.pop("stops_at", None)
    if stops_at and goal["stops"] == STOPS[1]:
        goal["stops_at"] = sorted(set(goal.get("stops_at", []) + stops_at))
    if included:
        goal["included"] = included
    how = "%s, %s" % ("a stop at each item" if goal["stops"] == STOPS[0] else "only the end" + (
        ", and a stop at " + _and(goal["stops_at"]) if "stops_at" in goal else ""), goal["included"])
    goal["ready"] = [line for line in goal.get("ready", []) if line["line"] != "how"] + [{"line": "how", "holds": True, "says": how}]
    for lane in board["left"]:
        if lane.get("goal") == goal["name"]:
            if new:
                # All that is left now is the plan the person says "go" to.
                lane.pop("later", None)
            _steps_of_run(goal, lane)
    return "%s %s: %s." % (goal["name"], "runs as a swarm from now on" if new else "runs on, changed for the lanes that start from now on", how)


def _steps_of_run(goal, lane):
    """An item's lane that is left gets the steps its goal's stops give. A release, an install or a cleanup
    keeps its own."""
    if kind_of(lane) == "worker":
        lane["steps"] = [{"name": step} for step in (EACH_ITEM if stops_here(goal, lane) else THE_END)]


# How hard the work of a lane is that a night takes.
FOR_A_NIGHT = "light"


def not_tonight(board, lane):
    """Why a night does not take a lane that is left, in words, or "" when it may. Nothing lands during a night, so one
    that has to wait for another now would wait all night."""
    if kind_of(lane) != "worker" or not lane.get("issues"):
        return "is no issue's work"
    how = lane.get("how_hard", {}).get("how")
    if how != FOR_A_NIGHT:
        return "does not say how hard it is" if how is None else "is %s work" % how
    return why(board, lane)


def no_night_yet(goal):
    """Refuses a goal that has a night: that one is ended before another one or a run begins."""
    if is_night(goal):
        raise Refused(["the %s goal has a night already, until %s: end that first (back)" % (goal["name"], goal["night"]["until"])])


def start_night(board, name, ids, until, at):
    """A goal is run for one night: the lanes named start by themselves until then, and each stops for the
    person. All of them, or nothing. Gives what to say of it."""
    goal = _goal(board, name)
    if is_run(goal):
        raise Refused(["a swarm runs the %s goal already: a night is for a goal that is manual" % goal["name"]])
    no_night_yet(goal)
    if not A_TIME.match(until) or until <= at:
        raise Refused(["%s is no time to come, like 2026-03-10 07:00" % until])
    words = [x for x in re.split(r"[\s,]+", ids.lower()) if x]
    lanes = [_left(board, word) for word in words]
    if not lanes:
        raise Refused(["the night names no lane"])
    wrong = ["%s %s" % (lane["id"], "is not of the %s goal" % goal["name"] if lane.get("goal") != goal["name"] else not_tonight(board, lane))
             for lane in lanes if lane.get("goal") != goal["name"] or not_tonight(board, lane)]
    if wrong:
        raise Refused(["the night cannot take all of these:"] + ["  " + line for line in wrong])
    named = {lane["id"] for lane in lanes}
    # Their steps are given when they start (fill): one that is not started stays as it was.
    goal["night"] = {"lanes": [lane["id"] for lane in board["left"] if lane["id"] in named], "until": until, "since": at}
    return "%s has a night, until %s: %s, each up to where it stops for the person." % (goal["name"], until, _and(goal["night"]["lanes"]))


def end_nights(board, at):
    """Each night that is over is taken off its goal, which is manual again: its time is over, or none of the lanes it
    names is left. Its lanes that are under way go on to where they stop. Gives what to say, a line each."""
    said = []
    for goal in [goal for goal in board["goals"] if is_night(goal)]:
        rest = [lane["id"] for lane in board["left"] if lane["id"] in goal["night"]["lanes"]]
        if rest and at < goal["night"]["until"]:
            continue
        del goal["night"]
        said.append("The night of %s starts nothing more: %s." % (goal["name"], "its time is over. Not started, and ordinary again: %s" % _and(rest)
                                                                   if rest else "nothing of its list is left to start"))
    return said


def take_in(board, name):
    """A lane that came later is in its goal's run from now on. Gives what to say of it."""
    lane = _left(board, name)
    if lane.get("later") is not True:
        raise Refused(["%s did not come later: it is in the plan already" % lane["id"]])
    del lane["later"]
    goal = goal_of(board, lane)
    if is_run(goal):
        _steps_of_run(goal, lane)
        # The plan has grown: once it is done, a walkthrough follows again.
        goal.pop("walked", None)
    return "%s is in the run of %s from now on." % (lane["id"], lane.get("goal", "no goal"))


def start_over(board, name):
    """A lane that a run started, and that stopped, gets a new session at the next round. Gives what to say."""
    hits = _called(board["lanes"], name)
    if len(hits) != 1:
        raise Refused(["%s is no lane that is under way" % name])
    lane = board["lanes"][hits[0]]
    if not by_run(lane):
        raise Refused(["lane %s was not started by a run: its session is the planner's to open" % lane["number"]])
    if lane["state"] != "stopped":
        raise Refused(["lane %s has not stopped: it is %s" % (lane["number"], lane["state"])])
    was_held = is_on_hold(lane)
    for field in ("needs", "again", "terminal", "on_hold"):
        lane.pop(field, None)
    lane["state"] = "running"
    return "Lane %s %sgets a new session at the next round, in its worktree, with the steps that are left." % (
        lane["number"], "is off hold, and " if was_held else "")


def came_in(board, lane):
    """A lane is added to what is left: under a goal that runs it came later. Gives what to say, or ""."""
    goal = goal_of(board, lane) if isinstance(lane, dict) else None
    if not is_run(goal) or lane.get("later") is True:
        return ""
    lane["later"] = True
    _steps_of_run(goal, lane)
    return ("%s came after the run of %s began: the run does not start it. Offer it to the person, and on their "
            "\"take it in\": python board.py in %s" % (lane.get("id"), goal["name"], lane.get("id")))


def take_back(board, name):
    """A goal that runs is manual again. Gives what to say of it: which lanes are to be told."""
    goal = _goal(board, name)
    there = [lane for lane in under_way(board) if lane.get("goal") == goal["name"] and by_night(lane)]
    # One whose list is through is off the goal already, and may have lanes at work: its end is said the same.
    if is_night(goal) or (there and not is_run(goal)):
        goal.pop("night", None)
        return "The night of %s is over: nothing more of it starts.%s" % (
            goal["name"], " What is under way goes on to where it stops for the person: %s." % _and("lane %d" % lane["number"] for lane in there) if there else "")
    if not is_run(goal):
        raise Refused(["the %s goal is manual already" % goal["name"]])
    for k in ("run",) + OF_A_RUN:
        goal.pop(k, None)
    goal["ready"] = [line for line in goal.get("ready", []) if line["line"] != "how"]
    if not goal["ready"]:
        del goal["ready"]
    for lane in board["left"]:
        if lane.get("goal") == goal["name"]:
            lane.pop("later", None)
            if kind_of(lane) == "worker":
                lane["steps"] = [{"name": step} for step in EACH_ITEM]
    told = []
    for lane in under_way(board):
        if lane.get("goal") != goal["name"] or not by_run(lane):
            continue
        # It is the person's lane from now on: it takes one of their places, and the planner looks after it.
        del lane["picked"]["by"]
        lane.pop("again", None)
        last = lane["steps"][-1]
        if last["name"] == "land" and not last["done"]:
            last["name"] = "stop for you"
            told.append(lane)
    line = "%s is manual again: each free place waits for \"go\", and its lanes under way are yours." % goal["name"]
    if told:
        line += " Tell %s to stop for the person in the place of landing, unless its landing is under way: %s." % (
            "its session" if len(told) == 1 else "each of these sessions",
            ", ".join("lane %d%s" % (lane["number"], " (%s)" % lane["terminal"] if "terminal" in lane else "") for lane in told))
    return line


def hold(board, name, held_now):
    """Nothing new starts for a goal that runs, or it is filled again. Gives what to say of it."""
    goal = _goal(board, name)
    if is_night(goal):
        raise Refused(["the %s goal has a night, which is not held: back ends it" % goal["name"]])
    if not is_run(goal):
        raise Refused(["the %s goal is manual: there is no run to hold. \"Go\" starts each of its lanes" % goal["name"]])
    if (goal.get("held") is True) == held_now:
        return "Nothing changed: %s." % ("%s is held already" % goal["name"] if held_now else "nothing is held")
    if held_now:
        goal["held"] = True
        return "%s is held: nothing new starts for it, and what is under way goes on to its end." % goal["name"]
    del goal["held"]
    return "%s goes on: its free places are filled again." % goal["name"]


def past_the_line(board, week):
    """Why the swarms start nothing new, with so many percent of the week's limit used, or "" when they may."""
    line = board["dial"].get("week", USUAL_WEEK)
    return "the week is at %d%%, and nothing new starts past %d%%" % (week, line) if week is not None and week >= line else ""


WALK = "walk-"
# What a line of fill begins with that says which goal was left out, and why (swarm.py).
LEFT_OUT = "Left out, "
# What a release or an install of a goal waits for while that goal is on a branch of its own (swarm.py).
ON_MAIN = "the %s goal is on main"


def waits_for_main(lane):
    """Whether a lane that is left has to wait until its goal is on main: the walkthrough comes before that."""
    return any(tie.get("what") == ON_MAIN % lane.get("goal") for tie in _objects(lane, "needs_first"))


def walk_id(board, goal):
    """The id of the lane of a goal's walkthrough: walk- and the word its branch has, and a number after it when a
    lane of the file has that id already, as the walkthrough before this one, or one of a goal whose name gives
    the same word."""
    word = new = WALK + (branches.word_of(goal["name"]) or str(goal["issue"]["number"]))
    taken, n = [lane.get("id") for lane in _objects(board, "lanes") + _objects(board, "left")], 1
    while new in taken:
        n += 1
        new = "%s-%d" % (word, n)
    return new


def walk_due(board):
    """The goals whose run is at its end: a swarm runs them, nothing of their plan is left or under way,
    and no walkthrough was started for that. A lane that came later and was not taken in is outside the plan,
    and one that waits until the goal is on main comes after the walkthrough."""
    busy = [lane.get("goal") for lane in under_way(board)] + [lane.get("goal") for lane in board["left"]
                                                              if not came_later(board, lane) and not waits_for_main(lane)]
    return [goal for goal in board["goals"] if is_run(goal) and goal.get("held") is not True and goal.get("walked") is not True
            and goal["name"] not in busy and "issue" in goal]


def fill(board, at, week=None, settings=None, faults=None):
    """Every lane that a run starts by itself starts, and a run that is at its end gets its walkthrough, a
    lane this makes. Gives the lanes that started, or why none did. A goal of which one cannot start is left
    out from there on, and the others go on: `faults` gets a line for each such goal."""
    plan = work_out(board)
    why_not = past_the_line(board, week)
    if why_not:
        # Said only when it holds something back.
        return [], why_not if plan["auto"] or walk_due(board)[:max(0, plan["free_swarm"])] else _swarm_line(board, plan)
    new, left_out = [], []
    while True:
        # One at a time: what a goal's fault would have taken a place for is worked out again without it.
        plan = work_out(board, left_out)
        due = [goal for goal in walk_due(board) if goal["name"] not in left_out] if plan["free_swarm"] else []
        if not plan["auto"] and not due:
            break
        name = plan["auto"][0]["goal"] if plan["auto"] else due[0]["name"]
        kept, number = json.dumps(board), _lowest(set(_numbers(board)))
        try:
            if plan["auto"]:
                _start_by_itself(board, plan["auto"][0], number, at)
            else:
                _start_walk(board, due[0], number, at, settings)
            errs = check(board, numbered=False)
            if errs:
                raise Refused(errs)
        except (Refused, models.Refused) as e:
            board.clear()
            board.update(json.loads(kept))
            left_out.append(name)
            if faults is not None:
                faults.append("%sthe %s goal: %s" % (LEFT_OUT, name, "; ".join(line.strip() for line in str(e).splitlines())))
            continue
        new.append(number)
    return new, "" if new else _swarm_line(board, plan)


def _start_by_itself(board, lane, number, at):
    """A lane that is left starts for its goal's run, or for the night on it."""
    night = is_night(goal_of(board, lane))
    if night:
        # Whatever its steps were, it stops before it lands.
        lane["steps"] = [{"name": step} for step in EACH_ITEM]
    _start(board, lane, number, ("a night on the %s goal" if night else "run the %s goal") % lane["goal"], at, by="night" if night else "run")


def _start_walk(board, goal, number, at, settings):
    """The lane of a goal's walkthrough is made, and starts."""
    lane = {"number": number, "id": walk_id(board, goal), "goal": goal["name"], "repo": goal["issue"]["repo"],
            "title": "the walkthrough of the %s goal" % goal["name"], "issues": [dict(goal["issue"])],
            "picked": {"at": at, "words": "run the %s goal" % goal["name"], "by": "run"},
            "steps": [{"name": "walk through", "done": False, "by": "walker"}], "state": "running"}
    if settings:
        lane["runs"] = by_rule(settings, lane)
    board["lanes"].append(lane)
    goal["walked"] = True


def gather(board):
    """What a run landed without the person is listed on its goal, for the end: each issue of a lane that a
    run started, whose last step is the landing and is done."""
    for lane in _objects(board, "lanes"):
        steps = _objects(lane, "steps")
        goal = goal_of(board, lane)
        if not (goal and by_run(lane) and lane.get("state") == "ended" and steps and steps[-1].get("name") == "land"
                and all(step.get("done") is True for step in steps)):
            continue
        for issue in lane.get("issues", []):
            if isinstance(issue, dict) and _issue_key(issue) not in [_issue_key(x) for x in goal.get("landed", [])]:
                goal.setdefault("landed", []).append(dict(issue))


def would(board, name, words, week=None):
    """What a run of a goal would be, as lines: what is missing for one, its lanes in order, and the limits."""
    board = json.loads(json.dumps(board))
    goal = _goal(board, name)
    no_night_yet(goal)
    stops, stops_at, included = read_run(board, goal, words) if words else (None, [], None)
    missing = open_lines(goal)
    lines = ["The %s goal, run by a swarm: %s, %s." % (
        goal["name"], {None: "what the person sees is not said yet (each item, or only the end)", STOPS[0]: "a stop at each item",
                       STOPS[1]: "only the end" + (", and a stop at " + _and(stops_at) if stops_at else "")}[stops], included or INCLUDED[0])]
    lines.append("Ready: yes." if not missing else "Not ready. Open on its checklist:")
    lines += ["  " + line for line in missing]
    if not is_run(goal):
        goal.update(run="swarm", stops=stops or STOPS[1], included=included or INCLUDED[0], since="now")
        if stops_at and goal["stops"] == STOPS[1]:
            goal["stops_at"] = stops_at
        for lane in board["left"]:
            if lane.get("goal") == goal["name"]:
                lane.pop("later", None)
                _steps_of_run(goal, lane)
    settle(board)
    plan = work_out(board)
    lines.append("Its lanes, in order:")
    mine = [lane for lane in board["left"] if lane.get("goal") == goal["name"]]
    for lane in mine:
        steps = " → ".join(step["name"] for step in lane["steps"]) if stops or kind_of(lane) != "worker" else "its steps follow what the person sees"
        says = _says(board, plan, lane)
        # What it would collide with is said also where it waits for something else first: it tells how many run at once.
        beside = [] if "collide" in says else [tie["lane"] for tie in lane.get("collides_with", []) if not tie.get("anyway")]
        lines.append("  %s (%s): %s. %s. %s%s%s" % (lane["id"], lane["repo"], lane["title"], steps, says,
                                                     ", and not beside %s: they would collide" % _and(beside) if beside else "",
                                                     ". On %s" % runs_on(lane) if "runs" in lane else ""))
    if not mine:
        lines.append("  Nothing is left to start in it.")
    busy = [lane for lane in plan["under_way"] if lane.get("goal") == goal["name"]]
    if busy:
        lines.append("Under way already, and not changed by the run: %s." % ", ".join("lane %d" % lane["number"] for lane in busy))
    lines.append("The limits: %s at once for the swarm, and nothing new once %d%% of the week are used%s." % (
        AT_ONCE[plan["swarm"] - 1], board["dial"].get("week", USUAL_WEEK), "" if week is None else ", which is at %d%% now" % week))
    alone = [lane["id"] for lane in mine if not of_run(board, lane)] + [
        "%s (%s)" % (lane["id"], tie["what"]) for lane in mine for tie in lane.get("needs_first", []) if "what" in tie]
    if alone:
        lines.append("Not by itself, each waits for the person's word: %s." % ", ".join(alone))
    return lines


def _says(board, plan, lane):
    """What the rule says of a lane that is left, in a few words."""
    if "number" in lane:
        return 'lane %d, "go" starts it' % lane["number"]
    held_by = why(board, lane)
    if held_by:
        return held_by
    if came_later(board, lane):
        return "came after the run began: \"take it in\" puts it in the run"
    if is_night(goal_of(board, lane)) and of_run(board, lane):
        return "starts tonight by itself" if lane in plan["auto"] else "starts tonight by itself once a place of the swarm is free"
    if of_run(board, lane):
        if goal_of(board, lane).get("held") is True:
            return "its run is held"
        return "starts by itself" if lane in plan["auto"] else "starts by itself once a place of the swarm is free"
    if is_run(goal_of(board, lane)):
        return "can start, and waits for \"go\": the run does not include it"
    return "can start"


def _swarm_line(board, plan=None):
    """What the swarms may take and what follows from it, or "" when no goal runs."""
    plan = plan or work_out(board)
    if not plan["swarm"]:
        return ""
    names = [goal["name"] + (", held" if goal.get("held") is True else "") for goal in board["goals"] if is_run(goal)]
    nights = ["%s has a night until %s" % (goal["name"], goal["night"]["until"]) for goal in board["goals"] if is_night(goal)]
    who = " and ".join((["a swarm runs " + _and(names)] if names else []) + nights)
    parts = ["%s: %d at once, %s" % (who, plan["swarm"], "%d free" % plan["free_swarm"] if plan["free_swarm"] else "no place free")]
    if plan["auto"]:
        parts.append("%s %s by itself" % ("the run starts" if names else "the night starts", _and(lane["id"] for lane in plan["auto"])))
    elif plan["free_swarm"]:
        parts.append("nothing of it can start")
    parts.append("nothing new past %d%% of the week" % board["dial"].get("week", USUAL_WEEK))
    return " · ".join(parts)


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


def save(board, path, settings=None, before=()):
    """Check, stamp and write the board, whole or not at all. `settings`: what each kind of agent runs on.
    With none, what the lanes run on stays as it is. `before`: as for follow."""
    board["version"] = VERSION
    board["written"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    # The program that fills a run's places writes the file too, and it stays the planner's.
    if not os.environ.get("DEV_BOARD_KEEPS_PLANNER"):
        board["planner"] = os.environ.get("HC_TERMINAL_ID") or None
    taken = set(_numbers(board))
    for lane in _objects(board, "lanes"):
        if "number" not in lane:
            _number(lane, _lowest(taken))
    if isinstance(board.get("goals"), list):
        gather(board)
    errs = check(board, numbered=False)
    if errs:
        raise Refused(errs)
    settle(board)
    if settings:
        follow(board, settings, before)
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


def _many(n, one, more):
    return "%d %s" % (n, one if n == 1 else more)


def _plan_line(board):
    """The dial, and what follows from it."""
    plan = work_out(board)
    parts = ["%d at once, %s" % (board["dial"]["lanes"], "%d free" % plan["free"] if plan["free"] else "no place free")]
    if plan["go"]:
        parts.append("\"go\" starts " + ", ".join(
            "%d %s%s" % (lane["number"], lane["id"], " (%s)" % runs_on(lane) if "runs" in lane else "") for lane in plan["go"]))
    more = len([lane for lane in plan["can"] if not of_run(board, lane) and not came_later(board, lane)]) - len(plan["go"])
    if more:
        parts.append("%d more can start" % more)
    if plan["wait"]:
        parts.append("%s to wait" % _many(len(plan["wait"]), "has", "have"))
    if plan["free"] > len(plan["go"]):
        parts.append("nothing else can start" if plan["go"] else "nothing can start")
    return " · ".join(parts)


def summary(board):
    """One line that counts what the board holds: what the answer's last line says too."""
    lanes = ["%d %s" % (l["number"], "on hold" if is_on_hold(l) else l["state"]) for l in board["lanes"]]
    on_hold = [l for l in board["lanes"] if is_on_hold(l)]
    numbers, terminals = [l["number"] for l in on_hold], [l["terminal"] for l in on_hold if "terminal" in l]
    asks = [ask for ask in board["asks"] if not ask["lanes"] or any(x not in numbers for x in ask["lanes"])]
    parts = [_many(len(lanes), "lane", "lanes") + (": " + ", ".join(lanes) if lanes else ""), _plan_line(board)]
    if _swarm_line(board):
        parts.append(_swarm_line(board))
    parts.append(_many(len(asks), "question", "questions") + " of the planner's")
    waits = ["lane %d" % w["lane"] if "lane" in w else ("%s #%d" % (w["issues"][0]["repo"], w["issues"][0]["number"]) if w["issues"] else w["tab"])
             for w in board["waits"] if w.get("lane") not in numbers and w["terminal"] not in terminals]
    parts.append(_many(len(waits), "session waits", "sessions wait") + (": " + ", ".join(waits) if waits else ""))
    if board["could"]:
        parts.append(_many(len(board["could"]), "other offer", "other offers"))
    if board["told"]:
        parts.append('%d told, waiting for "got it"' % len(board["told"]))
    if board["notes"]:
        parts.append("%d only to know" % len(board["notes"]))
    return " · ".join(parts)


def all_left(board):
    """All that is left, a line each, in order, with what the rule says of it."""
    plan = work_out(board)
    lines = [_plan_line(board)] + ([_swarm_line(board, plan)] if plan["swarm"] else [])
    for lane in board["left"]:
        says = _says(board, plan, lane)
        beside = [tie["lane"] for tie in lane.get("collides_with", []) if _ran_anyway(tie) and _is_open(board, tie)]
        lines.append("%s (%s, %s): %s. %s%s%s" % (lane["id"], lane.get("goal", "no goal"), lane["repo"], lane["title"], says,
                                                  ", beside %s anyway" % _and(beside) if beside else "",
                                                  ". On %s" % runs_on(lane) if "runs" in lane else ""))
    return "\n".join(lines + ([] if plan["can"] or plan["wait"] else ["Nothing is left."]))


def started(lane, settings, unread):
    """What to say of a lane that was just picked. `unread`: its row said nothing of what it runs on, nor of
    how hard it is, so nobody has looked."""
    line = "Lane %d is %s: %s (%s)" % (lane["number"], lane["id"], lane["title"], " → ".join(step["name"] for step in lane["steps"]))
    if "runs" not in lane:
        return line
    if unread:
        return line + (". On %s, as usual work, but nobody has read how hard its issue says it is. Read that before its session "
                       "is opened, and where it says: set lanes.%d.how_hard, then runs %d rule"
                       % (model_of(lane), lane["number"], lane["number"]))
    line += ". On %s" % runs_on(lane)
    now = by_rule(settings, lane) if settings and lane["runs"]["by"] in BY_RULE else lane["runs"]
    return line if now == lane["runs"] else line + ", as its row said. The settings give %s by now" % runs_on(dict(lane, runs=now))


def said(done, board, was, settings, why_not):
    """What a command says at its end. `was`: upgrade's, for a file of an older form. `settings` and
    `why_not`: what settings_now gave."""
    out(done + ": " + summary(board))
    late = behind(board, settings) if settings else []
    if late:
        out("Behind the settings in what they run on: %s. python board.py runs puts that right" % ", ".join(late))
    if why_not:
        out("What the lanes run on is left as it was, since the settings could not be read: %s" % why_not)
    if was is not None:
        out(renumbered(was, board))


def out(text, to=None):
    to = to or sys.stdout
    to.buffer.write((text + "\n").encode("utf-8"))
    to.buffer.flush()


# The commands that may write the file: each is one read, one change and one write, under the lock.
WRITES = ("write", "set", "add", "del", "go", "pick", "runs", "run", "hold", "on", "back", "in", "over", "fill", "night")


def _lock(path, wait=15.0, stale=60.0):
    """Take the lock beside the board, or give "" after waiting. One that is older than a minute was left
    behind by a command that died, and is taken over."""
    lock = path + ".lock"
    os.makedirs(os.path.dirname(os.path.abspath(lock)), exist_ok=True)
    until = time.time() + wait
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return lock
        except (FileExistsError, PermissionError):
            try:
                if time.time() - os.path.getmtime(lock) > stale:
                    os.remove(lock)
                    continue
            except OSError:
                pass
            if time.time() > until:
                return ""
            time.sleep(0.05)


def main(argv, stdin=None):
    """One command. A change of the file is made under the lock, since the planner and the program that
    fills a run's places both make them."""
    if not argv or argv[0] not in WRITES:
        return _main(argv, stdin)
    lock = _lock(board_path())
    if not lock:
        out("Refused, and the file is as it was:\n  another change of the board has been under way for a while (%s.lock)" % board_path())
        return 1
    try:
        return _main(argv, stdin)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


def _main(argv, stdin=None):
    stdin = stdin or (lambda: sys.stdin.buffer.read().decode("utf-8-sig"))
    path = board_path()
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    takes = {"check": (0, 0), "get": (0, 1), "set": (2, None), "add": (2, 2), "del": (1, 1), "pick": (2, 2),
             "left": (0, 0), "go": (1, 1), "runs": (0, None), "argv": (1, 1), "write": (0, 0), "fields": (0, 0),
             "would": (1, 2), "run": (2, 2), "hold": (1, 1), "on": (1, 1), "back": (1, 1), "in": (1, 1), "over": (1, 1), "fill": (0, 0), "night": (3, 3)}
    week = None
    if cmd in ("would", "fill") and "--week" in args:
        at = args.index("--week")
        if at + 1 < len(args) and re.match(r"^\d{1,3}(?:\.\d+)?%?$", args[at + 1]):
            week = int(float(args[at + 1].rstrip("%")))
            args = args[:at] + args[at + 2:]
    if cmd in ("-h", "--help", "help", ""):
        out(__doc__.strip())
        return 0 if cmd else 2
    # What a set depends on, and what it takes away, stand before its paths.
    depends, away = [], []
    while cmd == "set" and len(args) >= 2 and args[0] in ("--if", "--del"):
        (depends if args[0] == "--if" else away).append(args[1])
        args = args[2:]
    least, most = takes.get(cmd, (0, 0))
    least = 0 if away else least
    if cmd not in takes or len(args) < least or (most is not None and len(args) > most) or (cmd == "set" and len(args) % 2) \
            or (cmd == "runs" and len(args) == 1):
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
            # A board with no version is of this one: whoever writes one leaves that to the script.
            was = upgrade(board)
            for k, v in empty().items():
                board.setdefault(k, v)
            settings, why_not = settings_now()
            save(board, path, settings)
            said("Written", board, was, settings, why_not)
            return 0
        board = load(path)
        was = upgrade(board)
        if was is not None and not check(board, numbered=False):
            settle(board)
        if (cmd == "check" or cmd == "runs" and not args) and not os.path.exists(path):
            out("There is no board: %s is not there." % path)
            return 0
        if cmd == "check":
            errs = check(board)
            if errs:
                raise Refused(errs)
            said("In order", board, was, *settings_now())
            return 0
        if cmd == "get":
            part = get(board, args[0]) if args else board
            out(json.dumps(part, ensure_ascii=False, indent=2))
            return 0
        if cmd in ("left", "go", "pick", "runs", "argv", "would", "run", "hold", "on", "back", "in", "over", "fill", "night"):
            errs = check(board)
            if errs:
                raise Refused(errs)
        if cmd == "left":
            out(all_left(board))
            return 0
        if cmd == "would":
            out("\n".join(would(board, args[0], args[1] if len(args) > 1 else "", week)))
            return 0
        settings, why_not = settings_now()
        if why_not and cmd in ("runs", "argv"):
            raise Refused(why_not.splitlines())
        if cmd == "argv":
            out(json.dumps(argv_of(board, settings, args[0])))
            return 0
        if cmd == "runs" and not args:
            if behind(board, settings):
                save(board, path, settings)
                said("Written", board, was, settings, why_not)
            out(all_left(board))
            return 0
        before = json.loads(json.dumps(board["left"]))
        unread = [lane["id"] for lane in before if "runs" not in lane and "how_hard" not in lane and kind_of(lane) == "worker"]
        if cmd in ("go", "pick", "fill") and settings:
            # For one from before lanes said what they run on. Any other starts on what its row said.
            follow(board, settings, before)
        there = [lane["number"] for lane in board["lanes"]] if cmd in ("go", "pick", "fill") else []
        line = ""
        if cmd == "fill":
            now = time.strftime("%Y-%m-%d %H:%M")
            over = end_nights(board, now)
            faults = []
            new, line = fill(board, now, week, settings, faults)
            over += end_nights(board, now)
            if over and not new:
                save(board, path, settings, before)
            if not new:
                if over or faults:
                    out("\n".join(over + faults))
                out("Nothing started by itself: %s." % (line or "no goal is run by a swarm"))
                return 0
            line = "\n".join(over + faults)
        elif cmd == "night":
            line = start_night(board, args[0], args[1], args[2], time.strftime("%Y-%m-%d %H:%M"))
        elif cmd == "run":
            line = start_run(board, args[0], args[1], time.strftime("%Y-%m-%d %H:%M"))
        elif cmd in ("hold", "on"):
            line = hold(board, args[0], cmd == "hold")
            if line.startswith("Nothing changed"):
                out(line)
                return 0
        elif cmd == "back":
            line = take_back(board, args[0])
        elif cmd == "in":
            line = take_in(board, args[0])
        elif cmd == "over":
            line = start_over(board, args[0])
        elif cmd == "del":
            take(board, args[0])
        elif cmd == "go":
            go(board, args[0], time.strftime("%Y-%m-%d %H:%M"), was)
        elif cmd == "pick":
            pick(board, args[0], args[1], time.strftime("%Y-%m-%d %H:%M"), was)
        elif cmd == "add":
            value = value_of(args[1], stdin)
            add(board, args[0], value)
            line = came_in(board, value) if args[0] == "left" else ""
        elif cmd == "runs":
            lanes = json.dumps(board["lanes"] + board["left"])
            line = change_runs(board, settings, args[0], " ".join(args[1:]), was)
            if json.dumps(board["lanes"] + board["left"]) == lanes:
                out(line)
                return 0
        else:
            for one in depends:
                as_it_was(board, one, stdin)
            for where, arg in zip(args[0::2], args[1::2]):
                put(board, where, value_of(arg, stdin))
            for where in away:
                take(board, where)
        save(board, path, settings, before)
        if line:
            out(line)
        for lane in board["lanes"] if cmd in ("go", "pick", "fill") else []:
            if lane["number"] not in there:
                out(started(lane, settings, lane["id"] in unread))
        said("Written", board, was, settings, why_not)
        return 0
    except Moved as e:
        out("Not changed, and the file is as it was:")
        for line in e.lines:
            out("  " + line)
        return 3
    except (Refused, models.Refused) as e:
        # What argv prints on the output is given on as it is, so why there is nothing goes beside it.
        to = sys.stderr if cmd == "argv" else sys.stdout
        out("Refused, and the file is as it was:", to)
        for line in e.lines if isinstance(e, Refused) else str(e).splitlines():
            out("  " + line, to)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
