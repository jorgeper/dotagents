import importlib.util
import io
import json
import os
import random
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "skills" / "dev-dispatch" / "swarm.py"

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("swarm", str(SCRIPT))
swarm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(swarm)
board = swarm.board
models = swarm.models

AGENTS = """# almanac

## How work is done here

| | |
|---|---|
| Worktrees | `../almanac-work/<slug>` (beside the main checkout), on the branch `work/<slug>` |
| Prove a change | start it on a port of its own, in a throwaway home, and search for a note. Tried on 2026-12-25. |
"""

GOAL = """Short name: search
Run: manual

## What I am after

I find a note in a few seconds. I type what I remember of it.

## Done when

- I type three letters and the note is on the screen within a second.
- It works the same on my phone.

## Not included

- Search in pictures.

## Decided ahead

<!-- dev-interview at=2026-12-25 done-when=2 agent=1 eyes=1 decided=2 agents=1 kept=1 -->

- **the search box**: search starts as I type, not on Enter.

## Plan

- [ ] the search box `#14`
"""


class World(object):
    """What stands in for the terminal app and gh. git is the real one, in a folder of its own."""

    def __init__(self):
        self.sessions, self.screens = {}, {}
        self.sent, self.opened, self.labels, self.spaces = [], [], [], [{"id": "sp1", "name": "almanac"}]
        self.refuse_tab = False
        self.n = 40
        # What GitHub has of an issue, by its owner, repo and number. One that nothing is said of is open.
        self.issues, self.comments = {}, {}

    def issue(self, path, state="open", labels=(), reason=None, comment=None, by="OWNER", at=None):
        """Something happened to an issue ("someone/almanac/14") now, or at a time."""
        at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at))
        self.issues[path] = {"state": state, "state_reason": reason, "closed_at": at if state == "closed" else None, "labels": [{"name": x} for x in labels]}
        if comment:
            self.comments.setdefault(path, []).append({"body": comment, "author_association": by, "created_at": at})

    def github(self, path):
        m = re.match(r"^repos/([^/]+)/([^/]+)/issues/(\d+)(/comments\?per_page=100&since=(\S+))?$", path)
        key = "/".join(m.groups()[:3])
        if m.group(4):
            return 0, json.dumps([x for x in self.comments.get(key, []) if x["created_at"] >= m.group(5)])
        return 0, json.dumps(self.issues.get(key, {"state": "open", "state_reason": None, "closed_at": None, "labels": []}))

    def session(self, address, state="working", waits=False, gone=False, argv=None, turn=3, msg="", labels=None, cwd=None):
        """`waits`: the turn it wrote in its label before it stopped, or True for one turn before this one."""
        label = dict(labels or {}, **({} if waits is False else {"dev.waits": str(turn - 1 if waits is True else waits)}))
        self.sessions[address] = {"address": address, "state": "live", "exit_code": 1 if gone else None, "finished_ms": None, "turn": turn,
                                  "status": {"app": "claude-code", "state": state, "msg": msg}, "labels": label,
                                  "foreground": {"argv": argv or []}, "cwd": cwd or (self.sessions.get(address) or {}).get("cwd")}

    def run(self, argv, cwd=None, wait=None):
        if argv[0] == "hc":
            if argv[1] == "get":
                # As hc says it: an error is JSON, and one that is not there has the status 3.
                got = self.sessions.get(argv[2])
                return (0, json.dumps(got)) if got else (3, json.dumps({"error": {"kind": "not_found", "message": "there is no terminal " + argv[2]}}))
            if argv[1] == "server":
                return 0, "the core runs"
            if argv[1] == "read":
                return (0, self.screens[argv[2]]) if argv[2] in self.screens else (1, "")
            if argv[1] == "send":
                # hc types nothing at a question of a session's harness.
                if ((self.sessions.get(argv[2]) or {}).get("status") or {}).get("state") == "blocked":
                    return 1, "%s is blocked" % argv[2]
                self.sent.append((argv[2], argv[3]))
                return 0, ""
            if argv[1] == "label":
                self.labels.append((argv[2], argv[3:]))
                if argv[2] in self.sessions:
                    has = self.sessions[argv[2]]["labels"]
                    has.update(dict(x.split("=", 1) for x in argv[3:]))
                    # One that is set to nothing is taken off.
                    self.sessions[argv[2]]["labels"] = {k: v for k, v in has.items() if v}
                return 0, ""
            if argv[1] == "ls":
                # As the terminal app lists them: only the live ones, those with the label asked for, the status as its
                # one word, and no labels.
                name, value = argv[argv.index("--label") + 1].split("=", 1) if "--label" in argv else ("", None)
                return 0, json.dumps({"terminals": [dict({k: v for k, v in s.items() if k not in ("foreground", "labels")}, status=(s["status"] or {}).get("state"),
                                                         agent=(s.get("foreground") or {}).get("name"))
                                                     for s in self.sessions.values() if s["exit_code"] is None and (not name or s["labels"].get(name) == value)]})
        if argv[0] == "herdr-app":
            if argv[1] == "ls":
                return 0, json.dumps({"spaces": [dict(space, tabs=space.get("tabs", []) + [
                    {"name": tab.get("--tab") or tab["--name"], "terminals": [{"terminal": tab["terminal"]}]} for tab in self.opened if tab["in"] == space["id"]])
                    for space in self.spaces]})
            if self.refuse_tab:
                return 1, json.dumps({"error": "the window is not open"})
            self.n += 1
            address = "t%d" % self.n
            got = dict(zip(argv[3::2], argv[4::2]))
            if argv[2] == "space.new":
                self.spaces.append({"id": "sp%d" % self.n, "name": got["--name"]})
            self.opened.append(dict(got, command=argv[2], terminal=address, **{"in": got.get("--space") or self.spaces[-1]["id"]}))
            self.session(address, cwd=got["--folder"], argv=json.loads(got["--argv"]) + ([got["--task"]] if "--task" in got else []))
            return 0, json.dumps({"pane": "p1", "terminal": address})
        if argv[0] == "gh":
            return self.github(argv[2]) if argv[1] == "api" and argv[2].startswith("repos/") else (0, GOAL)
        return swarm_run(argv, cwd, wait)


swarm_run, owner_of = swarm.run, swarm.branches.owner_of
BOX, WALK = "Build \u201cthe search box\u201d, almanac #14", "Walk through the \u201csearch\u201d goal, almanac #12"


def item(word, title, number, goal="search", **more):
    return dict({"id": word, "repo": "almanac", "title": title, "issues": [{"repo": "almanac", "number": number}], "goal": goal,
                 "how_hard": {"how": "usual"}, "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}]}, **more)


def almanac():
    b = board.empty()
    b["goals"] = [{"name": "search", "issue": {"repo": "almanac", "number": 12}}, {"name": "fixes", "issue": {"repo": "almanac", "number": 30}}]
    b["left"] = [item("box", "the search box", 14), item("dates", "search by date", 15),
                 item("marks", "match marks", 16, collides_with=[{"lane": "box", "both": "the list's rows"}]),
                 item("typo", "a typo in the footer", 31, goal="fixes")]
    b["issues"] = [{"repo": "almanac", "number": n, "title": "x"} for n in (12, 14, 15, 16, 30, 31)]
    b.pop("version")
    return b


class InAWorld(unittest.TestCase):
    """A home with one repo in it, a planner's file, and a made-up terminal app."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.main = self.root / "src" / "almanac"
        self.main.mkdir(parents=True)
        self.git_vars = dict(GIT_AUTHOR_NAME="x", GIT_AUTHOR_EMAIL="x@example.com", GIT_COMMITTER_NAME="x",
                             GIT_COMMITTER_EMAIL="x@example.com", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git_env = dict(os.environ, **self.git_vars)
        self.git("init", "-q", "-b", "main")
        (self.main / "AGENTS.md").write_text(AGENTS, encoding="utf-8")
        (self.main / "list.js").write_text("rows\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "first")
        self.world = World()
        self.world.session("t5", state="done")
        env = patch.dict(os.environ, {"DEV_BOARD": str(self.root / "dev" / "board.json"), "HC_TERMINAL_ID": "t5",
                                      "DEV_MODELS": str(self.root / "dev" / "models.json"), "DEV_SWARM": str(self.root / "dev" / "swarm.json")})
        for p in (env, patch.object(swarm, "run", self.world.run), patch.object(swarm, "home", lambda: str(self.root / "src")),
                  patch.object(swarm.branches, "owner_of", lambda main: owner_of(main) or (("someone", os.path.basename(main)) if main else None)),
                  patch.dict(os.environ, self.git_vars)):
            p.start()
            self.addCleanup(p.stop)

    def git(self, *args, cwd=None):
        return subprocess.run(["git"] + list(args), cwd=str(cwd or self.main), env=self.git_env, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT).stdout.decode("utf-8")

    def board(self):
        return json.loads(Path(os.environ["DEV_BOARD"]).read_bytes().decode("utf-8"))

    def lane(self, word):
        return [lane for lane in self.board()["lanes"] if lane["id"] == word][0]

    def write(self, b=None):
        swarm.change("write") if b is None else None
        if b is not None:
            said = []
            with patch.object(board.sys, "stdout", type("O", (), {"buffer": type("B", (), {"write": staticmethod(said.append), "flush": staticmethod(lambda: None)})})()):
                self.assertEqual(board.main(["write"], stdin=lambda: json.dumps(b)), 0, said)

    def run_goal(self, words="the end", b=None):
        self.write(almanac() if b is None else b)
        (self.root / "goal.md").write_text(GOAL, encoding="utf-8")
        swarm.ready("search", str(self.root / "goal.md"))
        swarm.change("run", "search", words)

    def land(self, word, number, there=None):
        """What dev-done leaves: the item's commit on the branch of its goal, or on main, its issue labelled built, or
        closed, and no worktree."""
        folder = self.root / "src" / "almanac-work" / ("%d-%s" % (number, word))
        self.git("commit", "-q", "--allow-empty", "-m", "the item\n\nRefs #%d" % number, cwd=folder)
        self.git("merge", "-q", "--ff-only", "work/%d-%s" % (number, word), cwd=there or self.root / "src" / "almanac-work" / "goal-search")
        self.git("worktree", "remove", "--force", str(folder))
        self.git("branch", "-q", "-D", "work/%d-%s" % (number, word))
        path = "someone/almanac/%d" % number
        self.world.issue(path, state="closed", reason="completed") if there else self.world.issue(path, labels=["built"])


class Ready(InAWorld):
    def lines(self, body, b=None):
        b = b or self.board()
        return {line["line"]: (line["holds"], line["says"]) for line in swarm.checklist(b, b["goals"][0], body)}

    def test_a_goal_that_is_ready(self):
        self.write(almanac())
        self.assertEqual(self.lines(GOAL), {
            "after": (True, "it says what you are after"),
            "done-when": (True, "2 lines, 1 an agent can check, 1 for your eyes"),
            "not-included": (True, "1 line"),
            "decided": (True, "2 decided, 1 left to the agents, 1 kept for you"),
            "plan": (True, "3 lanes left"),
            "proven": (True, "almanac says how a change is proven, tried on 2026-12-25")})

    def test_what_is_missing_is_said_line_by_line(self):
        self.write(almanac())
        got = self.lines(GOAL.replace("<!-- dev-interview at=2026-12-25 done-when=2 agent=1 eyes=1 decided=2 agents=1 kept=1 -->\n", ""))
        self.assertEqual(got["done-when"], (False, "2 lines, and nobody has asked whether an agent can check each: the interview does"))
        self.assertEqual(got["decided"], (False, "not interviewed yet"))
        got = self.lines(GOAL.replace("- It works the same on my phone.\n", ""))
        self.assertEqual(got["done-when"], (False, "1 line now, and the interview saw 2: it is asked again"))
        self.assertEqual(self.lines(GOAL.replace("- I type three letters and the note is on the screen within a second.\n- It works the same on my phone.", "- Not worked out yet."))["done-when"],
                         (False, "not worked out yet"))
        self.assertEqual(self.lines(GOAL.replace("- I type three letters and the note is on the screen within a second.\n- It works the same on my phone.", "- I say it is done."))["done-when"][0], False)
        self.assertEqual(self.lines(GOAL.replace("- Search in pictures.", "- Nothing named yet."))["not-included"], (False, "nothing is named"))
        self.assertEqual(self.lines(GOAL.split("## Plan")[0])["plan"], (False, "it has no plan: 'plan the search goal' makes one"))
        self.assertEqual(self.lines(GOAL.replace("I find a note in a few seconds. I type what I remember of it.", ""))["after"][0], False)

    def test_the_plan_and_the_repos_are_read_from_the_board_and_the_clones(self):
        b = almanac()
        del b["left"][1]["how_hard"]
        b["left"][0]["repo"] = "kiln"
        self.write(b)
        got = self.lines(GOAL)
        self.assertEqual(got["plan"], (False, "dates does not say how hard the work is"))
        self.assertEqual(got["proven"], (False, "kiln has no clone on this machine"))
        (self.main / "AGENTS.md").write_text(AGENTS.replace("| Prove a change |", "| Try a change |"), encoding="utf-8")
        b = almanac()
        self.write(b)
        self.assertEqual(self.lines(GOAL)["proven"], (False, "almanac does not say how a change is proven: dev-setup adds the row"))
        (self.main / "AGENTS.md").write_text(AGENTS.replace(" Tried on 2026-12-25.", ""), encoding="utf-8")
        self.assertEqual(self.lines(GOAL)["proven"], (False, "almanac says how a change is proven, and nobody has tried that yet: dev-setup tries it once"))
        b["left"] = [b["left"][-1]]
        self.write(b)
        self.assertEqual(self.lines(GOAL)["plan"], (False, "nothing of its plan is on the planner's board"))

    def test_a_row_says_that_it_was_tried_in_its_last_words(self):
        self.assertEqual(swarm.tried_on("start it in a throwaway home. Tried on 2026-03-09."), "2026-03-09")
        self.assertEqual(swarm.tried_on("`HOME=\"$(mktemp -d)\" bash install.sh` Tried on 2026-03-09"), "2026-03-09")
        for cell in ("start it in a throwaway home", "Tried on 2026-03-09, then start it", "Tried on a Monday.", "Not Tried on2026-03-09.", "Retried on 2026-03-09."):
            self.assertEqual(swarm.tried_on(cell), "", cell)
        self.assertEqual(swarm.proof_of(str(self.main)), "2026-12-25")
        self.assertIs(swarm.proven_here("almanac"), True)
        self.assertIsNone(swarm.proven_here("kiln"))
        (self.main / "AGENTS.md").write_text(AGENTS.replace(" Tried on 2026-12-25.", ""), encoding="utf-8")
        self.assertEqual((swarm.proof_of(str(self.main)), swarm.proven_here("almanac")), ("untried", "untried"))
        (self.main / "AGENTS.md").write_text(AGENTS.replace("| Prove a change |", "| Try a change |"), encoding="utf-8")
        self.assertIs(swarm.proven_here("almanac"), False)

    def test_ready_writes_the_checklist_and_keeps_how_it_runs(self):
        self.write(almanac())
        (self.root / "goal.md").write_text(GOAL, encoding="utf-8")
        said = swarm.ready("search", str(self.root / "goal.md"))
        self.assertEqual(said[0], "The search goal, for a swarm:")
        self.assertIn("  yes   Done when: 2 lines, 1 an agent can check, 1 for your eyes", said)
        self.assertIn("  then  How it runs: said when the run is started: each item, or only the end, and what is included", said)
        self.assertEqual(said[-1], "Ready for a run.")
        self.assertEqual([line["line"] for line in self.board()["goals"][0]["ready"]], [x for x in board.LINES if x != "how"])
        self.assertEqual(self.board()["planner"], "t5")
        swarm.change("run", "search", "the end")
        with patch.object(swarm.branches, "owner_of", owner_of):
            with self.assertRaises(swarm.Refused):
                swarm.ready("search")
            self.git("remote", "add", "origin", "https://github.com/someone/almanac.git")
            said = swarm.ready("search")
        self.assertIn("  yes   How it runs: only the end, landing only", said)
        self.assertEqual(self.board()["goals"][0]["ready"][-1]["line"], "how")
        with self.assertRaises(swarm.Refused):
            swarm.ready("nothing")
        with patch.object(swarm, "out", lambda text: None):
            self.assertEqual(swarm.main(["ready", "search", str(self.root / "no.md")]), 1)

    def test_a_goal_that_is_not_ready_says_how_many_lines_are_open(self):
        self.write(almanac())
        (self.root / "goal.md").write_text(GOAL.split("## Decided ahead")[0], encoding="utf-8")
        said = swarm.ready("search", str(self.root / "goal.md"))
        self.assertEqual(said[-1], "Not ready: 3 lines are open.")
        with self.assertRaises(swarm.Refused):
            swarm.change("run", "search", "the end")


class Words(InAWorld):
    def test_the_week_is_read_from_a_status_line(self):
        self.assertEqual(swarm.week_of("  ⏳ week ░░░░░░░░ 6% ↻Mon"), 6)
        self.assertEqual(swarm.week_of("🧠 ███ 88%\n ⏳ 5h ███░ 23% ↻2h  week ██████░░ 71% ↻Mon  Fable wk ░ 4%"), 71)
        self.assertIsNone(swarm.week_of("🧠 ███ 88%"))
        self.write(almanac())
        self.assertIsNone(swarm.week_now(self.board()))
        self.world.screens["t5"] = "⏳ week ░░ 12% ↻Mon"
        self.assertEqual(swarm.week_now(self.board()), 12)
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.main(["week"]), 0)
        self.assertEqual(said, ["12"])

    def test_when_a_session_waits_for_the_person(self):
        def how(**session):
            self.world.session("t9", **session)
            return swarm.how_it_is(swarm.session("t9"))

        self.assertEqual(how(), "working")
        self.assertEqual(how(state="blocked"), "blocked")
        self.assertEqual(how(state="done"), "silent")
        self.assertEqual(how(state="idle", turn=10, waits=9), "waits")
        self.assertEqual(how(state="done", turn=10, waits=10), "waits")
        self.assertEqual(how(state="done", turn=11, waits=9), "silent")
        self.assertEqual(how(state="working", turn=10, waits=9), "working")
        # A shell left in the background: it has stopped, and that stop moved no turn.
        self.assertEqual(how(state="working", msg="1 shell still running", turn=10, waits=10), "waits")
        self.assertEqual(how(state="working", msg="1 shell still running", turn=10, waits=9), "silent")
        self.assertEqual(how(gone=True), "gone")
        self.assertEqual(swarm.how_it_is(swarm.session("t77")), "gone")

    def test_a_lane_of_a_run_is_told_its_steps_and_where_its_rules_are(self):
        self.run_goal("the end, and at marks")
        b = self.board()
        box = dict(board.get(b, "left.box"), number=1, picked={"at": "x", "words": "run the search goal", "by": "run"})
        text = swarm.first_message(b, box, "Z:/src/almanac-work/14-box", "14-box")
        self.assertEqual(text, "Work on issue #14, as the dev-start skill says. Its worktree is already made and this session is in it: "
                               "Z:/src/almanac-work/14-box, on the branch work/14-box. It is new: run this repo's 'After making a worktree' step if it has one. "
                               "From the person, who runs the search goal as a swarm and said yes to its whole plan: build it, have another session use it "
                               "and review it, fix the clear findings, land it, in that order, without stopping in between. Not included: a release, an install. "
                               "This lane lands without them. What was decided ahead, when to ask them, when to stop and what to report is in dispatched.md "
                               "of the dev-dispatch skill, under 'A lane' and 'A lane of a run'.")
        marks = dict(board.get(b, "left.marks"), number=2, picked={"at": "x", "words": "x", "by": "run"}, runs={"model": "opus", "effort": "high", "by": "cranked"})
        text = swarm.first_message(b, marks, "f", "16-marks")
        self.assertIn("build it, review it, fix the clear findings, and then stop for them, in that order", text)
        self.assertIn("Not included: landing, a release, an install. What was decided ahead", text)
        self.assertTrue(text.endswith("The person cranked this session up."))
        typo = dict(board.get(b, "left.typo"), number=3, picked={"at": "x", "words": "go"})
        text = swarm.first_message(b, typo, "f", "31-typo", new=False, over=True)
        self.assertTrue(text.startswith("Go back to 31-typo, as the dev-start skill says: this session is in its worktree, f. Its issue is #31. "))
        self.assertIn("The session before this one ended without a word", text)
        self.assertIn("From the person, who picked this lane:", text)
        self.assertTrue(text.endswith("under 'A lane'."))
        for text in (text, swarm.go_on(b, box)):
            self.assertNotIn('"', text)
            self.assertFalse(text.endswith("\\"))

    def test_where_a_lanes_worktree_is(self):
        self.assertEqual(swarm.worktrees_folder(str(self.main)), swarm.slash(str(self.root / "src" / "almanac-work")))
        (self.main / "AGENTS.md").write_text("# x\n", encoding="utf-8")
        self.assertEqual(swarm.worktrees_folder(str(self.main)), swarm.slash(str(self.main)) + "-work")
        lane = item("rows", "the rows", 18)
        lane["issues"] += [{"repo": "almanac", "number": 21}, {"repo": "kiln", "number": 3}]
        self.assertEqual(swarm.slug_of(lane), "18-21-kiln-3-rows")
        self.assertIsNone(swarm.worktree_of(str(self.main), lane))
        # One from before the other repo's issue was in the name, and one that somebody made for that issue.
        there = [name for name in ("18-21-rows", "kiln-3-tidy", "4-kiln-3", "kiln-31-tidy", "my-kiln-3", "3-tidy") if swarm.is_for(name, lane)]
        self.assertEqual(there, ["18-21-rows", "kiln-3-tidy", "4-kiln-3"])
        self.git("worktree", "add", "-q", "-b", "work/21-reverse-rows", str(self.root / "src" / "almanac-work" / "21-reverse-rows"), "main")
        self.assertEqual(swarm.worktree_of(str(self.main), lane)[1], "21-reverse-rows")
        self.assertIsNone(swarm.worktree_of(str(self.main), item("x", "x", 2)))


class Rules(unittest.TestCase):
    """What the program tells a session names parts of the rules by their headings."""

    def test_the_mark_of_a_landing_is_the_one_that_dev_done_writes(self):
        text = (HERE / "skills" / "dev-done" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(swarm.LANDED.findall(re.search(r"`(<!-- dev-done [^`]*-->)`", text).group(1)), ["<slug>"])

    def test_no_rule_reads_the_issues_of_a_commit_by_itself(self):
        for path in (HERE / "skills").rglob("*.md"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"grep[^\n]*(Refs|#<n>)", str(path))

    def test_the_names_of_the_tabs_are_those_of_the_rules(self):
        rules = (HERE / "skills" / "dev-dispatch" / "SKILL.md").read_text(encoding="utf-8")
        b = {"goals": [{"name": "search", "issue": {"repo": "pasta", "number": 12}}]}
        lane = {"id": "box", "repo": "pasta", "title": "the search box", "goal": "search", "issues": [{"repo": "pasta", "number": 14}]}
        for made in (swarm.tab_name(b, lane), swarm.tab_name(b, dict(lane, id="walk-search", issues=[]))):
            self.assertIn("| `%s`" % made, rules)

    def read(self, *name):
        with io.open(os.path.join(str(HERE), "skills", *name), encoding="utf-8") as f:
            return f.read()

    def test_the_parts_a_lane_is_sent_to_are_there(self):
        dispatched = self.read("dev-dispatch", "dispatched.md")
        self.assertIn("\n## A lane\n", dispatched)
        self.assertIn("\n## A lane of a run\n", dispatched)
        self.assertIn("\n## A lane of a night\n", dispatched)
        with io.open(str(SCRIPT), encoding="utf-8") as f:
            self.assertIn("under 'A lane' and 'A lane of a run'", f.read())
        walk = self.read("dev-dispatch", "walkthrough.md")
        self.assertIn("\n## What a walkthrough does\n", walk)
        self.assertIn("<!-- dev-walk commit=", walk)
        self.assertIn("<!-- dev-walk commit=", self.read("dev-goals", "SKILL.md"))

    def test_the_rules_name_commands_that_the_scripts_have(self):
        text = self.read("dev-dispatch", "board.md") + self.read("dev-dispatch", "planner.md") + self.read("dev-goals", "SKILL.md") + \
            self.read("dev-goals", "interview.md") + self.read("dev-dispatch", "thinker.md")
        said = set(re.findall(r"swarm\.py (\w+)", text))
        self.assertTrue(said, "no command of swarm.py is named")
        self.assertEqual(said - set(swarm.COMMANDS), set())
        for command in ("would", "run", "hold", "on", "back", "in", "fill", "night"):
            self.assertIn("board.py %s " % command, text)

    def test_the_interviews_mark_is_the_one_the_script_reads(self):
        text = self.read("dev-goals", "interview.md")
        mark = swarm.MARK.search(text)
        self.assertTrue(mark, "interview.md shows no mark")
        self.assertEqual(sorted(swarm.mark_of(text)), ["agent", "agents", "at", "decided", "done-when", "eyes", "kept"])

    def test_the_checklists_lines_are_the_boards(self):
        text = self.read("dev-goals", "SKILL.md")
        for number, line in enumerate(board.LINES, 1):
            self.assertIn("| %d | %s |" % (number, board.LINE_SAYS[line]), text)


class Rounds(InAWorld):
    def test_with_no_run_a_round_does_nothing(self):
        self.write(almanac())
        self.assertEqual(swarm.tick(), (["No goal is run by a swarm."], False))
        self.assertEqual(self.world.opened, [])

    def test_a_round_starts_what_the_run_starts_and_opens_each_session(self):
        self.run_goal()
        said, runs = swarm.tick()
        self.assertTrue(runs)
        self.assertEqual([x for x in said if "started by itself" in x], [
            "Lane 1 (the search box) started by itself, in t41: start → review by another → fix → land.",
            "Lane 2 (search by date) started by itself, in t42: start → review by another → fix → land."])
        self.assertIn("No agent shows how much of the week is used: the run goes by the count alone.", said)
        b = self.board()
        self.assertEqual([(lane["id"], lane["terminal"], lane["picked"]["by"]) for lane in b["lanes"]], [("box", "t41", "run"), ("dates", "t42", "run")])
        self.assertTrue(all(step["given"] for lane in b["lanes"] for step in lane["steps"]))
        self.assertEqual(b["planner"], "t5")
        tab = self.world.opened[0]
        self.assertEqual((tab["command"], tab["--name"], tab["--space"], tab["--focus"]), ("tab.new", BOX, "sp1", "false"))
        self.assertEqual(tab["--folder"], swarm.slash(str(self.root / "src" / "almanac-work" / "14-box")))
        self.assertEqual(json.loads(tab["--argv"]), models.opened_on(models.START, b["lanes"][0]["runs"]))
        self.assertIn("who runs the search goal as a swarm", tab["--task"])
        self.assertNotIn('"', tab["--task"])
        self.assertIn(("t41", ["dev.item=almanac/14-box", "dev.goal=almanac/12", "dev.swarm=search", "dev.planner=t5"]), self.world.labels)
        self.assertIn("work/14-box", self.git("branch", "--list", "work/*"))
        # Nothing more starts: the swarm's two places are taken, and "go" is the person's.
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual(len(self.world.opened), 2)
        self.assertEqual(self.board()["lanes"][0]["steps"][0]["done"], True)
        self.assertEqual(self.world.sent, [])

    def test_a_space_is_made_for_a_repo_that_has_none(self):
        self.world.spaces = []
        self.run_goal()
        swarm.tick()
        tab = self.world.opened[0]
        self.assertEqual((tab["command"], tab["--name"], tab["--tab"]), ("space.new", "almanac", BOX))

    def test_an_item_that_landed_ends_its_lane_and_the_next_one_starts(self):
        self.run_goal()
        swarm.tick()
        self.land("box", 14)
        said = swarm.tick()[0]
        self.assertIn("Lane 1 (the search box) landed.", said)
        self.assertIn("Lane 3 (match marks) started by itself, in t43: start → review by another → fix → land.", said)
        b = self.board()
        self.assertEqual((self.lane("box")["state"], b["goals"][0]["landed"]), ("ended", [{"repo": "almanac", "number": 14}]))
        self.assertTrue(all(step["done"] for step in self.lane("box")["steps"]))

    def test_a_session_that_waits_for_the_person_stops_its_lane_until_it_works_again(self):
        self.run_goal("each item")
        swarm.tick()
        self.world.session("t41", state="done", waits=True)
        said = swarm.tick()[0]
        self.assertEqual(said, ["Lane 1 (the search box) stopped for the person: its agent waits for them."])
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"]), ("stopped", swarm.WAITS))
        self.assertEqual(self.world.sent, [("t5", "From the program that fills a run's places: lane 1 (the search box) stopped for the person: its agent waits for them, in t41.")])
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual(len(self.world.sent), 1)
        self.world.session("t41", state="working")
        swarm.tick()
        self.assertEqual(self.lane("box")["state"], "running")
        # One that the planner stopped, in words of its own, is the planner's to set going.
        swarm.change("set", "lanes.1.state", "stopped", "lanes.1.needs", "the person decides the format")
        swarm.tick()
        self.assertEqual(self.lane("box")["state"], "stopped")

    def test_a_session_at_a_question_of_its_harness_stops_its_lane(self):
        self.run_goal()
        swarm.tick()
        self.world.session("t42", state="blocked")
        self.assertEqual(swarm.tick()[0], ["Lane 2 (search by date) stopped: its agent waits at a question of its harness."])
        self.assertEqual(self.lane("dates")["needs"], swarm.ASKS)

    def test_a_silent_session_is_told_to_go_on_once_and_then_its_lane_stops(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        self.assertEqual(swarm.tick(now=1010)[0], [])
        self.assertEqual(swarm.tick(now=1010 + swarm.QUIET - 1)[0], [])
        self.assertEqual(swarm.tick(now=1010 + swarm.QUIET)[0], ["Lane 1 (the search box) was silent for 5 minutes, and was told to go on."])
        self.assertEqual(self.world.sent[0][0], "t41")
        self.assertIn("Go on with the steps of your lane", self.world.sent[0][1])
        self.assertNotIn("again", self.lane("box"))
        # It works, then is silent again.
        self.world.session("t41", state="working")
        swarm.tick(now=3000)
        self.world.session("t41", state="done")
        swarm.tick(now=3010)
        said = swarm.tick(now=3010 + swarm.QUIET)[0]
        self.assertEqual(said, ["Lane 1 (the search box) stopped for the person: its agent stopped twice without a word."])
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"]), ("stopped", swarm.TWICE))
        self.assertEqual(self.world.sent[-1][0], "t5")

    def test_a_session_that_waits_for_its_reviewer_is_not_silent(self):
        self.run_goal()
        swarm.tick(now=1000)
        # Its turn ended with no word, as reviewer.md has it, while its reviewer works in the same worktree.
        self.world.session("t41", state="done")
        self.world.session("t60", state="working", labels={"dev.review": "almanac/14-box"})
        for now in (1010, 1010 + swarm.QUIET, 1010 + 3 * swarm.QUIET):
            self.assertEqual(swarm.tick(now=now)[0], [])
        self.assertEqual((self.world.sent, self.lane("box")["state"]), ([], "running"))
        self.assertNotIn("box", swarm.remembered()["quiet"])
        # The reviewer is through and said nothing to it: from then on it is silent, and is told once.
        self.world.session("t60", state="done", labels={"dev.review": "almanac/14-box"})
        self.assertEqual(swarm.tick(now=5000)[0], [])
        self.assertEqual(swarm.tick(now=5000 + swarm.QUIET)[0], ["Lane 1 (the search box) was silent for 5 minutes, and was told to go on."])
        # A tester at work is waited for in the same way.
        self.world.session("t61", state="working", labels={"dev.try": "almanac/14-box"})
        self.assertTrue(swarm.reviewed(self.lane("box")))
        self.world.session("t61", state="done", labels={"dev.try": "almanac/14-box"})
        self.assertFalse(swarm.reviewed(self.lane("box")))
        # Another item's reviewer says nothing of this one.
        self.assertFalse(swarm.reviewed(dict(self.lane("box"), id="dates", issues=[{"repo": "almanac", "number": 15}])))

    def test_how_a_session_is_reads_the_status_as_an_object_or_as_its_word(self):
        live = {"state": "live", "exit_code": None, "finished_ms": None, "turn": 3, "labels": {}}
        self.assertEqual([swarm.how_it_is(dict(live, status=s)) for s in ({"state": "working"}, "working", "blocked", "done", {"state": "done"})],
                         ["working", "working", "blocked", "silent", "silent"])

    def test_a_lane_whose_tab_came_back_as_a_shell_is_sent_nothing_and_waits_for_the_planner(self):
        self.run_goal()
        swarm.tick(now=1000)
        # After a restart: the tab is there, at its address and with its labels, and a shell is in front.
        self.world.sessions["t41"].update(status=None, foreground={"name": "pwsh", "argv": ["pwsh", "-NoExit"]})
        self.assertEqual(swarm.how_it_is(self.world.sessions["t41"]), "shell")
        self.assertEqual(swarm.tick(now=1010)[0], [])
        said = swarm.tick(now=1010 + swarm.QUIET)[0]
        self.assertEqual(said, ["Lane 1 (the search box) stopped: its agent is not in its tab any more, and a shell is in front there."])
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"], self.lane("box")["terminal"]), ("stopped", swarm.SHELL, "t41"))
        # Nothing was typed into the shell, and no second session was opened for the item.
        self.assertEqual([to for to, _ in self.world.sent], ["t5"])
        self.assertNotIn("again", self.lane("box"))
        # Opened again in its own tab, it works, and the lane runs.
        self.world.session("t41", state="working")
        swarm.tick(now=3000)
        self.assertEqual(self.lane("box")["state"], "running")

    def test_a_lane_the_planner_stopped_after_a_restart_is_left_alone_until_its_session_works(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        board_change = swarm.change
        board_change("set", "lanes.%d.state" % self.lane("box")["number"], "stopped", "lanes.%d.needs" % self.lane("box")["number"], "=" + swarm.RESTART)
        for now in (1010, 1010 + swarm.QUIET, 1010 + 3 * swarm.QUIET):
            swarm.tick(now=now)
        self.assertNotIn("t41", [to for to, _ in self.world.sent])
        self.world.session("t41", state="working")
        swarm.tick(now=5000)
        self.assertEqual(self.lane("box")["state"], "running")

    def test_a_session_at_the_five_hour_limit_is_told_to_go_on_until_it_works(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        self.world.screens["t41"] = "⏳ 5h ████████ 99% ↻12m  week ██░░░░░░ 30% ↻Mon"
        swarm.tick(now=1010)
        self.assertEqual(swarm.tick(now=1010 + swarm.QUIET)[0],
                         ["Lane 1 (the search box) is at the 5-hour limit: it is told to go on every 30 minutes, until it works again."])
        self.assertEqual(len(self.world.sent), 1)
        # Not again before half an hour, and then as often as it takes: it is not counted.
        self.assertEqual(swarm.tick(now=1400 + swarm.QUIET)[0], [])
        self.assertEqual(len(self.world.sent), 1)
        for n in (1, 2, 3):
            self.assertEqual(swarm.tick(now=1010 + swarm.QUIET + n * swarm.LIMIT_EVERY)[0], [])
            self.assertEqual(len(self.world.sent), 1 + n)
        self.assertEqual(self.lane("box")["state"], "running")
        # It works again, and a silence after that is its first.
        self.world.session("t41", state="working")
        self.world.screens["t41"] = "⏳ 5h █░░░░░░░ 4% ↻4h  week ██░░░░░░ 31% ↻Mon"
        swarm.tick(now=9000)
        self.world.session("t41", state="done")
        swarm.tick(now=9010)
        self.assertEqual(swarm.tick(now=9010 + swarm.QUIET)[0], ["Lane 1 (the search box) was silent for 5 minutes, and was told to go on."])
        self.assertEqual(self.lane("box")["state"], "running")

    def test_a_silence_and_an_ended_session_are_counted_apart(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        swarm.tick(now=1010)
        swarm.tick(now=1010 + swarm.QUIET)
        self.world.session("t41", gone=True)
        said = swarm.tick(now=2000)[0]
        self.assertEqual(said[0], "The agent of lane 1 (the search box) ended without a word: it is started over, once.")
        self.assertEqual(self.lane("box")["state"], "running")

    def test_a_session_that_ended_is_started_over_once(self):
        self.run_goal()
        swarm.tick()
        self.world.session("t41", gone=True)
        said = swarm.tick()[0]
        self.assertEqual(said, ["The agent of lane 1 (the search box) ended without a word: it is started over, once.",
                                "Lane 1 (the search box) was started over, in t43: start → review by another → fix → land."])
        self.assertEqual((self.lane("box")["terminal"], self.lane("box")["again"]), ("t43", 1))
        task = self.world.opened[-1]["--task"]
        self.assertTrue(task.startswith("Go back to 14-box, as the dev-start skill says"))
        self.assertIn("The session before this one ended without a word", task)
        self.assertEqual(self.world.opened[-1]["--folder"], self.world.opened[0]["--folder"])
        del self.world.sessions["t43"]
        said = swarm.tick()[0]
        self.assertEqual(said, ["Lane 1 (the search box) stopped for the person: its agent ended twice without a word."])
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"]), ("stopped", swarm.ENDED))
        self.assertEqual(len(self.world.opened), 3)

    def test_past_the_line_on_the_week_nothing_starts_and_it_is_said_once_a_day(self):
        self.run_goal()
        self.world.screens["t5"] = "⏳ week ██████░░ 71% ↻Mon"
        self.assertEqual(swarm.tick()[0], ["Nothing started by itself: the week is at 71%, and nothing new starts past 70%."])
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual((self.board()["lanes"], self.world.opened), ([], []))
        self.world.screens["t5"] = "⏳ week ██████░░ 69% ↻Mon"
        self.assertEqual(len([line for line in swarm.tick()[0] if "started by itself" in line]), 2)

    def test_a_session_that_cannot_be_opened_stops_its_lane(self):
        self.run_goal()
        self.world.refuse_tab = True
        said = swarm.tick()[0]
        self.assertIn("Lane 1 (the search box) stopped: the terminal app opened no agent: {\"error\": \"the window is not open\"}.", said)
        self.assertEqual(self.lane("box")["state"], "stopped")
        self.assertNotIn("terminal", self.lane("box"))

    def test_a_repo_with_no_clone_or_no_setup_stops_its_lane(self):
        b = almanac()
        b["left"][0]["repo"] = "kiln"
        b["left"][0]["issues"] = []
        self.write(b)
        swarm.change("set", "goals.search.ready", json.dumps([{"line": x, "holds": True, "says": "x"} for x in board.LINES if x != "how"]))
        swarm.change("run", "search", "the end")
        (self.main / "AGENTS.md").write_text("# almanac\n", encoding="utf-8")
        said = swarm.tick()[0]
        self.assertIn("Lane 1 (the search box) stopped: its repo has no clone on this machine.", said)
        self.assertIn("Lane 2 (search by date) stopped: its repo is not set up for the dev skills.", said)

    def test_a_first_message_that_arrived_cut_short_is_sent_whole(self):
        self.run_goal()
        swarm.tick()
        whole = self.world.opened[0]["--task"]
        self.world.session("t41", argv=["claude", "--model", "x", whole[:80], whole[81:90]])
        self.assertEqual(swarm.tick()[0], ["Lane 1 (the search box) got its first message cut short, and was sent it whole."])
        self.assertEqual(self.world.sent, [("t41", "The first message of this session arrived cut short. Whole, it reads: " + whole)])
        self.assertEqual(swarm.tick()[0], [])

    def test_a_release_that_the_run_includes_is_the_planners_to_open(self):
        b = almanac()
        b["left"] = [{"id": "almanac-out", "repo": "almanac", "title": "the release of Almanac", "issues": [], "goal": "search",
                      "steps": [{"name": "release 0.9.0", "by": "releaser"}]}, item("box", "the search box", 14)]
        self.run_goal("the end, releases included", b)
        said = swarm.tick()[0]
        self.assertIn("Lane 1 (the release of Almanac) is due: the planner was told, since a release or an install is the planner's to open.", said)
        self.assertEqual(self.world.sent, [("t5", "From the program that fills a run's places: lane 1 (the release of Almanac) is due, and the run includes it: run its steps as board.md says.")])
        swarm.tick()
        self.assertEqual(len(self.world.sent), 1)
        self.assertEqual([tab["--name"] for tab in self.world.opened], [BOX])

    def test_at_the_end_of_a_run_the_walkthrough_is_opened_in_the_main_checkout(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14)]
        self.run_goal("the end", b)
        swarm.tick()
        self.land("box", 14)
        said = swarm.tick()[0]
        self.assertIn("Lane 2 (the walkthrough of the search goal) started by itself, in t42: walk through.", said)
        tab = self.world.opened[-1]
        self.assertEqual((tab["--name"], tab["--folder"]), (WALK, swarm.slash(str(self.main))))
        self.assertEqual(json.loads(tab["--argv"]), models.opened_on(models.START, dict(models.START["kinds"]["reviewer"], by="always")))
        self.assertEqual(tab["--task"], "You are the walkthrough of the search goal, issue #12 of almanac: a session that holds no item and changes no file. "
                                        "Read walkthrough.md in the dev-dispatch skill's folder, and do what it says. It is lane 2 of the planner's board.")
        self.assertIn(("t42", ["dev.walk=almanac/search", "dev.goal=almanac/12", "dev.swarm=search", "dev.planner=t5"]), self.world.labels)
        # Its item's worktree is gone, and the one of the goal's branch stays.
        self.assertEqual([branch for _, branch in swarm.worktrees(str(self.main))], ["goal/search"])
        self.world.session("t42", state="done", waits=True)
        self.assertEqual(swarm.tick()[0], ["Lane 2 (the walkthrough of the search goal) stopped for the person: its agent waits for them."])
        self.assertEqual(self.lane("walk-search")["needs"], swarm.WALKED_APART)

    def two_goals(self):
        """Two goals that a swarm runs, one with a name of two words, and a lane of the other that waits for its last one."""
        b = almanac()
        b["goals"] = [{"name": "match day", "issue": {"repo": "almanac", "number": 12}},
                      {"name": "other", "issue": {"repo": "almanac", "number": 30}}]
        b["left"] = [item("box", "the search box", 14, goal="match day"), item("typo", "a typo", 31, goal="other"),
                     item("port", "the port", 16, goal="other", needs_first=[{"lane": "box"}])]
        self.write(b)
        (self.root / "goal.md").write_text(GOAL, encoding="utf-8")
        for goal in ("match day", "other"):
            swarm.ready(goal, str(self.root / "goal.md"))
            swarm.change("run", goal, "the end")
        swarm.change("go", "three for the swarm")

    def test_a_goal_with_a_two_word_name_goes_from_its_first_lane_to_its_walkthrough(self):
        self.two_goals()
        swarm.tick()
        self.assertEqual(self.lane("box")["terminal"], "t41")
        self.assertIn(("t41", ["dev.item=almanac/14-box", "dev.goal=almanac/12", "dev.swarm=match day", "dev.planner=t5"]), self.world.labels)
        folder = self.root / "src" / "almanac-work" / "goal-match-day"
        self.assertEqual(swarm.branches.base(str(self.root / "src" / "almanac-work" / "14-box")), "goal/match-day")
        self.land("box", 14, folder)
        swarm.tick()
        walk = self.lane("walk-match-day")
        tab = [tab for tab in self.world.opened if tab["terminal"] == walk["terminal"]][0]
        self.assertEqual(tab["--name"], "Walk through the \u201cmatch day\u201d goal, almanac #12")
        self.assertIn("You are the walkthrough of the match day goal, issue #12 of almanac", tab["--task"])
        self.assertIn((walk["terminal"], ["dev.walk=almanac/match day", "dev.goal=almanac/12", "dev.swarm=match day", "dev.planner=t5"]), self.world.labels)
        # Its session closes its tab once it is answered: the lane is known as a walkthrough's by its id.
        self.world.sessions.pop(walk["terminal"])
        swarm.tick()
        self.assertEqual(self.lane("walk-match-day")["state"], "ended")

    def test_a_goal_with_a_fault_does_not_stop_another_and_the_planner_is_told_once(self):
        self.two_goals()
        swarm.tick()
        self.land("box", 14, self.root / "src" / "almanac-work" / "goal-match-day")
        swarm.change("add", "left", json.dumps({k: v for k, v in item("extra", "one with no goal", 15).items() if k != "goal"}))
        fault = "the match day goal: lanes.4.id: must be a word"
        with patch.object(board, "walk_id", lambda b, goal: "walk-match day"):
            said = swarm.tick()[0]
            self.assertEqual(len([line for line in said if line.startswith("Left out, " + fault)]), 1, said)
            self.assertIn("terminal", self.lane("port"))
            self.assertFalse([line for line in swarm.tick()[0] if "Left out" in line])
            # A round in which the goal is not tried, and then one with another lane there, are no new reason.
            swarm.change("set", "dial.swarm", "1")
            self.assertFalse([line for line in swarm.tick()[0] if "Left out" in line])
            swarm.change("set", "dial.swarm", "3")
            swarm.change("pick", "extra", "start it")
            self.assertFalse([line for line in swarm.tick()[0] if "Left out" in line])
        self.assertEqual(len([text for to, text in self.world.sent if to == "t5" and "left out, the match day goal: " in text]), 1)
        swarm.tick()
        self.assertIn("terminal", self.lane("walk-match-day"))

    def test_a_lane_is_built_on_the_branch_of_its_goal_and_lands_there(self):
        self.run_goal()
        said = swarm.tick()[0]
        self.assertTrue([line for line in said if line.startswith("goal/search was made, from main at ")], said)
        box = self.root / "src" / "almanac-work" / "14-box"
        self.assertEqual(swarm.branches.base(str(box)), "goal/search")
        self.assertIn("on the branch work/14-box. It is new: run this repo's 'After making a worktree' step if it has one. It is built on "
                      "goal/search, the branch of its goal, and not on main: ", self.world.opened[0]["--task"])
        was = self.git("rev-parse", "main")
        self.land("box", 14)
        self.assertIn("Lane 1 (the search box) landed.", swarm.tick()[0])
        self.assertEqual(self.git("rev-parse", "main"), was)
        # The next one has what the first one built, and what main got meanwhile.
        self.assertIn("Refs #14", self.git("log", "--format=%B", "work/16-marks"))
        self.assertNotIn("Refs #14", self.git("log", "--format=%B", "main"))

    def test_a_goal_whose_branch_cannot_take_main_in_goes_on_and_the_planner_is_told(self):
        self.run_goal()
        swarm.tick()
        self.land("box", 14)
        goal = self.root / "src" / "almanac-work" / "goal-search"
        for folder, text in ((goal, "the goal's"), (self.main, "main's")):
            (folder / "list.js").write_text(text, encoding="utf-8")
            self.git("commit", "-q", "-am", text, cwd=folder)
        said = swarm.tick()[0]
        self.assertTrue([line for line in said if "did not take main in, and is as it was: both changed list.js" in line], said)
        self.assertTrue([line for line in said if "(match marks) started by itself" in line], said)
        self.assertEqual(len([x for x in self.world.sent if "did not take main in" in x[1]]), 1)

    def test_a_worktree_the_person_made_from_main_is_moved_or_stops_its_lane(self):
        self.run_goal()
        for name in ("14-find", "15-dates"):
            self.git("worktree", "add", "-q", "-b", "work/" + name, str(self.root / "src" / "almanac-work" / name), "main")
        (self.root / "src" / "almanac-work" / "15-dates" / "list.js").write_text("half\n", encoding="utf-8")
        swarm.tick()
        self.assertEqual(swarm.branches.base(str(self.root / "src" / "almanac-work" / "14-find")), "goal/search")
        self.assertEqual(self.lane("box")["state"], "running")
        self.assertEqual(self.lane("dates")["state"], "stopped")
        self.assertIn("not committed", self.lane("dates")["needs"])

    def test_a_release_waits_until_the_goal_is_on_main_and_the_walkthrough_does_not(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14),
                     {"id": "release", "repo": "almanac", "goal": "search", "title": "the release of Almanac", "issues": [],
                      "steps": [{"name": "release 0.9.0", "by": "releaser"}], "needs_first": [{"lane": "box"}]}]
        self.run_goal("the end, releases included", b)
        swarm.tick()
        self.land("box", 14)
        said = swarm.tick()[0]
        self.assertIn("the release of Almanac waits until the search goal is on main.", said)
        self.assertTrue([line for line in said if "(the walkthrough of the search goal) started by itself" in line], said)
        self.assertIn({"what": "the search goal is on main"}, self.board()["left"][0]["needs_first"])
        self.assertFalse([line for line in swarm.tick()[0] if "release" in line])
        # What dev-done leaves once the person said "land the search goal".
        self.git("merge", "-q", "--no-ff", "-m", "The search goal", "goal/search")
        self.git("worktree", "remove", str(self.root / "src" / "almanac-work" / "goal-search"))
        self.git("branch", "-q", "-d", "goal/search")
        said = swarm.tick()[0]
        self.assertTrue([line for line in said if "(the release of Almanac) is due" in line], said)

    def test_an_item_that_needs_a_release_of_its_own_goal_is_told_once(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14),
                     {"id": "release", "repo": "almanac", "goal": "search", "title": "the release of Almanac", "issues": [],
                      "steps": [{"name": "release 0.9.0", "by": "releaser"}], "needs_first": [{"lane": "box"}]},
                     item("dates", "search by date", 15, needs_first=[{"lane": "release"}])]
        self.run_goal("the end, releases included", b)
        swarm.tick()
        said = swarm.tick()[0]
        want = "The search goal's run cannot get past the release of Almanac: it is made from main, the goal is on a branch of its own, and search by date needs it first."
        self.assertIn(want, said)
        self.assertEqual(len([x for x in self.world.sent if "cannot get past" in x[1]]), 1)
        self.assertNotIn(want, swarm.tick()[0])

    def test_a_goal_is_on_a_branch_also_when_only_another_repo_has_it(self):
        b = {"goals": [{"name": "search", "issue": {"repo": "kiln", "number": 1}, "landed": [{"repo": "almanac", "number": 14}]}], "lanes": [], "left": []}
        self.assertFalse(swarm.apart(b, "search"))
        self.git("branch", "goal/search")
        self.assertTrue(swarm.apart(b, "search"))
        self.assertFalse(swarm.apart(b, "fixes"))

    def test_work_of_the_persons_that_changes_the_same_file_is_noted_once(self):
        self.run_goal()
        swarm.tick()
        box = self.root / "src" / "almanac-work" / "14-box"
        (box / "list.js").write_text("rows, marked\n", encoding="utf-8")
        mine = self.root / "src" / "almanac-work" / "33-footer"
        self.git("worktree", "add", "-q", "-b", "work/33-footer", str(mine), "main")
        (mine / "footer.js").write_text("x\n", encoding="utf-8")
        self.assertEqual(swarm.tick()[0], [])
        (mine / "list.js").write_text("rows, wider\n", encoding="utf-8")
        self.git("commit", "-q", "-am", "wider rows", cwd=mine)
        said = swarm.tick()[0]
        self.assertEqual(said, ["Lane 1 (the search box) and the worktree 33-footer both change list.js."])
        notes = self.board()["notes"]
        self.assertEqual([(note["id"], note["lane"]) for note in notes], [("same-box-33-footer", 1)])
        self.assertIn("the person's work wins", notes[0]["text"])
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual(len(self.world.sent), 1)
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.main(["files"]), 0)
        self.assertEqual(said, ["lane 1 (the search box) and 33-footer: list.js"])

    def test_one_round_at_a_time(self):
        self.run_goal()
        Path(os.environ["DEV_SWARM"] + ".lock").write_bytes(b"")
        self.assertEqual(swarm.tick(), (["A round is under way already."], True))
        old = os.path.getmtime(os.environ["DEV_SWARM"] + ".lock") - swarm.ROUND - 5
        os.utime(os.environ["DEV_SWARM"] + ".lock", (old, old))
        self.assertEqual(len(self.world.opened), 0)
        swarm.tick()
        self.assertEqual(len(self.world.opened), 2)
        self.assertFalse(Path(os.environ["DEV_SWARM"] + ".lock").exists())

    def test_a_goal_that_is_taken_back_is_the_persons_and_the_program_leaves_its_lanes_alone(self):
        self.run_goal()
        swarm.tick()
        swarm.change("back", "search")
        self.world.session("t41", state="done", waits=True)
        said, runs = swarm.tick()
        self.assertFalse(runs)
        self.assertEqual(said, ["No goal is run by a swarm."])
        self.assertEqual(self.lane("box")["state"], "running")
        self.assertEqual(len(self.world.opened), 2)


class Run(unittest.TestCase):
    """A command, as the program runs it."""

    def test_a_command_is_given_up_when_what_it_left_behind_holds_its_output(self):
        # What a hook, a credential helper or a shim leaves: a child that lives on, with the output still open.
        child = "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','import time; time.sleep(20)']); time.sleep(40)"
        began = time.time()
        status, text = swarm_run([sys.executable, "-c", child], wait=2)
        self.assertEqual(status, 124, text)
        self.assertLess(time.time() - began, 12)

    def test_what_a_command_says_beside_its_output_is_kept_apart(self):
        status, text = swarm_run([sys.executable, "-c", "import sys; sys.stderr.write('warning: a newer one is there\\n'); print('{}')"])
        self.assertEqual((status, text.strip()), (0, "{}"))
        # Of one that failed, why is given too.
        status, text = swarm_run([sys.executable, "-c", "import sys; sys.stderr.write('no such thing\\n'); sys.exit(3)"])
        self.assertEqual((status, text.strip()), (3, "no such thing"))
        self.assertEqual(swarm_run(["no-such-program-of-dotagents"])[0], 127)

    def test_json_is_read_past_a_line_before_it(self):
        self.assertEqual(swarm.read_json('warning: a newer hc is there\n{"state": "live"}\n'), {"state": "live"})
        self.assertEqual(swarm.read_json('[1]'), [1])
        self.assertIsNone(swarm.read_json("timed out"))
        self.assertIsNone(swarm.read_json(""))


class Nights(InAWorld):
    """A goal with no end, run for one night."""

    BODY = "Short name: fixes\nRun: manual\n\n## Done when\n\n- I say it is done. Until then things may be added.\n"

    def fixes(self, swarm_dial=1):
        b = almanac()
        b["left"] = b["left"][:-1] + [item(word, word + " is wrong", n, goal="fixes", how_hard={"how": how})
                                      for word, n, how in (("typo", 31, "light"), ("port", 32, "light"), ("hard", 33, "hard"), ("date", 34, "light"))]
        b["issues"] += [{"repo": "almanac", "number": n, "title": "x"} for n in (32, 33, 34)]
        b["dial"]["swarm"] = swarm_dial
        self.write(b)
        self.body = str(self.root / "fixes.md")
        Path(self.body).write_text(self.BODY, encoding="utf-8")

    def test_the_list_that_the_person_sees(self):
        self.fixes()
        before = self.board()
        said = "\n".join(swarm.tonight("fixes", "2", self.body))
        self.assertIn("in this order:\n  typo (almanac #31): typo is wrong", said)
        self.assertIn("Not tonight:\n  date (almanac #34): date is wrong: it could, and is past the number\n  hard (almanac #33): hard is wrong: it is hard work", said)
        self.assertTrue(said.endswith('python swarm.py night "fixes" "typo, port"'))
        self.assertIn('"typo, port, date"', swarm.tonight("fixes", self.body)[-1])
        self.assertEqual(self.board(), before)
        self.assertNotIn("A swarm runs", said)
        swarm.ready("search", str(self.goal_file()))
        swarm.change("run", "search", "each item")
        self.assertIn("A swarm runs search and has the same places", "\n".join(swarm.tonight("fixes", self.body)))

    def goal_file(self):
        (self.root / "goal.md").write_text(GOAL, encoding="utf-8")
        return self.root / "goal.md"

    def test_a_goal_with_an_end_and_a_repo_nobody_tried_have_no_night(self):
        self.fixes()
        with self.assertRaises(swarm.Refused) as e:
            swarm.tonight("search", str(self.goal_file()))
        self.assertIn("a night is for those", " ".join(e.exception.lines))
        text = (self.main / "AGENTS.md").read_text(encoding="utf-8")
        (self.main / "AGENTS.md").write_text(re.sub(r" ?Tried on [\d-]+\.", "", text), encoding="utf-8")
        said = "\n".join(swarm.tonight("fixes", self.body))
        self.assertIn("in this order:\n  nothing\n", said)
        self.assertIn("nobody has tried that yet", said)
        with self.assertRaises(swarm.Refused):
            swarm.night("fixes", "typo", self.body)
        self.assertNotIn("night", self.board()["goals"][1])

    def test_the_hour_is_the_next_one_on_the_clock(self):
        def at(*when):
            return time.mktime(when + (0, 0, 0, -1))
        self.assertEqual(swarm.next_time("7", at(2026, 3, 9, 22, 0)), "2026-03-10 07:00")
        self.assertEqual(swarm.next_time("7", at(2026, 3, 10, 2, 0)), "2026-03-10 07:00")
        self.assertEqual(swarm.next_time("8:30", at(2026, 12, 31, 8, 30)), "2027-01-01 08:30")
        for hour in ("24", "nine", "7:5"):
            with self.assertRaises(swarm.Refused):
                swarm.next_time(hour)

    def test_a_night_from_its_yes_to_the_morning(self):
        self.fixes()
        said = swarm.night("fixes", "typo, port, date", "9", self.body)
        self.assertEqual(len(said), 1)
        self.assertIn("fixes has a night, until ", said[0])
        said, runs = swarm.tick(now=1000)
        self.assertTrue(runs)
        self.assertEqual(len(self.world.opened), 1)
        typo = self.lane("typo")
        task = self.world.opened[0]["--task"]
        self.assertIn("From the person, who said yes to this item for a night on the fixes goal and is not there while it runs: build it, review it, "
                      "fix the clear findings, and then stop for them", task)
        self.assertIn("Not included: landing, a release, an install.", task)
        self.assertTrue(task.endswith("under 'A lane', 'A lane of a run' and 'A lane of a night'."))
        # A goal with no end has no branch: what a night builds is made from main.
        self.assertEqual((swarm.branches.goals_here(str(self.main)), "goal/fixes" in task), ([], False))
        # It waits for the person: the next one starts, with one place for the swarm.
        self.world.session(typo["terminal"], state="done", waits=True)
        swarm.tick(now=1060)
        self.assertEqual((self.lane("typo")["state"], self.lane("port")["state"]), ("stopped", "running"))
        self.assertEqual(len(self.world.opened), 2)
        # The morning: date is not started, the planner is told once, and port goes on and is still looked after.
        swarm.change("set", "goals.fixes.night.until", "2020-01-01 07:00")
        self.world.session(self.lane("port")["terminal"], state="done", waits=True)
        said, runs = swarm.tick(now=1120)
        self.assertTrue(runs)
        line = "The night of fixes starts nothing more: its time is over. Not started, and ordinary again: date."
        self.assertIn(line, said)
        self.assertEqual(len([text for _, text in self.world.sent if "Not started, and ordinary again: date" in text]), 1)
        self.assertEqual((self.lane("port")["state"], len(self.world.opened)), ("stopped", 2))
        self.assertNotIn("night", self.board()["goals"][1])
        said, _ = swarm.tick(now=1180)
        self.assertNotIn(line, said)
        # The person says of one that it is done.
        self.land("typo", 31, self.main)
        swarm.tick(now=1240)
        self.assertEqual(self.lane("typo")["state"], "ended")


class OnlyOnce(InAWorld):
    """An item is built once, and one session at a time is at work on it."""

    def work(self, name):
        return self.root / "src" / "almanac-work" / name

    def tabs(self):
        """The folder of each tab that was opened, by its name: an item's worktree, or the main checkout."""
        return [os.path.basename(tab["--folder"]) for tab in self.world.opened]

    def told(self):
        return [text for to, text in self.world.sent if to == "t5"]

    def gone(self, name, address):
        """The worktree and its branch are removed, and the tab that worked there is closed."""
        self.git("worktree", "remove", "--force", str(self.work(name)))
        self.git("branch", "-q", "-D", "work/" + name)
        self.world.session(address, gone=True)

    def live(self, holds="almanac/14-box"):
        """The live sessions that say they hold an item."""
        return [address for address, got in self.world.sessions.items() if got["exit_code"] is None and got["labels"].get("dev.item") == holds]

    def failing(self, fails):
        """The world, where the commands that `fails` says yes to do not answer."""
        real = self.world.run
        return patch.object(swarm, "run", lambda argv, cwd=None, wait=None: (124, "it did not end") if fails(argv) else real(argv, cwd, wait))

    # ---- what landed

    def test_two_issues_on_one_line_landed(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14)]
        b["left"][0]["issues"].append({"repo": "almanac", "number": 15})
        self.run_goal("the end", b)
        swarm.tick(now=1000)
        self.git("commit", "-q", "--allow-empty", "-m", "the item\n\nRefs #14, #15", cwd=self.work("14-15-box"))
        self.git("merge", "-q", "--ff-only", "work/14-15-box", cwd=self.work("goal-search"))
        self.assertEqual(swarm.branches.refs(str(self.work("goal-search")), "main..goal/search"), ["#14", "#15"])
        for n in (14, 15):
            self.world.issue("someone/almanac/%d" % n, labels=["built"])
        self.gone("14-15-box", "t41")
        swarm.tick(now=1060)
        self.assertEqual((self.lane("box")["state"], self.tabs().count("14-15-box")), ("ended", 1))

    def test_an_issue_of_another_repo_landed(self):
        b = almanac()
        b["issues"].append({"repo": "kiln", "number": 3, "title": "x"})
        b["left"] = [item("tidy", "tidy the rows", 3)]
        b["left"][0]["issues"] = [{"repo": "kiln", "number": 3}]        # filed there, built here
        self.run_goal("the end", b)
        swarm.tick(now=1000)
        task = self.world.opened[0]["--task"]
        self.assertIn("Work on issue someone/kiln#3, as the dev-start skill says", task)
        self.assertIn("each commit for it says 'Refs someone/kiln#3'", task)
        self.git("commit", "-q", "--allow-empty", "-m", "tidy\n\nRefs someone/kiln#3", cwd=self.work("kiln-3-tidy"))
        self.assertEqual(swarm.branches.refs(str(self.work("kiln-3-tidy"))), ["someone/kiln#3"])
        self.git("merge", "-q", "--ff-only", "work/kiln-3-tidy", cwd=self.work("goal-search"))
        # It stays open, and has the comment of a landing.
        self.world.issue("someone/kiln/3", comment="Tidied, and checked.\n\n<!-- dev-done item=kiln-3-tidy on=goal/search commit=1a2b3c4 -->")
        self.gone("kiln-3-tidy", "t41")
        swarm.tick(now=1060)
        self.assertEqual((self.lane("tidy")["state"], self.tabs().count("kiln-3-tidy")), ("ended", 1))

    def test_a_git_log_that_does_not_answer_decides_nothing(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.land("box", 14)
        self.world.session("t41", gone=True)
        with self.failing(lambda argv: argv[0] == "git" and "log" in argv):
            swarm.tick(now=1060)
        self.assertEqual(self.tabs().count("14-box"), 1)

    def test_a_github_that_does_not_answer_decides_nothing(self):
        self.run_goal()
        with self.failing(lambda argv: argv[0] == "gh"):
            said = swarm.tick(now=1000)[0]
            self.assertEqual((self.tabs(), self.lane("box")["state"]), ([], "running"))
            self.assertEqual(len([line for line in said if "is left as it is: GitHub did not answer" in line]), 2)
        swarm.tick(now=1060)
        self.land("box", 14)
        self.world.session("t41", gone=True)
        before = self.lane("box")
        with self.failing(lambda argv: argv[0] == "gh"):
            swarm.tick(now=1120)
        self.assertEqual((self.lane("box"), self.tabs().count("14-box")), (before, 1))
        self.assertIn("Lane 1 (the search box) landed.", swarm.tick(now=1180)[0])

    def test_an_item_that_was_given_up_is_not_built_again(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.gone("14-box", "t41")
        swarm.tick(now=1060)
        self.assertEqual(self.tabs().count("14-box"), 1)
        self.assertTrue(self.told())
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"]), ("stopped", swarm.NOTHING_LEFT))
        # It stays so, and is said once. On their word it is built from the start.
        self.assertEqual((swarm.tick(now=1120)[0], len(self.told())), ([], 1))
        swarm.change("over", "1")
        swarm.tick(now=1180)
        self.assertEqual((self.tabs().count("14-box"), self.lane("box")["state"]), (2, "running"))

    def test_an_item_that_was_given_up_did_not_land(self):
        self.git("commit", "-q", "--allow-empty", "-m", "a first part\n\nRefs #14")
        self.run_goal()
        swarm.tick(now=1000)
        self.gone("14-box", "t41")
        said = swarm.tick(now=1060)[0]
        self.assertNotIn("Lane 1 (the search box) landed.", said)
        self.assertNotIn("landed", self.board()["goals"][0])
        self.assertNotIn("16-marks", self.tabs())

    def test_an_item_given_up_in_a_tab_that_stays_is_not_told_to_go_on(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.git("commit", "-q", "--allow-empty", "-m", "dates\n\nleaves room for the box. Refs #15 and #14", cwd=self.work("goal-search"))
        self.gone("14-box", "t41")
        self.world.session("t41", state="done", labels={"dev.item": "almanac/14-box"})
        swarm.tick(now=1060)
        self.assertEqual((self.lane("box")["needs"], [to for to, _ in self.world.sent]), (swarm.NOTHING_LEFT, ["t5"]))
        # The commit that names it is no landing, and the planner is told of it.
        self.assertRegex(self.told()[0], r"[0-9a-f]{7,} on goal/search names #14\.$")

    def test_what_github_says_of_a_landing(self):
        self.run_goal()
        swarm.tick()
        lane, path = self.lane("box"), "someone/almanac/14"
        built = "Built, and on `goal/search` in 1a2b3c4: not on `main` yet.\n\n<!-- dev-done item=14-box on=goal/search commit=1a2b3c4 -->"
        day = 24 * 3600
        for want, more in ((False, {}), (True, {"labels": ["Built"]}), (True, {"state": "closed", "reason": "completed"}), (True, {"state": "closed"}),
                           (False, {"state": "closed", "reason": "not_planned"}), (False, {"state": "closed", "reason": "completed", "at": time.time() - day}),
                           (True, {"comment": built}), (False, {"comment": built, "at": time.time() - day}), (False, {"comment": built, "by": "NONE"}),
                           (False, {"comment": "Nothing is built yet"}),
                           # Built in a worktree that somebody made for it, and one of another item, whose commit names this one too.
                           (True, {"comment": "Half of it.\n\n<!-- dev-done item=14-find on=main commit=1a2b3c4 -->"}),
                           (False, {"comment": built.replace("14-box", "15-dates")})):
            self.world.issues.clear()
            self.world.comments.clear()
            self.world.issue(path, **more)
            self.assertEqual(swarm.issue_landed(lane, lane["issues"][0]), want, more)

    def test_a_fix_that_did_not_land_is_no_landing(self):
        # The box was built the day before, did not work after all, and its label is off again.
        self.world.issue("someone/almanac/14", comment="Built.\n\n<!-- dev-done item=14-box on=goal/search commit=1a2b3c4 -->", at=time.time() - 24 * 3600)
        self.run_goal()
        swarm.tick(now=1000)
        self.gone("14-box", "t41")
        swarm.tick(now=1060)
        self.assertEqual((self.lane("box")["state"], self.tabs().count("14-box")), ("stopped", 1))

    def test_an_item_with_no_issue_is_never_built_again_either(self):
        b = almanac()
        b["left"] = [dict(item("tidy", "tidy the rows", 14), issues=[])]
        self.run_goal("the end", b)
        swarm.tick(now=1000)
        self.gone("tidy", "t41")
        swarm.tick(now=1060)
        self.assertEqual((self.lane("tidy")["needs"], self.tabs()), (swarm.NOTHING_LEFT, ["tidy"]))

    # ---- what is done already, or in somebody's hands

    def test_an_item_that_is_built_already_is_not_built_again(self):
        self.world.issue("someone/almanac/14", labels=["built"])
        self.world.issue("someone/almanac/15", state="closed", reason="completed")
        self.run_goal()
        said = swarm.tick()[0]
        self.assertEqual(self.tabs(), [])
        self.assertIn("Lane 1 (the search box) does not start: almanac #14 is built.", said)
        self.assertEqual((self.lane("box")["state"], self.lane("dates")["needs"]), ("stopped", "not started: almanac #15 is closed"))
        self.assertEqual(len(self.told()), 2)

    def test_no_second_session_where_somebody_works(self):
        self.run_goal()
        self.git("worktree", "add", "-q", "-b", "work/14-find", str(self.work("14-find")), "main")
        self.git("commit", "-q", "--allow-empty", "-m", "mine\n\nRefs #14", cwd=self.work("14-find"))
        self.world.session("t33", labels={"dev.items": "almanac/3-other,almanac/14-find"})
        was = self.git("rev-parse", "HEAD", cwd=self.work("14-find"))
        swarm.tick()
        self.assertEqual([tab for tab in self.world.opened if tab["--folder"].endswith("14-find")], [])
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.work("14-find")), was)
        self.assertEqual(self.lane("box")["needs"], "an agent is at work on it already, in t33 (almanac/14-find)")
        self.assertIn("lane 1 (the search box) does not start", self.told()[0])
        # That session lands it: the lane ends, what waited for it starts, and the run does not say that it landed it.
        self.git("worktree", "remove", "--force", str(self.work("14-find")))
        self.git("branch", "-q", "-D", "work/14-find")
        self.world.issue("someone/almanac/14", state="closed", reason="completed")
        swarm.tick()
        self.assertEqual((self.lane("box")["state"], "16-marks" in self.tabs()), ("ended", True))
        self.assertNotIn("landed", self.board()["goals"][0])

    def test_who_is_at_work_on_an_item(self):
        self.run_goal()
        folder = swarm.slash(str(self.work("14-box")))
        lane = dict(self.board()["left"][0], number=1)

        def at_work(at):
            return (swarm.at_work_on(self.board(), str(self.main), lane, at)[0] or ("",))[0]

        def who(at=folder, **more):
            self.world.sessions = {"t5": self.world.sessions["t5"]}
            self.world.session("t33", **more)
            return at_work(at)
        # By the folder it stands in, also deeper, or by what its labels say.
        self.assertEqual(who(state="done", cwd=folder.replace("/", os.sep)), "t33")
        self.assertEqual(who(state="done", cwd=folder + "/src"), "t33")
        self.assertEqual(who(state="done", labels={"dev.item": "almanac/14-box"}), "t33")
        self.assertEqual(who(cwd=folder + "-2"), "")
        self.assertEqual(who(labels={"dev.item": "kiln/14-box"}), "")
        self.assertEqual(who(cwd=folder, gone=True), "")
        # Its reviewer holds nothing, and one whose worktree is gone holds it only while it works.
        self.assertEqual(who(cwd=folder, labels={"dev.review": "almanac/14-box"}), "")
        self.assertEqual(who("", state="done", labels={"dev.item": "almanac/14-box"}), "")
        self.assertEqual(who("", labels={"dev.item": "almanac/14-box"}), "t33")
        # A shell somebody left there is no session. One that a restart left, with the item's label, can be opened again.
        for labels, want in (({}, ""), ({"dev.item": "almanac/14-box"}, "t33")):
            who(cwd=folder, labels=labels)
            self.world.sessions["t33"].update(status=None, foreground={"name": "pwsh"})
            self.assertEqual(at_work(folder), want)
        with self.failing(lambda argv: argv[:2] == ["hc", "ls"]):
            with self.assertRaises(swarm.NotKnown):
                at_work(folder)
        # One of another computer counts by its label, and never by its folder.
        for labels, want in (({}, ""), ({"dev.item": "almanac/14-box"}, "mac/t9")):
            self.world.sessions = {"t5": self.world.sessions["t5"]}
            self.world.session("mac/t9", state="done", cwd=folder, labels=labels)
            self.assertEqual((at_work(folder), at_work("")), (want, want))

    def test_an_issue_that_somebody_took_on_in_the_worktree_of_another(self):
        self.run_goal()
        self.git("worktree", "add", "-q", "-b", "work/22-foo", str(self.work("22-foo")), "main")
        self.git("commit", "-q", "--allow-empty", "-m", "mine\n\nRefs #22, #14", cwd=self.work("22-foo"))
        self.world.session("t33", state="done", labels={"dev.items": "almanac/22-foo"})
        swarm.tick()
        self.assertEqual((self.tabs(), self.lane("box")["needs"]), (["15-dates"], "an agent is at work on it already, in t33 (almanac/22-foo)"))

    def test_a_commit_of_another_lane_that_names_the_issue_holds_nothing(self):
        b = almanac()
        b["dial"]["swarm"] = 1
        self.run_goal("the end", b)
        swarm.tick(now=1000)
        self.git("commit", "-q", "--allow-empty", "-m", "leaves room for the dates\n\nRefs #14 and #15", cwd=self.work("14-box"))
        b = self.board()
        b["dial"]["swarm"] = 2
        self.write(b)
        swarm.tick(now=1060)
        self.assertEqual(self.tabs(), ["14-box", "15-dates"])

    # ---- started over

    def over(self, needs=swarm.TWICE):
        swarm.change("set", "lanes.1.state", "stopped", "lanes.1.needs", needs)
        swarm.change("over", "1")

    def test_started_over_leaves_one_session_on_the_item(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done", labels=dict(self.world.sessions["t41"]["labels"], **{"dev.items": "almanac/14-box,kiln/2-x"}))
        self.over()
        said = swarm.tick(now=1060)[0]
        self.assertEqual((self.live(), self.lane("box")["terminal"]), (["t43"], "t43"))
        self.assertTrue([line for line in said if line.startswith("Lane 1 (the search box) was started over, in t43")], said)
        self.assertEqual(self.world.sessions["t41"]["labels"], {"dev.items": "kiln/2-x", "dev.was": "almanac/14-box"})
        self.assertEqual([to for to, _ in self.world.sent], ["t41", "t5"])
        self.assertIn("another session goes on with it", self.world.sent[0][1])
        self.assertIn("t41 had it before, holds it no more, and its tab can be closed", self.told()[0])
        # The old tab is still there: started over once more, only the newest one holds the item.
        self.world.session("t43", state="done", labels=self.world.sessions["t43"]["labels"])
        self.over()
        swarm.tick(now=1120)
        self.assertEqual(self.live(), ["t44"])

    def test_one_that_still_works_is_waited_for_before_another_is_opened(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.over()
        swarm.tick(now=1060)
        swarm.tick(now=1120)
        self.assertEqual((self.live(), self.tabs().count("14-box")), (["t41"], 1))
        self.assertEqual([to for to, _ in self.world.sent], ["t41", "t5"])
        self.assertIn("is started over once t41 has stopped", self.told()[0])
        self.world.session("t41", state="done", labels=self.world.sessions["t41"]["labels"])
        swarm.tick(now=1180)
        self.assertEqual((self.live(), [to for to, _ in self.world.sent]), (["t43"], ["t41", "t5", "t5"]))

    def test_what_one_that_is_waited_for_does_with_the_item_is_seen(self):
        for lands in (True, False):
            self.doCleanups()
            self.setUp()
            self.run_goal()
            swarm.tick(now=1000)
            self.over()
            swarm.tick(now=1060)
            # Its label is on the issue before its worktree is gone: it is not stopped in the middle of its landing.
            if lands:
                self.world.issue("someone/almanac/14", labels=["built"])
                self.assertEqual((swarm.tick(now=1080)[0], self.lane("box")["state"]), ([], "running"))
                self.land("box", 14)
            else:
                self.gone("14-box", "t41")
            said = swarm.tick(now=1120)[0]
            self.assertEqual(self.tabs().count("14-box"), 1)
            if lands:
                self.assertIn("Lane 1 (the search box) landed.", said)
                self.assertEqual((self.lane("box")["state"], self.board()["goals"][0]["landed"]), ("ended", [{"repo": "almanac", "number": 14}]))
            else:
                self.assertEqual(self.lane("box")["needs"], swarm.NOTHING_LEFT)
                swarm.change("over", "1")
                swarm.tick(now=1180)
                self.assertEqual(self.tabs().count("14-box"), 2)

    def test_one_at_a_question_of_its_harness_is_told_once_it_is_past_it(self):
        self.run_goal()
        swarm.tick(now=1000)
        labels = self.world.sessions["t41"]["labels"]
        self.world.session("t41", state="blocked", labels=labels)
        self.over()
        swarm.tick(now=1060)
        self.assertEqual([to for to, _ in self.world.sent], ["t5"])
        self.assertIn("at a question of its harness, and is told once that is answered", self.told()[0])
        self.world.session("t41", state="working", labels=labels)
        swarm.tick(now=1120)
        swarm.tick(now=1180)
        self.assertEqual(([to for to, _ in self.world.sent], self.tabs().count("14-box")), (["t5", "t41"], 1))
        self.world.session("t41", state="done", labels=labels)
        swarm.tick(now=1240)
        self.assertEqual((self.live(), [to for to, _ in self.world.sent]), (["t43"], ["t5", "t41", "t5"]))

    def test_one_whose_round_was_cut_off_after_it_was_written_is_not_given_back(self):
        self.run_goal()
        took, remember, dead = swarm.took, swarm.remember, []

        def cut(*x):
            took(*x)
            dead.append(1)
            raise KeyboardInterrupt()
        with patch.object(swarm, "took", cut), patch.object(swarm, "remember", lambda state: None if dead else remember(state)):
            with self.assertRaises(KeyboardInterrupt):
                swarm.tick(now=1000)
        self.assertIn("box", swarm.remembered()["opened"])
        swarm.tick(now=1060)
        self.world.session("t41", state="done", labels=self.world.sessions["t41"]["labels"])
        self.over()
        swarm.tick(now=1120)
        self.assertEqual((self.lane("box")["terminal"], len(self.live())), (self.world.opened[-1]["terminal"], 1))
        self.assertNotEqual(self.lane("box")["terminal"], "t41")

    def test_a_walkthrough_that_is_started_over_leaves_one_too(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14)]
        self.run_goal("the end", b)
        swarm.tick(now=1000)
        self.land("box", 14)
        self.world.session("t41", gone=True)
        swarm.tick(now=1060)
        was = self.lane("walk-search")
        self.world.session(was["terminal"], state="done", labels=self.world.sessions[was["terminal"]]["labels"])
        swarm.change("set", "lanes.%d.state" % was["number"], "stopped", "lanes.%d.needs" % was["number"], swarm.TWICE)
        swarm.change("over", str(was["number"]))
        swarm.tick(now=1120)
        there = [address for address, got in self.world.sessions.items() if got["labels"].get("dev.walk") and got["exit_code"] is None]
        self.assertEqual((there, len([to for to, _ in self.world.sent if to == was["terminal"]])), ([self.lane("walk-search")["terminal"]], 1))
        self.assertNotEqual(there, [was["terminal"]])
        self.assertIn("its tab can be closed", self.told()[-1])

    def test_nothing_is_typed_into_the_shell_of_one_that_is_started_over(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.sessions["t41"].update(status=None, foreground={"name": "pwsh", "argv": ["pwsh"]})
        self.over(swarm.SHELL)
        swarm.tick(now=1060)
        self.assertEqual((self.live(), [to for to, _ in self.world.sent]), (["t43"], ["t5"]))

    def test_a_mark_left_over_from_a_worktree_that_is_gone_is_taken_off(self):
        self.run_goal()
        self.world.session("t33", state="done", labels={"dev.item": "almanac/14-box"})
        swarm.tick()
        self.assertEqual((self.live(), self.world.sessions["t33"]["labels"]), (["t41"], {"dev.was": "almanac/14-box"}))

    # ---- a round that is cut off

    def test_a_round_that_was_killed_right_after_a_tab_opened(self):
        self.run_goal()
        real = self.world.run

        def run(argv, cwd=None, wait=None):
            if argv[:2] == ["hc", "label"]:
                raise KeyboardInterrupt()
            return real(argv, cwd, wait)
        with patch.object(swarm, "run", run):
            with self.assertRaises(KeyboardInterrupt):
                swarm.tick(now=1000)
        swarm.tick(now=1060)
        self.assertEqual(self.tabs().count("14-box"), 1)
        self.assertEqual((self.live(), self.lane("box")["terminal"]), (["t41"], "t41"))

    def test_a_round_that_was_killed_before_it_wrote_down_which_tab_it_opened(self):
        self.run_goal()
        real, remember, dead = self.world.run, swarm.remember, []

        def run(argv, cwd=None, wait=None):
            got = real(argv, cwd, wait)
            if argv[:3] == ["herdr-app", "do", "tab.new"]:
                dead.append(1)
                raise KeyboardInterrupt()
            return got
        # Nothing at all is written after that moment, as when its process is ended.
        with patch.object(swarm, "run", run), patch.object(swarm, "remember", lambda state: None if dead else remember(state)):
            with self.assertRaises(KeyboardInterrupt):
                swarm.tick(now=1000)
        self.assertNotIn("terminal", swarm.remembered()["opened"]["box"])
        swarm.tick(now=1060)
        self.assertEqual((self.tabs().count("14-box"), self.live(), self.lane("box")["terminal"]), (1, ["t41"], "t41"))
        self.assertTrue(all(step["given"] for step in self.lane("box")["steps"]))

    def test_a_session_whose_opening_was_cut_off_is_known_by_its_first_message(self):
        said = "Work on the item 'box', as the dev-start skill says. More of it."
        shell = {"argv": ["powershell.exe", "-Command", "& 'claude' '%s'" % said.replace("'", "''")], "foreground": {"argv": ["powershell.exe"]}}
        for got, want in ((shell, True), ({"foreground": {"argv": ["claude", said]}}, True), ({"foreground": {"argv": ["claude", said[:30]]}}, True),
                          ({"foreground": {"argv": ["claude", "You are a reviewer"]}}, False), ({"foreground": None}, False), ({"argv": [""]}, False)):
            self.assertEqual(swarm.was_given(got, said), want, str(got))
        # Another session in the same folder is not taken for it, whatever its tab is called.
        folder = swarm.slash(str(self.main))
        self.world.session("t33", cwd=folder, argv=["claude", "Something else"])
        opened = {"folder": folder, "task": said, "there": ["t32"], "slug": "14-box"}
        self.world.session("t32", cwd=folder, argv=["claude", said])
        self.assertEqual(swarm.tab_since(opened), "")
        self.world.session("t34", cwd=folder, argv=["claude", said])
        self.assertEqual(swarm.tab_since(opened), "t34")

    def test_a_tab_that_opened_though_the_answer_came_late(self):
        self.run_goal()
        real = self.world.run

        def run(argv, cwd=None, wait=None):
            got = real(argv, cwd, wait)
            return (124, "it did not end") if argv[:3] == ["herdr-app", "do", "tab.new"] else got
        with patch.object(swarm, "run", run):
            swarm.tick(now=1000)
        if self.lane("box")["state"] == "stopped":
            swarm.change("over", "1")
        swarm.tick(now=1060)
        self.assertEqual(self.tabs().count("14-box"), 1)
        self.assertEqual(self.live(), ["t41"])

    def test_a_tab_that_opens_only_after_the_round_gave_up(self):
        self.run_goal()
        late = []

        def run(argv, cwd=None, wait=None):
            if argv[:3] == ["herdr-app", "do", "tab.new"]:
                late.append(argv)
                return 124, "it did not end"
            return self.world.run(argv, cwd, wait)
        with patch.object(swarm, "run", run):
            swarm.tick(now=1000)
        self.assertEqual((self.lane("box")["state"], "terminal" in self.lane("box")), ("running", False))
        self.world.run(late[0])
        swarm.tick(now=1060)
        self.assertEqual((self.tabs().count("14-box"), self.live(), self.lane("box")["terminal"]), (1, ["t41"], "t41"))
        # The one that never opened is opened now.
        self.assertEqual(self.tabs().count("15-dates"), 1)

    # ---- the planner's file

    def test_one_issue_in_two_lanes_is_refused(self):
        self.run_goal()
        swarm.tick()
        with self.assertRaises(swarm.Refused):
            swarm.change("add", "left", json.dumps(item("rows", "the rows", 14)))

    def test_one_session_on_two_lanes_is_refused(self):
        self.run_goal()
        swarm.tick()
        with self.assertRaises(swarm.Refused):
            swarm.change("set", "lanes.2.terminal", "t41")


class AnyOrder(InAWorld):
    """Made-up runs, in which anything may happen to an item and to a round, in any order. SWARM_RUNS says how many are
    tried, and SWARM_SEED with which one they begin: thirty is a good look after a change of a round."""

    ROUNDS = 30

    def one(self, seed):
        r = random.Random(seed)
        b = almanac()
        many = r.randint(3, 5)
        b["left"] = []
        for i in range(many):
            more = {"collides_with": [{"lane": "w%d" % r.randrange(i), "both": "the list"}]} if i and r.random() < 0.2 else {}
            b["left"].append(item("w%d" % i, "thing %d" % i, 14 + i, **more))
        b["issues"] = [{"repo": "almanac", "number": n, "title": "x"} for n in [12, 30] + list(range(14, 14 + many))]
        b["dial"]["swarm"] = r.randint(1, 4)
        self.run_goal("the end", b)
        real, remember, at = self.world.run, swarm.remember, {"round": False, "dead": False}
        landed, dropped, turns, wrong = set(), set(), {}, []

        def run(argv, cwd=None, wait=None):
            if not at["round"] or argv[0] == "git" and "list" not in argv:
                return real(argv, cwd, wait)
            x = r.random()
            if x < 0.004:
                # The round is ended, before this command or right after it, and writes nothing any more.
                real(argv, cwd, wait) if x < 0.002 else None
                at["dead"] = True
                raise KeyboardInterrupt()
            if x < 0.03:
                # It does not answer in time, and what it does may be done all the same.
                real(argv, cwd, wait) if r.random() < 0.5 else None
                return 124, "it did not end"
            return real(argv, cwd, wait)

        def happens(lane):
            name = "%d-%s" % (lane["issues"][0]["number"], lane["id"])
            # A lane that is started over waits for the session it had, which goes on meanwhile.
            address = lane.get("terminal") or next((a for a, got in self.world.sessions.items() if got["exit_code"] is None and
                                                    got["labels"].get("dev.item") == "almanac/" + name), None)
            if not address:
                return
            got, folder = self.world.sessions[address], self.root / "src" / "almanac-work" / name
            turns[address] = turns.get(address, 3) + 1
            keep = dict(turn=turns[address], labels={k: v for k, v in got["labels"].items() if k != "dev.waits"})
            x = r.random()
            if got["exit_code"] is not None or not folder.exists():
                return
            if x < 0.25:
                self.git("commit", "-q", "--allow-empty", "-m", "the item\n\nRefs #%d" % lane["issues"][0]["number"], cwd=folder)
                self.git("rebase", "-q", "goal/search", cwd=folder)
                self.land(lane["id"], lane["issues"][0]["number"])
                landed.add(lane["id"])
                self.world.session(address, state="done", gone=r.random() < 0.6, **keep)
            elif x < 0.33:
                self.git("worktree", "remove", "--force", str(folder))
                self.git("branch", "-q", "-D", "work/" + name)
                dropped.add(lane["id"])
                self.world.session(address, state="done", gone=r.random() < 0.6, **keep)
            elif x < 0.43:
                self.world.session(address, gone=True, **keep)
            elif x < 0.55:
                self.world.session(address, state="done", waits=True, **keep)
            elif x < 0.60:
                self.world.session(address, state="blocked", **keep)
            elif x < 0.70:
                self.world.session(address, state="done", **keep)
            else:
                self.world.session(address, state="working", **keep)

        with patch.object(swarm, "run", run), patch.object(swarm, "remember", lambda state: None if at["dead"] else remember(state)):
            for k in range(self.ROUNDS):
                opened, over = len(self.world.opened), set(dropped)
                at.update(round=True, dead=False)
                try:
                    swarm.tick(now=1000 + 200 * k)
                except (KeyboardInterrupt, swarm.Refused):
                    pass
                at["round"] = False
                b = self.board()
                for name in set(got["labels"].get("dev.item") for got in self.world.sessions.values()) - {None}:
                    there = [address for address, got in self.world.sessions.items() if got["exit_code"] is None and got["labels"].get("dev.item") == name]
                    wrong += ["round %d: %s has %s" % (k, name, there)] if len(there) > 1 else []
                for tab in self.world.opened[opened:]:
                    word = (tab.get("--tab") or tab["--name"]).split("-", 1)[-1]
                    wrong += ["round %d: %s was built again" % (k, word)] if word in landed | over else []
                listed = set("w%d" % (issue["number"] - 14) for issue in b["goals"][0].get("landed", []))
                wrong += ["round %d: %s did not land" % (k, listed - landed)] if listed - landed else []
                if any(lane["id"].startswith(board.WALK) for lane in b["lanes"]):
                    break
                for lane in [lane for lane in b["lanes"] if lane["state"] != "ended"]:
                    if lane["state"] == "stopped" and r.random() < 0.4:
                        swarm.change("over", str(lane["number"]))
                        dropped.discard(lane["id"])
                    else:
                        happens(lane)
        return wrong, k

    def test_an_item_is_built_once_and_has_one_session_whatever_happens(self):
        first, wrong = int(os.environ.get("SWARM_SEED", "1")), []
        for seed in range(first, first + int(os.environ.get("SWARM_RUNS", "3"))):
            self.doCleanups()
            self.setUp()
            said, rounds = self.one(seed)
            wrong += ["seed %d, %s" % (seed, line) for line in said]
        self.assertEqual(wrong, [])


class Asked(InAWorld):
    """What the terminal app and git say of a lane, and what is done when they say nothing."""

    def answering(self, answer, only=None):
        """The world, where `hc get` gives this answer: of every terminal, or of the ones named. A function
        is given what the world would answer."""
        real = self.world.run

        def run(argv, cwd=None, wait=None):
            if argv[:2] == ["hc", "get"] and (only is None or argv[2] in only):
                return answer(real(argv, cwd, wait)) if callable(answer) else answer
            return real(argv, cwd, wait)
        return patch.object(swarm, "run", run)

    def test_a_session_that_the_terminal_app_says_nothing_of_is_not_gone(self):
        self.run_goal()
        swarm.tick()
        swarm.tick()
        before = self.board()["lanes"]
        # A command that did not end, a core that is starting again, and an answer that is no JSON.
        for answer in ((124, "hc did not end within 30 seconds"), (1, json.dumps({"error": {"kind": "unavailable", "message": "the core is starting"}})),
                       (0, "not what was asked for")):
            with self.answering(answer):
                said = swarm.tick()[0]
            self.assertEqual([x for x in said if "ended" in x or "started" in x], [], answer)
            self.assertEqual((len(self.world.opened), self.board()["lanes"], self.world.sent), (2, before, []), answer)
        # It is said once for as long as it lasts, and nothing of it is left once the terminal app answers.
        with self.answering((124, "hc did not end within 30 seconds")):
            self.assertEqual(swarm.tick()[0], [])
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual((len(self.world.opened), self.board()["lanes"]), (2, before))

    def test_a_line_before_the_answer_does_not_make_a_session_gone(self):
        self.run_goal()
        swarm.tick()
        with self.answering(lambda got: (got[0], "warning: a newer hc is there\n" + got[1])):
            self.assertEqual(swarm.tick()[0], [])
        self.assertEqual((len(self.world.opened), self.lane("box")["terminal"]), (2, "t41"))
        self.assertNotIn("again", self.lane("box"))

    def test_a_terminal_that_is_refused_twice_while_the_app_answers_is_gone(self):
        self.run_goal()
        swarm.tick()
        with self.answering((1, "hc: something else went wrong"), only=("t41",)):
            said = swarm.tick()[0]
        self.assertEqual(said[0], "The agent of lane 1 (the search box) ended without a word: it is started over, once.")
        # One that the terminal app says is not there is gone at once.
        self.assertIsNone(swarm.session("t77"))
        with self.answering((124, "hc did not end within 30 seconds")):
            with self.assertRaises(swarm.NotKnown):
                swarm.session("t41")

    def test_a_worktree_on_no_branch_is_still_there(self):
        self.run_goal()
        swarm.tick()
        # An earlier commit on main names the issue, and its worktree is in the middle of a rebase.
        self.git("commit", "-q", "--allow-empty", "-m", "a first part\n\nRefs #14")
        box = self.root / "src" / "almanac-work" / "14-box"
        self.git("checkout", "-q", "--detach", cwd=box)
        self.assertIn("detached", self.git("worktree", "list", "--porcelain"))
        self.assertEqual(swarm.worktree_of(str(self.main), self.lane("box"))[1], "14-box")
        said = swarm.tick()[0]
        self.assertEqual((said, self.lane("box")["state"]), ([], "running"))
        self.assertNotIn("landed", self.board()["goals"][0])

    def test_the_main_checkout_is_left_out_whatever_it_is_on(self):
        self.run_goal()
        swarm.tick()
        self.git("checkout", "-q", "--detach")
        self.assertEqual([(os.path.basename(folder), branch) for folder, branch in swarm.worktrees(str(self.main))],
                         [("14-box", "work/14-box"), ("15-dates", "work/15-dates"), ("goal-search", "goal/search")])

    def test_when_git_does_not_list_the_worktrees_nothing_is_decided(self):
        self.run_goal()
        swarm.tick()
        self.git("commit", "-q", "--allow-empty", "-m", "a first part\n\nRefs #14")
        # Lane 2 has no session: it would get a worktree, were its own not looked for.
        self.world.session("t42", state="done")
        swarm.change("set", "lanes.2.state", "stopped", "lanes.2.needs", "the person looks at it")
        swarm.change("over", "2")
        real = self.world.run

        def run(argv, cwd=None, wait=None):
            if argv[0] == "git" and "worktree" in argv and "list" in argv:
                return 128, "fatal: unable to read the index"
            return real(argv, cwd, wait)
        with patch.object(swarm, "run", run), patch.object(swarm.branches, "run", run):
            with self.assertRaises(swarm.NotKnown):
                swarm.worktrees(str(self.main))
            swarm.tick()
        self.assertEqual((self.lane("box")["state"], self.lane("dates")["state"], len(self.world.opened)), ("running", "running", 2))
        self.assertNotIn("landed", self.board()["goals"][0])
        self.assertNotIn("terminal", self.lane("dates"))
        swarm.tick()
        self.assertEqual((self.lane("dates")["terminal"], len(self.world.opened)), ("t43", 3))

    def test_a_folder_named_by_a_day_is_no_issues_worktree(self):
        work = self.root / "src" / "almanac-work"
        self.git("worktree", "add", "-q", "-b", "work/2026-12-25-notes", str(work / "2026-12-25-notes"), "main")
        self.git("worktree", "add", "-q", "-b", "work/21-22-video-fixes", str(work / "21-22-video-fixes"), "main")
        for number in (12, 25, 2026):
            self.assertIsNone(swarm.worktree_of(str(self.main), item("x", "x", number)), number)
        for number in (21, 22):
            self.assertEqual(swarm.worktree_of(str(self.main), item("x", "x", number))[1], "21-22-video-fixes")
        self.assertEqual([swarm.issues_named(name) for name in ("14-box", "21-22-video-fixes", "2026-12-25-notes", "2026-12-25-14-notes", "notes", "007-notes")],
                         [[14], [21, 22], [], [14], [], []])

    def test_an_owner_made_of_digits_stays_text(self):
        asked = []

        def run(argv, cwd=None, wait=None):
            asked.append(argv)
            return 1, "gh: not reached"
        with patch.object(swarm, "run", run), patch.object(swarm, "owner_of", lambda repo: ("1234", "5678")):
            with self.assertRaises(swarm.Refused):
                swarm.read_goal("almanac", 12)
        argv = asked[-1]
        self.assertEqual([argv[at - 1] for at, part in enumerate(argv) if part in ("o=1234", "r=5678", "n=12")], ["-f", "-f", "-F"])

    def test_an_empty_part_of_what_a_session_was_opened_with_is_no_start_of_its_message(self):
        self.run_goal()
        swarm.tick()
        whole = self.world.opened[0]["--task"]
        self.world.session("t41", argv=["claude", "--model", "x", "", whole + " "])
        self.assertEqual((swarm.tick()[0], self.world.sent), ([], []))

    def test_a_file_of_its_own_that_cannot_be_read_is_not_taken_for_an_empty_one(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        swarm.tick(now=1010)
        self.assertEqual(swarm.remembered()["quiet"], {"box": 1010})
        real = open

        def no(path, *args, **more):
            if str(path) == os.environ["DEV_SWARM"]:
                raise OSError(5, "Input/output error")
            return real(path, *args, **more)
        with patch("builtins.open", no):
            with self.assertRaises(swarm.Refused):
                swarm.tick(now=1020)
        self.assertEqual(swarm.remembered()["quiet"], {"box": 1010})
        # Only one that is not there is empty.
        os.remove(os.environ["DEV_SWARM"])
        self.assertEqual(swarm.remembered()["quiet"], {})
        Path(os.environ["DEV_SWARM"]).write_bytes(b"{")
        with self.assertRaises(swarm.Refused):
            swarm.remembered()


class Kept(InAWorld):
    """What a round leaves as others wrote it, and what it remembers from one round to the next."""

    def test_what_the_planner_wrote_while_a_round_looked_is_kept(self):
        self.run_goal("each item")
        swarm.tick()
        self.world.session("t41", state="done", waits=True)
        real = swarm.look

        def look(b, lane, state, now):
            if lane["id"] == "box":      # between the round's read and its change, the planner stops the lane itself
                swarm.change("set", "lanes.1.state", "stopped", "lanes.1.needs", "=the person decides the format first")
            return real(b, lane, state, now)
        with patch.object(swarm, "look", look):
            said = swarm.tick()[0]
        self.assertEqual(said, ["Lane 1 (the search box) was changed while the round looked at it (lanes.1.state is stopped, not running): "
                                "it is left as it was written, and looked at again at the next round."])
        self.assertEqual((self.lane("box")["needs"], self.world.sent), ("the person decides the format first", []))
        # So the program does not set going what the planner stopped.
        self.world.session("t41", state="working")
        swarm.tick()
        self.assertEqual(self.lane("box")["state"], "stopped")

    def test_each_change_of_a_lane_depends_on_what_the_round_saw(self):
        self.run_goal()
        made, real = [], swarm.change

        def change(*argv):
            made.append(argv)
            return real(*argv)
        with patch.object(swarm, "change", change):
            swarm.tick()
            self.world.session("t41", gone=True)
            self.world.session("t42", state="blocked")
            swarm.tick()
        of_lanes = [argv for argv in made if argv[0] == "set" and any(str(word).startswith("lanes.") for word in argv)]
        self.assertTrue(len(of_lanes) >= 4, made)
        for argv in of_lanes:
            number = [word for word in argv if str(word).startswith("lanes.")][0].split(".")[1]
            self.assertEqual([argv[at + 1].split("=")[0] for at, word in enumerate(argv) if word == "--if"],
                             ["lanes.%s.%s" % (number, field) for field in ("id", "state", "terminal", "needs")], argv)

    def test_a_session_that_ended_is_counted_and_taken_off_in_one_change(self):
        self.run_goal()
        swarm.tick()
        self.world.session("t41", gone=True)
        real = swarm.change

        def change(*argv):
            if argv[0] == "del":
                raise swarm.Refused(["another change of the board has been under way for a while"])
            return real(*argv)
        with patch.object(swarm, "change", change):
            try:
                swarm.tick()
            except swarm.Refused:
                pass
        lane = self.lane("box")
        # Never the one without the other: counted with its session still named, it would stop at the next
        # round, and never be started over. It is, in the same round.
        self.assertEqual((lane["again"], lane["terminal"]), (1, "t43"))

    def test_a_session_that_was_opened_and_not_written_is_the_lanes_at_the_next_round(self):
        self.run_goal()
        real = swarm.change

        def change(*argv):
            if argv[0] == "set" and "lanes.1.terminal" in argv:
                raise swarm.Refused(["another change of the board has been under way for a while"])
            return real(*argv)
        with patch.object(swarm, "change", change):
            with self.assertRaises(swarm.Refused) as e:
                swarm.tick()
        self.assertEqual(e.exception.lines[0], "an agent was opened for lane 1 (the search box), in t41, and the planner's file does not say so yet "
                                               "(another change of the board has been under way for a while)")
        # No second lane is opened in a round that cannot write, and the planner knows of the first.
        self.assertEqual(([tab["terminal"] for tab in self.world.opened], [to for to, _ in self.world.sent]), (["t41"], ["t5"]))
        self.assertNotIn("terminal", self.lane("box"))
        self.assertEqual(swarm.remembered()["opened"]["box"]["terminal"], "t41")
        said = swarm.tick()[0]
        self.assertEqual(said[0], "Lane 1 (the search box) has the agent that was opened for it before, in t41.")
        self.assertEqual((self.lane("box")["terminal"], self.lane("dates")["terminal"], len(self.world.opened)), ("t41", "t42", 2))
        self.assertTrue(all(step["given"] for step in self.lane("box")["steps"]))
        self.assertEqual(swarm.remembered()["opened"], {})

    def test_a_lane_that_was_changed_while_its_session_opened_keeps_what_was_written(self):
        self.run_goal()
        real = swarm.open_tab

        def open_tab(name, repo, folder, argv, task):
            address = real(name, repo, folder, argv, task)
            if name == BOX:
                swarm.change("set", "lanes.1.state", "stopped", "lanes.1.needs", "=the person holds it back")
            return address
        with patch.object(swarm, "open_tab", open_tab):
            said = swarm.tick()[0]
        self.assertIn("Lane 1 (the search box) got an agent in t41, and was changed meanwhile: it is written at the next round, if the lane has no agent then.", said)
        self.assertEqual((self.lane("box")["needs"], "terminal" in self.lane("box")), ("the person holds it back", False))
        self.assertIn("in t41", self.world.sent[0][1])
        # Set going again by the planner, it gets that session and no second one.
        swarm.change("set", "lanes.1.state", "running")
        swarm.tick()
        self.assertEqual((self.lane("box")["terminal"], len(self.world.opened)), ("t41", 2))

    def test_a_round_that_is_refused_remembers_what_it_saw(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        real = swarm.change

        def change(*argv):
            if argv[0] == "fill":
                raise swarm.Refused(["another change of the board has been under way for a while"])
            return real(*argv)
        with patch.object(swarm, "change", change):
            for k in range(0, 6):
                with self.assertRaises(swarm.Refused):
                    swarm.tick(now=1010 + 60 * k)
                # Silent since the first of them, and told to go on at the sixth, five minutes later.
                self.assertEqual(swarm.remembered()["quiet"], {"box": 1010} if k < 5 else {}, k)
        self.assertEqual([to for to, _ in self.world.sent], ["t41"])
        self.assertIn("Go on with the steps of your lane", self.world.sent[0][1])
        self.assertFalse(Path(os.environ["DEV_SWARM"] + ".lock").exists())

    def test_a_stopped_lane_whose_session_went_on_runs_again(self):
        self.run_goal("each item")
        swarm.tick(now=1000)
        self.world.session("t41", state="done", turn=5, waits=4)
        self.assertEqual(swarm.tick(now=1060)[0], ["Lane 1 (the search box) stopped for the person: its agent waits for them."])
        self.assertEqual(swarm.tick(now=1120)[0], [])
        # The person answers in its tab. It works for less than a round, and stops with no word and no mark.
        self.world.session("t41", state="done", turn=7, waits=4)
        self.assertEqual(swarm.tick(now=1180)[0], ["Lane 1 (the search box) runs again: its agent went on since the lane stopped."])
        self.assertEqual(self.lane("box")["state"], "running")
        self.assertNotIn("needs", self.lane("box"))
        # From then on it is looked at as any lane that runs.
        self.assertEqual(swarm.tick(now=1180 + swarm.QUIET)[0], ["Lane 1 (the search box) was silent for 5 minutes, and was told to go on."])
        # One that waits again at a later turn stops again, and the planner is told again.
        self.world.session("t41", state="done", turn=9, waits=8)
        self.assertEqual(swarm.tick(now=3000)[0], ["Lane 1 (the search box) stopped for the person: its agent waits for them."])
        self.world.session("t41", state="done", turn=11, waits=10)
        self.assertEqual(swarm.tick(now=3060)[0], ["Lane 1 (the search box) runs again: its agent went on since the lane stopped.",
                                                  "Lane 1 (the search box) stopped for the person: its agent waits for them."])
        self.assertEqual([to for to, _ in self.world.sent], ["t5", "t41", "t5", "t5"])
        # One that the planner stopped in its own words is the planner's, whatever its session does.
        swarm.change("set", "lanes.1.needs", "=the person decides the format")
        self.world.session("t41", state="done", turn=13, waits=10)
        self.assertEqual((swarm.tick(now=3120)[0], self.lane("box")["state"]), ([], "stopped"))

    def test_a_lane_that_is_started_over_is_told_to_go_on_once_again(self):
        self.run_goal()
        swarm.tick(now=1000)
        self.world.session("t41", state="done")
        swarm.tick(now=1010)
        swarm.tick(now=1010 + swarm.QUIET)
        self.world.session("t41", state="working")
        swarm.tick(now=3000)
        self.world.session("t41", state="done")
        swarm.tick(now=3010)
        self.assertEqual(swarm.tick(now=3010 + swarm.QUIET)[0], ["Lane 1 (the search box) stopped for the person: its agent stopped twice without a word."])
        swarm.change("over", "1")
        swarm.tick(now=5000)
        new = self.lane("box")["terminal"]
        self.assertNotEqual(new, "t41")
        self.world.session(new, state="done")
        swarm.tick(now=5010)
        self.assertEqual(swarm.tick(now=5010 + swarm.QUIET)[0], ["Lane 1 (the search box) was silent for 5 minutes, and was told to go on."])
        self.assertEqual((self.world.sent[-1][0], self.lane("box")["state"]), (new, "running"))

    def test_a_note_that_the_planner_took_out_is_not_written_again(self):
        self.run_goal()
        swarm.tick()
        box = self.root / "src" / "almanac-work" / "14-box"
        (box / "list.js").write_text("rows, marked\n", encoding="utf-8")
        mine = self.root / "src" / "almanac-work" / "33-footer"
        self.git("worktree", "add", "-q", "-b", "work/33-footer", str(mine), "main")
        (mine / "list.js").write_text("rows, wider\n", encoding="utf-8")
        self.assertEqual(swarm.tick()[0], ["Lane 1 (the search box) and the worktree 33-footer both change list.js."])
        swarm.change("del", "notes.same-box-33-footer")     # the planner takes the note out once it was said
        for _ in range(3):
            self.assertEqual(swarm.tick()[0], [])
            self.assertEqual((self.board()["notes"], len(self.world.sent)), ([], 1))
        # It is kept for as long as the lane is under way.
        self.land("box", 14)
        swarm.tick()
        swarm.change("del", "lanes.1")
        swarm.tick()
        self.assertEqual(swarm.remembered()["noted"], {})

    def test_a_walkthrough_that_closed_its_tab_has_ended(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14)]
        self.run_goal("the end", b)
        swarm.tick()
        self.land("box", 14)
        swarm.tick()
        self.assertEqual(self.lane("walk-search")["terminal"], "t42")
        # It has its answer and closes its own tab, as walkthrough.md says.
        del self.world.sessions["t42"]
        self.assertEqual(swarm.tick()[0], ["Lane 2 (the walkthrough of the search goal) ended: its agent closed its tab. It is not started over."])
        self.assertEqual(self.lane("walk-search")["state"], "ended")
        self.assertNotIn("again", self.lane("walk-search"))
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual([tab["--name"] for tab in self.world.opened], [BOX, WALK])

    def test_a_walkthrough_that_waited_for_the_person_and_closed_its_tab_has_ended(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14)]
        self.run_goal("the end", b)
        swarm.tick()
        self.land("box", 14)
        swarm.tick()
        self.world.session("t42", state="done", waits=True)
        swarm.tick()
        self.assertEqual(self.lane("walk-search")["needs"], swarm.WALKED_APART)
        del self.world.sessions["t42"]
        swarm.tick()
        self.assertEqual((self.lane("walk-search")["state"], len(self.world.opened)), ("ended", 2))

    def test_settings_that_cannot_be_read_open_nothing_and_stop_nothing(self):
        self.run_goal()
        path = Path(os.environ["DEV_MODELS"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"{ not json")
        said = swarm.tick()[0]
        self.assertEqual(len([x for x in said if x.startswith("No agent is opened this round, and 2 lanes wait for one: the settings of what agents run on could not be read (")]), 1, said)
        self.assertEqual([(lane["state"], "terminal" in lane, "needs" in lane) for lane in self.board()["lanes"]], [("running", False, False)] * 2)
        self.assertEqual((self.world.opened, self.world.sent), ([], []))
        # Said once, and the planner is told when it lasts.
        self.assertEqual([x for x in swarm.tick()[0] if "settings" in x], [])
        self.assertEqual([to for to, _ in self.world.sent], ["t5"])
        self.assertEqual([x for x in swarm.tick()[0] if "settings" in x], [])
        self.assertEqual(len(self.world.sent), 1)
        # Once they can be read, the lanes get their sessions.
        path.unlink()
        self.assertEqual(len([x for x in swarm.tick()[0] if "started by itself" in x]), 2)

    def test_a_lane_that_cannot_be_opened_from_here_stops_and_the_round_goes_on(self):
        self.run_goal()

        def opened_on(settings, setting):
            raise models.Refused("an agent on Codex cannot be opened from here yet")
        with patch.object(models, "opened_on", opened_on):
            said = swarm.tick()[0]
        self.assertIn("Lane 1 (the search box) stopped: an agent on Codex cannot be opened from here yet.", said)
        self.assertEqual([(lane["state"], lane.get("needs")) for lane in self.board()["lanes"]], [("stopped", "an agent on Codex cannot be opened from here yet")] * 2)
        self.assertEqual(self.git("worktree", "list").count("\n"), 1)


class Limits(InAWorld):
    """The limits, read from what statusline.py prints."""

    def status_line(self, **limits):
        """What the status line prints for a session with these limits (percent used, and seconds until it
        starts anew), as a screen shows it: without its colours."""
        folder = Path(tempfile.mkdtemp(dir=str(self.root)))
        # The script alone: what tells the terminal of a session stands beside it, and is left out.
        shutil.copy(str(HERE / "statusline" / "statusline.py"), str(folder))
        told = {"session_id": "made-up", "cwd": str(folder), "model": {"display_name": "Fable"}, "context_window": {"used_percentage": 40},
                "rate_limits": {name: {"used_percentage": used, "resets_at": time.time() + left} for name, (used, left) in limits.items()}}
        env = {k: v for k, v in os.environ.items() if k not in ("OSC7577_TOKEN", "CLAUDE_PID")}
        env.update(HOME=str(self.root), USERPROFILE=str(self.root), COLUMNS="200")
        done = subprocess.run([sys.executable, str(folder / "statusline.py")], input=json.dumps(told).encode("utf-8"), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=env, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return re.sub(r"\033\[[0-9;]*m", "", done.stdout.decode("utf-8"))

    def test_each_limit_is_read_by_its_own_name(self):
        # The week starts anew in five hours: its "5h" is not the 5-hour limit.
        screen = self.status_line(five_hour=(99, 750), seven_day=(30, 5 * 3600 + 90), seven_day_fable=(4, 3 * 86400))
        self.assertRegex(screen, r"⏳ 5h █+░* 99% ↻12m  week █+░+ 30% ↻5h  Fable wk ░+ 4% ↻\w+")
        self.assertEqual((swarm.five_of(screen), swarm.week_of(screen)), (99, 30))
        self.assertEqual(swarm.limits_of(screen), {"5h": 99, "week": 30, "fable wk": 4})
        # A limit with nothing used, and one that says no time.
        screen = self.status_line(five_hour=(0, 3 * 3600 + 90), seven_day=(100, -5))
        self.assertEqual((swarm.five_of(screen), swarm.week_of(screen)), (0, 100))

    def test_only_a_status_line_is_read(self):
        screen = "  the week is at 91%, and nothing new starts past 70%\n  5h of work, 97% done\n\n" + self.status_line(five_hour=(12, 3 * 3600 + 90))
        self.assertEqual((swarm.five_of(screen), swarm.week_of(screen)), (12, None))
        self.assertEqual((swarm.five_of("no status line: 5h 99%, week 80%"), swarm.week_of("no status line: 5h 99%, week 80%")), (None, None))
        self.assertIsNone(swarm.week_of(self.status_line()))

    def test_the_week_is_the_highest_that_a_session_shows(self):
        self.run_goal()
        swarm.tick()
        # The planner's status line is as old as its last turn.
        self.world.screens["t5"] = self.status_line(seven_day=(12, 86400))
        self.world.screens["t41"] = self.status_line(five_hour=(50, 600), seven_day=(30, 86400))
        self.world.screens["t42"] = self.status_line(five_hour=(50, 600))
        self.assertEqual(swarm.week_now(self.board()), 30)


class LabelsAndNames(InAWorld):
    """What an agent's terminal says of it, and what its tab is called."""

    def refusing(self, rounds, first=1000):
        """The first round, and `rounds` more, while hc refuses every label."""
        real = self.world.run

        def run(argv, cwd=None, wait=None):
            return (124, "hc did not end within 30 seconds") if argv[:2] == ["hc", "label"] else real(argv, cwd, wait)
        with patch.object(swarm, "run", run):
            return [swarm.tick(now=first + 60 * n)[0] for n in range(rounds + 1)]

    def test_labels_that_were_refused_are_written_at_the_first_round_that_can(self):
        self.run_goal()
        self.refusing(0)
        self.assertEqual(self.world.sessions["t41"]["labels"], {})
        self.assertEqual(swarm.tick(now=1060)[0], [])
        self.assertEqual(self.world.sessions["t41"]["labels"], {"dev.item": "almanac/14-box", "dev.goal": "almanac/12", "dev.swarm": "search", "dev.planner": "t5"})
        self.assertEqual(self.world.sessions["t42"]["labels"]["dev.item"], "almanac/15-dates")
        self.assertEqual(self.world.sent, [])
        # They are there: nothing is written again.
        self.world.labels.clear()
        swarm.tick(now=1120)
        self.assertEqual(self.world.labels, [])

    def test_labels_that_stay_refused_are_told_to_the_planner_once(self):
        self.run_goal()
        said = self.refusing(6)
        why = "the labels of its agent, in t41, could not be written for 3 rounds (dev.item, dev.goal, dev.swarm, dev.planner)"
        self.assertEqual([n for n, lines in enumerate(said) if any(why in line for line in lines)], [3])
        self.assertEqual(len([text for address, text in self.world.sent if address == "t5" and why in text]), 1)
        self.assertEqual(self.lane("box")["state"], "running")

    def test_the_label_of_the_goal_moves_with_the_lane_and_the_others_stay(self):
        self.run_goal()
        swarm.tick()
        self.world.sessions["t41"]["labels"].update({"dev.item": "almanac/14-by-hand", "dev.waits": "2"})
        swarm.change("set", "lanes.1.goal", "fixes")
        swarm.tick()
        self.assertEqual(self.world.sessions["t41"]["labels"], {"dev.item": "almanac/14-by-hand", "dev.goal": "almanac/30", "dev.swarm": "fixes",
                                                                "dev.planner": "t5", "dev.waits": "2"})

    def test_a_lane_that_is_taken_out_of_every_goal_loses_the_labels_of_the_goal(self):
        self.run_goal()
        swarm.tick()
        swarm.change("del", "lanes.1.goal")
        with patch.object(swarm, "write_labels", wraps=swarm.write_labels) as wrote:
            swarm.tick()
            swarm.tick()
        labels = self.world.sessions["t41"]["labels"]
        self.assertEqual(("", ""), (labels.get("dev.goal", ""), labels.get("dev.swarm", "")))
        self.assertEqual(labels["dev.item"], "almanac/14-box")
        self.assertEqual([c for c in wrote.call_args_list if c[0][0] == "t41"][1:], [], "written once")

    def test_a_lane_that_waits_gets_its_labels_too_and_a_shell_gets_none(self):
        self.run_goal()
        swarm.tick()
        self.world.session("t41", state="done", waits=True)
        self.world.session("t42")
        self.world.sessions["t42"].update(status=None, foreground={"name": "pwsh", "argv": ["pwsh"]})
        self.world.sessions["t42"]["labels"] = {}
        swarm.tick()
        self.assertEqual(self.world.sessions["t41"]["labels"]["dev.goal"], "almanac/12")
        self.assertEqual(self.world.sessions["t42"]["labels"], {})

    def test_a_goal_that_is_not_in_the_file_any_more_leaves_the_label_as_it_is(self):
        self.write(almanac())
        b = self.board()
        lane = dict(b["left"][0], number=1, terminal="t9", goal="gone")
        self.assertNotIn("dev.goal", swarm.labels_of(b, lane, "14-box"))
        self.world.session("t9", labels={"dev.item": "almanac/14-box", "dev.goal": "almanac/12", "dev.swarm": "gone", "dev.planner": "t5"})
        self.assertEqual(swarm.keep_labels(b, lane, self.world.sessions["t9"], {"labels": {}}), [])
        self.assertEqual((self.world.labels, self.world.sessions["t9"]["labels"]["dev.goal"]), ([], "almanac/12"))

    def test_what_a_tab_is_called(self):
        b = almanac()

        def name(title="the rows", issues=((18, "almanac"),), **more):
            return swarm.tab_name(b, dict(item("rows", title, 18), issues=[{"repo": repo, "number": n} for n, repo in issues], **more))
        self.assertEqual(name(), "Build \u201cthe rows\u201d, almanac #18")
        self.assertEqual(name(issues=((18, "almanac"), (21, "almanac"), (3, "kiln"))), "Build \u201cthe rows\u201d, almanac #18, #21, kiln #3")
        self.assertEqual(name(issues=()), "Build \u201cthe rows\u201d, almanac")
        self.assertEqual(name('the "new"  \u201crows\u201d'), "Build \u201cthe new rows\u201d, almanac #18")
        self.assertEqual(name("the rows of the list, in the order they were written in"), "Build \u201cthe rows of the list, in the order they\u2026\u201d, almanac #18")
        self.assertEqual(name("x" * 60), "Build \u201c%s\u2026\u201d, almanac #18" % ("x" * 40))
        self.assertEqual(name(id="walk-search", goal="search"), WALK)

    def test_a_lane_that_was_stopped_in_the_words_of_before_runs_again(self):
        self.run_goal()
        swarm.tick()
        swarm.change("set", "lanes.1.state", "stopped", "lanes.1.needs", "=its session waits for you")
        self.world.session("t41", state="working")
        swarm.tick()
        self.assertEqual(self.lane("box")["state"], "running")


class Program(InAWorld):
    def test_the_program_does_rounds_until_no_goal_runs(self):
        self.run_goal()
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.watch(every=7, rounds=2, sleep=lambda s: said.append("slept %d" % s)), 0)
        self.assertIn(("t5", ["dev.program=swarm"]), self.world.labels)
        self.assertEqual(len(self.world.opened), 2)
        self.assertEqual(said.count("slept 7"), 2)
        self.assertTrue(any("Lane 1 (the search box) started by itself" in line for line in said))
        self.write(almanac())
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.watch(every=1, sleep=lambda s: None), 0)
        self.assertTrue(said[-1].endswith("No goal is run by a swarm any more: the program ends."))
        self.assertIn(("t5", ["dev.program=ended"]), self.world.labels)

    def test_the_program_is_opened_once(self):
        self.write(almanac())
        said = swarm.start()
        self.assertEqual(said, "The program runs in t41, in the tab 'swarm': a round every minute, until no goal is run by a swarm.")
        tab = self.world.opened[0]
        self.assertEqual((tab["--name"], json.loads(tab["--argv"])[1:]), ("swarm", [swarm.slash(str(SCRIPT)), "watch"]))
        self.assertIn(("t41", ["dev.program=swarm"]), self.world.labels)
        self.assertEqual(swarm.start(), "The program runs already, in t41. It has done no round yet.")
        # A round that the planner does says nothing of the program: only its own are written down.
        swarm.tick()
        self.assertEqual(swarm.start(), "The program runs already, in t41. It has done no round yet.")
        swarm.remember(dict(swarm.remembered(), round=swarm.time.time() - 40))
        self.assertRegex(swarm.start(), r"^The program runs already, in t41: its last round was 4\d seconds ago\.$")
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.watch(), 0)
        self.assertEqual(said, ["The program runs already, in t41."])
        self.world.session("t41", gone=True)
        self.world.sessions["t41"]["labels"]["dev.program"] = "swarm"
        self.world.refuse_tab = True
        with self.assertRaises(swarm.Refused) as e:
            swarm.start()
        self.assertIn("python swarm.py tick", e.exception.lines[1])

    def test_a_tab_that_a_restart_brought_back_as_a_shell_is_not_the_program(self):
        self.write(almanac())
        swarm.start()
        # On Windows a shell is in front of the program while it runs too: only its rounds say that it is there.
        self.world.sessions["t41"].update(status=None, foreground={"name": "powershell.exe", "argv": ["powershell.exe", "-NoExit"]})
        swarm.remember(dict(swarm.remembered(), round=swarm.time.time() - 30))
        self.assertRegex(swarm.start(), r"^The program runs already, in t41: its last round was 3\d seconds ago\.$")
        # After a restart nothing does a round any more, and the tab still has the label.
        swarm.remember(dict(swarm.remembered(), started=swarm.time.time() - 900, round=swarm.time.time() - 900))
        self.assertEqual(swarm.running(), "")
        self.assertEqual(swarm.start(), "The tab t41 had the program's label, and the program was not heard of for over 5 minutes, as after a restart: "
                         "its label is taken off, and that tab can be closed. The program runs in t42, in the tab 'swarm': a round every minute, until no goal is run by a swarm.")
        self.assertEqual((self.world.sessions["t41"]["labels"]["dev.program"], self.world.sessions["t42"]["labels"]["dev.program"]), ("ended", "swarm"))
        self.assertEqual(swarm.start(), "The program runs already, in t42. It has done no round yet.")

    def test_the_program_typed_in_another_tab_takes_over_from_one_that_is_not_there_and_the_old_one_ends(self):
        self.run_goal()
        self.world.session("t5")
        self.world.session("t30", labels={"dev.program": "swarm"})
        swarm.remember(dict(swarm.remembered(), started=swarm.time.time() - 900, round=swarm.time.time() - 900))
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.watch(every=1, rounds=1, sleep=lambda s: None), 0)
        self.assertEqual((self.world.sessions["t30"]["labels"]["dev.program"], self.world.sessions["t5"]["labels"]["dev.program"]), ("ended", "swarm"))
        # The one whose label was taken off does no further round.
        said, slept = [], []

        def sleep(s):
            slept.append(s)
            self.world.sessions["t5"]["labels"]["dev.program"] = "ended"
        with patch.object(swarm, "out", said.append), patch.object(swarm, "running", lambda: ""), patch.object(swarm, "program_tab", lambda: ""):
            self.assertEqual(swarm.watch(every=1, rounds=5, sleep=sleep), 0)
        self.assertEqual(len(slept), 1)
        self.assertTrue(said[-1].endswith("This tab does not have the program's label any more: the program ends here."))

    def test_a_program_whose_label_was_taken_stops_before_its_next_lane(self):
        self.run_goal()
        real = swarm.open_lane

        def open_lane(b, lane, state, settings):
            said = real(b, lane, state, settings)
            # A round that takes long looks dead: `start` takes the label off this tab, for another program.
            self.world.sessions["t5"]["labels"]["dev.program"] = "ended"
            return said
        said = []
        with patch.object(swarm, "out", said.append), patch.object(swarm, "open_lane", open_lane):
            self.assertEqual(swarm.watch(every=1, rounds=3, sleep=lambda s: None), 0)
        self.assertEqual([tab["--name"] for tab in self.world.opened], [BOX])
        self.assertTrue(said[-1].endswith("This tab does not have the program's label any more: the program ends here."))
        # What it did until then is written down, and its round is over.
        self.assertEqual((self.lane("box")["terminal"], sorted(swarm.remembered()["sent"])), ("t41", ["box"]))
        self.assertFalse(Path(os.environ["DEV_SWARM"] + ".lock").exists())

    def test_a_program_whose_label_is_not_there_any_more_ends_as_one_whose_label_says_ended(self):
        # By hand, `hc label <tab> dev.program=` leaves no label at all.
        self.run_goal()
        slept = []

        def sleep(s):
            slept.append(s)
            self.world.sessions["t5"]["labels"].pop("dev.program", None)
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.watch(every=1, rounds=5, sleep=sleep), 0)
        self.assertEqual(len(slept), 1)
        self.assertTrue(said[-1].endswith("This tab does not have the program's label any more: the program ends here."))

    def test_the_program_says_between_two_lanes_that_it_is_there(self):
        self.run_goal()
        swarm.remember(dict(swarm.remembered(), started=time.time() - 900, round=time.time() - 900))
        seen, real_open, real_look = [], swarm.open_lane, swarm.look

        def open_lane(b, lane, state, settings):
            seen.append(swarm.alive())
            return real_open(b, lane, state, settings)

        def look(b, lane, state, now):
            seen.append(swarm.alive())
            return real_look(b, lane, state, now)
        with patch.object(swarm, "out", lambda text: None), patch.object(swarm, "open_lane", open_lane), patch.object(swarm, "look", look):
            self.assertEqual(swarm.watch(every=1, rounds=2, sleep=lambda s: None), 0)
        self.assertEqual(seen, [True] * 4)
        # A round that the planner does says nothing of the program.
        swarm.remember(dict(swarm.remembered(), started=time.time() - 900, round=time.time() - 900))
        swarm.tick()
        self.assertFalse(swarm.alive())

    def test_a_round_that_fails_does_not_end_the_program(self):
        self.run_goal()
        real, rounds = swarm.tick, []

        def tick(*args, **more):
            rounds.append(1)
            if len(rounds) <= 3:
                # What nobody foresaw: an answer of the terminal app in another form, twice, and then another.
                raise KeyError("status") if len(rounds) < 3 else TypeError("'NoneType' object is not subscriptable")
            return real(*args, **more)
        said = []
        with patch.object(swarm, "out", said.append), patch.object(swarm, "tick", tick):
            self.assertEqual(swarm.watch(every=1, rounds=5, sleep=lambda s: None), 0)
        self.assertEqual(len([x for x in said if x.endswith("The round failed, and the next one is tried: KeyError: 'status'")]), 2, said)
        self.assertEqual(len([x for x in said if "TypeError" in x]), 1)
        # The planner is told once of each, not every minute, and the program went on.
        told = [text for to, text in self.world.sent if to == "t5"]
        self.assertEqual(len(told), 2, told)
        self.assertIn("places: a round failed, and the next one is tried: KeyError: 'status'. ", told[0])
        self.assertIn("places: a round failed, and the next one is tried: TypeError: 'NoneType' object is not subscriptable. ", told[1])
        self.assertEqual(len(self.world.opened), 2)
        self.assertTrue(swarm.alive())

    def test_a_program_that_cannot_write_down_its_round_goes_on(self):
        self.run_goal()
        real, calls = swarm.remember, []

        def remember(state):
            calls.append(1)
            if len(calls) > 3:
                raise OSError(28, "No space left on device")
            return real(state)
        said = []
        with patch.object(swarm, "out", said.append), patch.object(swarm, "remember", remember):
            self.assertEqual(swarm.watch(every=1, rounds=3, sleep=lambda s: None), 0)
        self.assertTrue([x for x in said if "The round failed, and the next one is tried: OSError" in x], said)
        self.assertEqual(len([to for to, text in self.world.sent if "OSError" in text]), 1)

    def test_the_planner_is_told_when_two_rounds_in_a_row_were_refused(self):
        self.run_goal()
        real = swarm.change

        def change(*argv):
            if argv[0] == "fill":
                raise swarm.Refused(["another change of the board has been under way for a while"])
            return real(*argv)
        said = []
        with patch.object(swarm, "out", said.append), patch.object(swarm, "change", change):
            self.assertEqual(swarm.watch(every=1, rounds=4, sleep=lambda s: None), 0)
            self.assertEqual(len([x for x in said if x.endswith("Refused: another change of the board has been under way for a while")]), 4)
            self.assertEqual([text for to, text in self.world.sent],
                             ["From the program that fills a run's places: 2 rounds in a row were refused, and what they would have started "
                              "or stopped is not done: another change of the board has been under way for a while"])
        # One that is not refused, and the count starts anew.
        with patch.object(swarm, "out", said.append):
            swarm.watch(every=1, rounds=1, sleep=lambda s: None)
        self.assertEqual(len(self.world.opened), 2)

    def test_the_shells_are_the_ones_the_restart_script_has(self):
        text = (HERE / "skills" / "dev-restart" / "restart.py").read_text(encoding="utf-8")
        self.assertEqual(swarm.SHELLS, tuple(re.findall(r'"([a-z]+)"', re.search(r"^SHELLS = \((.*?)\)$", text, re.M).group(1))))

    def test_the_program_opens_in_the_space_the_planners_tab_is_in(self):
        self.world.spaces = [{"id": "sp1", "name": "almanac", "tabs": []},
                             {"id": "sp9", "name": "home", "tabs": [{"name": "planner", "terminals": [{"terminal": "t7"}]}]}]
        with patch.dict(os.environ, {"HC_TERMINAL_ID": "t7"}):
            self.write(almanac())
            swarm.start()
        self.assertEqual(self.world.opened[0].get("--space"), "sp9")
        # Where the planner's tab is not found, the terminal app picks the place.
        self.assertEqual(swarm.space_with("t99"), "")

    def test_the_commands(self):
        self.run_goal()
        said = []
        with patch.object(swarm, "out", said.append):
            self.assertEqual(swarm.main([]), 2)
            self.assertEqual(swarm.main(["help"]), 0)
            self.assertEqual(swarm.main(["dance"]), 2)
            self.assertEqual(swarm.main(["watch", "soon"]), 2)
            self.assertEqual(swarm.main(["message", "box"]), 0)
            self.assertIn("Work on issue #14, as the dev-start skill says.", said[-1])
            self.assertEqual(swarm.main(["message", "nothing"]), 1)
            self.assertEqual(swarm.main(["week"]), 1)
            self.assertEqual(swarm.main(["tick"]), 0)
            self.assertIn("Lane 1 (the search box) started by itself", said[-1])
            self.assertEqual(swarm.main(["files"]), 0)
            self.assertEqual(said[-1], "No lane of a run changes a file that other work changes too.")


class Stages(unittest.TestCase):
    """Where a goal stands on the way to the planner: the cases the terminal app goes by too."""

    CASES = json.loads((HERE / "test_stage_cases.json").read_text(encoding="utf-8"))

    def test_each_case(self):
        self.assertEqual(tuple(self.CASES["stages"]), swarm.STAGES)
        for case in self.CASES["cases"]:
            with self.subTest(case["name"]):
                got = swarm.stages_of(case["goal"], case["board"], lambda repo, case=case: case["proven"].get(repo))
                self.assertEqual(got["at"], case["at"])
                self.assertEqual({s["stage"]: s["state"] for s in got["stages"]}, case["states"])
                self.assertEqual([s["stage"] for s in got["stages"]], list(swarm.STAGES))
                self.assertTrue(all(s["says"] for s in got["stages"]))
                # The stages the person went back to, and what a stage says, where the case says it.
                self.assertEqual(got["again"], case.get("again", []))
                says = {s["stage"]: s["says"] for s in got["stages"]}
                self.assertEqual({stage: says[stage] for stage in case.get("says", {})}, case.get("says", {}))

    def test_a_stage_the_person_went_back_to_is_open_again(self):
        # The line is read as the other lines at the top of a goal's issue, and only there.
        self.assertTrue([c for c in self.CASES["cases"] if c.get("again")])
        self.assertEqual(swarm.open_again("Short name: search\r\nRun: swarm\r\nOpen again: Interview ,plan\r\n\r\n## Plan\r\n"), ["plan", "interview"])
        self.assertEqual(swarm.open_again("Short name: search\n\n## Not included\n\nOpen again: plan\n"), [])
        self.assertEqual(swarm.open_again("Short name: search\nOpen again:\n"), [])
        self.assertEqual(swarm.open_again(""), [])
        case = [c for c in self.CASES["cases"] if c["name"] == "The person went back to the plan"][0]
        with patch.object(swarm, "read_goal", lambda repo, number: case["goal"]), \
                patch.object(swarm, "read_board", lambda: None), patch.object(swarm, "proven_here", lambda repo: True):
            said = swarm.stages("pasta", "12")
            self.assertIn("  HERE  The items and the plan: you went back to it: 2 items, 2 of them left", said)
            self.assertIn("  done  The interview: 3 decided, 2 left to the agents, 0 kept for you", said)
            self.assertEqual(said[-1], "It is at: The items and the plan.")
            self.assertEqual(json.loads(swarm.stages("pasta", "12", "json")[0])["again"], ["plan"])

    def test_a_row_that_nobody_tried_leaves_the_stage_open(self):
        case = [c for c in self.CASES["cases"] if c["name"] == "Planned and usable, not interviewed"][0]
        said = {known: [s for s in swarm.stages_of(case["goal"], None, lambda repo: known)["stages"] if s["stage"] == "proven"][0]
                for known in (None, False, "untried", True)}
        self.assertEqual({known: s["state"] for known, s in said.items()}, {None: "open", False: "open", "untried": "open", True: "done"})
        self.assertEqual(said["untried"]["says"], "pasta says how a change is proven, and nobody has tried that yet")
        self.assertEqual(said[False]["says"], "pasta does not say how a change is proven")
        self.assertEqual(said[True]["says"], "pasta says how a change is proven, and it was tried")

    def test_every_stage_has_its_words(self):
        self.assertEqual(sorted(swarm.STAGE_SAYS), sorted(swarm.STAGES))
        self.assertTrue(set(swarm.FOR_A_SWARM) <= set(swarm.STAGES))

    def test_the_run_line_starts_nothing(self):
        # A goal that says it is meant for a swarm is not run by one: only the planner's file says that.
        case = [c for c in self.CASES["cases"] if c["name"] == "Ready and now, and no run is started"][0]
        got = swarm.stages_of(case["goal"], case["board"], lambda repo: True)
        self.assertEqual(got["run"], "swarm")
        self.assertEqual(got["at"], "handed")
        self.assertIn("no run is started", got["stages"][-1]["says"])

    def test_in_words(self):
        case = [c for c in self.CASES["cases"] if c["name"] == "Planned and usable, not interviewed"][0]
        with patch.object(swarm, "read_goal", lambda repo, number: case["goal"]), \
                patch.object(swarm, "read_board", lambda: None), patch.object(swarm, "proven_here", lambda repo: True):
            said = swarm.stages("pasta", "12")
            self.assertEqual(said[0], "The search goal pasta #12, meant for a swarm:")
            self.assertIn("  HERE  The interview: not interviewed yet", said)
            self.assertEqual(said[-1], "It is at: The interview.")
            self.assertEqual(json.loads(swarm.stages("pasta", "#12", "json")[0])["at"], "interview")
            with self.assertRaises(swarm.Refused):
                swarm.stages("pasta", "twelve")

    def test_a_manual_goal_does_not_show_a_swarm_s_stages(self):
        case = [c for c in self.CASES["cases"] if c["name"] == "A manual goal that the planner has"][0]
        with patch.object(swarm, "read_goal", lambda repo, number: case["goal"]), \
                patch.object(swarm, "read_board", lambda: case["board"]), patch.object(swarm, "proven_here", lambda repo: None):
            said = swarm.stages("pasta", "12")
            self.assertFalse([line for line in said if "The interview" in line or "An agent can use it" in line])
            self.assertEqual(said[-1], "Every stage is done.")


if __name__ == "__main__":
    unittest.main()
