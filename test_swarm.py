import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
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

    def session(self, address, state="working", waits=False, gone=False, argv=None, turn=3, msg="", labels=None):
        """`waits`: the turn it wrote in its label before it stopped, or True for one turn before this one."""
        label = dict(labels or {}, **({} if waits is False else {"dev.waits": str(turn - 1 if waits is True else waits)}))
        self.sessions[address] = {"address": address, "state": "live", "exit_code": 1 if gone else None, "finished_ms": None, "turn": turn,
                                  "status": {"app": "claude-code", "state": state, "msg": msg}, "labels": label,
                                  "foreground": {"argv": argv or []}}

    def run(self, argv, cwd=None, wait=120):
        if argv[0] == "hc":
            if argv[1] == "get":
                got = self.sessions.get(argv[2])
                return (0, json.dumps(got)) if got else (1, "no such terminal")
            if argv[1] == "read":
                return (0, self.screens[argv[2]]) if argv[2] in self.screens else (1, "")
            if argv[1] == "send":
                self.sent.append((argv[2], argv[3]))
                return 0, ""
            if argv[1] == "label":
                self.labels.append((argv[2], argv[3:]))
                if argv[2] in self.sessions:
                    self.sessions[argv[2]]["labels"].update(dict(x.split("=", 1) for x in argv[3:]))
                return 0, ""
            if argv[1] == "ls":
                # As the terminal app lists them: those with the label asked for, the status as its one word.
                name, value = argv[argv.index("--label") + 1].split("=", 1)
                return 0, json.dumps({"terminals": [dict({k: v for k, v in s.items() if k != "foreground"}, status=(s["status"] or {}).get("state"), agent=(s.get("foreground") or {}).get("name"))
                                                     for s in self.sessions.values() if s["labels"].get(name) == value]})
        if argv[0] == "herdr-app":
            if argv[1] == "ls":
                return 0, json.dumps({"spaces": self.spaces})
            if self.refuse_tab:
                return 1, json.dumps({"error": "the window is not open"})
            self.n += 1
            address = "t%d" % self.n
            got = dict(zip(argv[3::2], argv[4::2]))
            self.opened.append(dict(got, command=argv[2], terminal=address))
            self.session(address, argv=json.loads(got["--argv"]) + ([got["--task"]] if "--task" in got else []))
            return 0, json.dumps({"pane": "p1", "terminal": address})
        if argv[0] == "gh":
            return 0, GOAL
        return swarm_run(argv, cwd, wait)


swarm_run = swarm.run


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

    def land(self, word, number):
        """What dev-done leaves: the item's commit on main, and no worktree."""
        folder = self.root / "src" / "almanac-work" / ("%d-%s" % (number, word))
        self.git("commit", "-q", "--allow-empty", "-m", "the item\n\nRefs #%d" % number, cwd=folder)
        self.git("merge", "-q", "--ff-only", "work/%d-%s" % (number, word))
        self.git("worktree", "remove", "--force", str(folder))
        self.git("branch", "-q", "-D", "work/%d-%s" % (number, word))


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
        self.assertEqual(swarm.slug_of(lane), "18-21-rows")
        self.assertIsNone(swarm.worktree_of(str(self.main), lane))
        self.git("worktree", "add", "-q", "-b", "work/21-reverse-rows", str(self.root / "src" / "almanac-work" / "21-reverse-rows"), "main")
        self.assertEqual(swarm.worktree_of(str(self.main), lane)[1], "21-reverse-rows")
        self.assertIsNone(swarm.worktree_of(str(self.main), item("x", "x", 2)))


class Rules(unittest.TestCase):
    """What the program tells a session names parts of the rules by their headings."""

    def read(self, *name):
        with io.open(os.path.join(str(HERE), "skills", *name), encoding="utf-8") as f:
            return f.read()

    def test_the_parts_a_lane_is_sent_to_are_there(self):
        dispatched = self.read("dev-dispatch", "dispatched.md")
        self.assertIn("\n## A lane\n", dispatched)
        self.assertIn("\n## A lane of a run\n", dispatched)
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
        for command in ("would", "run", "hold", "on", "back", "in", "fill"):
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
        self.assertIn("No session shows how much of the week is used: the run goes by the count alone.", said)
        b = self.board()
        self.assertEqual([(lane["id"], lane["terminal"], lane["picked"]["by"]) for lane in b["lanes"]], [("box", "t41", "run"), ("dates", "t42", "run")])
        self.assertTrue(all(step["given"] for lane in b["lanes"] for step in lane["steps"]))
        self.assertEqual(b["planner"], "t5")
        tab = self.world.opened[0]
        self.assertEqual((tab["command"], tab["--name"], tab["--space"], tab["--focus"]), ("tab.new", "14-box", "sp1", "false"))
        self.assertEqual(tab["--folder"], swarm.slash(str(self.root / "src" / "almanac-work" / "14-box")))
        self.assertEqual(json.loads(tab["--argv"]), models.opened_on(models.START, b["lanes"][0]["runs"]))
        self.assertIn("who runs the search goal as a swarm", tab["--task"])
        self.assertNotIn('"', tab["--task"])
        self.assertIn(("t41", ["dev.item=almanac/14-box", "dev.swarm=search", "dev.planner=t5"]), self.world.labels)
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
        self.assertEqual((tab["command"], tab["--name"], tab["--tab"]), ("space.new", "almanac", "14-box"))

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
        self.assertEqual(said, ["Lane 1 (the search box) stopped for the person: its session waits for them."])
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"]), ("stopped", swarm.WAITS))
        self.assertEqual(self.world.sent, [("t5", "From the program that fills a run's places: lane 1 (the search box) stopped for the person: its session waits for them, in t41.")])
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
        self.assertEqual(swarm.tick()[0], ["Lane 2 (search by date) stopped: its session waits at a question of its harness."])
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
        self.assertEqual(said, ["Lane 1 (the search box) stopped for the person: its session stopped twice without a word."])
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
        self.assertEqual(said, ["Lane 1 (the search box) stopped: its session is not in its tab any more, and a shell is in front there."])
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
        self.assertEqual(said[0], "The session of lane 1 (the search box) ended without a word: it is started over, once.")
        self.assertEqual(self.lane("box")["state"], "running")

    def test_a_session_that_ended_is_started_over_once(self):
        self.run_goal()
        swarm.tick()
        self.world.session("t41", gone=True)
        said = swarm.tick()[0]
        self.assertEqual(said, ["The session of lane 1 (the search box) ended without a word: it is started over, once.",
                                "Lane 1 (the search box) was started over, in t43: start → review by another → fix → land."])
        self.assertEqual((self.lane("box")["terminal"], self.lane("box")["again"]), ("t43", 1))
        task = self.world.opened[-1]["--task"]
        self.assertTrue(task.startswith("Go back to 14-box, as the dev-start skill says"))
        self.assertIn("The session before this one ended without a word", task)
        self.assertEqual(self.world.opened[-1]["--folder"], self.world.opened[0]["--folder"])
        del self.world.sessions["t43"]
        said = swarm.tick()[0]
        self.assertEqual(said, ["Lane 1 (the search box) stopped for the person: its session ended twice without a word."])
        self.assertEqual((self.lane("box")["state"], self.lane("box")["needs"]), ("stopped", swarm.ENDED))
        self.assertEqual(len(self.world.opened), 3)

    def test_past_the_line_on_the_week_nothing_starts_and_it_is_said_once_a_day(self):
        self.run_goal()
        self.world.screens["t5"] = "⏳ week ██████░░ 71% ↻Mon"
        self.assertEqual(swarm.tick()[0], ["Nothing started by itself: the week is at 71%, and nothing new starts past 70%."])
        self.assertEqual(swarm.tick()[0], [])
        self.assertEqual((self.board()["lanes"], self.world.opened), ([], []))
        self.world.screens["t5"] = "⏳ week ██████░░ 69% ↻Mon"
        self.assertEqual(len(swarm.tick()[0]), 2)

    def test_a_session_that_cannot_be_opened_stops_its_lane(self):
        self.run_goal()
        self.world.refuse_tab = True
        said = swarm.tick()[0]
        self.assertIn("Lane 1 (the search box) stopped: the terminal app opened no session: {\"error\": \"the window is not open\"}.", said)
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
        self.assertEqual([tab["--name"] for tab in self.world.opened], ["14-box"])

    def test_at_the_end_of_a_run_the_walkthrough_is_opened_in_the_main_checkout(self):
        b = almanac()
        b["left"] = [item("box", "the search box", 14)]
        self.run_goal("the end", b)
        swarm.tick()
        self.land("box", 14)
        said = swarm.tick()[0]
        self.assertIn("Lane 2 (the walkthrough of the search goal) started by itself, in t42: walk through.", said)
        tab = self.world.opened[-1]
        self.assertEqual((tab["--name"], tab["--folder"]), ("walk-search", swarm.slash(str(self.main))))
        self.assertEqual(json.loads(tab["--argv"]), models.opened_on(models.START, dict(models.START["kinds"]["reviewer"], by="always")))
        self.assertEqual(tab["--task"], "You are the walkthrough of the search goal, issue #12 of almanac: a session that holds no item and changes no file. "
                                        "Read walkthrough.md in the dev-dispatch skill's folder, and do what it says. It is lane 2 of the planner's board.")
        self.assertIn(("t42", ["dev.walk=almanac/search", "dev.swarm=search", "dev.planner=t5"]), self.world.labels)
        self.assertEqual(self.git("worktree", "list").count("\n"), 1)
        self.world.session("t42", state="done", waits=True)
        self.assertEqual(swarm.tick()[0], ["Lane 2 (the walkthrough of the search goal) stopped for the person: its session waits for them."])
        self.assertEqual(self.lane("walk-search")["needs"], swarm.WALKED)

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
        self.world.sessions["t5"]["labels"]["dev.program"] = "ended"
        said, slept = [], []

        def sleep(s):
            slept.append(s)
        with patch.object(swarm, "out", said.append), patch.object(swarm, "running", lambda: ""), patch.object(swarm, "program_tab", lambda: ""), \
                patch.object(swarm, "run", lambda argv, cwd=None, wait=120: (0, "") if argv[:2] == ["hc", "label"] else self.world.run(argv, cwd, wait)):
            self.assertEqual(swarm.watch(every=1, rounds=5, sleep=sleep), 0)
        self.assertEqual(len(slept), 1)
        self.assertTrue(said[-1].endswith("This tab does not have the program's label any more: the program ends here."))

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
