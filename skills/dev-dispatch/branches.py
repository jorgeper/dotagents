#!/usr/bin/env python3
"""What an item is built on: main, or the branch of its goal.

    python branches.py base [<folder>]      what the item in this folder is built on and lands on: main, or
                                            goal/<name>. One word, for a command: git log <it>..HEAD
    python branches.py item <main> <slug> [<goal> | --main]
                                            the item's worktree, from what it is to be built on. Made when it is
                                            not there. Its goal is read with gh from the issues the slug
                                            begins with, or it is the short name given. --main: from main,
                                            and nothing is read
    python branches.py where <main> <issue> [<issue> ...]
                                            where these issues land, by their goals: main, or goal/<name>. Ends
                                            with 1 when they do not all land in the same place
    python branches.py goal <main> <goal>   the goal's branch and its worktree, made when they are not there
    python branches.py take-in <main> [<goal>]
                                            put what main has into each goal's branch of this repo, or into
                                            the one named. Ends with 1 when one could not take it in
    python branches.py list <main>          each goal's branch: what it holds, what it misses, what is built on it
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
which goes with the branch. With none there, or with one whose branch is gone, it is main.

main is taken in by a merge, never by a rebase: the items are built on the commits that are there. It is
done only where nothing has to be decided. A conflict is taken back whole and said. So is a merge that would
put a line of the goal under a version that is released already, which git does without a word.

Nothing here pushes, lands or removes anything. Python 3.7, the standard library only.
"""
import collections
import json
import os
import re
import signal
import subprocess
import sys

MAIN = "main"
GOAL = "goal/"
SETTING = "dev-base"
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


def many(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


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


def worktrees(main):
    """A repo's worktrees but the main checkout, as [(folder, branch)]. The branch is "" for one that is on
    none, as in the middle of a rebase: it is a worktree all the same. The main checkout is the first one
    git lists, whatever it is on. One whose folder is gone, and that git only still knows of, is left out.
    NotKnown when git does not say."""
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
    return [(folder, branch) for folder, branch, there in found[1:] if there]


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


def between(folder, old, new):
    """How many commits `new` has that `old` has not."""
    said = ask(folder, "rev-list", "--count", "%s..%s" % (old, new))
    return int(said) if said.isdigit() else 0


def owner_of(main):
    """The GitHub owner and name of a clone's repo, or None."""
    m = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?\s*$", ask(main, "remote", "get-url", "origin")) if main else None
    return (m.group(1), m.group(2)) if m else None


# ---- what an item is built on ----

def base_of(folder, branch):
    """What a branch is built on and lands on: what git was told, while that branch is there, or main."""
    told = ask(folder, "config", "--get", "branch.%s.%s" % (branch, SETTING)) if branch else ""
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


def parent_of(main, number):
    """The issue that an issue is under, or None when it is under none."""
    whose = owner_of(main)
    if not whose:
        return None
    status, text = run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", "o=" + whose[0], "-f", "r=" + whose[1], "-F", "n=%d" % number])
    try:
        issue = json.loads(text)["data"]["repository"]["issue"] if status == 0 else None
    except (ValueError, KeyError, TypeError):
        issue = None
    if not isinstance(issue, dict):
        raise Refused(["gh could not read what goal #%d is under: %s" % (number, last(text)),
                       "Say it: the goal's short name when it has a branch, or --main."])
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
    built = ["#%d" % i["number"] for i in goal["subIssues"]["nodes"]
             if i["state"] == "OPEN" and i["repository"]["name"].lower() == owner_of(main)[1].lower() and BUILT in _labels(i)]
    if built and not is_there(main, want):
        git(main, "fetch", "-q", "origin")
        if not on_github(main, want):
            raise Refused(["%s %s built on %s, and that branch is neither here nor on GitHub: it is on another computer, or was lost"
                           % (", ".join(built), "is" if len(built) == 1 else "are", want)])
    return name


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


# ---- making them ----

def make_goal(main, goal):
    """A goal's branch and its worktree. Gives (the branch, its folder, what was made, in words)."""
    branch = branch_name(goal)
    folder = folder_of(main, branch)
    if folder:
        return branch, folder, ""
    folder = worktrees_folder(main) + "/" + branch.replace("/", "-")
    if is_there(main, branch):
        how, said = [folder, branch], "%s was here, and has its worktree again" % branch
    else:
        git(main, "fetch", "-q", "origin")
        if on_github(main, branch):
            how, said = ["--track", "-b", branch, folder, "origin/" + branch], "%s came from GitHub" % branch
        else:
            how, said = ["--no-track", "-b", branch, folder, MAIN], "%s was made, from main at %s" % (branch, ask(main, "rev-parse", "--short", MAIN))
    status, text = git(main, "worktree", "add", *how)
    if status != 0:
        # Another session may have made it a moment ago.
        there = folder_of(main, branch)
        if there:
            return branch, there, ""
        raise Refused(["the worktree of %s could not be made: %s" % (branch, last(text))])
    return branch, slash(folder), said


def make_item(main, slug, goal=None):
    """An item's worktree. `goal`: its goal's short name, "" for main, None to read it from its issues.
    Gives an Item."""
    branch = "work/" + slug
    folder = folder_of(main, branch)
    if folder and base_of(main, branch) != MAIN:
        return Item(folder, base_of(main, branch), False, True, [])
    if goal is None:
        goal = goal_of_all(main, numbers_in(slug))
    said, on, all_in = [], MAIN, True
    if goal:
        on, _, made = make_goal(main, goal)
        said += [made] if made else []
        all_in, more = take_in(main, on)
        said += more
    if folder:
        if on != MAIN:
            move(folder, on)
            git(main, "config", "branch.%s.%s" % (branch, SETTING), on)
            said.append("it was made from main, and is on %s now" % on)
        return Item(folder, on, False, all_in, said)
    folder = worktrees_folder(main) + "/" + slug
    status, text = git(main, "worktree", "add", "--no-track", "-b", branch, folder, on)
    if status != 0:
        raise Refused(["the worktree of %s could not be made: %s" % (slug, last(text))])
    if on != MAIN:
        git(main, "config", "branch.%s.%s" % (branch, SETTING), on)
    return Item(slash(folder), on, True, all_in, said)


def move(folder, on):
    """Put an item that was started from main on its goal's branch: its own commits, and none of main's."""
    if ask(folder, "status", "--porcelain"):
        raise Refused(["%s was made from main, and has changes that are not committed: commit them, then ask again to have it moved to %s" % (slash(folder), on)])
    status, _ = git(folder, "rebase", "--onto", on, MAIN)
    if status != 0:
        files = ask(folder, "diff", "--name-only", "--diff-filter=U").splitlines()
        git(folder, "rebase", "--abort")
        raise Refused(["%s was made from main, and its commits do not go on %s by themselves%s" % (slash(folder), on, ": " + ", ".join(files) if files else ""),
                       "Nothing was changed. By hand, in that folder: git rebase --onto %s main, and then git config branch.%s.%s %s"
                       % (on, ask(folder, "symbolic-ref", "--short", "HEAD"), SETTING, on)])


# ---- taking main in ----

def released(folder, spec):
    """What a CHANGELOG.md says below `## Unreleased`, the versions that are out, or None with no such file."""
    status, text = git(folder, "show", spec + ":CHANGELOG.md")
    if status != 0:
        return None
    parts = re.split(r"(?m)^(?=## )", text.replace("\r", ""))
    return "".join(part for part in parts[1:] if not part.startswith("## Unreleased")).strip()


def take_in(main, branch):
    """Put what main has into a goal's branch, where nothing has to be decided. Gives (whether the branch now
    has all of main, what to say of it, a line each)."""
    folder = folder_of(main, branch)
    if not folder:
        folder = make_goal(main, branch[len(GOAL):])[1]
    if ask(folder, "status", "--porcelain", "--untracked-files=no"):
        if between(main, branch, MAIN):
            return False, ["%s did not take main in: its worktree, %s, has changes that are not committed" % (branch, folder)]
        return True, []
    said = []
    if on_github(main, branch) and between(main, branch, "origin/" + branch):
        status, _ = git(folder, "merge", "--ff-only", "origin/" + branch)
        if status != 0:
            return False, ["%s here and on GitHub have parted: each has commits the other has not" % branch]
        said.append("%s took in what GitHub had of it" % branch)
    n = between(main, branch, MAIN)
    if not n:
        return True, said
    if not between(main, MAIN, branch):
        status, text = git(folder, "merge", "--ff-only", MAIN)
        return (True, said + ["%s took in %s of main" % (branch, many(n, "commit"))]) if status == 0 else (False, said + ["%s did not take main in: %s" % (branch, last(text))])
    status, text = git(folder, "merge", "--no-ff", "--no-commit", MAIN)
    why = ""
    if status != 0:
        files = ask(folder, "diff", "--name-only", "--diff-filter=U").splitlines()
        why = "both changed %s" % ", ".join(files) if files else last(text)
    elif released(folder, "") != released(folder, MAIN):
        why = "in CHANGELOG.md a line of the goal would stand under a version that is released already"
    else:
        status, text = git(folder, "commit", "-q", "-m", "Take main into %s" % branch)
        why = last(text) if status != 0 else ""
    if why:
        git(folder, "merge", "--abort")
        return False, said + ["%s did not take main in, and is as it was: %s" % (branch, why)]
    return True, said + ["%s took in %s of main" % (branch, many(n, "commit"))]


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


COMMANDS = {"base": (0, 1), "item": (2, 3), "where": (2, 99), "goal": (2, 2), "take-in": (1, 2), "list": (1, 1), "refs": (0, 3)}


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
        if cmd == "item":
            goal = None if len(args) < 3 else "" if args[2] == "--main" else args[2]
            item = make_item(repo, args[1], goal)
            out("%s: %s, on the branch work/%s, from %s at %s."
                % ("Made" if item.made else "It is there", item.folder, args[1], item.on, ask(repo, "rev-parse", "--short", item.on)))
            if item.on != MAIN:
                out("It lands on %s, and not on main." % item.on)
            for line in item.said:
                out("Also: %s." % line)
            return 0
        if cmd == "where":
            if not all(n.lstrip("#").isdigit() for n in args[1:]):
                raise Refused(["say the issues by their numbers"])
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
                done, said = take_in(repo, branch)
                all_in = all_in and done
                for line in said or ["%s has all of main" % branch]:
                    out(line + ".")
            return 0 if all_in else 1
        for branch in goals_here(repo):
            out(says(repo, branch))
        return 0
    except NotKnown as e:
        out("Not known: %s." % e)
        return 1
    except Refused as e:
        out("Refused:")
        for line in e.lines:
            out("  " + line)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
