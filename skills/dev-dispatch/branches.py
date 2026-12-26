#!/usr/bin/env python3
"""What an item is built on: main, or the branch of its goal.

    python branches.py base [<folder>]      what the item in this folder is built on and lands on: main, or
                                            goal/<name>. One word, for a command: git log <it>..HEAD
    python branches.py item <main> <slug> [<goal> | --main]
                                            the item's worktree, from what it is to be built on. Made when it is
                                            not there. Its goal is read with gh from the issues the slug
                                            begins with, or it is the short name given. --main: from main,
                                            and nothing is read. One that is there and built on something
                                            else is moved to what is given
    python branches.py where <main> <issue> [<issue> ...]
                                            where these issues land, by their goals: main, or goal/<name>. Ends
                                            with 1 when they do not all land in the same place
    python branches.py where <folder>       where the item in this worktree lands. Ends with 1, and says why, when it
                                            cannot land there as it is
    python branches.py under <main> <issue> [<issue> ...]
                                            the goal these issues are under, as the label dev.goal has it
                                            (almanac/12), or nothing when they are under none
    python branches.py goal <main> <goal>   the goal's branch and its worktree, made when they are not there
    python branches.py take-in <main> [<goal>]
                                            put what main has into each goal's branch of this repo, or into
                                            the one named. Ends with 1 when one could not take it in
    python branches.py up <main>            bring main here up to what GitHub has
    python branches.py list <main>          each goal's branch: what it holds, what it misses, what is built on it
    python branches.py land <folder> [<goal> | --main]
                                            put the item in this worktree on what it is built on, as the same
                                            commits. Refused when that is not where its goal says it lands now,
                                            which is read with gh, or is what is given here
    python branches.py land <a goal's folder> "<what the person can now do>"
                                            put the goal's whole branch on main, as one merge with these words
    python branches.py landed <folder>      whether it is there, here and on GitHub, looked up after the push.
                                            Ends with 1 when it is not: nothing is closed or removed then
    python branches.py refs [<folder>] [<range>] [<issue>]
                                            the issues that the commits of a range name, one a line: #14, or
                                            someone/kiln#3 for one of another repo. With no range it is
                                            the item's own commits, <base>..HEAD. With an issue (14, or
                                            someone/kiln#3): the commits there that name it, one a line

<main> is a repo's main checkout, <goal> a goal's short name, always in quotes, since it may have two
words, <slug> an item's (dev-start).

A goal may have a branch that stands in for main for its items (branch.md of the dev-goals skill): goal/ and
its short name, the same in every repo, in a worktree of its own that nobody works in. What an item is built
on is written in git, in the setting branch.<its branch>.dev-base, which every worktree of the repo reads and
which goes with the branch. With none there, or with one whose branch is gone, it is main. Which goal a branch
is of is beside it, in branch.<the goal's branch>.dev-goal: two names can give the same one.

main is taken in by a merge, never by a rebase: the items are built on the commits that are there. It is
done only where nothing has to be decided. A conflict is taken back whole and said. So is a merge that would
put a line of the goal under a version that is released already, which git does without a word.

Several of these may run at once, in one repo: what changes something there is done one after the other, under
a lock in the repo's .git, which goes with the process that holds it.

Nothing here pushes, closes an issue or removes any work, and nothing lands but by land. What git is made to
forget is a worktree whose folder is gone, and the branches that GitHub has no more. Python 3.7, the standard
library only.
"""
import collections
import contextlib
import errno
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

if os.name == "nt":
    import msvcrt
else:
    import fcntl

MAIN = "main"
GOAL = "goal/"
SETTING = "dev-base"
NAMED = "dev-goal"
BUILT = "built"
# An item's worktree: its folder, what it is built on, whether it was made just now, whether the branch it is
# built on has all of main, and what else there is to say, a line each.
Item = collections.namedtuple("Item", "folder on made all_in said")


class Refused(Exception):
    def __init__(self, lines):
        super(Refused, self).__init__("\n".join(lines))
        self.lines = lines


# How long a command may take, in seconds: one of the terminal app, and any other.
WAIT_HC, WAIT = 30, 120
# What run gives as the status of a command that did not end in time, and of one that is not there.
NO_END, NOT_THERE = 124, 127


class NotKnown(Exception):
    """Something could not be read: nothing is decided from it. A round of swarm.py leaves the lane as it is."""


class Busy(NotKnown):
    """Another command has the repo for longer than one waits for it. Nothing was changed."""


def end(proc):
    """End a command and whatever it started: a child it left behind may hold its output open."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=15)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        proc.kill()
    except OSError:
        pass


def run(argv, cwd=None, wait=None):
    """A command, as (its status, what it printed). Of one that ended well that is its output alone: a
    warning it wrote beside it is not part of what is read. Of one that failed, what it wrote beside it
    comes after, since that says why. A program that is not there gives 127, and one that did not end in
    time 124: it is ended, with whatever it started, and given up."""
    wait = wait or (WAIT_HC if argv[0] == "hc" else WAIT)
    try:
        # Elsewhere than on Windows it gets a group of its own, which is ended whole.
        proc = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                start_new_session=os.name != "nt")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return NOT_THERE, str(e)
    try:
        said, beside = proc.communicate(timeout=wait)
    except subprocess.TimeoutExpired:
        end(proc)
        try:
            proc.communicate(timeout=5)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        return NO_END, "%s did not end within %d seconds" % (argv[0], wait)
    text = said.decode("utf-8", "replace")
    if proc.returncode != 0:
        text += beside.decode("utf-8", "replace")
    return proc.returncode, text


def git(folder, *args):
    return run(["git", "-C", folder] + list(args))


def ask(folder, *args):
    """What a git command that only reads says, or "" when it fails."""
    status, text = git(folder, *args)
    return text.strip() if status == 0 else ""


def last(text):
    return (text.strip().splitlines() or ["git said nothing"])[-1][:200]


def why(text):
    """What git says stands in the way: its lines that begin with error: or fatal:, with the files it names
    under them, or its last line."""
    found, under = [], False
    for line in text.replace("\r", "").splitlines():
        m = re.match(r"(?:error|fatal): (.*)", line)
        if m:
            found.append(m.group(1).strip())
        elif under and line.startswith("\t"):
            found[-1] += (" " if found[-1].endswith(":") else ", ") + line.strip()
        under = bool(m) or under and line.startswith("\t")
    return "; ".join(found)[:600] or last(text)


def many(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


# ---- one at a time ----

# How long one waits for the others, in seconds: less than the two minutes that an agent gives a command.
WAIT_LOCK = 90
_held = threading.local()


def _take(fd):
    """Take the lock on an open file, or say that another has it. It goes with the process, however that ends."""
    try:
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError as e:
        if e.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            return False
        raise


@contextlib.contextmanager
def one_at_a_time(main):
    """Hold a repo while something in it is changed: its branches, the worktrees of its goals, its main checkout.
    Taken again by the one that holds it, it is held on. Never while gh is asked: that may take long."""
    where = ask(main, "rev-parse", "--git-common-dir")
    if not where:
        raise NotKnown("git did not say where the repo of %s is" % main)
    path = os.path.normcase(os.path.realpath(os.path.join(main, where, "dev-lock")))
    held = _held.__dict__.setdefault("paths", set())
    if path in held:
        yield
        return
    try:
        fd = os.open(path, os.O_CREAT | os.O_RDWR)
    except OSError as e:
        raise Refused(["the repo could not be held while it is changed: %s" % e])
    try:
        until = time.time() + WAIT_LOCK
        try:
            while not _take(fd):
                if time.time() > until:
                    raise Busy("another command has been changing %s for over %d seconds. Nothing was changed: say the same again"
                               % (os.path.basename(main), WAIT_LOCK))
                time.sleep(0.05)
        except OSError as e:
            raise Refused(["the repo could not be held while it is changed: %s" % e])
        held.add(path)
        try:
            yield
        finally:
            held.discard(path)
            if os.name == "nt":
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


# ---- a repo ----

def slash(path):
    """A folder as it is written in a message: no backslash, which a first message must not end in."""
    return os.path.abspath(path).replace("\\", "/")


def row(main, name):
    """What the project's table says in the row of that name ("How work is done here"), or ""."""
    try:
        with open(os.path.join(main, "AGENTS.md"), "rb") as f:
            text = f.read().decode("utf-8-sig")
    except OSError:
        return ""
    if "## How work is done here" not in text:
        return ""
    for line in text.split("## How work is done here", 1)[1].split("\n## ", 1)[0].splitlines():
        m = re.match(r"^\|\s*%s\s*\|(.*)\|\s*$" % re.escape(name), line.strip())
        if m:
            return m.group(1).strip()
    return ""


def worktrees_folder(main):
    """Where a repo's worktrees are made: what its Worktrees row says, or beside it, as dev-start has it."""
    m = re.search(r"`([^`]*)/<slug>`", row(main, "Worktrees"))
    if m:
        return slash(os.path.normpath(os.path.join(main, m.group(1))))
    return slash(main) + "-work"


def known_worktrees(main):
    """A repo's worktrees but the main checkout, as [[folder, branch, whether its folder is there]]. The branch
    is "" for one that is on none, as in the middle of a rebase: it is a worktree all the same. The main
    checkout is the first one git lists, whatever it is on. NotKnown when git does not say."""
    status, text = run(["git", "-C", main, "worktree", "list", "--porcelain"])
    if status != 0:
        raise NotKnown("git did not list the worktrees of %s" % os.path.basename(main))
    found = []
    for line in text.splitlines():
        if line.startswith("worktree "):
            found.append([slash(line[len("worktree "):].strip()), "", True])
        elif line.startswith("branch refs/heads/") and found:
            found[-1][1] = line[len("branch refs/heads/"):].strip()
        elif line.split(" ")[0] == "prunable" and found:
            found[-1][2] = False
    return found[1:]


def worktrees(main):
    """The worktrees whose folder is there, as [(folder, branch)]."""
    return [(folder, branch) for folder, branch, there in known_worktrees(main) if there]


def folder_of(main, branch):
    """The worktree that has a branch, or ""."""
    return next((folder for folder, has in worktrees(main) if has == branch), "")


def is_there(folder, branch):
    """Whether a repo has a branch. NotKnown when git does not say."""
    status, text = git(folder, "rev-parse", "--verify", "--quiet", "refs/heads/" + branch)
    if status not in (0, 1):
        raise NotKnown("git did not say whether %s has %s: %s" % (os.path.basename(folder), branch, last(text)))
    return status == 0


def on_github(folder, branch):
    """Whether GitHub has a branch, as of the last fetch."""
    return git(folder, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/" + branch)[0] == 0


def fetch(main):
    """Read what GitHub has, and forget the branches it has no more: one that was given up on another computer
    must not come back from here. Gives what there is to say, a line each. With no GitHub there is nothing.
    It takes long and touches no branch of this computer, so the repo is not held for it."""
    if not ask(main, "remote", "get-url", "origin"):
        return []
    status, text = git(main, "fetch", "-q", "--prune", "origin")
    if status != 0:
        # Two at the same moment are in each other's way, and the second time finds what the other brought.
        status, text = git(main, "fetch", "-q", "--prune", "origin")
    return [] if status == 0 else ["GitHub could not be read, so what is here may be older than what it has: %s" % why(text)]


def has_all(folder, branch, commit):
    """Whether a branch has a commit, and with it all that came before. NotKnown when git does not say."""
    status, text = git(folder, "merge-base", "--is-ancestor", commit, branch)
    if status not in (0, 1):
        raise NotKnown("git did not say whether %s has %s: %s" % (branch, commit, why(text)))
    return status == 0


def between(folder, old, new):
    """How many commits `new` has that `old` has not."""
    said = ask(folder, "rev-list", "--count", "%s..%s" % (old, new))
    return int(said) if said.isdigit() else 0


def owner_of(main):
    """The GitHub owner and name of a clone's repo, or None. The host may have a name of the person's own after
    it, from their ssh settings (github.com-work)."""
    m = re.search(r"(?i)(?:^|[@/.])github\.com(?:-[\w.-]+)?(?::\d+(?=/))?[:/]+([^/\s:]+)/([^/\s]+?)(?:\.git)?/*\s*$",
                  ask(main, "remote", "get-url", "origin")) if main else None
    return (m.group(1), m.group(2)) if m else None


def far(address):
    """Whether a remote's address is on another computer, and no folder of this one."""
    return bool(re.match(r"(?i)(?!file:|[a-z]:[\\/])[^/\\:]+:", address))


# ---- what an item is built on ----

def told_of(folder, branch):
    """What git was told that a branch is built on, or "". It may be gone by now."""
    return ask(folder, "config", "--get", "branch.%s.%s" % (branch, SETTING)) if branch else ""


def base_of(folder, branch):
    """What a branch is built on and lands on: what git was told, while that branch is there, or main."""
    told = told_of(folder, branch)
    return told if told and is_there(folder, told) else MAIN


def item_branch(folder, has):
    """The branch of the item in a worktree. In the middle of a rebase git says that it is on none: then it is
    the one the folder is named for (dev-start)."""
    return has or "work/" + os.path.basename(folder)


def base(folder):
    has = ask(folder, "symbolic-ref", "--quiet", "--short", "HEAD")
    return base_of(folder, item_branch(ask(folder, "rev-parse", "--show-toplevel"), has))


def word_of(goal):
    """A goal's short name as one word, for a branch, a lane's id or a tab: small letters, and a hyphen for what is no
    letter or digit. "" when nothing is left of it."""
    return re.sub(r"[^a-z0-9]+", "-", goal.lower()).strip("-")


def branch_name(goal):
    """The branch of a goal, by its short name: the same in every repo."""
    word = word_of(goal)
    if not word:
        raise Refused(["a goal's branch is named by its short name, and '%s' gives none" % goal])
    return GOAL + word


def top_line(body, name):
    """What a line at the top of a goal's issue says ("Short name:", "Run:"), or ""."""
    for line in body.replace("\r", "").split("\n"):
        if line.startswith("## "):
            break
        if line.startswith(name):
            return line[len(name):].strip()
    return ""


QUERY = """query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){issue(number:$n){
  parent{number body repository{name} labels(first:50){nodes{name}}
    subIssues(first:100){nodes{number state repository{name} labels(first:50){nodes{name}}}}}}}}"""


SAY_IT = "Say it: the goal's short name when it has a branch, or --main."


def parent_of(main, number):
    """The issue that an issue is under, or None when it is under none."""
    whose = owner_of(main)
    if not whose:
        address = ask(main, "remote", "get-url", "origin")
        if far(address):
            raise Refused(["what goal #%d is under is not known: the address of origin does not say which repo on GitHub it is" % number, SAY_IT])
        return None
    status, text = run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", "o=" + whose[0], "-f", "r=" + whose[1], "-F", "n=%d" % number])
    try:
        issue = json.loads(text)["data"]["repository"]["issue"] if status == 0 else None
    except (ValueError, KeyError, TypeError):
        issue = None
    if not isinstance(issue, dict):
        raise Refused(["gh could not read what goal #%d is under: %s" % (number, last(text)), SAY_IT])
    return issue.get("parent")


def _labels(issue):
    return [x["name"].lower() for x in issue["labels"]["nodes"]]


def goal_of(main, number):
    """The short name of an issue's goal when that goal has a branch, or "" when its items land on main."""
    goal = parent_of(main, number)
    if not goal or "goal" not in _labels(goal):
        return ""
    body = goal.get("body") or ""
    name, line = top_line(body, "Short name:"), top_line(body, "Branch:")
    where = "%s #%d" % (goal["repository"]["name"], goal["number"])
    swarm = top_line(body, "Run:").lower() == "swarm"
    if not name:
        if line and line.lower() != "none":
            raise Refused(["the goal %s says it has a branch, and has no short name to call it by" % where])
        return ""
    want = branch_name(name)
    # A goal that a swarm runs always has one, also where nobody wrote the line yet.
    if not swarm and not is_there(main, want) and line.lower() in ("", "none"):
        return ""
    if line and line.lower() != "none" and line != want:
        raise Refused(["the goal %s says its branch is %s, and by its short name it is %s: put one of the two right first" % (where, line, want)])
    built = [i["number"] for i in goal["subIssues"]["nodes"]
             if i["state"] == "OPEN" and i["repository"]["name"].lower() == owner_of(main)[1].lower() and BUILT in _labels(i)]
    if built and not is_there(main, want):
        fetch(main)
        # One that was built under another goal, and moved here, is on the branch of that one: nothing is missing.
        built = ["#%d" % n for n in built if not built_there(main, n)]
        if built and not on_github(main, want):
            raise Refused(["%s %s built on %s, and that branch is neither here nor on GitHub: it is on another computer, or was lost"
                           % (", ".join(built), "is" if len(built) == 1 else "are", want)])
    return name


def built_there(main, number):
    """Whether the branch of some goal, here or on GitHub, has a commit for an issue that main has not."""
    goals = ask(main, "for-each-ref", "--format=%(refname)", "refs/heads/" + GOAL, "refs/remotes/origin/" + GOAL).splitlines()
    return any(refs(main, MAIN + ".." + goal, str(number)) for goal in goals)


# A day at the start of a folder's name ("2026-12-25-notes"): its numbers are no issues'.
A_DAY = re.compile(r"^(?:19|20)\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$")


def numbers_in(slug):
    """The issues a worktree is named for: the numbers its name starts with, as dev-start names one (21 and
    22 of 21-22-video-fixes). A day at its start is not that, nor a number that starts with 0."""
    parts = re.findall(r"\d+", re.match(r"^((?:\d+(?:-|$))*)", slug).group(1))
    if A_DAY.match("-".join(parts[:3])):
        parts = parts[3:]
    return [int(part) for part in parts if not part.startswith("0")]


def goal_of_all(main, numbers):
    """The goal whose branch an item goes on, by its issues, or "" for main. Two branches are refused."""
    found = [(n, goal_of(main, n)) for n in numbers]
    names = sorted(set(name for _, name in found))
    if len(names) > 1:
        raise Refused(["these issues do not land in the same place, so they are not one item:"]
                      + ["#%d lands on %s" % (n, branch_name(name) if name else MAIN) for n, name in found])
    return names[0] if names else ""


# ---- the issues that commits name ----

# How a commit names its issues: the word Refs, with small letters or capitals, and every number in the list
# after it: "Refs #14, #15", "Refs #14, refs #15", "refs #14 and someone/kiln#3". What comes after the list is
# none of it ("Refs #14: leaves room for #15"). This is the one place that says so: the rules call `refs`.
_ONE = r"(?:[\w.-]+/[\w.-]+)?#\d+\b"
REFS = re.compile(r"(?<![\w-])refs:?[ \t]+(%s(?:(?:[ \t;&]|,\s*|and\b|refs\b:?)*%s)*)" % (_ONE, _ONE), re.I)


def named(text, own=""):
    """The issues that a commit's text names, as [(repo, number)]: the repo is "" for the commit's own, and
    otherwise its owner and name. `own`: the owner and name of the commit's own repo, when it is known."""
    found = []
    for m in REFS.finditer(text):
        for one in re.findall(_ONE, m.group(1)):
            repo, number = one.split("#")
            key = ("" if repo.lower() == own.lower() else repo, int(number))
            if (key[0].lower(), key[1]) not in [(x[0].lower(), x[1]) for x in found]:
                found.append(key)
    return found


def commits(folder, span, since=""):
    """The commits of a range, newest first, as [(its short name and its first line, its whole text)]. `since`: none
    from before that time. NotKnown when git does not say."""
    status, text = git(folder, "log", "--format=%x1e%h %s%x1f%B", *(["--since=" + since] if since else []) + [span, "--"])
    if status != 0:
        raise NotKnown("git did not list the commits of %s: %s" % (span, last(text)))
    return [tuple(part.split("\x1f", 1)) for part in text.split("\x1e")[1:]]


def refs(folder, span="", issue="", since=""):
    """What `refs` prints: the issues that the commits of a range name, or the commits that name one issue."""
    own = "/".join(owner_of(folder) or ())
    found = commits(folder, span or base(folder) + "..HEAD", since)
    if issue:
        m = re.match(r"^(?:([\w.-]+/[\w.-]+)?#)?(\d+)$", issue)
        if not m:
            raise Refused(["%s is no issue: 14, or someone/kiln#3" % issue])
        repo = "" if (m.group(1) or "").lower() == own.lower() else (m.group(1) or "").lower()
        return [line for line, text in found if (repo, int(m.group(2))) in [(r.lower(), n) for r, n in named(text, own)]]
    keys = set()
    for _, text in found:
        keys.update((repo.lower(), n) for repo, n in named(text, own))
    return ["%s#%d" % key for key in sorted(keys)]


def under(main, numbers):
    """The goal an item works for, "<its repo>/<its number>", or "": the first of its issues that is under one says it."""
    for number in numbers:
        goal = parent_of(main, number)
        if goal and "goal" in _labels(goal):
            return "%s/%d" % (goal["repository"]["name"], goal["number"])
    return ""


# ---- making them ----

def forget(main, branch):
    """Have git let go of the worktree of a branch when its folder was deleted by hand: of that one, and no other."""
    for folder, has, there in known_worktrees(main):
        if has == branch and not there and not os.path.exists(folder):
            git(main, "worktree", "remove", folder)


def claim(main, branch, goal):
    """Write down which goal a branch is of. Refused where it is another one's: C++ and c# give the same."""
    def plain(name):
        return re.sub(r"[\s-]+", " ", name.lower()).strip()
    setting = "branch.%s.%s" % (branch, NAMED)
    has = ask(main, "config", "--get", setting)
    # After a rename the name that is kept is the one from before: it gives another branch, and says nothing.
    if has and plain(has) != plain(goal) and branch_name(has) == branch:
        raise Refused(["%s is the branch of the goal '%s', and '%s' would have the same: give one of the two another short name" % (branch, has, goal)])
    if has != goal:
        git(main, "config", setting, goal)


def is_free(main, folder, branch):
    """Refuse where the folder a worktree is to be in has one already, that is on something else."""
    for other, has in worktrees(main):
        if os.path.normcase(other) == os.path.normcase(folder):
            raise Refused(["%s's worktree, %s, is on %s: %s. Put it back there first: git -C %s status says what is under way"
                           % (branch, folder, has or "no branch", "it was put on another one" if has else "a rebase was left half way, or a commit was checked out", folder)])


def make_goal(main, goal, fetched=False):
    """A goal's branch and its worktree. Gives (the branch, its folder, what was made, in words). `fetched`: what
    GitHub has was read just now."""
    branch, more = branch_name(goal), []
    if not fetched and not is_there(main, branch):
        more = fetch(main)
    with one_at_a_time(main):
        folder, said = _goal(main, branch)
        claim(main, branch, goal)
    return branch, folder, ". ".join(([said] + more) if said else [])


def _goal(main, branch):
    """The worktree of a goal's branch, made where it is not there, as (its folder, what was made)."""
    forget(main, branch)
    folder = folder_of(main, branch)
    if folder:
        return folder, ""
    folder = worktrees_folder(main) + "/" + branch.replace("/", "-")
    is_free(main, folder, branch)
    if is_there(main, branch):
        how, said = [folder, branch], "%s was here, and has its worktree again" % branch
    elif on_github(main, branch):
        how, said = ["--track", "-b", branch, folder, "origin/" + branch], "%s came from GitHub" % branch
    else:
        how, said = ["--no-track", "-b", branch, folder, MAIN], "%s was made, from main at %s" % (branch, ask(main, "rev-parse", "--short", MAIN))
    status, text = git(main, "worktree", "add", *how)
    if status != 0:
        raise Refused(["the worktree of %s could not be made: %s" % (branch, why(text))])
    return slash(folder), said


def make_item(main, slug, goal=None, moving=False):
    """An item's worktree. `goal`: its goal's short name, "" for main, None to read it from its issues.
    Gives an Item. One that is there and was started from main, before its goal had a branch, is moved to that.
    Any other stays on what it is built on, and what differs is said, but with `moving`: then someone asked for it."""
    branch, said = "work/" + slug, []
    told = told_of(main, branch)
    if told and not moving:
        on = base_of(main, branch)
        with one_at_a_time(main):
            folder, said = _item(main, slug, on)
        return Item(folder, on, False, True, said + ([gone(slug, told)] if on == MAIN else elsewhere(main, slug, on, goal)))
    if goal is None:
        goal = goal_of_all(main, numbers_in(slug))
    if goal:
        said += fetch(main)
    with one_at_a_time(main):
        # Read before its goal gets a branch: one that is gone, and is made anew here, is not what it is built on.
        was, on, all_in, taken = base_of(main, branch), branch_name(goal) if goal else MAIN, True, []
        there, setting = is_there(main, branch), "branch.%s.%s" % (branch, SETTING)
        if goal and not (there and was == on):
            made = make_goal(main, goal, fetched=True)[2]
            said += [made] if made else []
            all_in, taken = take_in(main, on)
        folder, more = _item(main, slug, on)
        said += more
        if there and was != on:
            move(folder, was, on)
            said.append("it was %s %s, and is on %s now: the checks are run again before it lands" % ("made from" if was == MAIN else "built on", was, on))
        if on != MAIN:
            git(main, "config", setting, on)
        elif told_of(main, branch):
            git(main, "config", "--unset", setting)
        # What the branch did not take in stands last: swarm.py tells the planner that line.
        return Item(folder, on, not there, all_in, said + taken)


def _item(main, slug, on):
    """The worktree of an item, as (its folder, what there is to say). Made from `on` where the item has no
    branch, and put back where it has one and its worktree is gone."""
    branch = "work/" + slug
    forget(main, branch)
    folder = folder_of(main, branch)
    if folder:
        return folder, []
    folder = worktrees_folder(main) + "/" + slug
    is_free(main, folder, branch)
    there = is_there(main, branch)
    status, text = git(main, "worktree", "add", *([folder, branch] if there else ["--no-track", "-b", branch, folder, on]))
    if status != 0:
        raise Refused(["the worktree of %s could not be made: %s" % (slug, why(text))])
    return slash(folder), ["%s was here, and has its worktree again" % branch] if there else []


def gone(slug, told):
    """What to say of an item when the branch it was built on is not there any more."""
    return "%s was built on %s, which is not there any more: that goal is on main, or was given up" % (slug, told)


def elsewhere(main, slug, on, goal=None):
    """What to say of an item whose issue is not under the goal any more whose branch it is built on, a line each."""
    numbers = numbers_in(slug)
    if goal is None and not numbers:
        return []
    try:
        goal = goal_of_all(main, numbers) if goal is None else goal
    except Refused as e:
        return ["whether its goal is still that one could not be read, so it stays on %s: %s" % (on, e.lines[0])]
    want = branch_name(goal) if goal else MAIN
    return [] if want == on else ["by the goal that its issue is under now it lands on %s, and it is built on %s: %s" % (want, on, moves(main, slug, goal))]


def moves(main, slug, goal):
    """The command that moves an item, for a message."""
    return "'branches.py item %s %s %s' moves it there" % (slash(main), slug, '"%s"' % goal if goal else "--main")


def move(folder, was, on):
    """Put an item on another branch than the one it was started from: its own commits, and none of that one's."""
    if ask(folder, "status", "--porcelain"):
        raise Refused(["%s is built on %s, and has changes that are not committed: commit them, then ask again to have it moved to %s" % (slash(folder), was, on)])
    status, _ = git(folder, "rebase", "--onto", on, was)
    if status != 0:
        files = ask(folder, "diff", "--name-only", "--diff-filter=U").splitlines()
        git(folder, "rebase", "--abort")
        name = ask(folder, "symbolic-ref", "--short", "HEAD")
        raise Refused(["%s is built on %s, and its commits do not go on %s by themselves%s" % (slash(folder), was, on, ": " + ", ".join(files) if files else ""),
                       "Nothing was changed. By hand, in that folder: git rebase --onto %s %s, and then git config %s"
                       % (on, was, "branch.%s.%s %s" % (name, SETTING, on) if on != MAIN else "--unset branch.%s.%s" % (name, SETTING))])


# ---- taking main in ----

def released(folder, spec):
    """The lines a CHANGELOG.md has below `## Unreleased`, in the versions that are out, each with how often."""
    status, text = git(folder, "show", spec + ":CHANGELOG.md")
    parts = re.split(r"(?m)^(?=## )", text.replace("\r", "")) if status == 0 else []
    return collections.Counter(line.strip() for part in parts[1:] if not part.startswith("## Unreleased") for line in part.splitlines() if line.strip())


def merging(folder):
    """Whether a merge is under way in a worktree."""
    return git(folder, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")[0] == 0


def take_in(main, branch):
    """Put what main has into a goal's branch, where nothing has to be decided. Gives (whether the branch now
    has all of main, what to say of it, a line each)."""
    with one_at_a_time(main):
        return _take_in(main, branch)


def _take_in(main, branch):
    folder = _goal(main, branch)[0]
    if merging(folder):
        return False, ["%s did not take main in: a merge is under way in its worktree, %s, and is another's to end" % (branch, folder)]
    if ask(folder, "status", "--porcelain", "--untracked-files=no"):
        if between(main, branch, MAIN):
            return False, ["%s did not take main in: its worktree, %s, has changes that are not committed" % (branch, folder)]
        return True, []
    said = []
    if on_github(main, branch) and between(main, branch, "origin/" + branch):
        if between(main, "origin/" + branch, branch):
            return False, ["%s here and on GitHub have parted: each has commits the other has not" % branch]
        status, text = git(folder, "merge", "--ff-only", "origin/" + branch)
        if status != 0:
            return False, ["%s did not take in what GitHub has of it: %s" % (branch, why(text))]
        said.append("%s took in what GitHub had of it" % branch)
    n = between(main, branch, MAIN)
    if not n:
        return True, said
    if not between(main, MAIN, branch):
        status, text = git(folder, "merge", "--ff-only", MAIN)
        return (True, said + ["%s took in %s of main" % (branch, many(n, "commit"))]) if status == 0 else (False, said + ["%s did not take main in: %s" % (branch, why(text))])
    mine = released(folder, branch)
    status, text = git(folder, "merge", "--no-ff", "--no-commit", MAIN)
    reason = ""
    if status != 0:
        files = ask(folder, "diff", "--name-only", "--diff-filter=U").splitlines()
        reason = "both changed %s" % ", ".join(files) if files else why(text)
    elif released(folder, "") - released(folder, MAIN) - mine:
        # A word that the goal corrected in a version that is out stood there in the goal too: that is no such line.
        reason = "in CHANGELOG.md a line of the goal would stand under a version that is released already"
    else:
        status, text = git(folder, "commit", "-q", "-m", "Take main into %s" % branch)
        reason = why(text) if status != 0 else ""
    if reason:
        # None was under way before, so the one that is there now was begun here.
        if merging(folder):
            git(folder, "merge", "--abort")
        return False, said + ["%s did not take main in, and is as it was: %s" % (branch, reason)]
    return True, said + ["%s took in %s of main" % (branch, many(n, "commit"))]


# ---- landing ----

def on_main(main):
    """Refuse where the main checkout is not on main: what is merged there would go on something else."""
    has = ask(main, "symbolic-ref", "--quiet", "--short", "HEAD")
    if has == MAIN:
        return
    n = between(main, MAIN, "HEAD")
    raise Refused(["the main checkout, %s, is on %s, and not on main: nothing was landed" % (main, has or "no branch (a detached HEAD at %s)" % ask(main, "rev-parse", "--short", "HEAD")),
                   ("It has %s that main has not. " % many(n, "commit") if n else "") + "Someone may be at work there: ask the person. Then: git -C %s switch main" % main])


def here(folder):
    """What a worktree holds, as (the main checkout, its folder, its branch). Refused for one that lands nowhere."""
    main, folder = checkout(folder), slash(ask(folder, "rev-parse", "--show-toplevel"))
    if os.path.normcase(folder) == os.path.normcase(main):
        raise Refused(["%s is the main checkout, and no item's worktree" % folder])
    branch = ask(folder, "symbolic-ref", "--quiet", "--short", "HEAD")
    if not branch:
        raise Refused(["%s is on no branch: a rebase was left half way, or a commit was checked out. git -C %s status says which" % (folder, folder)])
    return main, folder, branch


def issues_of(folder, branch, on):
    """The issues an item is for: the numbers its name starts with, or the ones its commits name."""
    return (numbers_in(branch[len("work/"):] if branch.startswith("work/") else os.path.basename(folder))
            or [int(one[1:]) for one in refs(folder, on + "..HEAD") if one.startswith("#")])


def name_of(folder, branch):
    """What an item is called: its slug."""
    return branch[len("work/"):] if branch.startswith("work/") else os.path.basename(folder)


def lands(folder, goal=None):
    """Where the item in a worktree lands. Refused, with what to do, when it cannot land there as it is: the branch
    it was built on is gone, its goal says another place now, or the main checkout is not on main. `goal`: where it
    is to land, as make_item takes it."""
    main, folder, branch = here(folder)
    slug, told, on = name_of(folder, branch), told_of(main, branch), base_of(main, branch)
    if told and on == MAIN and goal != "":
        own = ask(main, "log", "--reverse", "--format=%h %s", "%s..%s" % (MAIN, branch)).splitlines()
        raise Refused([gone(slug, told), "These go with it wherever it lands: %s" % ("; ".join(own[:12]) + ("; and %d more" % (len(own) - 12) if len(own) > 12 else "") or "no commits"),
                       "One that is not the item's own is the goal's, and was given up with it: take it out first, with 'git rebase --onto main <the last such one>' in %s" % folder,
                       "On main it goes only on the person's word for this item, and never as a lane of a run: 'branches.py land %s --main'" % folder,
                       "On a new branch of the goal, on their word too: %s" % moves(main, slug, told[len(GOAL):])])
    if goal is None:
        numbers = issues_of(folder, branch, on)
        goal = goal_of_all(main, numbers) if numbers else on[len(GOAL):] if on != MAIN else ""
    want = branch_name(goal) if goal else MAIN
    if on != want:
        raise Refused(["%s is built on %s, and by its goal it lands on %s: nothing was landed" % (slug, on, want), "%s. Then the checks, and this again" % moves(main, slug, goal)])
    if on == MAIN:
        on_main(main)
    return on


def put(main, to, on, branch, how):
    """The merge of a landing, in the checkout `to`, which is on `on`. Taken back when it does not go."""
    if merging(to):
        raise Refused(["a merge is under way in %s, and is another's to end: nothing was landed" % to])
    status, text = git(to, "merge", "-q", *(how + [branch]))
    if status != 0:
        if merging(to):
            git(to, "merge", "--abort")
        raise Refused(["%s was not put on %s: %s" % (branch, on, why(text))])
    if not has_all(main, on, branch):
        raise Refused(["%s was merged in %s, and %s has it not: look what that checkout is on" % (branch, to, on)])


def land(folder, goal=None):
    """Put an item on what it is built on. `goal`: as in lands. Gives what to say."""
    want = lands(folder, goal)
    main, folder, branch = here(folder)
    slug = name_of(folder, branch)
    with one_at_a_time(main):
        # Read again: a goal may have landed, or got its branch, since.
        on = base_of(main, branch)
        if on != want:
            raise Refused(["what %s is built on changed a moment ago: it is %s now. Nothing was landed: look, and say the same again" % (slug, on)])
        if on == MAIN:
            on_main(main)
        to = main if on == MAIN else _goal(main, on)[0]
        if has_all(main, on, branch):
            return ["%s has all of %s already: there was nothing to land" % (on, slug)]
        if not has_all(main, branch, on):
            raise Refused(["%s has %s that %s has not: something else landed there meanwhile. Nothing was landed" % (on, many(between(main, branch, on), "commit"), slug),
                           "In %s: git rebase %s. Then the checks, and this again" % (folder, on)])
        n = between(main, on, branch)
        put(main, to, on, branch, ["--ff-only"])
        return ["%s is on %s, in %s: %s. It is not pushed" % (slug, on, ask(main, "rev-parse", "--short", on), many(n, "commit"))]


def land_goal(folder, words):
    """Put a goal's whole branch on main, as one merge. Gives what to say."""
    main, folder, branch = here(folder)
    with one_at_a_time(main):
        on_main(main)
        if has_all(main, MAIN, branch):
            return ["main has all of %s already: there was nothing to land" % branch]
        if not has_all(main, branch, MAIN):
            raise Refused(["main has %s that %s has not, so what was checked is not what main would be. Nothing was landed" % (many(between(main, branch, MAIN), "commit"), branch),
                           "Take main in ('branches.py take-in %s \"%s\"'), run the checks, and then this again" % (main, branch[len(GOAL):])])
        put(main, main, MAIN, branch, ["--no-ff", "-m", words])
        return ["%s is on main, as one merge, %s. It is not pushed" % (branch, ask(main, "rev-parse", "--short", MAIN))]


def up(main):
    """Bring main here up to what GitHub has. Gives what to say."""
    unread = fetch(main)
    if unread:
        raise NotKnown(unread[0])
    with one_at_a_time(main):
        on_main(main)
        there = "origin/" + MAIN
        if not on_github(main, MAIN):
            return "main is on this computer only"
        if has_all(main, MAIN, there):
            return "main has all that GitHub has"
        if not has_all(main, there, MAIN):
            raise Refused(["main here and on GitHub have parted: each has commits the other has not"])
        n = between(main, MAIN, there)
        put(main, main, MAIN, there, ["--ff-only"])
        return "main took in %s from GitHub" % many(n, "commit")


def landed(folder):
    """Whether what a worktree holds is where it lands, here and on GitHub, as (whether it is, what to say)."""
    main, folder, branch = here(folder)
    on, name = base_of(main, branch), branch if branch.startswith(GOAL) else name_of(folder, branch)
    if not has_all(main, on, branch):
        return False, "%s is not on %s: %s of it %s not there" % (name, on, many(between(main, on, branch), "commit"), "is" if between(main, on, branch) == 1 else "are")
    unread = fetch(main)
    if unread:
        raise NotKnown("%s has %s here. %s" % (on, name, unread[0]))
    if not on_github(main, on):
        return True, "%s has %s, on this computer only: GitHub has no %s" % (on, name, on)
    if not has_all(main, "origin/" + on, branch):
        return False, "%s has %s here, and not on GitHub: it is not pushed" % (on, name)
    return True, "%s has %s, here and on GitHub" % (on, name)


def goals_here(main):
    """The branches of goals that this repo has."""
    return ask(main, "for-each-ref", "--format=%(refname:short)", "refs/heads/" + GOAL).splitlines()


def built_on(main, branch):
    """The items that are built on a branch and have not landed there: each worktree's name, with the commits
    that would be lost with it, and how many files in it are changed and not committed."""
    found = []
    for folder, has in worktrees(main):
        if has == branch or base_of(main, item_branch(folder, has)) != branch:
            continue
        n, files = between(main, branch, item_branch(folder, has)), len(ask(folder, "status", "--porcelain").splitlines())
        found.append("%s (%s%s)" % (os.path.basename(folder), many(n, "commit") if n else "no commits",
                                    ", %s not committed" % many(files, "file") if files else ""))
    return found


def says(main, branch):
    """One goal's branch, in a line."""
    folder = folder_of(main, branch)
    n, behind = between(main, MAIN, branch), between(main, branch, MAIN)
    parts = ["%s that main has not" % many(n, "commit") if n else "nothing that main has not"]
    parts.append("%s of main not taken in" % many(behind, "commit") if behind else "has all of main")
    if on_github(main, branch):
        out = between(main, "origin/" + branch, branch)
        parts.append("on GitHub" + (", but for %s" % many(out, "commit") if out else ""))
    else:
        parts.append("on this computer only")
    if folder and ask(folder, "status", "--porcelain"):
        parts.append("changes that are not committed")
    items = built_on(main, branch)
    parts.append("being built on it: " + ", ".join(items) if items else "nothing is being built on it")
    return "%s, in %s: %s" % (branch, folder or "no worktree", "; ".join(parts))


# ---- the program ----

def out(text):
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def checkout(folder):
    """The main checkout of the repo a folder is in."""
    status, text = git(folder, "worktree", "list", "--porcelain")
    if status != 0 or not text.startswith("worktree "):
        raise Refused(["%s is not in a git repo" % folder])
    return slash(text.splitlines()[0][len("worktree "):].strip())


COMMANDS = {"base": (0, 1), "item": (2, 3), "where": (1, 99), "under": (2, 99), "goal": (2, 2), "take-in": (1, 2), "list": (1, 1), "refs": (0, 3), "land": (1, 2), "landed": (1, 1), "up": (1, 1)}


def main(argv):
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    if cmd in ("-h", "--help", "help", ""):
        out(__doc__.strip())
        return 0 if cmd else 2
    if cmd not in COMMANDS or not COMMANDS[cmd][0] <= len(args) <= COMMANDS[cmd][1]:
        out("Not a command of branches.py: %s\n\n%s" % (" ".join(argv), __doc__.strip()))
        return 2
    try:
        if cmd == "base":
            folder = args[0] if args else "."
            checkout(folder)
            out(base(folder))
            return 0
        if cmd == "refs":
            folder = args[0] if args else "."
            checkout(folder)
            lines = refs(folder, *args[1:])
            if lines:
                out("\n".join(lines))
            return 0
        repo = checkout(args[0])
        if cmd == "land":
            more = args[1] if len(args) > 1 else None
            if here(args[0])[2].startswith(GOAL):
                if not more or not more.strip() or more == "--main":
                    raise Refused(["say in a few words what the person can now do: they are the words of the merge"])
                said = land_goal(args[0], more)
            else:
                said = land(args[0], "" if more == "--main" else more)
            for line in said:
                out(line + ".")
            return 0
        if cmd == "landed":
            there, said = landed(args[0])
            out(said + ("." if there else ". Nothing of it is to be closed or removed."))
            return 0 if there else 1
        if cmd == "item":
            goal = None if len(args) < 3 else "" if args[2] == "--main" else args[2]
            item = make_item(repo, args[1], goal, moving=goal is not None)
            out("%s: %s, on the branch work/%s, from %s at %s."
                % ("Made" if item.made else "It is there", item.folder, args[1], item.on, ask(repo, "rev-parse", "--short", item.on)))
            if item.on != MAIN:
                out("It lands on %s, and not on main." % item.on)
            for line in item.said:
                out("Also: %s." % line)
            return 0
        if cmd == "up":
            out(up(repo) + ".")
            return 0
        if cmd == "where" and len(args) == 1:
            out(lands(args[0]))
            return 0
        if cmd in ("where", "under"):
            if not all(n.lstrip("#").isdigit() for n in args[1:]):
                raise Refused(["say the issues by their numbers"])
            if cmd == "under":
                goal = under(repo, [int(n.lstrip("#")) for n in args[1:]])
                if goal:
                    out(goal)
                return 0
            goal = goal_of_all(repo, [int(n.lstrip("#")) for n in args[1:]])
            out(branch_name(goal) if goal else MAIN)
            return 0
        if cmd == "goal":
            branch, folder, made = make_goal(repo, args[1])
            out(says(repo, branch))
            if made:
                out("Also: %s." % made)
            return 0
        if cmd == "take-in":
            named = branch_name(args[1]) if len(args) > 1 else ""
            if named and not is_there(repo, named):
                raise Refused(["there is no %s here" % named])
            all_in = True
            for branch in [named] if named else goals_here(repo):
                try:
                    done, said = take_in(repo, branch)
                except (Refused, NotKnown) as e:
                    # One goal in a bad state does not keep main out of the others.
                    done, said = False, ["%s did not take main in: %s" % (branch, e.lines[0] if isinstance(e, Refused) else e)]
                all_in = all_in and done
                for line in said or ["%s has all of main" % branch]:
                    out(line + ".")
            return 0 if all_in else 1
        for branch in goals_here(repo):
            out(says(repo, branch))
        return 0
    except NotKnown as e:
        out("%s: %s." % ("Busy" if isinstance(e, Busy) else "Not known", e))
        return 1
    except Refused as e:
        out("Refused:")
        for line in e.lines:
            out("  " + line)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
