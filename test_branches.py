import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "skills" / "dev-dispatch" / "branches.py"

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("branches", str(SCRIPT))
branches = importlib.util.module_from_spec(spec)
spec.loader.exec_module(branches)

LOG = """# Changelog

## Unreleased

### Added

- one

## 0.1.0 - 2026-01-01

### Added

- the first
"""
real_run = branches.run


def issue(number, state="OPEN", labels=(), repo="almanac"):
    return {"number": number, "state": state, "repository": {"name": repo}, "labels": {"nodes": [{"name": x} for x in labels]}}


class InARepo(unittest.TestCase):
    """A clone in a folder of its own, with the repo it came from beside it. gh is made up."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        self.main = self.root / "almanac"
        self.main.mkdir()
        self.goals, self.asked = {}, []
        for p in (patch.dict(os.environ, dict(GIT_AUTHOR_NAME="x", GIT_AUTHOR_EMAIL="x@example.com", GIT_COMMITTER_NAME="x", GIT_COMMITTER_EMAIL="x@example.com",
                                              GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")),
                  patch.object(branches, "run", self.run_), patch.object(branches, "owner_of", lambda main: ("someone", "almanac"))):
            p.start()
            self.addCleanup(p.stop)
        self.git("init", "-q", "-b", "main")
        self.write("CHANGELOG.md", LOG)
        self.write("list.js", "a\nb\nc\n")
        self.commit("first")

    def run_(self, argv, cwd=None, wait=120):
        if argv[0] != "gh":
            return real_run(argv, cwd, wait)
        number = int(argv[-1][2:])
        self.asked.append(number)
        if self.goals.get(number) == "refused":
            return 1, "not signed in"
        return 0, json.dumps({"data": {"repository": {"issue": {"parent": self.goals.get(number)}}}})

    def goal(self, top, number=12, items=(), labels=("goal", "now 1")):
        return {"number": number, "body": top + "\n\n## What I am after\n\nBranch: goal/not-this\n", "repository": {"name": "almanac"},
                "labels": {"nodes": [{"name": x} for x in labels]}, "subIssues": {"nodes": list(items)}}

    def git(self, *args, cwd=None):
        return subprocess.run(["git"] + list(args), cwd=str(cwd or self.main), check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8").strip()

    def write(self, name, text, cwd=None):
        (Path(cwd or self.main) / name).write_bytes(text.encode("utf-8"))

    def commit(self, words, cwd=None):
        self.git("add", "-A", cwd=cwd)
        self.git("commit", "-q", "--allow-empty", "-m", words, cwd=cwd)

    def say(self, *argv):
        """A command of the script, as (its status, what it said)."""
        kept = io.BytesIO()
        with patch.object(branches.sys, "stdout", io.TextIOWrapper(kept, encoding="utf-8")) as wrapped:
            status = branches.main([str(x) for x in argv])
            wrapped.flush()
            return status, kept.getvalue().decode("utf-8")


class Base(InARepo):
    def test_it_is_main_until_git_was_told_another(self):
        folder, on, made, all_in, said = branches.make_item(str(self.main), "33-footer", "")
        self.assertEqual((on, made, all_in, said, branches.base(folder)), ("main", True, True, [], "main"))
        self.assertEqual(self.say("base", folder), (0, "main\n"))

    def test_an_item_of_a_goal_with_a_branch(self):
        folder, on, made, _, _ = branches.make_item(str(self.main), "14-box", "search")
        self.assertEqual((on, made), ("goal/search", True))
        self.assertEqual(self.say("base", folder), (0, "goal/search\n"))
        # Read the same from every other checkout of the repo, and gone with the branch.
        self.assertEqual(branches.base_of(str(self.main), "work/14-box"), "goal/search")
        self.git("worktree", "remove", folder)
        self.git("branch", "-D", "work/14-box")
        self.git("branch", "work/14-box")
        self.assertEqual(branches.base_of(str(self.main), "work/14-box"), "main")

    def test_a_goal_whose_branch_is_gone_leaves_main(self):
        folder = branches.make_item(str(self.main), "14-box", "search").folder
        self.git("worktree", "remove", branches.folder_of(str(self.main), "goal/search"))
        self.git("branch", "-D", "goal/search")
        self.assertEqual(branches.base(folder), "main")

    def test_an_item_in_the_middle_of_a_rebase_is_still_built_on_its_goals_branch(self):
        folder = branches.make_item(str(self.main), "14-box", "search").folder
        self.git("checkout", "-q", "--detach", cwd=folder)
        self.assertEqual(branches.base(folder), "goal/search")
        self.assertEqual(branches.built_on(str(self.main), "goal/search"), ["14-box (no commits)"])

    def test_when_git_does_not_answer_nothing_is_taken_for_main(self):
        folder = branches.make_item(str(self.main), "14-box", "search").folder

        def run(argv, cwd=None, wait=None):
            return (124, "git did not end within 120 seconds") if "rev-parse" in argv and "--verify" in argv else real_run(argv, cwd, wait)
        with patch.object(branches, "run", run):
            with self.assertRaises(branches.NotKnown):
                branches.base(folder)
            status, said = self.say("base", folder)
        self.assertEqual((status, said.startswith("Not known: git did not say whether 14-box has goal/search")), (1, True), said)

    def test_a_day_at_the_start_of_a_name_is_no_issues(self):
        self.assertEqual([branches.numbers_in(x) for x in ("2026-12-25-notes", "2026-12-25-14-notes", "007-notes")], [[], [14], []])

    def test_with_no_branch_checked_out_and_outside_a_repo(self):
        self.git("checkout", "-q", "--detach")
        self.assertEqual(branches.base(str(self.main)), "main")
        folder = branches.make_item(str(self.main), "33-footer", "")[0]
        self.assertEqual(branches.worktrees(str(self.main)), [(folder, "work/33-footer")])
        self.assertEqual(self.say("base", self.root)[0], 1)


class Item(InARepo):
    def test_its_goal_is_read_from_its_issue(self):
        self.goals = {14: self.goal("Short name: search\nRun: manual\nBranch: goal/search"), 33: self.goal("Short name: fixes\nRun: manual", 30),
                      34: self.goal("Short name: kit\nBranch: none", 31), 35: None, 36: self.goal("Short name: x\nBranch: goal/x", labels=("bug",))}
        self.assertEqual([branches.goal_of(str(self.main), n) for n in (14, 33, 34, 35, 36)], ["search", "", "", "", ""])
        self.assertEqual(branches.make_item(str(self.main), "14-box")[1], "goal/search")
        self.assertEqual(branches.make_item(str(self.main), "33-footer")[1], "main")

    def test_a_goal_for_a_swarm_has_one_also_when_nobody_wrote_the_line(self):
        self.goals = {14: self.goal("Short name: Match marks\nRun: swarm")}
        self.assertEqual(branches.make_item(str(self.main), "14-box")[1], "goal/match-marks")

    def test_a_name_with_no_number_reads_nothing(self):
        self.assertEqual(branches.make_item(str(self.main), "signin-cleanup")[1], "main")
        self.assertEqual(self.asked, [])
        self.assertEqual([branches.numbers_in(x) for x in ("21-22-video-fixes", "21", "3d-view", "a-22")], [[21, 22], [21], [], []])

    def test_issues_that_land_in_two_places_are_no_item(self):
        self.goals = {14: self.goal("Short name: search\nBranch: goal/search"), 33: self.goal("Short name: fixes", 30)}
        status, said = self.say("item", self.main, "14-33-both")
        self.assertEqual(status, 1)
        self.assertIn("#14 lands on goal/search", said)
        self.assertIn("#33 lands on main", said)
        self.assertEqual(branches.worktrees(str(self.main)), [])

    def test_where_issues_land(self):
        self.goals = {14: self.goal("Short name: search\nBranch: goal/search"), 15: self.goal("Short name: search\nRun: swarm\nBranch: none"), 33: None}
        self.assertEqual(self.say("where", self.main, "14", "#15"), (0, "goal/search\n"))
        self.assertEqual(self.say("where", self.main, "33"), (0, "main\n"))
        self.assertEqual([self.say("where", self.main, *x)[0] for x in (("14", "33"), ("box",))], [1, 1])
        self.assertEqual(branches.goals_here(str(self.main)), [])

    def test_the_goal_that_an_issue_is_under(self):
        self.goals = {14: self.goal("Short name: search"), 20: self.goal("x", number=9, labels=("bug",)), 33: None, 1: "refused"}
        self.assertEqual(self.say("under", self.main, "14"), (0, "almanac/12\n"))
        # The first that is under one says it. An issue under one that is no goal is under none.
        self.assertEqual(self.say("under", self.main, "33", "#20", "14"), (0, "almanac/12\n"))
        self.assertEqual(self.say("under", self.main, "20", "33"), (0, ""))
        self.assertEqual([self.say("under", self.main, x)[0] for x in ("1", "box")], [1, 1])

    def test_what_cannot_be_right_is_refused_and_makes_nothing(self):
        self.goals = {1: "refused", 2: self.goal("Short name: search\nBranch: goal/find"), 3: self.goal("Branch: goal/find"),
                      4: self.goal("Short name: search\nBranch: goal/search", items=[issue(5, labels=["built"]), issue(6, "CLOSED", ["built"]), issue(7, labels=["built"], repo="kiln")])}
        for n, words in ((1, "not signed in"), (2, "put one of the two right"), (3, "no short name"), (4, "#5 is built on goal/search, and that branch is neither here nor on GitHub")):
            status, said = self.say("item", self.main, "%d-x" % n)
            self.assertEqual((status, words in said), (1, True), said)
        self.assertEqual((branches.worktrees(str(self.main)), branches.goals_here(str(self.main))), ([], []))
        self.assertEqual(self.say("item", self.main, "1-x", "--main")[0], 0)

    def test_one_that_was_made_from_main_is_put_on_its_goals_branch(self):
        self.goals = {14: self.goal("Short name: search\nBranch: goal/search"), 15: self.goal("Short name: search\nBranch: goal/search")}
        early = branches.make_item(str(self.main), "14-box", "")[0]
        self.write("box.js", "box\n", early)
        self.commit("box", early)
        goal = branches.make_goal(str(self.main), "search")[1]
        self.write("dates.js", "dates\n", goal)
        self.commit("dates", goal)
        self.assertEqual(self.say("item", self.main, "14-box")[0], 0)
        self.assertEqual(branches.base(early), "goal/search")
        self.assertEqual(self.git("log", "--format=%s", "goal/search..HEAD", cwd=early), "box")
        self.assertTrue((Path(early) / "dates.js").exists())
        # Asked again it is left where it is, also when its goal cannot be read.
        self.assertEqual(branches.make_item(str(self.main), "14-box"), (early, "goal/search", False, True, []))
        self.goals = {14: "refused"}
        folder, on, _, _, said = branches.make_item(str(self.main), "14-box")
        self.assertEqual((folder, on, "could not be read, so it stays on goal/search" in said[0]), (early, "goal/search", True), said)

    def test_one_that_does_not_go_there_by_itself_is_left_as_it_was(self):
        early = branches.make_item(str(self.main), "14-box", "")[0]
        self.write("list.js", "mine\n", early)
        self.assertEqual(self.say("item", self.main, "14-box", "search")[0], 1)
        self.commit("mine", early)
        was = self.git("rev-parse", "HEAD", cwd=early)
        goal = branches.make_goal(str(self.main), "search")[1]
        self.write("list.js", "the goal's\n", goal)
        self.commit("other", goal)
        status, said = self.say("item", self.main, "14-box", "search")
        self.assertEqual((status, "list.js" in said, self.git("rev-parse", "HEAD", cwd=early), self.git("status", "--short", cwd=early), branches.base(early)),
                         (1, True, was, "", "main"))


class TakeIn(InARepo):
    def setUp(self):
        super().setUp()
        self.folder = branches.make_goal(str(self.main), "search")[1]

    def on_goal(self, name, text):
        self.write(name, text, self.folder)
        self.commit("the goal's %s" % name, self.folder)

    def on_main(self, name, text):
        self.write(name, text)
        self.commit("main's %s" % name)

    def test_what_main_got_comes_in_by_a_merge(self):
        self.on_goal("box.js", "box\n")
        mine = self.git("rev-parse", "HEAD", cwd=self.folder)
        self.on_main("footer.js", "footer\n")
        self.assertEqual(self.say("take-in", self.main), (0, "goal/search took in 1 commit of main.\n"))
        self.assertTrue((Path(self.folder) / "footer.js").exists())
        self.git("merge-base", "--is-ancestor", mine, "goal/search")
        self.assertEqual(self.say("take-in", self.main, "search"), (0, "goal/search has all of main.\n"))

    def test_with_nothing_of_its_own_it_just_follows_main(self):
        self.on_main("footer.js", "footer\n")
        self.assertEqual(self.say("take-in", self.main)[0], 0)
        self.assertEqual(self.git("rev-parse", "goal/search"), self.git("rev-parse", "main"))

    def test_a_conflict_is_taken_back_and_said(self):
        self.on_goal("list.js", "the goal's\n")
        self.on_main("list.js", "main's\n")
        was = self.git("rev-parse", "goal/search")
        status, said = self.say("take-in", self.main)
        self.assertEqual((status, "both changed list.js" in said), (1, True), said)
        self.assertEqual((self.git("rev-parse", "goal/search"), self.git("status", "--short", cwd=self.folder)), (was, ""))

    def test_a_line_of_the_goal_never_ends_up_under_a_released_version(self):
        # The goal adds a line, and main moves the ones above it under a version: git merges that with no conflict.
        self.on_goal("CHANGELOG.md", LOG.replace("- one\n", "- one\n- the goal's\n"))
        self.on_main("CHANGELOG.md", LOG.replace("## Unreleased\n", "## Unreleased\n\n## 0.2.0 - 2026-02-02\n"))
        was = self.git("rev-parse", "goal/search")
        status, said = self.say("take-in", self.main)
        self.assertEqual((status, "a version that is released already" in said), (1, True), said)
        self.assertEqual((self.git("rev-parse", "goal/search"), self.git("status", "--short", cwd=self.folder)), (was, ""))

    def test_a_release_that_does_not_touch_the_goals_lines_comes_in(self):
        self.on_goal("box.js", "box\n")
        self.on_main("CHANGELOG.md", LOG.replace("## Unreleased\n", "## Unreleased\n\n## 0.2.0 - 2026-02-02\n"))
        self.assertEqual(self.say("take-in", self.main)[0], 0)

    def test_changes_that_are_not_committed_keep_it_out(self):
        self.write("list.js", "half\n", self.folder)
        self.assertEqual(self.say("take-in", self.main)[0], 0)
        self.on_main("footer.js", "footer\n")
        status, said = self.say("take-in", self.main)
        self.assertEqual((status, "not committed" in said), (1, True), said)

    def test_what_github_has_of_it_comes_in_first(self):
        self.git("init", "-q", "--bare", "-b", "main", str(self.root / "github.git"))
        self.git("remote", "add", "origin", str(self.root / "github.git"))
        self.on_goal("box.js", "box\n")
        self.git("push", "-q", "-u", "origin", "main", "goal/search")
        self.git("reset", "-q", "--hard", "main", cwd=self.folder)
        self.assertEqual(self.say("take-in", self.main), (0, "goal/search took in what GitHub had of it.\n"))
        # On another computer the branch comes from there, and not from main.
        self.git("worktree", "remove", self.folder)
        self.git("branch", "-D", "goal/search")
        self.assertIn("came from GitHub", branches.make_goal(str(self.main), "search")[2])
        self.assertEqual(self.git("rev-parse", "goal/search"), self.git("rev-parse", "origin/goal/search"))
        self.git("commit", "-q", "--amend", "-m", "parted", cwd=self.folder)
        self.assertIn("have parted", self.say("take-in", self.main)[1])


class SeveralAtOnce(InARepo):
    def at_once(self, *calls):
        """Each call in a thread of its own, all at the same moment. Gives what each gave, or what it raised."""
        gave, start = [None] * len(calls), threading.Barrier(len(calls))

        def one(i):
            start.wait()
            try:
                gave[i] = calls[i]()
            except Exception as e:
                gave[i] = e
        threads = [threading.Thread(target=one, args=(i,)) for i in range(len(calls))]
        [t.start() for t in threads]
        [t.join() for t in threads]
        return gave

    def test_a_landing_beside_a_take_in(self):
        for i in range(10):
            goal, slug = "g%d" % i, "x%d" % i
            item = branches.make_item(str(self.main), slug, goal).folder
            self.write("i%d.js" % i, "i\n", item)
            self.commit("the item's", item)
            self.write("m%d.js" % i, "m\n")
            self.commit("main's")
            branch = "goal/" + goal
            landed, taken = self.at_once(lambda: branches.land(item), lambda: branches.take_in(str(self.main), branch))
            self.assertEqual(taken[0], True, taken)
            folder = branches.folder_of(str(self.main), branch)
            self.assertEqual(self.git("status", "--porcelain", cwd=folder), "")
            self.assertTrue(branches.has_all(str(self.main), branch, "main"))
            # The one that came second says what came first, by name, and lands once that is taken in.
            if isinstance(landed, Exception):
                self.assertIn("something else landed there meanwhile", str(landed))
                self.git("rebase", "-q", branch, cwd=item)
                branches.land(item)
            self.assertTrue(branches.has_all(str(self.main), branch, "work/" + slug))

    def test_two_items_that_land_at_once(self):
        folders = [branches.make_item(str(self.main), name, "").folder for name in ("one", "two")]
        for folder in folders:
            self.write(os.path.basename(folder) + ".js", "x\n", folder)
            self.commit("work", folder)
        gave = self.at_once(*[lambda f=folder: branches.land(f) for folder in folders])
        self.assertEqual(sorted(isinstance(x, branches.Refused) for x in gave), [False, True], gave)
        self.assertEqual((self.git("status", "--porcelain"), branches.between(str(self.main), "HEAD~1", "main")), ("", 1))

    def test_one_that_waits_too_long_changes_nothing_and_says_so(self):
        branches.make_goal(str(self.main), "search")
        held, done = threading.Event(), threading.Event()

        def hold():
            with branches.one_at_a_time(str(self.main)):
                held.set()
                done.wait(60)
        other = threading.Thread(target=hold)
        other.start()
        held.wait(60)
        try:
            with patch.object(branches, "WAIT_LOCK", 0.2):
                status, said = self.say("item", self.main, "33-footer", "--main")
        finally:
            done.set()
            other.join()
        self.assertEqual((status, said.startswith("Busy: another command has been changing almanac")), (1, True), said)
        self.assertEqual(self.say("item", self.main, "33-footer", "--main")[0], 0)

    def test_another_process_is_waited_for_and_one_that_was_ended_holds_nothing(self):
        code = ("import sys, time; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import branches\n"
                "with branches.one_at_a_time(sys.argv[2]):\n    print('held', flush=True)\n    time.sleep(60)\n")
        other = subprocess.Popen([sys.executable, "-c", code, str(SCRIPT.parent), str(self.main)], stdout=subprocess.PIPE)
        self.addCleanup(other.stdout.close)
        try:
            self.assertEqual(other.stdout.readline().strip(), b"held")
            with patch.object(branches, "WAIT_LOCK", 0.2), self.assertRaises(branches.Busy):
                branches.make_goal(str(self.main), "search")
        finally:
            other.kill()
            other.wait()
        self.assertEqual(branches.make_goal(str(self.main), "search")[0], "goal/search")

    def test_two_take_ins_at_once_leave_the_folder_clean(self):
        for i in range(25):
            branch, folder, _ = branches.make_goal(str(self.main), "g%d" % i)
            self.write("g%d.js" % i, "g\n", folder)
            self.commit("the goal's", folder)
            self.write("m%d.js" % i, "m\n")
            self.commit("main's")
            both = [threading.Thread(target=branches.take_in, args=(str(self.main), branch)) for _ in range(2)]
            [t.start() for t in both]
            [t.join() for t in both]
            self.assertEqual(self.git("status", "--porcelain", cwd=folder), "", "try %d" % i)
            self.assertEqual(branches.between(str(self.main), branch, "main"), 0, "try %d" % i)


class Landing(InARepo):
    """What is said to be on main is on main."""

    def github(self):
        self.git("init", "-q", "--bare", "-b", "main", str(self.root / "github.git"))
        self.git("remote", "add", "origin", str(self.root / "github.git"))
        self.git("push", "-q", "-u", "origin", "main")

    def item(self, slug, goal="", name="box.js"):
        folder = branches.make_item(str(self.main), slug, goal).folder
        self.write(name, "x\n", folder)
        self.commit("work\n\nRefs #14", folder)
        return folder

    def test_an_item_lands_and_is_looked_up_after_the_push(self):
        self.github()
        folder = self.item("14-box")
        status, said = self.say("landed", folder)
        self.assertEqual((status, said), (1, "14-box is not on main: 1 commit of it is not there. Nothing of it is to be closed or removed.\n"))
        status, said = self.say("land", folder)
        self.assertEqual((status, said), (0, "14-box is on main, in %s: 1 commit. It is not pushed.\n" % self.git("rev-parse", "--short", "main")))
        self.assertTrue((self.main / "box.js").exists())
        status, said = self.say("landed", folder)
        self.assertEqual((status, "here, and not on GitHub: it is not pushed" in said), (1, True), said)
        self.git("push", "-q", "origin", "main")
        self.assertEqual(self.say("landed", folder), (0, "main has 14-box, here and on GitHub.\n"))
        self.assertEqual(self.say("land", folder), (0, "main has all of 14-box already: there was nothing to land.\n"))

    def test_with_no_github_it_is_here_only(self):
        folder = self.item("14-box")
        self.say("land", folder)
        self.assertEqual(self.say("landed", folder), (0, "main has 14-box, on this computer only: GitHub has no main.\n"))

    def test_when_github_cannot_be_read_it_is_not_said_to_be_there(self):
        self.github()
        folder = self.item("14-box")
        self.say("land", folder)
        self.git("push", "-q", "origin", "main")
        self.git("remote", "set-url", "origin", str(self.root / "gone.git"))
        self.assertEqual(self.say("landed", folder)[0], 1)

    def test_the_main_checkout_is_not_on_main(self):
        self.github()
        folder = self.item("14-box")
        goal = branches.make_goal(str(self.main), "kit")[1]
        self.write("kit.js", "x\n", goal)
        self.commit("kit", goal)
        was = self.git("rev-parse", "main")
        for how, words in ((["--detach"], "is on no branch (a detached HEAD at "), (["-b", "spike"], "is on spike, and not on main")):
            self.git("checkout", "-q", *how)
            self.commit("something looked at")
            for argv in (("land", folder), ("land", goal, "A kit is there")):
                status, said = self.say(*argv)
                self.assertEqual((status, words in said, "1 commit that main has not" in said or "2 commits that main has not" in said), (1, True, True), said)
            self.assertEqual((self.git("rev-parse", "main"), self.say("landed", folder)[0]), (was, 1))
        # An item of a goal goes on the goal's branch, whatever the main checkout is on.
        self.assertEqual(self.say("land", self.item("15-dates", "search", "dates.js"), "search")[0], 0)

    def test_what_was_merged_by_hand_with_the_checkout_on_no_branch_is_not_there(self):
        folder = self.item("14-box")
        self.git("checkout", "-q", "--detach")
        self.git("merge", "-q", "--ff-only", "work/14-box")
        self.assertEqual(self.say("landed", folder)[0], 1)

    def test_a_goal_lands_whole_as_one_merge(self):
        self.github()
        self.goals = {14: self.goal("Short name: search\nRun: swarm")}
        self.assertEqual(self.say("land", self.item("14-box", "search"))[0], 0)
        goal = branches.folder_of(str(self.main), "goal/search")
        self.write("n.js", "n\n")
        self.commit("main moved")
        status, said = self.say("land", goal, "The search goal: find a paste")
        self.assertEqual((status, "main has 1 commit that goal/search has not" in said), (1, True), said)
        self.say("take-in", self.main)
        self.assertEqual([self.say("land", goal, *x)[0] for x in ((), ("--main",), (" ",))], [1, 1, 1])
        self.assertEqual(self.say("land", goal, "The search goal: find a paste")[0], 0)
        self.assertEqual((self.git("log", "-1", "--format=%s"), self.git("diff", "--stat", "goal/search", "main")), ("The search goal: find a paste", ""))
        self.assertEqual(self.say("landed", goal)[0], 1)
        self.git("push", "-q", "origin", "main")
        self.assertEqual(self.say("landed", goal), (0, "main has goal/search, here and on GitHub.\n"))

    def test_a_lane_whose_goal_landed_meanwhile_stops(self):
        self.goals = {14: self.goal("Short name: search\nRun: swarm"), 15: self.goal("Short name: search\nRun: swarm")}
        box = self.item("14-box", "search")
        self.say("land", self.item("15-dates", "search", "dates.js"))
        goal = branches.folder_of(str(self.main), "goal/search")
        self.say("land", goal, "The search goal")
        self.git("worktree", "remove", goal)
        self.git("branch", "-d", "goal/search")
        was = self.git("rev-parse", "main")
        for argv in ((), ("search",)):
            status, said = self.say("land", box, *argv)
            self.assertEqual((status, "goal/search, which is not there any more" in said, "only on the person's word" in said), (1, True, True), said)
        self.assertEqual(self.git("rev-parse", "main"), was)
        # Nobody moves it unasked: not the look before it lands, nor going back to it, nor the program that opens its lane anew.
        self.assertEqual(self.say("where", box)[0], 1)
        self.assertIn("goal/search, which is not there any more", self.say("item", self.main, "14-box")[1])
        self.assertIn("not there any more", branches.make_item(str(self.main), "14-box", "search").said[0])
        self.assertEqual((branches.base(box), branches.goals_here(str(self.main))), ("main", []))
        # The goal gets a new branch, or the person says that it goes on main.
        self.assertEqual(self.say("item", self.main, "14-box", "search")[0], 0)
        self.assertEqual((branches.base(box), self.git("log", "--format=%s", "goal/search..HEAD", cwd=box)), ("goal/search", "work"))
        self.git("worktree", "remove", branches.folder_of(str(self.main), "goal/search"))
        self.git("branch", "-D", "goal/search")
        self.git("rebase", "-q", "main", cwd=box)
        self.assertEqual(self.say("land", box, "--main")[0], 0)
        self.assertEqual(self.git("rev-parse", "main"), self.git("rev-parse", "work/14-box"))

    def test_what_was_given_up_with_the_goal_is_named_before_the_item_lands(self):
        goal = branches.make_goal(str(self.main), "search")[1]
        self.write("dropped.js", "x\n", goal)
        self.commit("given up", goal)
        box = self.item("14-box", "search")
        self.git("worktree", "remove", goal)
        self.git("branch", "-D", "goal/search")
        status, said = self.say("where", box)
        self.assertEqual((status, " given up; " in said, " work\n" in said, "take it out first" in said), (1, True, True, True), said)

    def test_one_that_is_put_on_main_stays_there(self):
        box = self.item("14-box", "search")
        self.git("worktree", "remove", branches.folder_of(str(self.main), "goal/search"))
        self.git("branch", "-D", "goal/search")
        self.assertEqual(self.say("item", self.main, "14-box", "--main")[0], 0)
        branches.make_goal(str(self.main), "search")
        self.assertEqual((branches.base(box), self.say("where", box)), ("main", (0, "main\n")))

    def test_the_program_that_opens_a_lane_anew_moves_no_item_to_another_goal(self):
        box = self.item("14-box", "kit")
        for goal, want in (("", "main"), ("search", "goal/search")):
            folder, on, made, _, said = branches.make_item(str(self.main), "14-box", goal)
            self.assertEqual((folder, on, made, "lands on %s, and it is built on goal/kit" % want in said[0]), (box, "goal/kit", False, True), said)
        self.assertEqual(branches.base(box), "goal/kit")

    def test_main_is_brought_up_to_github(self):
        self.assertEqual(self.say("up", self.main), (0, "main is on this computer only.\n"))
        self.github()
        self.commit("from another computer")
        self.git("push", "-q", "origin", "main")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.assertEqual(self.say("up", self.main), (0, "main took in 1 commit from GitHub.\n"))
        self.assertEqual(self.say("up", self.main), (0, "main has all that GitHub has.\n"))
        self.git("commit", "-q", "--amend", "--allow-empty", "-m", "parted")
        self.assertEqual((self.say("up", self.main)[0], "have parted" in self.say("up", self.main)[1]), (1, True))
        self.git("checkout", "-q", "--detach")
        self.assertIn("is on no branch", self.say("up", self.main)[1])

    def test_one_that_was_started_before_its_goal_had_a_branch(self):
        box = self.item("14-box")
        self.goals = {14: self.goal("Short name: search\nBranch: goal/search")}
        branches.make_goal(str(self.main), "search")
        was = self.git("rev-parse", "main")
        status, said = self.say("land", box)
        self.assertEqual((status, "built on main, and by its goal it lands on goal/search" in said, "14-box \"search\"' moves it there" in said), (1, True, True), said)
        self.assertEqual((self.say("item", self.main, "14-box", "search")[0], self.say("land", box)[0]), (0, 0))
        self.assertEqual((self.git("rev-parse", "main"), branches.has_all(str(self.main), "goal/search", "work/14-box")), (was, True))

    def test_one_whose_issue_was_moved_lands_where_its_goal_says_now(self):
        box = self.item("14-box", "search")
        self.write("other.js", "o\n", branches.folder_of(str(self.main), "goal/search"))
        self.commit("search's own", branches.folder_of(str(self.main), "goal/search"))
        self.git("rebase", "-q", "goal/search", cwd=box)
        for top, want, how in (("Short name: kit\nBranch: goal/kit", "goal/kit", "kit"), ("Short name: fixes", "main", "--main")):
            self.goals = {14: self.goal(top, 40)}
            on = branches.base(box)
            status, said = self.say("land", box)
            self.assertEqual((status, "built on %s, and by its goal it lands on %s" % (on, want) in said), (1, True), said)
            # Asked for with nothing named, it stays, and that is said.
            self.assertIn("lands on %s, and it is built on %s" % (want, on), self.say("item", self.main, "14-box")[1])
            self.assertEqual(branches.base(box), on)
            status, said = self.say("item", self.main, "14-box", how)
            self.assertEqual((status, branches.base(box), self.git("log", "--format=%s", want + "..HEAD", cwd=box)), (0, want, "work"), said)
        self.assertFalse((Path(box) / "other.js").exists())
        self.assertEqual(self.say("land", box)[0], 0)
        self.assertEqual(self.git("rev-parse", "main"), self.git("rev-parse", "work/14-box"))

    def test_with_no_number_in_its_name_its_commits_say_which_issue(self):
        folder = self.item("signin")
        self.goals = {14: self.goal("Short name: search\nBranch: goal/search")}
        self.assertIn("by its goal it lands on goal/search", self.say("land", folder)[1])
        self.goals = {14: "refused"}
        self.assertIn("or --main", self.say("land", folder)[1])
        self.assertEqual(self.say("land", folder, "--main")[0], 0)

    def test_what_holds_no_item_does_not_land(self):
        folder = self.item("14-box")
        self.assertIn("is the main checkout", self.say("land", self.main)[1])
        self.git("checkout", "-q", "--detach", cwd=folder)
        self.assertIn("is on no branch", self.say("land", folder)[1])

    def test_a_file_that_is_changed_in_the_main_checkout_is_named(self):
        folder = self.item("14-box", name="list.js")
        self.write("list.js", "another session's\n")
        status, said = self.say("land", folder)
        self.assertEqual((status, "list.js" in said, (self.main / "list.js").read_bytes()), (1, True, b"another session's\n"), said)


class InABadState(InARepo):
    def test_an_item_whose_issue_was_moved_to_another_goal(self):
        self.goals = {14: self.goal("Short name: search\nBranch: goal/search")}
        self.say("item", self.main, "14-box")
        self.goals = {14: self.goal("Short name: kit\nBranch: goal/kit", 40)}
        status, said = self.say("item", self.main, "14-box")
        self.assertIn("goal/kit", said)

    def test_one_goal_in_a_bad_state_does_not_stop_the_others(self):
        alpha = branches.make_goal(str(self.main), "alpha")[1]
        branches.make_goal(str(self.main), "beta")
        self.git("checkout", "-q", "--detach", cwd=alpha)
        self.write("n.js", "n\n")
        self.commit("main moved")
        self.say("take-in", self.main)
        self.assertEqual(branches.between(str(self.main), "goal/beta", "main"), 0)

    def test_an_item_whose_branch_is_there_and_its_worktree_is_gone(self):
        folder = branches.make_item(str(self.main), "14-box", "search").folder
        self.write("box.js", "b\n", folder)
        self.commit("the box", folder)
        self.git("worktree", "remove", folder)
        status, said = self.say("item", self.main, "14-box", "search")
        self.assertEqual(status, 0, said)

    def test_a_goals_folder_that_was_deleted_by_hand(self):
        shutil.rmtree(branches.make_goal(str(self.main), "search")[1])
        status, said = self.say("item", self.main, "14-box", "search")
        self.assertEqual(status, 0, said)

    def test_a_file_in_the_way_is_named(self):
        folder = branches.make_goal(str(self.main), "search")[1]
        self.write("g.js", "g\n", folder)
        self.commit("the goal's", folder)
        self.write("notes.js", "not tracked\n", folder)
        self.write("notes.js", "main's\n")
        self.commit("main's")
        self.assertIn("notes.js", self.say("take-in", self.main, "search")[1])

    def test_a_branch_that_was_dropped_elsewhere_does_not_come_back(self):
        self.git("init", "-q", "--bare", "-b", "main", str(self.root / "github.git"))
        self.git("remote", "add", "origin", str(self.root / "github.git"))
        self.git("push", "-q", "-u", "origin", "main")
        other = self.root / "other"
        self.git("clone", "-q", str(self.root / "github.git"), str(other), cwd=self.root)
        self.git("checkout", "-q", "-b", "goal/search", cwd=other)
        self.write("dropped.js", "given up\n", other)
        self.commit("given up", other)
        self.git("push", "-q", "-u", "origin", "goal/search", cwd=other)
        self.git("fetch", "-q", "origin")
        self.git("push", "-q", "origin", "--delete", "goal/search", cwd=other)
        folder = branches.make_goal(str(self.main), "search")[1]
        self.assertFalse((Path(folder) / "dropped.js").exists())

    def test_an_item_starts_from_what_github_has_of_its_goal_now(self):
        self.git("init", "-q", "--bare", "-b", "main", str(self.root / "github.git"))
        self.git("remote", "add", "origin", str(self.root / "github.git"))
        branches.make_goal(str(self.main), "search")
        self.git("push", "-q", "-u", "origin", "main", "goal/search")
        other = self.root / "other"
        self.git("clone", "-q", "-b", "goal/search", str(self.root / "github.git"), str(other), cwd=self.root)
        self.write("newer.js", "n\n", other)
        self.commit("from another computer", other)
        self.git("push", "-q", "origin", "goal/search", cwd=other)
        self.assertTrue((Path(branches.make_item(str(self.main), "14-box", "search").folder) / "newer.js").exists())
        self.git("remote", "set-url", "origin", str(self.root / "gone.git"))
        self.assertIn("Also: GitHub could not be read", self.say("item", self.main, "15-dates", "search")[1])

    def test_a_goal_on_no_branch_is_named_with_what_to_do(self):
        folder = branches.make_goal(str(self.main), "alpha")[1]
        self.git("checkout", "-q", "--detach", cwd=folder)
        status, said = self.say("take-in", self.main)
        self.assertEqual((status, "goal/alpha's worktree, %s, is on no branch" % folder in said), (1, True), said)

    def test_an_item_on_no_branch_is_named_with_what_to_do(self):
        folder = branches.make_item(str(self.main), "14-box", "").folder
        self.git("checkout", "-q", "--detach", cwd=folder)
        self.assertIn("work/14-box's worktree, %s, is on no branch" % folder, self.say("item", self.main, "14-box", "--main")[1])

    def test_an_issue_that_was_built_under_another_goal_keeps_no_item_of_this_one_back(self):
        box = branches.make_item(str(self.main), "14-box", "search").folder
        self.commit("the box\n\nRefs #14", box)
        branches.land(box, "search")
        self.goals = {15: self.goal("Short name: kit\nBranch: goal/kit", 40, items=[issue(14, labels=["built"])]),
                      16: self.goal("Short name: maps\nBranch: goal/maps", 41, items=[issue(1, labels=["built"])])}
        self.assertEqual(self.say("where", self.main, "15"), (0, "goal/kit\n"))
        # Nor does the number 14 count for the issue 1.
        self.assertIn("#1 is built on goal/maps, and that branch is neither here", self.say("where", self.main, "16")[1])

    def test_only_the_worktree_that_was_deleted_is_let_go(self):
        gone, other = [branches.make_item(str(self.main), x, "").folder for x in ("14-box", "15-dates")]
        for folder in (gone, other):
            shutil.rmtree(folder)
        self.assertEqual(self.say("item", self.main, "14-box", "--main")[0], 0)
        self.assertEqual([there for _, _, there in branches.known_worktrees(str(self.main))].count(False), 1)

    def test_a_merge_that_another_began_is_not_taken_back(self):
        folder = branches.make_goal(str(self.main), "search")[1]
        self.write("list.js", "the goal's\n", folder)
        self.commit("goal", folder)
        self.write("list.js", "main's\n")
        self.commit("main")
        subprocess.run(["git", "merge", "--no-commit", "main"], cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.write("list.js", "the goal's\n", folder)     # settled for the goal's side: nothing differs, and the merge is still open
        self.git("add", "list.js", cwd=folder)
        status, said = self.say("take-in", self.main)
        self.assertEqual((status, "a merge is under way" in said, branches.merging(folder)), (1, True, True), said)

    def test_a_word_put_right_in_a_version_that_is_out(self):
        folder = branches.make_goal(str(self.main), "search")[1]
        self.write("CHANGELOG.md", LOG.replace("- the first", "- the very first"), folder)
        self.commit("a word", folder)
        self.write("n.js", "n\n")
        self.commit("main moved")
        self.assertEqual(self.say("take-in", self.main), (0, "goal/search took in 1 commit of main.\n"))

    def test_two_goals_whose_names_give_one_branch(self):
        self.assertEqual(self.say("goal", self.main, "C++")[0], 0)
        status, said = self.say("goal", self.main, "c#")
        self.assertEqual((status, "goal/c is the branch of the goal 'C++'" in said), (1, True), said)
        self.assertEqual([self.say(*x)[0] for x in (("goal", self.main, "c++"), ("take-in", self.main, "C++"), ("goal", self.main, "Match marks"), ("goal", self.main, "match-marks"))], [0, 0, 0, 0])
        # A goal that got another short name, with its branch.
        self.git("branch", "-m", "goal/c", "goal/kit")
        self.assertEqual(self.say("goal", self.main, "kit")[0], 0)


class Addresses(unittest.TestCase):
    def test_who_owns_a_repo_by_its_address(self):
        def owner(address):
            with patch.object(branches, "ask", lambda *a: address):
                return branches.owner_of("x")
        for address in ("git@github.com:someone/almanac.git", "https://github.com/someone/almanac", "git@github.com-work:someone/almanac.git", "https://github.com/someone/almanac.git/",
                        "https://GitHub.com/someone/almanac.git", "ssh://git@ssh.github.com:443/someone/almanac.git", "https://github.com/someone/almanac/", "github.com:someone/almanac"):
            self.assertEqual(owner(address), ("someone", "almanac"), address)
        for address in ("git@work:someone/almanac.git", "https://notgithub.com/someone/almanac", "https://github.com.example.com/someone/almanac", "C:/src/github.git", ""):
            self.assertEqual(owner(address), None, address)

    def test_an_address_that_says_no_repo_is_said_and_never_taken_for_main(self):
        for address, far in (("git@work:someone/almanac.git", True), ("https://example.com/someone/almanac", True), ("C:/src/almanac.git", False), ("C:\\src\\almanac.git", False),
                             ("/src/almanac.git", False), ("../almanac.git", False), ("file:///src/almanac.git", False), ("", False)):
            with patch.object(branches, "ask", lambda *a: address):
                if far:
                    with self.assertRaises(branches.Refused):
                        branches.parent_of("x", 14)
                else:
                    self.assertEqual(branches.parent_of("x", 14), None, address)


class Refs(InARepo):
    """Which issues the commits name: the one place that reads such a line."""

    def test_every_number_after_refs_counts(self):
        for text, want in (("Refs #14, #15", [14, 15]), ("Refs #14, refs #15", [14, 15]), ("refs #14 and #15", [14, 15]), ("REFS: #1 & #2", [1, 2]),
                           ("Text (Refs #14, #15, and #16).", [14, 15, 16]), ("Refs #14,\n#15\n\n#16", [14, 15]), ("Refs #3\nRefs #4", [3, 4]),
                           # What comes after the list is none of it, and neither is a number with no such word before it.
                           ("Refs #14: leaves room for #15", [14]), ("Fixes #5, cross-refs #6, xrefs #7", []), ("Refs 14", [])):
            self.assertEqual(branches.named(text), [("", n) for n in want], text)
        self.assertEqual(branches.named("Refs Someone/Almanac#9, someone/kiln#3, #9", "someone/almanac"), [("", 9), ("someone/kiln", 3)])

    def test_the_issues_of_an_item_and_the_commits_that_name_one(self):
        item = branches.make_item(self.main, "14-box", "search").folder
        self.commit("not the item's\n\nRefs #99")
        self.assertEqual(self.say("refs", item), (0, ""))
        self.commit("the box\n\nRefs #15, refs #14", item)
        self.commit("wider\n\nrefs #14 and someone/kiln#3", item)
        self.assertEqual(self.say("refs", item)[1].split(), ["#14", "#15", "someone/kiln#3"])
        self.assertEqual(self.say("refs", self.main, "goal/search..work/14-box")[1].split(), ["#14", "#15", "someone/kiln#3"])
        for issue, want in (("14", ["wider", "the box"]), ("#15", ["the box"]), ("someone/kiln#3", ["wider"]), ("someone/almanac#15", ["the box"]), ("3", []), ("1", [])):
            self.assertEqual([line.split(" ", 1)[1] for line in self.say("refs", item, "goal/search..HEAD", issue)[1].splitlines()], want, issue)
        self.assertEqual((self.say("refs", item, "nothing..HEAD")[0], self.say("refs", item, "HEAD", "the box")[0]), (1, 1))


class Listed(InARepo):
    def test_what_each_goals_branch_holds(self):
        self.assertEqual(self.say("list", self.main), (0, ""))
        item = branches.make_item(str(self.main), "14-box", "search")[0]
        self.write("box.js", "box\n", item)
        self.commit("box", item)
        self.git("merge", "-q", "--ff-only", "work/14-box", cwd=branches.folder_of(str(self.main), "goal/search"))
        self.commit("on main")
        status, said = self.say("list", item)      # from any checkout of the repo
        self.assertEqual(status, 0)
        for words in ("goal/search, in ", "1 commit that main has not", "1 commit of main not taken in", "on this computer only", "being built on it: 14-box (no commits)"):
            self.assertIn(words, said)
        self.write("box.js", "a wider box\n", item)
        self.commit("wider", item)
        for name in ("box.js", "new.js"):
            self.write(name, "not committed\n", item)
        self.assertIn("being built on it: 14-box (1 commit, 2 files not committed)", self.say("list", self.main)[1])

    def test_the_words_it_takes(self):
        self.assertEqual([self.say(*x)[0] for x in ([], ["help"], ["dance"], ["item", "x"], ["goal", self.main, "--"], ["take-in", self.main, "nothing"])], [2, 0, 2, 2, 1, 1])
        self.assertEqual(branches.branch_name("Pasta fixes"), "goal/pasta-fixes")


if __name__ == "__main__":
    unittest.main()
