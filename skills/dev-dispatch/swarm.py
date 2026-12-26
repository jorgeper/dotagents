#!/usr/bin/env python3
"""A goal that a swarm runs: whether it is ready for one, and the program that fills its places.

    python swarm.py ready <goal> [<file>]   work out the checklist of a goal that is now, write it in the
                                            planner's file and print it. <file>: the text of the goal's
                                            issue, for when it was read already. Without it, gh reads it
    python swarm.py tonight <goal> [<how many>] [<file>]
                                            what one night on a goal with no end would take: its light issues
                                            that can start, in order, five when not said, and why not the
                                            others. It changes nothing. <file>: as for ready
    python swarm.py night <goal> <lanes> [<hour>] [<file>]
                                            the night begins, with the lanes the person said yes to, by their
                                            ids with commas between them. Nothing of it starts after that
                                            hour (7, or 8:30), 7 in the morning when not said
    python swarm.py stages <repo> <number> [json]
                                            where a goal stands on the way from an idea to the planner, by
                                            the stages of stages.md in the dev-goals skill, from its issue
                                            and the planner's file. For any goal, whatever its place
    python swarm.py week                    how many percent of the week's limit are used, as a session's
                                            status line says it. Nothing when no session shows it
    python swarm.py message <lane>          the first message of a lane's session, as it is sent
    python swarm.py tick                    one round: look at each lane a run started, start what a run
                                            starts by itself, open the sessions, and say what happened
    python swarm.py watch [<seconds>]       a round every so often, 60 seconds when not said, until no goal
                                            is run by a swarm. This is the program: it runs in a tab of its
                                            own, and needs no model
    python swarm.py start                   open that tab, when the program does not run yet
    python swarm.py files                   which lanes of a run change a file that other work changes too

A round does only what takes no judgment, by the rules of board.md ("A goal that a swarm runs"):

- a lane a run started whose item landed, on the branch of its goal or on main, has ended: its worktree is gone,
  and GitHub says of each of its issues that it landed. That a commit names an issue is no proof;
- a session that ended, or stopped without a word, is started over or told to go on, once. The second time
  its lane stops for the person. With the worktree and the branch gone there is nothing to go on with: the item
  was given up, or landed in a way nobody can tell, and its lane stops;
- a session that waits for the person, or at a question of its harness, has its lane stopped;
- every lane that a run or a night starts by itself starts (board.py fill), unless the week is past the line;
- a night whose time is over, or whose list has all started, is taken off its goal (board.py fill too);
- a lane with no session gets its worktree, made from the branch of its goal (branches.py), and its session,
  with all of its steps in the first message. One of a night is made from main: a goal with no end has no branch;
- an item that is closed or built already is not started, and neither is one that a session is at work on;
- a lane that is started over has one session: the one before it is told so, and holds the item no more;
- a release or an install of a goal that is on its branch has to wait until the goal is on main;
- a release or an install that a run includes is left to the planner, which is told that it is due;
- a label that the agent of a lane should have, its item and its goal say, and that is missing is written.

What a round could not read decides nothing: a session of which the terminal app says nothing, a repo
whose worktrees git does not list, an issue of which GitHub says nothing. Its lane is left as it is, with nothing
written and nothing sent, and is looked at again at the next round. A session is gone only when the terminal app says that it is.

The planner's file says what was done: a lane's state, its terminal, how often it was started over. What the
program has to remember besides, how long a session has been silent say, is in a file of its own beside
it, swarm.json. A session is written down there before it is opened, and again once it is there: a round that
is cut off in between leaves none that nobody knows of.

The planner is sent one line when a lane stopped for the person or did not start, when one is started over and
its old session is to stop or its tab can be closed, when the goal's branch could not take main in, when a release
or an install is due, and when the program itself is in the way: a round failed, two in a row were refused, a
session is open that the file does not name, the settings cannot be read. For nothing else.

A round decides from what it read, and the planner writes its file too. So each change of a lane is made
only if the lane is as the round saw it (board.py set --if): one that was changed in between is left as it
was written, and is looked at again at the next round.

The files are $DEV_BOARD and $DEV_SWARM when those are set, for a try that must not touch the real ones.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import json
import os
import re
import sys
import time

# board.py and models.py stand beside this script, in a folder that is installed as it is.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board  # noqa: E402
import branches  # noqa: E402

models = board.models
Refused = board.Refused
Moved = board.Moved
NotKnown = branches.NotKnown
run, MAIN, NO_END, NOT_THERE = branches.run, branches.MAIN, branches.NO_END, branches.NOT_THERE
row, slash, top_line, worktrees, worktrees_folder = branches.row, branches.slash, branches.top_line, branches.worktrees, branches.worktrees_folder
issues_named = branches.numbers_in

# How long a session may be silent before it is told to go on, and how long a round may take before
# another one takes its place, in seconds.
QUIET = 300
# A program that was not heard of for longer than this may be stuck. It says that it is there before each
# lane of a round, since a whole round may take longer.
STUCK = 300
# A session whose own status line says that this share of the 5-hour limit is used was stopped by the limit:
# its silence is not counted, and it is told to go on this often, until it works again.
LIMIT, LIMIT_EVERY = 97, 1800
ROUND = 600
# What a lane needs, in the words the program writes. Only a lane that says one of these is set going
# again by the program: any other was stopped by the planner or the person.
WAITS = "its agent waits for you"
ASKS = "its agent waits at a question of its harness"
TWICE = "its agent stopped twice without a word"
ENDED = "its agent ended twice without a word"
WALKED = "the walkthrough is written: is the goal reached?"
# The same for a goal that is on a branch of its own: it cannot be reached before it is on main.
WALKED_APART = "the walkthrough is written: does the goal go on main?"
# A tab that came back after a restart with no session in it has a shell in front: nothing is sent there.
SHELL = "its agent is not in its tab any more"
# What the planner writes of a lane after a restart (planner.md, "After a restart").
RESTART = "a restart cut it off"
# Not started, or not started over, and for the planner to settle: the program sets none of these going again.
NOTHING_LEFT = "its worktree and its branch are gone, and GitHub does not say that it landed"
HELD = "an agent is at work on it already"
OURS = (WAITS, ASKS, WALKED, WALKED_APART, SHELL, RESTART)
# As the program wrote them up to 1.8.0: a lane that was stopped then is still the program's.
OURS += tuple(needs.replace("its agent", "its session") for needs in (WAITS, ASKS, SHELL))
# The programs that are a shell, as restart.py of dev-restart has them: test_swarm.py holds the two equal.
SHELLS = ("powershell", "pwsh", "cmd", "bash", "zsh", "sh", "dash", "fish", "nu")
# A lane's steps, as its session is told them.
IN_WORDS = {"start": "build it", "build": "build it", "review": "review it", "fix": "fix the clear findings",
            "review by another": "have another session use it and review it",
            "try by another": "have another session try it", "land": "land it"}
STOP = "stop for you"
# What the program's own file keeps of each lane, by the lane's id: since when its session is silent, the
# first message it was sent, which session was told to go on, when it was last told so at its limit, why
# nothing could be read of it, where its session stood when the program stopped the lane, a session that is
# being opened for it, or that the planner's file does not name yet, the session it had last with the name of
# its worktree, the one that was told that another takes its place, and how many rounds in a row its labels
# could not be written.
OF_A_LANE = ("quiet", "sent", "nudged", "limit", "unknown", "stopped", "opened", "session", "leaving", "labels")
# The labels of an item's second session: a reviewer's, and a tester's (reviewer.md).
SECOND = ("dev.review", "dev.try")
# The label of a session whose lane was started over: what it held. It holds that no more.
WAS = "dev.was"
# After how many rounds of labels that could not be written the planner is told, and how long the words in the
# name of a tab may be.
LABEL_ROUNDS = 3
TITLE_LENGTH = 40
MARK = re.compile(r"<!--\s*dev-interview\b([^>]*?)-->")


def read_json(text):
    """What a command printed, read as JSON, or None when it is none. Lines before it are passed over."""
    try:
        return json.loads(text)
    except ValueError:
        pass
    lines = text.splitlines()
    for at, line in enumerate(lines):
        if line.lstrip()[:1] in ("{", "["):
            try:
                return json.JSONDecoder().raw_decode("\n".join(lines[at:]).lstrip())[0]
            except ValueError:
                return None
    return None


def out(text):
    board.out(text)


# ---- where things are on this machine ----

def home():
    """The folder the person's clones live in."""
    try:
        with open(os.path.expanduser("~/.config/dev/home"), "rb") as f:
            named = f.read().decode("utf-8-sig").strip().splitlines()
        if named and named[0].strip():
            return os.path.expanduser(named[0].strip())
    except OSError:
        pass
    return os.path.expanduser("~/src")


def last_line(text):
    """The last line of what a command said, for a line of the program's own."""
    return (text.strip().splitlines() or ["it said nothing"])[-1][:200]


def main_of(repo):
    """A repo's main checkout, or "" when it has no clone here."""
    folder = os.path.join(home(), repo)
    return folder if os.path.exists(os.path.join(folder, ".git")) else ""


# What the row "Prove a change" ends with once its way was run and nothing of the person's had changed
# (dev-setup, "Try the Prove a change row once"). The panel reads the same words.
TRIED = re.compile(r"(?:^|\s)Tried on (\d{4}-\d{2}-\d{2})\.?$")


def tried_on(cell):
    """The day a row says it was tried on ("... Tried on 2026-03-09."), or "" when it does not say."""
    m = TRIED.search(cell.strip())
    return m.group(1) if m else ""


def proof_of(main):
    """How far a clone says how a change is proven: False with no such row, "untried" with a row that nobody
    has tried, and with one that was tried the day it says."""
    cell = row(main, "Prove a change")
    return (tried_on(cell) or "untried") if cell else False


def not_proven(repo, known):
    """What keeps an agent from using a repo, in words, or "" when nothing does. known: None with no clone
    here, False with no row, "untried" with a row that nobody has tried, anything else with one that was."""
    if known is None:
        return "%s has no clone on this machine" % repo
    if known is False:
        return "%s does not say how a change is proven" % repo
    if known == "untried":
        return "%s says how a change is proven, and nobody has tried that yet" % repo
    return ""


def set_up(main):
    """Whether a repo is set up for the dev skills."""
    try:
        with open(os.path.join(main, "AGENTS.md"), "rb") as f:
            return "## How work is done here" in f.read().decode("utf-8-sig")
    except OSError:
        return False


def is_own(lane, issue):
    """Whether an issue is filed in the repo that a lane is built in."""
    return issue.get("repo", "").lower() == lane["repo"].lower()


def numbers(lane):
    """The numbers of a lane's issues in its own repo."""
    return [issue["number"] for issue in lane.get("issues", []) if is_own(lane, issue)]


def elsewhere(lane):
    """A lane's issues that are filed in another repo than the one it is built in."""
    return [issue for issue in lane.get("issues", []) if not is_own(lane, issue)]


def in_a_name(issue):
    """An issue of another repo in a worktree's name: kiln-3."""
    return "%s-%d" % (re.sub(r"[^a-z0-9]+", "-", issue["repo"].lower()).strip("-"), issue["number"])


def slug_of(lane):
    """What a lane's worktree is called: its issues' numbers, those of another repo after that repo's name, then its id."""
    return "-".join([str(n) for n in numbers(lane)] + [in_a_name(issue) for issue in elsewhere(lane)] + [lane["id"]])


def is_for(name, lane):
    """Whether a worktree of that name holds a lane's item: the one the program would make, or one that someone
    made for one of its issues, which is named for the issue's number."""
    # One from before an issue of another repo was in the name has the lane's own numbers and its id.
    if name in (slug_of(lane), "-".join([str(n) for n in numbers(lane)] + [lane["id"]])):
        return True
    rest = re.sub(r"^(?:\d+-)+", "", name) + "-"
    return any(n in issues_named(name) for n in numbers(lane)) or any(rest.startswith(in_a_name(issue) + "-") for issue in elsewhere(lane))


def worktree_of(main, lane):
    """The worktree that holds a lane's item, as (folder, slug), or None. NotKnown when git does not list the
    worktrees."""
    for folder, branch in worktrees(main):
        name = os.path.basename(folder)
        if is_for(name, lane) or branch == "work/" + slug_of(lane):
            return folder, name
    return None


def github_of(lane, issue):
    """The GitHub owner and name of the repo an issue is filed in, or None: from that repo's clone here, and with
    none the owner of the lane's own repo."""
    own = branches.owner_of(main_of(lane["repo"]))
    if is_own(lane, issue):
        return own
    return branches.owner_of(main_of(issue["repo"])) or ((own[0], issue["repo"]) if own else None)


def as_named(lane, issue):
    """An issue as a commit in the lane's repo names it: #14, or someone/kiln#3."""
    if is_own(lane, issue):
        return "#%d" % issue["number"]
    whose = github_of(lane, issue)
    return "%s#%d" % ("/".join(whose) if whose else issue["repo"], issue["number"])


def goal_branch(main, name):
    """The branch of a goal in a repo, or "" when it has none there: its items are then on main."""
    want = branches.branch_name(name) if main and name else ""
    return want if want and branches.is_there(main, want) else ""


def apart(b, name):
    """Whether a goal is on a branch of its own in any repo that the planner's file knows it to be in."""
    goal = next((goal for goal in b["goals"] if goal["name"] == name), {})
    lanes = [lane for lane in b["lanes"] + b["left"] if lane.get("goal") == name]
    repos = set(x["repo"] for x in lanes + goal.get("landed", []) + [goal.get("issue") or {}] if x.get("repo"))
    return any(goal_branch(main_of(repo), name) for repo in repos)


def ask_github(what):
    """What GitHub's API answers, or NotKnown."""
    status, text = run(["gh", "api", what])
    got = read_json(text) if status == 0 else None
    if not isinstance(got, (dict, list)):
        raise NotKnown("GitHub did not answer for %s: %s" % (what.split("?")[0], last_line(text)))
    return got


def path_of(lane, issue):
    """Where GitHub's API has an issue, or NotKnown when it is not known whose repo it is in."""
    whose = github_of(lane, issue)
    if not whose:
        raise NotKnown("%s has no clone here with a GitHub remote, so nothing says how its #%d stands" % (issue["repo"], issue["number"]))
    return "repos/%s/%s/issues/%d" % (whose + (issue["number"],))


def is_built(got):
    return branches.BUILT in [str(x.get("name", "")).lower() for x in got.get("labels") or [] if isinstance(x, dict)]


def done_already(lane):
    """Which issues of a lane nothing is left to do for, in words, before it is started: closed, or built. NotKnown when
    GitHub does not say."""
    said = []
    for issue in lane.get("issues", []):
        got = ask_github(path_of(lane, issue))
        how = "is closed" if got.get("state") == "closed" else "is built" if is_built(got) else ""
        said += ["%s #%d %s" % (issue["repo"], issue["number"], how)] if how else []
    return said


# What dev-done ends the comment of a landing with. It says which item landed: a commit may name an issue that it does
# not finish, and that issue gets the comment too, with the name of the item that did land.
LANDED = re.compile(r"<!--\s*dev-done\s+item=(\S+)\s.*?-->")
# Whose word a comment is: on a public repo anybody can write one.
WHOSE_WORD = ("OWNER", "MEMBER", "COLLABORATOR")


def began(lane):
    """When a lane was picked, as GitHub writes a time. Two minutes are given for clocks that do not agree."""
    at = time.mktime(time.strptime(lane["picked"]["at"], "%Y-%m-%d %H:%M"))
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at - 120))


def issue_landed(lane, issue):
    """Whether GitHub says that an issue landed since its lane began: it was closed as done, it has the label built,
    or it has the comment that dev-done writes at the landing of this item. NotKnown when GitHub does not say."""
    path, since = path_of(lane, issue), began(lane)
    got = ask_github(path)
    if is_built(got):
        return True
    if got.get("state") == "closed" and (got.get("closed_at") or since) >= since:
        # Closed as not planned, or as another one's double, is given up.
        return got.get("state_reason") in (None, "completed")
    return any(isinstance(x, dict) and x.get("author_association") in WHOSE_WORD and (x.get("created_at") or "") >= since
               and any(is_for(item, lane) for item in LANDED.findall(x.get("body") or ""))
               for x in ask_github("%s/comments?per_page=100&since=%s" % (path, since)))


def landed(main, lane):
    """Whether a lane's item landed, on main or on the branch of its goal: its worktree is gone, and GitHub says it of
    each of its issues. That a commit names an issue says nothing: work that does not finish it names it too.
    One with no issue is never taken as landed by the program. NotKnown when git or GitHub does not say."""
    return bool(lane.get("issues")) and not worktree_of(main, lane) and all(issue_landed(lane, issue) for issue in lane["issues"])


def nothing_left(main, lane, slug):
    """Whether there is nothing to go on with for a lane: its worktree is gone, and so is its branch."""
    return not worktree_of(main, lane) and not branches.is_there(main, "work/" + slug)


def named_by(main, lane):
    """Which commits since a lane began name one of its issues, on main and on the branch of its goal, in words, or "".
    It is no proof of a landing, and helps the planner to find out."""
    apart_on, found = goal_branch(main, lane.get("goal")), []
    for on, span in [(MAIN, MAIN)] + ([(apart_on, MAIN + ".." + apart_on)] if apart_on else []):
        for issue in lane.get("issues", []):
            for line in branches.refs(main, span, as_named(lane, issue), began(lane))[:1]:
                found.append("%s on %s names %s" % (line.split(" ")[0], on, as_named(lane, issue)))
    return " " + board._and(found) + "." if found else ""


# ---- the sessions ----

def no_such(status, text):
    """Whether the terminal app answered that there is no such terminal: its status 3, and an error of the
    kind not_found."""
    return status == 3 or "not_found" in text


def answers():
    """Whether the terminal app answers at all: asked for this tab, which is there, or for its core when
    this is no tab of its own."""
    me = os.environ.get("HC_TERMINAL_ID")
    status, text = run(["hc", "get", me, "--json"] if me else ["hc", "server", "status"])
    if status == 0:
        return not me or isinstance(read_json(text), dict)
    return bool(me) and status not in (NO_END, NOT_THERE) and no_such(status, text)


def session(address):
    """What the terminal app says of a session, or None when it says that there is no such terminal.

    Anything else says nothing of the session: a command that did not end, a core that is starting again,
    an answer that is no JSON. Then the terminal app is asked once whether it answers at all. If it does
    not, NotKnown. If it does, the session is asked for once more, and one that is refused again while
    the terminal app answers is gone."""
    for again in (False, True):
        status, text = run(["hc", "get", address, "--json"])
        got = read_json(text) if status == 0 else None
        if isinstance(got, dict):
            return got
        refused = status not in (0, NO_END, NOT_THERE)
        if refused and (again or no_such(status, text)):
            return None
        if again or not answers():
            break
    raise NotKnown("the terminal app does not say what became of %s" % address)


def in_front(got):
    """The name of the program in front in a terminal, without its folder and its .exe, or "". `hc get` has
    it in `foreground`, and `hc ls` in `agent`."""
    name = str((got.get("foreground") or {}).get("name") or got.get("agent") or "").replace("\\", "/").split("/")[-1].lower()
    return (name[:-4] if name.endswith(".exe") else name).lstrip("-")


def how_it_is(got):
    """A session, in one word: gone, shell, working, blocked, waits (for the person) or silent. It waits when
    it stopped one turn past the turn it wrote in its label dev.waits, or at that turn itself. shell: no
    agent says anything of the terminal and a shell is in front, as in a tab that a restart brought back
    without its session."""
    if not got or got.get("state") != "live" or got.get("exit_code") is not None or got.get("finished_ms"):
        return "gone"
    # `hc get` gives the status as an object, and `hc ls` as its one word.
    status = got.get("status") or {}
    status = {"state": status} if isinstance(status, str) else status
    state = status.get("state")
    if not state and in_front(got) in SHELLS:
        return "shell"
    # Claude Code says "working" for as long as a shell it left in the background runs: it has stopped,
    # and that stop moved no turn (planner.md, "The sessions").
    shell = state == "working" and re.search(r"\b\d+ shells? still running\b", str(status.get("msg", "")))
    if state == "blocked" or (state == "working" and not shell):
        return state
    try:
        past = int(got.get("turn")) - int((got.get("labels") or {}).get("dev.waits"))
    except (TypeError, ValueError):
        return "silent"
    return "waits" if past == 0 or (past == 1 and not shell) else "silent"


def reviewed(lane):
    """Whether a reviewer or a tester is at work on a lane's item: a terminal with the label dev.review or
    dev.try for its worktree (reviewer.md). The lane's own session has then ended its turn without a word,
    as that file says, and waits to be told: it is not silent."""
    main = main_of(lane["repo"])
    held = worktree_of(main, lane) if main else None
    for slug in sorted(set([slug_of(lane)] + ([held[1]] if held else []))):
        for label in SECOND:
            status, text = run(["hc", "ls", "--label", "%s=%s/%s" % (label, lane["repo"], slug), "--json"])
            found = read_json(text) if status == 0 else None
            found = found.get("terminals", []) if isinstance(found, dict) else found
            if not isinstance(found, list):
                raise NotKnown("the terminal app does not say whether a reviewer is at work on %s" % slug)
            for got in found:
                if isinstance(got, dict) and how_it_is(dict(got, state=got.get("state", "live"))) == "working":
                    return True
    return False


# The mark the status line prints before the limits (statusline.py), and one limit as it prints it: its
# name, a bar, the percent that is used, and when it starts anew.
HOURGLASS = "\u23f3"
ONE_LIMIT = re.compile("\\s*([^\u2588\u2591%\u21bb]+?)\\s+[\u2588\u2591]*\\s*(\\d{1,3})%(?:\\s*\u21bb\\S+)?")


def limits_of(screen):
    """What the status line on a screen says of the limits, as the percent used by each one's name:
    {"5h": 99, "week": 30, "fable wk": 4}. Only a line with the status line's mark is read, the last one on
    the screen, and there what comes after the mark: what a session talks of above is no status line."""
    for line in reversed(re.sub(r"\033\[[0-9;]*m", "", screen).splitlines()):
        if HOURGLASS not in line:
            continue
        found = {}
        for m in ONE_LIMIT.finditer(line.split(HOURGLASS)[-1].split("\u2502")[0]):
            name = " ".join(m.group(1).lower().split())
            if name not in found and int(m.group(2)) <= 100:
                found[name] = int(m.group(2))
        if found:
            return found
    return {}


def week_of(screen):
    """How many percent of the week's limit a status line says are used, or None."""
    return limits_of(screen).get("week")


def five_of(screen):
    """How many percent of the 5-hour limit a status line says are used, or None."""
    return limits_of(screen).get("5h")


def at_its_limit(address):
    """Whether a session's own status line says that its 5-hour limit is used up."""
    status, text = run(["hc", "read", address, "--lines", "0"])
    return status == 0 and (five_of(text) or 0) >= LIMIT


def week_now(b):
    """How much of the week is used, or None when no session shows it: the highest among the sessions that
    do, since a status line is as old as its session's last turn."""
    shown = []
    for address in [b.get("planner")] + [lane.get("terminal") for lane in board.under_way(b)]:
        if not address:
            continue
        status, text = run(["hc", "read", address, "--lines", "0"])
        week = week_of(text) if status == 0 else None
        if week is not None:
            shown.append(week)
    return max(shown) if shown else None


def tell(b, text):
    """One line to the planner. It may not be there, or may refuse: the file says the same."""
    if b.get("planner"):
        run(["hc", "send", b["planner"], "From the program that fills a run's places: " + text])


def spaces_now():
    """The spaces of the terminal app, with their tabs, or None when it does not list them."""
    status, text = run(["herdr-app", "ls"])
    got = read_json(text) if status == 0 else None
    got = got.get("spaces") if isinstance(got, dict) else None
    return [space for space in got if isinstance(space, dict)] if isinstance(got, list) else None


def space_of(repo):
    """The id of the space that is called after a repo, or "" when there is none. NotKnown when the terminal app does not
    list them: a second one would be made for the repo."""
    spaces = spaces_now()
    if spaces is None:
        raise NotKnown("the terminal app does not list its spaces")
    for space in spaces:
        if str(space.get("name", "")).lower() == repo.lower():
            return str(space.get("id", ""))
    return ""


def stands_in(got, folder):
    """Whether a terminal stands in a folder, or in one under it."""
    def same(path):
        return os.path.normcase(slash(path)).replace("\\", "/").rstrip("/") + "/"
    return any(isinstance(at, str) and at and same(at).startswith(same(folder)) for at in (got.get("cwd"), (got.get("foreground") or {}).get("cwd")))


def standing_in(folder):
    """The terminals of this computer that stand in a folder, as [(its address, what the terminal app says of it)]."""
    return [(address, got) for address, got in every_session() if "/" not in address and stands_in(got, folder)]


def was_given(got, task):
    """Whether a session was opened with a first message, which may have arrived cut short. In the line of a shell that
    opens it, each apostrophe stands twice."""
    given = [str(part) for part in (got.get("argv") or []) + ((got.get("foreground") or {}).get("argv") or [])]
    return any(part and task.startswith(part) for part in given) or any(task in part.replace("''", "'") for part in given)


def tab_since(opened):
    """The terminal that was about to be opened, as `opened` in swarm.json says, or "" when none came. It is known by its
    first message, and never by its tab's name."""
    return next((address for address, got in standing_in(opened["folder"])
                 if address not in opened["there"] and was_given(got, opened["task"])), "")


def every_session():
    """Every terminal that is not gone, those of other computers too, as [(its address, what the terminal app says of it)]. The
    terminal app lists them without their labels, so each is asked for. NotKnown when it does not say."""
    status, text = run(["hc", "ls", "--json"])
    found = read_json(text) if status == 0 else None
    found = found.get("terminals") if isinstance(found, dict) else found
    if not isinstance(found, list):
        raise NotKnown("the terminal app does not list its terminals")
    every = []
    for address in [str(x.get("address") or "") for x in found if isinstance(x, dict)]:
        got = session(address) if address else None
        if how_it_is(got) != "gone":
            every.append((address, got))
    return every


def held_by(got, repo):
    """The worktrees of a repo that a session's labels say it holds, by name."""
    labels = got.get("labels") or {}
    names = [x.strip() for x in [str(labels.get("dev.item") or "")] + str(labels.get("dev.items") or "").split(",")]
    return sorted(set(x.split("/", 1)[1] for x in names if x.lower().startswith(repo.lower() + "/")))


def taken_on_in(lane, others, got):
    """The worktree, by name, of another issue in which a session took on a lane's issue too, or "": it holds that worktree
    or stands in it, and a commit there names the issue. `others`: the worktrees that are not the lane's."""
    names, holds = [as_named(lane, issue).lower() for issue in lane.get("issues", [])], held_by(got, lane["repo"])
    return next((os.path.basename(folder) for folder in others if (os.path.basename(folder) in holds or stands_in(got, folder))
                 and any(name in names for name in branches.refs(folder))), "")


def at_work_on(b, main, lane, folder, but=""):
    """Which session holds a lane's item or stands in its worktree, as (its address, where it is), or None, and with it
    those whose label dev.item is only left over from a worktree that is gone, as [(address, what is said of it)].
    `folder`: the item's worktree, or "" when there is none. `but`: the session the lane had before.

    Not one of the first: a reviewer or a tester, which sits in the worktree and holds nothing; a shell that names no
    item; one that was told that another took its place, or whose worktree is gone, unless it works all the same; and one
    of another lane, whose commit may name this lane's issue and leave it to do."""
    over, others = [], [at for at, branch in worktrees(main) if branch.startswith("work/") and slash(at) != slash(folder)]
    of_lanes = [x.get("terminal") for x in b["lanes"] if x["state"] != "ended" and x["id"] != lane["id"]]
    for address, got in every_session():
        labels, how = got.get("labels") or {}, how_it_is(got)
        if address == but or any(labels.get(label) for label in SECOND + ("dev.program",)):
            continue
        holds, far = [name for name in held_by(got, lane["repo"]) if is_for(name, lane)], "/" in address
        if not holds and (far or not (folder and how != "shell" and stands_in(got, folder))):
            # One of another computer, whose address has that one's name before it, stands in no folder of this one.
            too = "" if far or how == "shell" or address in of_lanes else taken_on_in(lane, others, got)
            if too:
                return (address, "%s/%s" % (lane["repo"], too)), over
            continue
        if not far and (not folder or (labels.get(WAS) and not holds)) and how not in ("working", "blocked"):
            over += [(address, got)] if labels.get("dev.item") == "%s/%s" % (lane["repo"], slug_of(lane)) else []
            continue
        return (address, str(labels.get("where") or got.get("where") or "/".join([lane["repo"]] + holds[:1]))), over
    return None, over


def let_go(address, got, lane, slug):
    """Take a lane's item off a session: its labels say no more that it holds it, and say what it held."""
    mine = "%s/%s" % (lane["repo"], slug)
    others = [x for x in str((got.get("labels") or {}).get("dev.items") or "").split(",") if x.strip() and x.strip() != mine]
    status, text = run(["hc", "label", address, "dev.item=", "dev.items=" + ",".join(others), "dev.walk=", "dev.swarm=", "dev.planner=",
                        "dev.waits=", "%s=%s" % (WAS, mine)] + ([] if others else ["dev.goal="]))
    if status != 0:
        raise NotKnown("the labels of %s could not be taken off: %s" % (address, last_line(text)))


def open_tab(name, repo, folder, argv, task):
    """A new tab with a session in it, in the repo's space. Gives the terminal's address. NotKnown when the terminal
    app did not answer in time: the tab may be there all the same."""
    space = space_of(repo)
    if space:
        cmd = ["herdr-app", "do", "tab.new", "--name", name, "--space", space]
    else:
        cmd = ["herdr-app", "do", "space.new", "--name", repo, "--tab", name, "--machine", ""]
    cmd += ["--folder", folder, "--argv", json.dumps(argv), "--focus", "false"] + (["--task", task] if task else [])
    status, text = run(cmd)
    got = read_json(text)
    if status == NO_END:
        raise NotKnown("the terminal app did not say whether it opened an agent")
    if status != 0 or not isinstance(got, dict) or not got.get("terminal"):
        raise Refused(["the terminal app opened no agent: %s" % last_line(text)])
    return str(got["terminal"])


# ---- what a tab is called, and what its terminal says ----

def goal_issue(b, lane):
    """The issue of a lane's goal, or None when the planner's file does not have it."""
    found = (board.goal_of(b, lane) or {}).get("issue")
    # The walkthrough's own issue is its goal's.
    return found or (lane["issues"][0] if lane["id"].startswith(board.WALK) and lane["issues"] else None)


def few(words):
    """A title as it stands in the name of a tab: in typographic quotes, since Windows PowerShell loses the plain
    ones on their way to a program, and cut between two words where it is long."""
    words = " ".join(re.sub("[\"\u201c\u201d]", "", words).split())
    if len(words) > TITLE_LENGTH:
        words = (words[:TITLE_LENGTH].rsplit(" ", 1)[0] if " " in words[:TITLE_LENGTH] else words[:TITLE_LENGTH]).rstrip(" ,;:.-") + "\u2026"
    return "\u201c%s\u201d" % words


def tab_name(b, lane):
    """What the tab of a lane's agent is called (SKILL.md, "What a tab is called"). It is there to be read: no
    agent is ever found by it."""
    if lane["id"].startswith(board.WALK):
        issue = goal_issue(b, lane)
        return "Walk through the %s goal, %s" % (few(lane.get("goal", "")), "%s #%d" % (issue["repo"], issue["number"]) if issue else lane["repo"])
    where, last = [], None
    for issue in lane["issues"]:
        where.append("#%d" % issue["number"] if issue["repo"] == last else "%s #%d" % (issue["repo"], issue["number"]))
        last = issue["repo"]
    return "Build %s, %s" % (few(lane["title"]), ", ".join(where) or lane["repo"])


def labels_of(b, lane, slug):
    """What the terminal of a lane's agent says: what it holds, the goal it works for, the run, its planner."""
    walk, issue = lane["id"].startswith(board.WALK), goal_issue(b, lane)
    want = {"dev.walk": "%s/%s" % (lane["repo"], lane.get("goal", ""))} if walk else {"dev.item": "%s/%s" % (lane["repo"], slug)}
    if issue:
        want["dev.goal"] = "%s/%d" % (issue["repo"], issue["number"])
    elif not lane.get("goal"):
        want["dev.goal"] = ""        # taken out of every goal: an empty label is none
    want["dev.swarm"] = lane.get("goal", "")
    if b.get("planner"):
        want["dev.planner"] = b["planner"]
    return want


def write_labels(address, want):
    """Whether they could be written."""
    return run(["hc", "label", address] + ["%s=%s" % x for x in want.items()])[0] == 0


def keep_labels(b, lane, got, state):
    """Write the labels that the terminal of a lane's agent should have and does not: they were refused when it was
    opened, say. The two that name the goal follow the lane when it moves to another, or to none. Any other that is there
    stays as it is. Gives what to say."""
    has, key = got.get("labels"), lane["id"]
    has = has if isinstance(has, dict) else {}
    main = main_of(lane["repo"]) if "dev.item" not in has and not key.startswith(board.WALK) else ""
    held = worktree_of(main, lane) if main else None
    want = {k: v for k, v in labels_of(b, lane, held[1] if held else slug_of(lane)).items()
            if (has.get(k) or "") != v and (k in ("dev.goal", "dev.swarm") or not has.get(k))}
    if not want or write_labels(lane["terminal"], want):
        state["labels"].pop(key, None)
        return []
    state["labels"][key] = state["labels"].get(key, 0) + 1
    if state["labels"][key] != LABEL_ROUNDS:
        return []
    why = "the labels of its agent, in %s, could not be written for %d rounds (%s)" % (lane["terminal"], LABEL_ROUNDS, ", ".join(want))
    tell(b, "%s: %s. The list may not show it under its item or its goal. It is tried again at each round." % (name_of(lane), why))
    return ["%s: %s. It is tried again at each round." % (name_of(lane, True), why)]


# ---- what a session is told ----

def in_words(steps):
    """A lane's steps as its session is told them: "build it, review it, and then stop for them"."""
    said = [IN_WORDS.get(step["name"], step["name"]) for step in steps if step["name"] != STOP]
    if any(step["name"] == STOP for step in steps):
        said.append("and then stop for them")
    return ", ".join(said)


def issues_in_words(lane):
    ns = [as_named(lane, issue) for issue in lane["issues"]]
    if not ns:
        return "the item '%s'" % lane["title"].replace('"', "'")
    return "issue " + ns[0] if len(ns) == 1 else "issues " + board._and(ns)


def other_repo_words(lane):
    """What a session is told of the issues that are filed in another repo, or ""."""
    ns = [as_named(lane, issue) for issue in elsewhere(lane)]
    return "%s %s filed in another repo: each commit for it says 'Refs %s', and gh is given that repo. " % (
        board._and(ns), "is" if len(ns) == 1 else "are", ", ".join(ns)) if ns else ""


def lane_words(b, lane, steps=None):
    """What is added to a lane's first message: who asked, its steps, and where its rules are."""
    goal = board.goal_of(b, lane)
    steps = lane["steps"] if steps is None else steps
    lands = any(step["name"] == "land" for step in steps)
    # One that is still left is the run's when the run would start it.
    night = board.by_night(lane) or ("picked" not in lane and board.is_night(goal) and board.of_run(b, lane))
    of_run = not night and board.is_run(goal) and (board.by_run(lane) or ("picked" not in lane and board.of_run(b, lane)))
    who = "who runs the %s goal as a swarm and said yes to its whole plan" % goal["name"] if of_run else \
        "who said yes to this item for a night on the %s goal and is not there while it runs" % lane.get("goal", "") if night else "who picked this lane"
    left_out = ([] if lands else ["landing"]) + ["a release", "an install"]
    text = "From the person, %s: %s, in that order, without stopping in between. Not included: %s. " % (who, in_words(steps), ", ".join(left_out))
    if of_run:
        text += ("This lane lands without them. " if lands else "") + \
            "What was decided ahead, when to ask them, when to stop and what to report is in dispatched.md of the dev-dispatch skill, under 'A lane' and 'A lane of a run'."
    elif night:
        text += "When to ask them, when to stop and what to report is in dispatched.md of the dev-dispatch skill, under 'A lane', 'A lane of a run' and 'A lane of a night'."
    else:
        text += "When to stop and what to report is in dispatched.md of the dev-dispatch skill, under 'A lane'."
    by = (lane.get("runs") or {}).get("by")
    if by in ("cranked", "named"):
        text += " " + ("The person cranked this session up." if by == "cranked" else "The person named what this session runs on.")
    return text


def on_words(on):
    """What a session is told of the branch its item lands on, when that is not main."""
    return "" if on == MAIN else ("It is built on %s, the branch of its goal, and not on main: read, review and land it "
                                    "against that branch, as branch.md of the dev-goals skill says. " % on)


def first_message(b, lane, folder, slug, new=True, over=False, on=MAIN):
    """The first message of a lane's session. `new`: its worktree was just made. `over`: the session before
    this one ended without a word. `on`: what its item is built on."""
    if lane["id"].startswith(board.WALK):
        issue = goal_issue(b, lane) or {}
        return ("You are the walkthrough of the %s goal, issue #%s of %s: a session that holds no item and changes no file. "
                "Read walkthrough.md in the dev-dispatch skill's folder, and do what it says. It is lane %d of the planner's board."
                % (lane.get("goal", ""), issue.get("number", "?"), issue.get("repo", lane["repo"]), lane["number"]))
    if new:
        text = ("Work on %s, as the dev-start skill says. Its worktree is already made and this session is in it: %s, on the "
                "branch work/%s. It is new: run this repo's 'After making a worktree' step if it has one. "
                % (issues_in_words(lane), folder, slug))
        return text + other_repo_words(lane) + on_words(on) + lane_words(b, lane)
    ns = [as_named(lane, issue) for issue in lane["issues"]]
    its = "It has no issue" if not ns else "Its issue is " + ns[0] if len(ns) == 1 else "Its issues are " + board._and(ns)
    text = "Go back to %s, as the dev-start skill says: this session is in its worktree, %s. %s. Read where it stands and say so. " % (slug, folder, its)
    if over:
        text += "The session before this one ended without a word: read on its issue what is done already, and go on from there. "
    return text + other_repo_words(lane) + on_words(on) + lane_words(b, lane, [step for step in lane["steps"] if not step.get("done")] or lane["steps"])


def go_on(b, lane):
    """What a session that stopped without a word is told."""
    goal = lane.get("goal", "")
    return ("From the program that fills the places of the %s goal's run: this session stopped without a word to the planner. "
            "Go on with the steps of your lane. If you wait for the person, say so as the global rules say, with the mark that "
            "you wait. If a usage limit had stopped you, it has started anew." % goal)


# ---- the program's own file ----

def swarm_path():
    return os.environ.get("DEV_SWARM") or os.path.join(os.path.dirname(os.path.abspath(board.board_path())), "swarm.json")


def remembered():
    """What the program wrote down. Only a file that is not there is an empty one: one that cannot be read,
    or does not read as what the program writes, is refused, so that a round does not write nothing in its
    place."""
    path, raw = swarm_path(), None
    for left in range(4, -1, -1):
        try:
            with open(path, "rb") as f:
                raw = f.read()
        except FileNotFoundError:
            raw = b"{}"
        except PermissionError as e:
            # On Windows, for a moment, while another round puts a new file in its place.
            if not left:
                raise Refused(["%s cannot be read: %s" % (path, e)])
            time.sleep(0.1)
            continue
        except OSError as e:
            raise Refused(["%s cannot be read: %s" % (path, e)])
        break
    try:
        got = json.loads(raw.decode("utf-8-sig"))
    except ValueError as e:
        got = e
    if not isinstance(got, dict):
        raise Refused(["%s is not what the program wrote: %s" % (path, got if isinstance(got, ValueError) else "it holds no object"),
                       "Take the file away, and the program starts from nothing: what it had told a session is forgotten"])
    for key in ("told", "noted") + OF_A_LANE:
        if not isinstance(got.get(key), dict):
            got[key] = {}
    return got


def remember(state):
    path = swarm_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write((json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    board._replace(tmp, path)


# ---- the planner's file ----

def read_board():
    """The planner's file, in order, or a Refused that says what is wrong with it."""
    b = board.load(board.board_path())
    board.upgrade(b)
    errs = board.check(b, numbered=False)
    if errs:
        raise Refused(["the planner's file is not in order:"] + ["  " + e for e in errs[:5]])
    return b


def change(*argv):
    """One change of the planner's file, through its script, which checks it. The planner stays the one
    the file names. Gives what the script said. Refused, it raises Refused, and Moved when the change was to
    depend on something that is not so any more (set --if): the file is as it was then too."""
    said = []

    class Sink(object):
        class buffer(object):
            write = staticmethod(lambda raw: said.append(raw.decode("utf-8")))
            flush = staticmethod(lambda: None)

    kept, was = sys.stdout, os.environ.get("DEV_BOARD_KEEPS_PLANNER")
    os.environ["DEV_BOARD_KEEPS_PLANNER"] = "1"
    sys.stdout = Sink()
    try:
        status = board.main(list(argv), stdin=lambda: "")
    finally:
        sys.stdout = kept
        if was is None:
            del os.environ["DEV_BOARD_KEEPS_PLANNER"]
        else:
            os.environ["DEV_BOARD_KEEPS_PLANNER"] = was
    text = "".join(said)
    if status == 3:
        raise Moved([line.strip() for line in text.strip().splitlines()[1:]] or ["the file is not as it was seen"])
    if status != 0:
        raise Refused(text.strip().splitlines())
    return text


def as_seen(lane):
    """What makes a change of a lane depend on what the round saw of it (set --if): it is the same lane, in
    the same state, with the same session, and it needs the same. A round decides from what it read, and
    the planner writes the file too: a lane that was changed in between is left as it was written."""
    said = []
    for field in ("id", "state", "terminal", "needs"):
        said += ["--if", "lanes.%d.%s=%s" % (lane["number"], field, "=%s" % lane[field] if field in lane else "")]
    return said


def write(lane, *sets, **more):
    """One change of a lane, made only if the lane is as the round saw it. `sets`: its fields, each
    followed by its value. `away`: the fields that are taken away, in the same change."""
    argv = as_seen(lane)
    for field in more.get("away", ()):
        argv += ["--del", "lanes.%d.%s" % (lane["number"], field)]
    for field, value in zip(sets[0::2], sets[1::2]):
        argv += ["lanes.%d.%s" % (lane["number"], field), value]
    return change("set", *argv)


def stop(lane, needs):
    write(lane, "state", "stopped", "needs", "=" + needs)


def forget(state, key):
    """Nothing is kept of a lane any more: it ended, or it has another session."""
    for part in OF_A_LANE:
        state[part].pop(key, None)


def name_of(lane, first=False):
    """A lane as it is said in a line: "lane 2 (the search box)". `first`: at the start of a sentence."""
    return "%s %d (%s)" % ("Lane" if first else "lane", lane["number"], lane["title"])


# ---- a round ----

def it_landed(lane, state):
    """A lane of a run whose item landed has ended, with all of its steps done. Gives what to say."""
    done = []
    for i, step in enumerate(lane["steps"]):
        done += [] if step.get("done") else ["steps.%d.done" % i, "true"]
    write(lane, *(done + ["state", "ended"]))
    forget(state, lane["id"])
    return ["%s landed." % name_of(lane, True)]


def is_given_up(b, main, lane):
    """A lane with nothing left to go on with stops, and the planner is told. Gives what to say."""
    why = named_by(main, lane)
    stop(lane, NOTHING_LEFT)
    tell(b, "%s stopped: %s. It was given up, or it landed in a way that nobody can tell, so it is not started over.%s"
         % (name_of(lane), NOTHING_LEFT, why))
    return ["%s stopped: %s. It is not started over." % (name_of(lane, True), NOTHING_LEFT)]


def look(b, lane, state, now):
    """One lane that a run started and that has a session: what became of it. Gives what to say, a line or
    none. NotKnown when what became of it could not be read, and Moved when the lane was changed since the
    round read the file: nothing is written of it then."""
    key, address = lane["id"], lane["terminal"]
    walk = lane["id"].startswith(board.WALK)
    main = main_of(lane["repo"])
    if state["opened"].pop(key, None):
        # It has its session. Kept, it would be taken for one that the lane has yet to get, once that is started over.
        remember(state)
    if not walk and main and landed(main, lane):
        return it_landed(lane, state)
    got = session(address)
    how = how_it_is(got)
    labelled = keep_labels(b, lane, got, state) if how not in ("gone", "shell") else []
    ours = lane["state"] == "stopped" and lane.get("needs") in OURS
    if not walk and main:
        held = worktree_of(main, lane)
        kept = state["session"].get(key)
        slug = held[1] if held else kept["slug"] if kept else slug_of(lane)
        # What "start over" takes off the lane is still known here, so that the session it had is told. `left`: whether
        # there was a worktree or a branch to go on with, when this was looked at last.
        left = bool(held) or not nothing_left(main, lane, slug)
        state["session"][key] = {"terminal": address, "slug": slug, "left": left}
        if how in ("gone", "shell", "silent") and (lane["state"] == "running" or ours) and not left:
            return is_given_up(b, main, lane)
    if walk:
        state["session"][key] = {"terminal": address, "slug": lane.get("goal", ""), "left": True}
    if walk and how == "gone" and (lane["state"] == "running" or ours):
        # A walkthrough closes its own tab once it has the person's answer (walkthrough.md): that is its
        # end, and no session that ended without a word. It is never started over.
        write(lane, "state", "ended")
        forget(state, key)
        return ["%s ended: its agent closed its tab. It is not started over." % name_of(lane, True)]
    said = labelled
    # Where its session stands: a lane that the program stopped runs again once this has moved.
    at = {"terminal": address, "turn": (got or {}).get("turn")}
    if ours and how in ("waits", "blocked", "silent") and state["stopped"].setdefault(key, at) != at:
        # Its session went on and ended its turn again between two rounds, so no round saw it at work.
        write(lane, "state", "running")
        state["stopped"].pop(key, None)
        lane = {k: v for k, v in dict(lane, state="running").items() if k != "needs"}
        said.append("%s runs again: its agent went on since the lane stopped." % name_of(lane, True))
    if how == "shell":
        # Its tab is there and its session is not: a restart brought the tab back as a shell. Nothing is
        # sent there, where a shell would take the words for a command, and no second session is opened,
        # since the first can be opened again in its own tab with its conversation: that is the planner's.
        state["limit"].pop(key, None)
        if lane["state"] != "running":
            return said
        if now - state["quiet"].setdefault(key, now) < QUIET:
            return said
        state["quiet"].pop(key, None)
        stop(lane, SHELL)
        tell(b, "%s stopped: its agent is not in its tab any more, and %s has a shell in front. Nothing was sent there. After a restart, after.py of dev-restart has the line that opens it again." % (name_of(lane), address))
        return said + ["%s stopped: its agent is not in its tab any more, and a shell is in front there." % name_of(lane, True)]
    if how != "silent":
        state["quiet"].pop(key, None)
        state["limit"].pop(key, None)
    if how == "working":
        state["stopped"].pop(key, None)
        sent = state["sent"].pop(key, None)
        argv = ((got.get("foreground") or {}).get("argv") or []) if sent else []
        if sent and len(argv) > 1 and sent not in argv and any(str(part) and sent.startswith(str(part)) for part in argv[1:]):
            run(["hc", "send", address, "The first message of this session arrived cut short. Whole, it reads: " + sent])
            said.append("%s got its first message cut short, and was sent it whole." % name_of(lane, True))
        first = lane["steps"][0]
        sets = []
        if first["name"] in ("start", "build") and not first.get("done"):
            sets += ["steps.0.done", "true"]
        if ours:
            sets += ["state", "running"]
        if sets:
            write(lane, *sets)
        return said
    if lane["state"] != "running":
        return said
    if how == "waits":
        stop(lane, WAITS if not walk else WALKED_APART if apart(b, lane.get("goal")) else WALKED)
        state["stopped"][key] = at
        tell(b, "%s stopped for the person: its agent waits for them, in %s." % (name_of(lane), address))
        return said + ["%s stopped for the person: its agent waits for them." % name_of(lane, True)]
    if how == "blocked":
        stop(lane, ASKS)
        state["stopped"][key] = at
        tell(b, "%s stopped: its agent waits at a question of its harness, in %s." % (name_of(lane), address))
        return said + ["%s stopped: its agent waits at a question of its harness." % name_of(lane, True)]
    if how == "silent":
        if reviewed(lane):
            state["quiet"].pop(key, None)
            return said
        since = state["quiet"].setdefault(key, now)
        if now - since < QUIET:
            return said
        if at_its_limit(address):
            # Nobody's fault, and it may strike several times in a long run: not counted.
            last = state["limit"].get(key)
            if last is not None and now - last < LIMIT_EVERY:
                return said
            state["limit"][key] = now
            run(["hc", "send", address, go_on(b, lane)])
            return said if last is not None else said + ["%s is at the 5-hour limit: it is told to go on every %d minutes, until it works again."
                                                         % (name_of(lane, True), LIMIT_EVERY // 60)]
        state["quiet"].pop(key, None)
        # Told once is said of the session, not of the lane: one that was started over has another.
        if state["nudged"].get(key) == address:
            stop(lane, TWICE)
            tell(b, "%s stopped for the person: its agent stopped twice without a word, in %s." % (name_of(lane), address))
            return said + ["%s stopped for the person: its agent stopped twice without a word." % name_of(lane, True)]
        state["nudged"][key] = address
        run(["hc", "send", address, go_on(b, lane)])
        return said + ["%s was silent for %d minutes, and was told to go on." % (name_of(lane, True), QUIET // 60)]
    # Gone: its program ended, or its terminal is no more.
    if lane.get("again", 0):
        stop(lane, ENDED)
        tell(b, "%s stopped for the person: its agent ended twice without a word." % name_of(lane))
        return said + ["%s stopped for the person: its agent ended twice without a word." % name_of(lane, True)]
    # One change: counted and without its session, or neither.
    write(lane, "again", "1", away=("terminal",))
    kept = state["session"].get(key)
    forget(state, key)
    if kept:
        state["session"][key] = kept
    return said + ["The agent of %s ended without a word: it is started over, once." % name_of(lane)]


def ended_elsewhere(b, lane, state):
    """A lane that did not start, since a session was at work on its item: it ends once that one landed it. Gives what
    to say. None of its steps was done here, so the run does not count it among what it landed."""
    main = main_of(lane["repo"])
    if not main or not landed(main, lane):
        return []
    write(lane, "state", "ended")
    forget(state, lane["id"])
    return ["%s ended: the agent that was at work on it has landed it." % name_of(lane, True)]


def took(b, lane, state, address, slug, task):
    """A session that was opened for a lane is written down as the lane's: its labels, and its address in the planner's
    file. Raises what the change of that file raises."""
    walk = lane["id"].startswith(board.WALK)
    # Refused, they are written at a later round (keep_labels).
    write_labels(address, labels_of(b, lane, slug))
    given = []
    for i, step in enumerate(lane["steps"]):
        given += [] if step.get("given") else ["steps.%d.given" % i, "true"]
    write(lane, *(["terminal", "=" + address] + given))
    forget(state, lane["id"])
    state["sent"][lane["id"]] = task
    state["session"][lane["id"]] = {"terminal": address, "slug": lane.get("goal", "") if walk else slug, "left": True}


def leave(b, lane, state, last):
    """The session a lane had before is told that another one takes its place, and holds the item no more. Gives whether
    the other one has to wait, since this one is still at work in the worktree, and what to say."""
    key, address, said = lane["id"], last["terminal"], []
    got = session(address)
    how = how_it_is(got)
    if how == "gone" or (got.get("labels") or {}).get(WAS) == "%s/%s" % (lane["repo"], last["slug"]):
        return False, []
    kept = state["leaving"].get(key)
    if not kept or kept["terminal"] != address:
        kept = state["leaving"][key] = {"terminal": address, "told": False, "said": False}
    # Nothing is typed into a shell, nor at a question of its harness, which hc refuses: that one is told once it is past it.
    if not kept["told"] and how not in ("shell", "blocked"):
        kept["told"] = run(["hc", "send", address, "From the program that fills a run's places: %s is started over, so another session goes on "
                            "with it, in this folder. You hold it no more: change nothing there from now on, and start nothing. Say in one line "
                            "that you stopped." % ("this walkthrough" if key.startswith(board.WALK) else "this item")])[0] == 0
    if how in ("working", "blocked"):
        if not kept["said"]:
            kept["said"] = True
            why = "it is at a question of its harness, and is told once that is answered" if how == "blocked" else \
                "it is at work, and was told to stop" if kept["told"] else "it is at work, and could not be told to stop yet"
            tell(b, "%s is started over once %s has stopped: %s. Closing its tab does it too." % (name_of(lane), address, why))
            said = ["%s is started over once %s has stopped: two agents never work in one worktree." % (name_of(lane, True), address)]
        return True, said
    let_go(address, got, lane, last["slug"])
    tell(b, "%s is started over: %s had it before, holds it no more%s, and its tab can be closed."
         % (name_of(lane), address, "" if kept["told"] or how == "shell" else " and could not be told so"))
    return False, []


def open_lane(b, lane, state, settings):
    """A lane that a run started and that has no session gets one. Gives what to say."""
    over = bool(lane.get("again"))
    kind = board.kind_of(lane)
    if kind == "releaser" or kind is None:
        if state["told"].get(lane["id"]) != lane["picked"]["at"]:
            state["told"][lane["id"]] = lane["picked"]["at"]
            tell(b, "%s is due, and the run includes it: run its steps as board.md says." % name_of(lane))
            return ["%s is due: the planner was told, since a release or an install is the planner's to open." % name_of(lane, True)]
        return []
    key, last = lane["id"], state["session"].get(lane["id"])
    before = state["opened"].get(key)
    if before:
        # A session was opened for it in an earlier round, or was about to be: that round was cut off, the terminal app
        # answered too late, or the file could not be written then.
        address = before.get("terminal") or tab_since(before)
        if address and how_it_is(session(address)) != "gone":
            state["opened"][key] = dict(before, terminal=address)
            took(b, lane, state, address, before.get("slug") or slug_of(lane), before["task"])
            return ["%s has the agent that was opened for it before, in %s." % (name_of(lane, True), address)]
        state["opened"].pop(key, None)
    walk = lane["id"].startswith(board.WALK)
    main = main_of(lane["repo"])
    if not main:
        stop(lane, "its repo, %s, has no clone on this machine" % lane["repo"])
        return ["%s stopped: its repo has no clone on this machine." % name_of(lane, True)]
    if not set_up(main):
        stop(lane, "its repo, %s, is not set up for the dev skills" % lane["repo"])
        return ["%s stopped: its repo is not set up for the dev skills." % name_of(lane, True)]
    held = None if walk else worktree_of(main, lane)
    if not walk:
        if last and landed(main, lane):
            # The session it had landed it, after the lane was started over and before another one was opened.
            return it_landed(lane, state)
        if last and last.get("left") and not held and nothing_left(main, lane, last["slug"]):
            # It was given up in that time. Started over once more, it is built from the start: they know then.
            last["left"] = False
            return is_given_up(b, main, lane)
        # One that is still at work may be landing it now: how that ends is seen at a later round.
        done = [] if last and how_it_is(session(last["terminal"])) in ("working", "blocked") else done_already(lane)
        if done:
            stop(lane, "not started: %s" % board._and(done))
            tell(b, "%s does not start: %s. Its item was built or given up somewhere else." % (name_of(lane), board._and(done)))
            return ["%s does not start: %s." % (name_of(lane, True), board._and(done))]
        who, leftovers = at_work_on(b, main, lane, held[0] if held else "", last["terminal"] if last else "")
        if who:
            stop(lane, "%s, in %s (%s)" % ((HELD,) + who))
            tell(b, "%s does not start: %s, in %s (%s). One item has one agent, and its worktree was not touched." % ((name_of(lane), HELD) + who))
            return ["%s does not start: %s, in %s (%s)." % ((name_of(lane, True), HELD) + who)]
    if "runs" not in lane:
        lane = dict(lane, runs=board.by_rule(settings, lane))
    try:
        argv = models.opened_on(settings, lane["runs"])
    except models.Refused as e:
        why = (str(e).strip().splitlines() or ["what it runs on cannot be opened"])[0][:200]
        stop(lane, why)
        return ["%s stopped: %s." % (name_of(lane, True), why)]
    new, on, also = False, MAIN, []
    if walk:
        folder, slug = slash(main), lane["id"]
    else:
        slug = held[1] if held else last["slug"] if last and branches.is_there(main, "work/" + last["slug"]) else slug_of(lane)
        for address, got in leftovers:
            let_go(address, got, lane, slug)
    if last:
        wait, said = leave(b, lane, state, last)
        if wait:
            return said
    if not walk:
        try:
            if held and branches.folder_of(main, "work/" + slug) != held[0]:
                # Someone made it by hand, on a branch of another name: it is left as it is.
                folder, on = held[0], branches.base(held[0])
            else:
                # A goal that a swarm runs always has a branch, and one with a night, which has no end, never.
                made = branches.make_item(main, slug, "" if board.by_night(lane) else lane.get("goal", ""))
                folder, on, new, also = made.folder, made.on, made.made, made.said
                if not made.all_in:
                    tell(b, "%s: %s. The next item that lands there settles it." % (name_of(lane, True), also[-1]))
        except branches.Refused as e:
            stop(lane, "its worktree could not be made: %s" % e.lines[0][:200])
            return ["%s stopped: its worktree could not be made." % name_of(lane, True)]
    task = first_message(b, lane, folder, slug, new, over, on)
    # Written down before it is opened: a round that is cut off in between leaves no session that nobody knows of.
    about_to = {"slug": slug, "folder": folder, "task": task, "there": [address for address, _ in standing_in(folder)]}
    state["opened"][key] = about_to
    remember(state)
    try:
        address = open_tab(tab_name(b, lane), lane["repo"], folder, argv, task)
    except (Refused, NotKnown) as e:
        # It may have opened the tab all the same.
        address = tab_since(about_to)
        if not address and isinstance(e, NotKnown):
            raise
        if not address:
            state["opened"].pop(key, None)
            stop(lane, e.lines[0][:200])
            return ["%s stopped: %s." % (name_of(lane, True), e.lines[0])]
    about_to["terminal"] = address
    remember(state)
    try:
        took(b, lane, state, address, slug, task)
    except (Refused, Moved) as e:
        # The session is there, and the file does not say so: it is kept here, so that the next round
        # writes it and does not open a second one.
        why = "an agent was opened for %s, in %s, and the planner's file does not say so yet (%s)" % (name_of(lane), address, e.lines[0].strip())
        tell(b, why + ". The next round writes it, if the lane still has no agent then: else nobody holds that tab.")
        if isinstance(e, Refused):
            raise Refused([why] + e.lines)
        return ["%s got an agent in %s, and was changed meanwhile: it is written at the next round, if the lane has no agent then." % (name_of(lane, True), address)]
    return ["%s %s, in %s: %s." % (name_of(lane, True), "was started over" if over or last else "started by itself", address,
                                   " → ".join(step["name"] for step in lane["steps"]))] + ["%s." % line for line in also]


def changed(folder):
    """The files a worktree changes: what its branch has that main has not, or the branch of its goal, and
    what is not committed."""
    files = set()
    status, text = run(["git", "-C", folder, "diff", "--name-only", branches.base(folder) + "...HEAD"])
    if status == 0:
        files.update(line.strip() for line in text.splitlines() if line.strip())
    status, text = run(["git", "-C", folder, "status", "--porcelain"])
    if status == 0:
        files.update(line[3:].strip().split(" -> ")[-1].strip('"') for line in text.splitlines() if len(line) > 3)
    return files


def same_files(b):
    """Where a lane of a run and other work change the same file, as [(the run's lane, the other worktree's
    name, the other's lane or None, the files)]. Other work is every worktree of the repo that no run started,
    but for the ones of the goals' branches: nobody works there."""
    theirs, others, found = {}, {}, []
    lanes = board.under_way(b)
    for lane in lanes:
        main = main_of(lane["repo"])
        held = worktree_of(main, lane) if main and not lane["id"].startswith(board.WALK) else None
        if held:
            (theirs if board.by_run(lane) else others)[held[0]] = lane
    for folder, lane in sorted(theirs.items()):
        mine = None
        for other, branch in worktrees(main_of(lane["repo"])):
            if other in theirs or branch.startswith(branches.GOAL):
                continue
            mine = changed(folder) if mine is None else mine
            both = sorted(mine & changed(other)) if mine else []
            if both:
                found.append((lane, os.path.basename(other), others.get(other), both))
    return found


def about(lane):
    """Which session a note is about, for a lane: by its number, and by what it holds."""
    return dict({"lane": lane["number"]}, **({"issues": lane["issues"]} if lane["issues"] else {"holds": lane["title"]}))


def note_same_files(b, state):
    """Say once, on both lanes, that a lane of a run and work of the person's change the same file. That it
    was said is kept in the program's own file: the planner takes a note out once it was told."""
    said = []
    for lane, other, theirs, files in same_files(b):
        key = "same-%s-%s" % (lane["id"], re.sub(r"[^a-z0-9-]+", "-", other.lower()).strip("-"))
        if state["noted"].get(key) or any(note.get("id") == key for note in b.get("notes", [])):
            state["noted"][key] = lane["id"]
            continue
        what = "%s%s" % (files[0], " and %d more" % (len(files) - 1) if len(files) > 1 else "")
        text = "It changes %s, and so does %s, which no run started. Whichever lands second takes the other in, and the person's work wins." % (what, other)
        change("add", "notes", json.dumps(dict(about(lane), id=key, text=text)))
        state["noted"][key] = lane["id"]
        if theirs:
            change("add", "notes", json.dumps(dict(about(theirs), id=key + "-too",
                                                   text="It changes %s, and so does %s, a lane of a run. The run's lane takes this one in." % (what, name_of(lane)))))
        line = "%s and %s both change %s." % (name_of(lane, True), "lane %d" % theirs["number"] if theirs else "the worktree " + other, what)
        tell(b, line + " Nobody is stopped: it is a note on the board.")
        said.append(line)
    return said


def releases_wait(b, state):
    """A release and an install are made from main. So one of a goal that runs has to wait for as long as that
    goal is on a branch of its own, in any repo: an entry of needs_first says it, and goes once the goal is on
    main. An item that needs such a release cannot be built before that either: the planner is told, once, since
    the run stands still there. Gives what to say."""
    said = []
    for goal in [goal for goal in b["goals"] if board.is_run(goal)]:
        waits = apart(b, goal["name"])
        what = board.ON_MAIN % goal["name"]
        for lane in b["left"]:
            # A cleanup does not wait, and neither does an item.
            if lane.get("goal") != goal["name"] or board.kind_of(lane) != "releaser" or not any(step.get("by") == "releaser" for step in lane["steps"]):
                continue
            ties = lane.get("needs_first", [])
            rest = [tie for tie in ties if tie.get("what") != what]
            if waits and rest == ties:
                change("set", "left.%s.needs_first" % lane["id"], json.dumps(ties + [{"what": what}]))
                said.append("%s waits until the %s goal is on main." % (lane["title"], goal["name"]))
            elif not waits and rest != ties:
                change(*(["set", "left.%s.needs_first" % lane["id"], json.dumps(rest)] if rest else ["del", "left.%s.needs_first" % lane["id"]]))
            behind = [x["title"] for x in b["left"] if board.kind_of(x) == "worker" and any(tie.get("lane") == lane["id"] for tie in x.get("needs_first", []))]
            if waits and behind and state["told"].get("behind-" + lane["id"]) is None:
                state["told"]["behind-" + lane["id"]] = "said"
                text = "the %s goal's run cannot get past %s: it is made from main, the goal is on a branch of its own, and %s %s it first" % (
                    goal["name"], lane["title"], board._and(behind), "needs" if len(behind) == 1 else "need")
                tell(b, text + ". The person decides: land the goal as far as it is built, or change the plan.")
                said.append(text[0].upper() + text[1:] + ".")
    return said


def one(do, b, lane, state, *more):
    """One lane of a round: what there is to say of it. A lane of which something could not be read, or
    that was changed since the round read the file, is left as it is: nothing is written and nothing is
    sent. The first is said once, for as long as it lasts."""
    try:
        said = do(b, lane, state, *more)
    except NotKnown as e:
        if state["unknown"].get(lane["id"]):
            return []
        state["unknown"][lane["id"]] = str(e)
        return ["%s is left as it is: %s. It is looked at again at each round." % (name_of(lane, True), e)]
    except Moved as e:
        return ["%s was changed while the round looked at it (%s): it is left as it was written, and looked at again at the next round."
                % (name_of(lane, True), e.lines[0])]
    state["unknown"].pop(lane["id"], None)
    return said


def round_lock():
    """One round at a time, whoever asks for it: the program, or the planner in its place."""
    lock = swarm_path() + ".lock"
    os.makedirs(os.path.dirname(os.path.abspath(lock)), exist_ok=True)
    try:
        if time.time() - os.path.getmtime(lock) > ROUND:
            os.remove(lock)
    except OSError:
        pass
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return lock
    except (FileExistsError, PermissionError):
        return ""


def tick(now=None, beat=None):
    """One round. Gives (what to say, whether a goal is run by a swarm or a lane of one is under way).

    What the round saw is written down however it ends: one that is refused after it looked at the lanes
    still knows at the next round since when a session is silent. `beat`: what the program does before
    each lane, given what is remembered: it says there that it is still at work."""
    now = time.time() if now is None else now
    b = read_board()
    theirs = [lane for lane in board.under_way(b) if board.by_run(lane)]
    if not theirs and not any(board.starts_by_itself(goal) for goal in b["goals"]):
        return ["No goal is run by a swarm."], False
    lock = round_lock()
    if not lock:
        return ["A round is under way already."], True
    state = None

    def between():
        # The lock is this round's for as long as it goes from lane to lane, however long that takes.
        try:
            os.utime(lock, None)
        except OSError:
            pass
        if beat:
            beat(state)
    try:
        state = remembered()
        return lanes_round(b, theirs, state, now, between), True
    finally:
        try:
            if state is not None:
                remember(state)
        finally:
            try:
                os.remove(lock)
            except OSError:
                pass


def goals_left_out(b, there, text, state):
    """The goals that fill could not go on with, from what it said (text): the others went on. Each is said once, and
    again only with another reason or once a lane of it started in between: a round in which no place was free says
    nothing of it. `there`: the numbers of the lanes from before. Gives what to say."""
    said, told = [], state["told"].setdefault("left out", {})
    began = [lane.get("goal") for lane in read_board()["lanes"] if lane["number"] not in there]
    found = [m for m in (re.match(re.escape(board.LEFT_OUT) + r"the (.+?) goal: (.+)$", line) for line in text.splitlines()) if m]
    for name in list(told):
        if name in began or name not in [goal["name"] for goal in b["goals"]]:
            del told[name]
    for m in found:
        # The number a lane would have had is no part of the reason: it is another one with each lane that comes.
        why = re.sub(r"\blanes\.\d+", "lanes", m.group(2))
        if told.get(m.group(1)) != why:
            told[m.group(1)] = why
            said.append(m.group(0))
            tell(b, m.group(0)[0].lower() + m.group(0)[1:] + ". Nothing more of that goal starts until this is put right. The other goals go on.")
    return said


def lanes_round(b, theirs, state, now, between):
    """What a round does, in its order. Gives what to say."""
    said = []
    for lane in theirs:
        if "terminal" in lane:
            between()
            said += one(look, b, lane, state, now)
        elif lane["state"] == "stopped" and lane["needs"].startswith(HELD):
            said += one(ended_elsewhere, b, lane, state)
    try:
        said += releases_wait(read_board(), state)
    except NotKnown:
        pass
    b = read_board()
    week = week_now(b)
    there = [lane["number"] for lane in b["lanes"]]
    text = change(*(["fill"] + (["--week", str(week)] if week is not None else [])))
    for line in [line for line in text.splitlines() if line.startswith("The night of ")]:
        said.append(line)
        if "Not started" in line:
            tell(b, line[0].lower() + line[1:])
    said += goals_left_out(b, there, text, state)
    if "nothing new starts past" in text:
        day = time.strftime("%Y-%m-%d", time.localtime(now))
        if state["told"].get("week") != day:
            state["told"]["week"] = day
            said.append([line for line in text.splitlines() if "nothing new starts past" in line][0])
    elif week is None and state["told"].get("no week") is None and any(board.starts_by_itself(goal) for goal in b["goals"]):
        state["told"]["no week"] = "said"
        said.append("No agent shows how much of the week is used: the run goes by the count alone.")
    b = read_board()
    settings, why_not = board.settings_now()
    waiting = [lane for lane in board.under_way(b) if board.by_run(lane) and "terminal" not in lane and lane["state"] == "running"]
    if settings:
        state["told"].pop("no settings", None)
        for lane in waiting:
            between()
            said += one(open_lane, b, lane, state, settings)
    elif waiting:
        # Nothing is opened this round, and no lane is stopped for it: the file may be read again at the
        # next one. Said once, and the planner is told when it lasts.
        why = (why_not.strip().splitlines() or ["they are not there"])[0]
        seen = state["told"].get("no settings")
        rounds = seen["rounds"] + 1 if isinstance(seen, dict) and seen.get("why") == why else 1
        state["told"]["no settings"] = {"why": why, "rounds": rounds}
        if rounds == 1:
            said.append("No agent is opened this round, and %s for one: the settings of what agents run on could not be read (%s)."
                        % (board._many(len(waiting), "lane waits", "lanes wait"), why))
        elif rounds == 2:
            tell(b, "the settings of what agents run on cannot be read (%s): no agent is opened for a lane of a run until they can." % why)
    try:
        said += note_same_files(read_board(), state)
    except NotKnown:
        pass
    ids = set(lane["id"] for lane in board.under_way(read_board()))
    for part in OF_A_LANE:
        state[part] = {k: v for k, v in state[part].items() if k in ids}
    state["noted"] = {k: v for k, v in state["noted"].items() if v in ids}
    return said


# ---- whether a goal is ready ----

def parts_of(body):
    """A goal's text by its headings, each as its lines, and the lines of its lists."""
    parts, at = {}, None
    for line in body.replace("\r", "").split("\n"):
        if line.startswith("## "):
            at = line[3:].strip().lower()
            parts[at] = []
        elif at is not None:
            parts[at].append(line)
    return parts


def listed(lines):
    return [m.group(1).strip() for m in (re.match(r"^\s*(?:[-*]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.+)$", line) for line in lines) if m]


def is_bucket(body):
    """Whether a goal has no end, as an app's fixes goal: the one line of its "done when" is that the person says so."""
    done = listed(parts_of(body).get("done when", []))
    return len(done) == 1 and re.match(r"^i say it is done(?:\.|$)", done[0].lower()) is not None


def mark_of(body):
    """What the interview wrote of itself on the goal, as numbers by their names, or None when there was none."""
    m = MARK.search(body)
    if not m:
        return None
    return {k: int(v) for k, v in re.findall(r"([a-z-]+)=(\d+)", m.group(1))}


def checklist(b, goal, body):
    """The six lines of the checklist that are worked out, for a goal of the planner's file and its issue's text."""
    parts, mark = parts_of(body), mark_of(body)
    many = board._many
    lines = []

    def line(name, holds, says):
        lines.append({"line": name, "holds": bool(holds), "says": says})

    after = " ".join(x.strip() for x in parts.get("what i am after", []) if x.strip())
    line("after", after, "it says what you are after" if after else "nothing is under 'What I am after'")
    done = listed(parts.get("done when", []))
    vague = not done or [x.lower().rstrip(".") for x in done] == ["not worked out yet"]
    bucket = is_bucket(body)
    if vague:
        line("done-when", False, "not worked out yet")
    elif bucket:
        line("done-when", False, "a bucket has no end to walk through, so no swarm runs it. Its light issues can be run for a night: swarm.py tonight \"%s\"" % goal["name"])
    elif mark is None:
        line("done-when", False, "%s, and nobody has asked whether an agent can check each: the interview does" % many(len(done), "line", "lines"))
    elif mark.get("done-when") != len(done):
        line("done-when", False, "%s now, and the interview saw %d: it is asked again" % (many(len(done), "line", "lines"), mark.get("done-when", 0)))
    else:
        eyes = mark.get("eyes", 0)
        line("done-when", True, "%s, %s" % (many(len(done), "line", "lines"), "%d an agent can check, %d for your eyes" % (mark.get("agent", 0), eyes)
                                            if eyes else "which an agent can check"))
    out_of_it = [x for x in listed(parts.get("not included", [])) if x.lower().rstrip(".") != "nothing named yet"]
    line("not-included", out_of_it, many(len(out_of_it), "line", "lines") if out_of_it else "nothing is named")
    if mark is None:
        line("decided", False, "not interviewed yet")
    else:
        line("decided", True, "%d decided, %d left to the agents, %d kept for you" % (mark.get("decided", 0), mark.get("agents", 0), mark.get("kept", 0)))
    left = [lane for lane in b["left"] if lane.get("goal") == goal["name"]]
    busy = [lane for lane in board.under_way(b) if lane.get("goal") == goal["name"]]
    unsaid = [lane["id"] for lane in left if board.kind_of(lane) == "worker" and "how_hard" not in lane and lane.get("issues")]
    if not "".join(parts.get("plan", [])).strip():
        line("plan", False, "it has no plan: 'plan the %s goal' makes one" % goal["name"])
    elif not left and not busy:
        line("plan", False, "nothing of its plan is on the planner's board")
    elif unsaid:
        line("plan", False, "%s %s not say how hard the work is" % (board._and(unsaid), "does" if len(unsaid) == 1 else "do"))
    else:
        line("plan", True, "%s left%s" % (many(len(left), "lane", "lanes"), ", %d under way" % len(busy) if busy else ""))
    repos, missing, days = [], [], []
    for lane in left + busy:
        if board.kind_of(lane) == "worker" and lane["repo"] not in repos:
            repos.append(lane["repo"])
            main = main_of(lane["repo"])
            known = proof_of(main) if main else None
            if not_proven(lane["repo"], known):
                missing.append(not_proven(lane["repo"], known) + {False: ": dev-setup adds the row", "untried": ": dev-setup tries it once"}.get(known, ""))
            elif known not in days:
                days.append(known)
    if missing:
        line("proven", False, "; ".join(missing))
    elif not repos:
        line("proven", False, "no item of its plan is on the planner's board")
    else:
        line("proven", True, "%s %s how a change is proven, tried on %s" % (board._and(repos), "says" if len(repos) == 1 else "say", board._and(sorted(days))))
    return lines


def goal_body(goal):
    """The text of a goal's issue, read with gh from the repo its clone names."""
    issue = goal.get("issue") or {}
    main = main_of(issue.get("repo", ""))
    whose = branches.owner_of(main)
    if not whose:
        raise Refused(["the repo of the %s goal, %s, has no clone here with a GitHub remote: give the issue's text as a file" % (goal["name"], issue.get("repo", "?"))])
    status, text = run(["gh", "issue", "view", str(issue["number"]), "-R", "%s/%s" % whose, "--json", "body", "--jq", ".body"])
    if status != 0:
        raise Refused(["gh could not read the goal's issue: %s" % last_line(text)])
    return text


def text_of(goal, path=None):
    """The text of a goal's issue: from a file, when it was read already, or from GitHub."""
    if not path:
        return goal_body(goal)
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8-sig")
    except OSError as e:
        raise Refused(["%s cannot be read: %s" % (path, e)])


# ---- a night on a goal with no end ----

# How many issues a night takes, and at what hour it starts nothing more, when the person has not said.
A_NIGHT, MORNING = 5, "7"


def for_a_night(b, goal, path=None):
    """The lanes of a goal that a night may take, in order, and why not the others: ([lane], [(lane, why)]).
    Refused for a goal that has an end: a swarm runs that one."""
    if board.is_run(goal):
        raise Refused(["a swarm runs the %s goal already" % goal["name"]])
    board.no_night_yet(goal)
    if not is_bucket(text_of(goal, path)):
        raise Refused(["the %s goal is no goal without an end, as a fixes goal is: a night is for those. A swarm can run it: board.py would \"%s\""
                       % (goal["name"], goal["name"])])
    takes, others = [], []
    for lane in [lane for lane in b["left"] if lane.get("goal") == goal["name"]]:
        main = main_of(lane["repo"])
        why = board.not_tonight(b, lane)
        why = "it " + why if why else not_proven(lane["repo"], proof_of(main) if main else None)
        if why:
            others.append((lane, why))
        else:
            takes.append(lane)
    return takes, others


def tonight(name, *args):
    """What a night on a goal would take, in words."""
    args = list(args)
    many = int(args.pop(0)) if args and args[0].isdigit() else A_NIGHT
    if many < 1 or len(args) > 1:
        raise Refused(["say how many as a number, 1 or more, and after it at most one file"])
    b = read_board()
    goal = board._goal(b, name)
    takes, others = for_a_night(b, goal, *args)

    def words(lane):
        return "%s (%s): %s" % (lane["id"], ", ".join("%s #%d" % (i["repo"], i["number"]) for i in lane["issues"]) or lane["repo"], lane["title"])

    said = ["A night on the %s goal would take, in this order:" % goal["name"]]
    said += ["  %s%s" % (words(lane), ". On %s" % board.runs_on(lane) if "runs" in lane else "") for lane in takes[:many]] or ["  nothing"]
    if takes[many:] or others:
        said.append("Not tonight:")
        said += ["  %s: %s" % (words(lane), why) for lane, why in [(lane, "it could, and is past the number") for lane in takes[many:]] + others]
    runs = [other["name"] for other in b["goals"] if board.is_run(other)]
    if takes and runs:
        said.append("A swarm runs %s and has the same places: a night starts its lanes in what is free there, which may be none while lanes of that run wait for the person."
                    % board._and(runs))
    if takes:
        said.append('On the person\'s yes, without the ones they struck: python swarm.py night "%s" "%s"' % (goal["name"], ", ".join(lane["id"] for lane in takes[:many])))
    return said


def next_time(hour, now=None):
    """The next time a clock shows an hour ("7", "8:30"), as the board writes a time."""
    m = re.match(r"^(\d{1,2})(?::([0-5]\d))?$", hour)
    if not m or int(m.group(1)) > 23:
        raise Refused(["%s is no hour: 7, or 8:30" % hour])
    at = "%02d:%s" % (int(m.group(1)), m.group(2) or "00")
    now = time.time() if now is None else now
    here = time.localtime(now)
    # The day is counted from noon, so that a night on which the clock is changed is one day too.
    noon = time.mktime((here.tm_year, here.tm_mon, here.tm_mday, 12, 0, 0, 0, 0, -1))
    day = time.localtime(noon if time.strftime("%H:%M", here) < at else noon + 86400)
    return time.strftime("%Y-%m-%d ", day) + at


def night(name, ids, *args):
    """A night on a goal begins. Gives what to say."""
    args = list(args)
    hour = args.pop(0) if args and re.match(r"^\d{1,2}(?::\d\d)?$", args[0]) else MORNING
    if len(args) > 1:
        raise Refused(["after the hour stands at most one file"])
    b = read_board()
    goal = board._goal(b, name)
    until = next_time(hour)
    others = {lane["id"]: why for lane, why in for_a_night(b, goal, *args)[1]}
    wrong = ["  %s: %s" % (word, others[word]) for word in re.split(r"[\s,]+", ids.lower()) if word in others]
    if wrong:
        raise Refused(["the night cannot take all of these:"] + wrong)
    return change("night", goal["name"], ids, until).strip().splitlines()[:1]


def ready(name, path=None):
    """Work out a goal's checklist, write it in the planner's file, and give it in words."""
    b = read_board()
    goal = board._goal(b, name)
    body = text_of(goal, path)
    lines = checklist(b, goal, body)
    lines += [line for line in goal.get("ready", []) if line["line"] == "how"]
    change("set", "goals.%s.ready" % goal["name"], json.dumps(lines))
    said = ["The %s goal, for a swarm:" % goal["name"]]
    for line in lines:
        said.append("  %s  %s: %s" % ("yes " if line["holds"] else "OPEN", board.LINE_SAYS[line["line"]], line["says"]))
    if "how" not in [line["line"] for line in lines]:
        said.append("  %s  %s: %s" % ("then", board.LINE_SAYS["how"], "said when the run is started: each item, or only the end, and what is included"))
    missing = [line for line in lines if not line["holds"]]
    said.append("Ready for a run." if not missing else "Not ready: %s open." % board._many(len(missing), "line is", "lines are"))
    return said


# ---- the stages of making a goal ----

# The stages a goal goes through, from what the person is after to the planner's board, and how each is
# said. stages.md of the dev-goals skill says what happens in each, and the panel draws the same list.
STAGES = ("after", "run", "plan", "proven", "interview", "place", "handed")
STAGE_SAYS = {"after": "What you are after", "run": "Manual or a swarm", "plan": "The items and the plan",
              "proven": "An agent can use it", "interview": "The interview", "place": "Its place",
              "handed": "Handed to the planner"}
# The stages that only a goal meant for a swarm goes through.
FOR_A_SWARM = ("proven", "interview")
HOW_HARD = re.compile(r"^How hard: (light|usual|hard)\b", re.M)
# The line at the top of a goal's issue that names the stages the person went back to, by their keys
# ("Open again: plan, interview"), and what such a stage says before what is there. The goal's guide writes
# the line and takes a stage off it once that is settled anew (stages.md, "Going back to a stage").
OPEN_AGAIN = "Open again:"
WENT_BACK = "you went back to it"


def open_again(body):
    """The stages a goal's issue says are open again, in their order: the keys of its line "Open again:",
    with a comma between them. A word that is no stage's key is left out."""
    said = [x.strip().lower() for x in top_line(body, OPEN_AGAIN).split(",")]
    return [stage for stage in STAGES if stage in said]


def place_of(labels):
    """A goal's place, by its labels: now, next or later."""
    low = [x.lower() for x in labels]
    if any(re.match(r"^now [1-9][0-9]{0,3}$", x) for x in low):
        return "now"
    return "next" if "next" in low else "later"


def stages_of(goal, b=None, proven=None):
    """Where a goal stands: each stage with its state (done, open, or none for one it does not go through)
    and what there is to say of it, the first that is open, and those the person went back to (again): one
    that its issue names in the line "Open again:" is open whatever else the issue shows, and says so. One
    the goal does not go through is not opened by it.

    goal: repo, number, state, body, labels, and items, each with repo, number, state and body, and built when it
    is on the branch of its goal: it is open, and nothing is left to do for it.
    b: the planner's file, or None where there is none. proven: says of a repo's name how far it says how a
    change is proven: True when its row says so and that it was tried, "untried" when the row is there and
    nobody has tried it, False with no row, None when it has no clone here."""
    body = goal.get("body") or ""
    parts, mark, many = parts_of(body), mark_of(body), board._many
    run_line = top_line(body, "Run:").lower()
    swarm = run_line == "swarm"
    name = top_line(body, "Short name:") or "%s #%s" % (goal["repo"], goal["number"])
    found = []

    def stage(which, state, says):
        found.append({"stage": which, "state": state, "says": says})

    after = " ".join(x.strip() for x in parts.get("what i am after", []) if x.strip())
    done = listed(parts.get("done when", []))
    low = [x.lower().rstrip(".") for x in done]
    if not after:
        stage("after", "open", "nothing is under 'What I am after'")
    elif not done or low == ["not worked out yet"]:
        stage("after", "open", "it is noted, and what 'done' means is not worked out yet")
    elif "not included" not in parts:
        stage("after", "open", "it does not say what is not included")
    else:
        stage("after", "done", "you say it is done" if low == ["i say it is done"] else "%s say when it is done" % many(len(done), "line", "lines"))

    if not run_line:
        stage("run", "open", "nobody has said whether you work it or a swarm does")
    elif swarm:
        stage("run", "done", "a swarm: agents build it, and you decide ahead")
    else:
        stage("run", "done", "manual: you start each item and say when it is done")

    items = goal.get("items") or []
    still_open = [i for i in items if i.get("state", "OPEN").upper() == "OPEN"]
    left = [i for i in still_open if not i.get("built")]
    unsaid = ["%s #%s" % (i["repo"], i["number"]) for i in left if not HOW_HARD.search((i.get("body") or "").replace("\r", ""))]
    planned = bool("".join(parts.get("plan", [])).strip())
    if not items:
        stage("plan", "open", "it has no items yet")
    elif not planned and (swarm or len(left) > 1):
        stage("plan", "open", "%s, and no plan that says their order" % many(len(left), "item is left", "items are left"))
    elif swarm and unsaid:
        stage("plan", "open", "%s %s not say how hard the work is" % (board._and(unsaid), "does" if len(unsaid) == 1 else "do"))
    else:
        stage("plan", "done", "%s, %d of them left%s" % (many(len(items), "item", "items"), len(left), "" if planned else ", and no plan is needed for one"))

    repos = []
    for i in still_open:
        if i["repo"] not in repos:
            repos.append(i["repo"])
    if not swarm:
        stage("proven", "none", "only a swarm needs it")
    elif not still_open:
        stage("proven", "open", "no item is left to say which repos it is about")
    else:
        known = {r: (proven(r) if proven else None) for r in repos}
        missing = [not_proven(r, known[r]) for r in repos if not_proven(r, known[r])]
        if missing:
            stage("proven", "open", "; ".join(missing))
        else:
            stage("proven", "done", "%s %s how a change is proven, and it was tried" % (board._and(repos), "says" if len(repos) == 1 else "say"))

    if not swarm:
        stage("interview", "none", "only a swarm needs it")
    elif mark is None:
        stage("interview", "open", "not interviewed yet")
    elif mark.get("done-when") != len(done):
        stage("interview", "open", "'done when' has %s now, and the interview saw %d: it is asked again" % (many(len(done), "line", "lines"), mark.get("done-when", 0)))
    else:
        stage("interview", "done", "%d decided, %d left to the agents, %d kept for you" % (mark.get("decided", 0), mark.get("agents", 0), mark.get("kept", 0)))

    place = place_of(goal.get("labels") or [])
    if place == "later":
        stage("place", "open", "later: out of sight until you say it is now or next")
    else:
        stage("place", "done", "now: you are on it" if place == "now" else "next: it comes after what you are on")

    theirs = None
    for g in (b or {}).get("goals", []):
        issue = g.get("issue") or {}
        if issue.get("repo") == goal["repo"] and issue.get("number") == goal["number"]:
            theirs = g
    if place != "now":
        stage("handed", "open", "the planner takes it up once it is now")
    elif b is None:
        stage("handed", "open", "there is no planner's file on this machine")
    elif theirs is None:
        stage("handed", "open", "the planner has not read it yet")
    elif not swarm:
        stage("handed", "done", "the planner has it, and offers its lanes")
    elif theirs.get("run") == "swarm":
        stage("handed", "done", "a swarm runs it%s%s" % (", since %s" % theirs["since"] if theirs.get("since") else "", ", and it is held" if theirs.get("held") else ""))
    else:
        stage("handed", "open", "the planner has it, and no run is started")

    said = open_again(body)
    again = [s["stage"] for s in found if s["stage"] in said and s["state"] != "none"]
    for s in found:
        if s["stage"] in again:
            s["state"], s["says"] = "open", "%s: %s" % (WENT_BACK, s["says"])

    if (goal.get("state") or "OPEN").upper() != "OPEN":
        at = None
    else:
        at = next((s["stage"] for s in found if s["state"] == "open"), None)
    return {"goal": {"repo": goal["repo"], "number": goal["number"]}, "name": name, "run": "swarm" if swarm else "manual",
            "closed": (goal.get("state") or "OPEN").upper() != "OPEN", "at": at, "again": again, "stages": found}


def owner_of(repo):
    """The GitHub owner of a repo, from its clone here."""
    whose = branches.owner_of(main_of(repo))
    if not whose:
        raise Refused(["%s has no clone here with a GitHub remote" % repo])
    return whose


GOAL_QUERY = """query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){issue(number:$n){
  state body labels(first:50){nodes{name}}
  subIssues(first:100){nodes{number state body repository{name} labels(first:20){nodes{name}}}}}}}"""


def read_goal(repo, number):
    """A goal and its items, as stages_of takes them, read with gh. The owner and the repo are given as
    text (-f): as a value that is read (-F), one made of digits would be a number."""
    owner, name = owner_of(repo)
    status, text = run(["gh", "api", "graphql", "-f", "query=" + GOAL_QUERY, "-f", "o=" + owner, "-f", "r=" + name, "-F", "n=%d" % number])
    try:
        issue = json.loads(text)["data"]["repository"]["issue"] if status == 0 else None
    except (ValueError, KeyError, TypeError):
        issue = None
    if not issue:
        raise Refused(["gh could not read %s #%d: %s" % (repo, number, last_line(text))])
    return {"repo": repo, "number": number, "state": issue["state"], "body": issue.get("body") or "",
            "labels": [x["name"] for x in issue["labels"]["nodes"]],
            "items": [{"repo": i["repository"]["name"], "number": i["number"], "state": i["state"], "body": i.get("body") or "",
                       "built": branches.BUILT in [x["name"].lower() for x in i["labels"]["nodes"]]}
                      for i in issue["subIssues"]["nodes"]]}


def proven_here(repo):
    """What stages_of is given for a repo: None, False, "untried" or True."""
    main = main_of(repo)
    known = proof_of(main) if main else None
    return known if known in (None, False, "untried") else True


def stages(repo, number, form=None):
    """Where a goal stands, in words, or as JSON for a page."""
    if not str(number).lstrip("#").isdigit() or form not in (None, "json"):
        raise Refused(["say it as: stages <repo> <number> [json]"])
    goal = read_goal(repo, int(str(number).lstrip("#")))
    try:
        b = read_board()
    except (Refused, OSError, ValueError):
        b = None
    got = stages_of(goal, b, proven_here)
    if form == "json":
        return [json.dumps(got, ensure_ascii=False, indent=1)]
    said = ["The %s goal %s #%d, %s:" % (got["name"], repo, goal["number"],
                                        "closed" if got["closed"] else "meant for a swarm" if got["run"] == "swarm" else "manual")]
    for s in got["stages"]:
        if s["state"] == "none":
            continue
        tag = "done" if s["state"] == "done" else "HERE" if s["stage"] == got["at"] else "then"
        said.append("  %s  %s: %s" % (tag, STAGE_SAYS[s["stage"]], s["says"]))
    said.append("Every stage is done." if got["at"] is None and not got["closed"] else
                "It is closed." if got["closed"] else "It is at: %s." % STAGE_SAYS[got["at"]])
    return said


# ---- the program ----

def alive(now=None):
    """Whether the program was heard of less than STUCK seconds ago: it was started, it did a round, or it
    went on to the next lane of one. Its tab says nothing of that: on Windows a shell is in front of it
    while it runs, and after a restart too."""
    state, now = remembered(), time.time() if now is None else now
    seen = [x for x in (state.get("round"), state.get("started")) if isinstance(x, (int, float))]
    return bool(seen) and now - max(seen) <= STUCK


def running():
    """The terminal the program runs in, or "" when it does not run: the one with its label, when the
    program was heard of lately."""
    there = program_tab()
    return there if there and alive() else ""


def program_tab():
    """The terminal that has the program's label, other than this one, or "". It may be one that a restart
    brought back as a shell: `running` says whether the program is there."""
    status, text = run(["hc", "ls", "--label", "dev.program=swarm", "--json"])
    found = read_json(text) if status == 0 else []
    found = found.get("terminals", []) if isinstance(found, dict) else found
    me = os.environ.get("HC_TERMINAL_ID")
    for got in found if isinstance(found, list) else []:
        address = got.get("address") or got.get("terminal") if isinstance(got, dict) else None
        if address and address != me and how_it_is(dict(got, state=got.get("state", "live"))) != "gone":
            return str(address)
    return ""


def space_with(address):
    """The id of the space a terminal's tab is in, or "" when it is not found."""
    status, text = run(["herdr-app", "ls"])
    spaces = read_json(text) if status == 0 else None
    try:
        spaces = spaces.get("spaces", []) if isinstance(spaces, dict) else []
    except AttributeError:
        return ""
    for space in spaces:
        for tab in space.get("tabs", []):
            if any(term.get("terminal") == address for term in tab.get("terminals", [])):
                return str(space.get("id", ""))
    return ""


def start():
    """Open the program's tab, when it does not run yet. A tab that has the program's label and was not
    heard of for a while is not the program any more, as after a restart: its label is taken off."""
    there, was = running(), ""
    if there:
        last = remembered().get("round")
        if not isinstance(last, (int, float)):
            return "The program runs already, in %s. It has done no round yet." % there
        return "The program runs already, in %s: its last round was %d seconds ago." % (there, int(time.time() - last))
    old = program_tab()
    if old:
        run(["hc", "label", old, "dev.program=ended"])
        was = "The tab %s had the program's label, and the program was not heard of for over %d minutes, as after a restart: its label is taken off, and that tab can be closed. " % (old, STUCK // 60)
    # A round that an earlier program did says nothing of this one.
    remember(dict(remembered(), started=time.time(), round=None))
    cmd = ["herdr-app", "do", "tab.new", "--name", "swarm", "--folder", slash(home()), "--focus", "false",
           "--argv", json.dumps([sys.executable or "python", slash(os.path.abspath(__file__)), "watch"])]
    space = space_with(read_board().get("planner") or os.environ.get("HC_TERMINAL_ID"))
    if space:
        cmd += ["--space", space]
    status, text = run(cmd)
    got = read_json(text)
    if status != 0 or not isinstance(got, dict) or not got.get("terminal"):
        raise Refused(["the terminal app opened no tab for the program: %s" % last_line(text),
                       "Until it runs, the planner does a round itself before each answer: python swarm.py tick"])
    run(["hc", "label", str(got["terminal"]), "dev.program=swarm"])
    return was + "The program runs in %s, in the tab 'swarm': a round every minute, until no goal is run by a swarm." % got["terminal"]


class Taken(Exception):
    """This tab does not have the program's label any more: another one has taken the program over."""


def planner_now():
    """The planner's terminal, as the planner's file names it, also when that file is not in order."""
    try:
        return str(board.load(board.board_path()).get("planner") or "")
    except Exception:
        return ""


def watch(every=60, rounds=None, sleep=time.sleep):
    """A round every so often, until no goal is run by a swarm three rounds in a row.

    A round that fails does not end the program: it is said here in one line, and the next one is tried.
    The planner is told once of each way a round failed, and when two rounds in a row were refused."""
    me = os.environ.get("HC_TERMINAL_ID")
    if me:
        there = running()
        if there:
            out("The program runs already, in %s." % there)
            return 0
        old = program_tab()
        if old:
            run(["hc", "label", old, "dev.program=ended"])
        run(["hc", "label", me, "dev.program=swarm"])
    out("%s  The program that fills a run's places. A round every %d seconds." % (time.strftime("%H:%M"), every))

    def mine():
        """Whether this tab still has the program's label. Another tab may have taken the program over, or
        `start` took the label off this one."""
        if not me:
            return True
        try:
            got = session(me)
        except NotKnown:
            return True
        labels = (got or {}).get("labels")
        # Taken off is taken off, whether the label says another word or is not there any more. Only an
        # answer that names no labels at all says nothing.
        return not isinstance(labels, dict) or labels.get("dev.program") == "swarm"

    def beat(state):
        # Before each lane, since a round may take longer than a program may be silent (STUCK): this tab is
        # still the program, and the program is still there.
        if not mine():
            raise Taken()
        state["round"] = time.time()
        remember(state)

    def to_planner(text):
        tell({"planner": planner_now()}, text)

    known = set()

    def failed(e):
        line = ("%s: %s" % (type(e).__name__, " ".join(str(e).split())))[:300]
        if line not in known:
            known.add(line)
            to_planner("a round failed, and the next one is tried: %s. It is said in the program's tab at each round, and here once." % line)
        return "The round failed, and the next one is tried: " + line

    idle = done = refused = 0
    over = "%s  This tab does not have the program's label any more: the program ends here."
    while rounds is None or done < rounds:
        if done and not mine():
            out(over % time.strftime("%H:%M"))
            return 0
        done += 1
        try:
            said, runs = tick(beat=beat)
            refused = 0
        except Taken:
            out(over % time.strftime("%H:%M"))
            return 0
        except Refused as e:
            why = " ".join(line.strip() for line in e.lines)
            said, runs, refused = ["Refused: " + why], True, refused + 1
            if refused == 2:
                to_planner("2 rounds in a row were refused, and what they would have started or stopped is not done: %s" % why)
        except Exception as e:
            # Whatever it is, an answer in a form nobody foresaw say: the program is of no use once it ended.
            said, runs = [failed(e)], True
        # Only the program's own rounds are written down: one that the planner does says nothing of the program.
        try:
            remember(dict(remembered(), round=time.time()))
        except Exception as e:
            said, runs = said + [failed(e)], True
        idle = 0 if runs else idle + 1
        for line in said if runs else []:
            out("%s  %s" % (time.strftime("%H:%M"), line))
        if idle >= 3:
            out("%s  No goal is run by a swarm any more: the program ends." % time.strftime("%H:%M"))
            if me:
                run(["hc", "label", me, "dev.program=ended"])
            return 0
        sleep(every)
    return 0


# Each command, with how few and how many words it takes after its name.
COMMANDS = {"ready": (1, 2), "tonight": (1, 3), "night": (2, 4), "stages": (2, 3), "week": (0, 0), "message": (1, 1), "tick": (0, 0), "watch": (0, 1), "start": (0, 0), "files": (0, 0)}


def main(argv):
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    takes = COMMANDS
    if cmd in ("-h", "--help", "help", ""):
        out(__doc__.strip())
        return 0 if cmd else 2
    if cmd not in takes or not takes[cmd][0] <= len(args) <= takes[cmd][1] or (cmd == "watch" and args and not args[0].isdigit()):
        out("Not a command of swarm.py: %s\n\n%s" % (" ".join(argv), __doc__.strip()))
        return 2
    try:
        if cmd == "ready":
            out("\n".join(ready(*args)))
        elif cmd == "tonight":
            out("\n".join(tonight(*args)))
        elif cmd == "night":
            out("\n".join(night(*args)))
        elif cmd == "stages":
            out("\n".join(stages(*args)))
        elif cmd == "week":
            week = week_now(read_board())
            if week is None:
                out("No agent shows how much of the week is used.")
                return 1
            out(str(week))
        elif cmd == "message":
            b = read_board()
            lanes = board.under_way(b) + b["left"]
            hits = board._called(lanes, args[0])
            if len(hits) != 1:
                raise Refused(["there is no lane %s" % args[0]])
            lane = lanes[hits[0]]
            lane = dict(lane, number=lane.get("number", 0))
            main_folder = main_of(lane["repo"])
            held = worktree_of(main_folder, lane) if main_folder else None
            folder, slug = held or ((worktrees_folder(main_folder) if main_folder else "<the worktrees folder>") + "/" + slug_of(lane), slug_of(lane))
            on = branches.base(folder) if held else goal_branch(main_folder, lane.get("goal"))
            if not on:
                on = branches.branch_name(lane["goal"]) if board.is_run(board.goal_of(b, lane)) else MAIN
            out(first_message(b, lane, folder, slug, new=not held, on=on))
        elif cmd == "tick":
            out("\n".join(tick()[0]) or "Nothing to say.")
        elif cmd == "watch":
            return watch(int(args[0]) if args else 60)
        elif cmd == "start":
            out(start())
        elif cmd == "files":
            found = same_files(read_board())
            for lane, other, theirs, files in found:
                out("%s and %s: %s" % (name_of(lane), "lane %d" % theirs["number"] if theirs else other, ", ".join(files)))
            if not found:
                out("No lane of a run changes a file that other work changes too.")
        return 0
    except NotKnown as e:
        out("Not known: %s." % e)
        return 1
    except (Refused, branches.Refused, models.Refused) as e:
        out("Refused:")
        for line in e.lines if isinstance(e, (Refused, branches.Refused)) else str(e).splitlines():
            out("  " + line)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
