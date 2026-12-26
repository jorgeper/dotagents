import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def test_what_cannot_be_right_is_refused_and_makes_nothing(self):
        self.goals = {1: "refused", 2: self.goal("Short name: search\nBranch: goal/find"), 3: self.goal("Branch: goal/find"),
                      4: self.goal("Short name: search\nBranch: goal/search", items=[issue(5, labels=["built"]), issue(6, "CLOSED", ["built"]), issue(7, labels=["built"], repo="kiln")])}
        for n, words in ((1, "not signed in"), (2, "put one of the two right"), (3, "no short name"), (4, "#5 is built on goal/search")):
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
        # Asked again it is left where it is, and nothing is read.
        self.asked = []
        self.assertEqual(branches.make_item(str(self.main), "14-box"), (early, "goal/search", False, True, []))
        self.assertEqual(self.asked, [])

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
