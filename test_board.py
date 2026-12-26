import copy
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
SCRIPT = HERE / "skills" / "dev-dispatch" / "board.py"
CASES = json.loads((HERE / "test_board_cases.json").read_text(encoding="utf-8"))

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("board", str(SCRIPT))
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)
models = board.models


def whole():
    """A board with every part in it."""
    return {
        "version": 3,
        "dial": {"lanes": 3},
        "goals": [{"name": "paste", "issue": {"repo": "pasta", "number": 12}}],
        "lanes": [
            {"number": 1, "id": "upload", "repo": "street", "title": "the upload page",
             "issues": [{"repo": "street", "number": 12}],
             "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
             "steps": [{"name": "review", "done": True, "by": "session", "given": True},
                       {"name": "fix", "done": False, "by": "session", "given": True},
                       {"name": "land", "done": False, "by": "session", "given": True}],
             "state": "stopped", "needs": "at the fix: the sixth finding is the person's", "terminal": "t7"},
            {"number": 2, "id": "installs", "goal": "paste", "repo": "all apps", "title": "installs from main", "issues": [],
             "collides_with": [{"lane": "upload", "both": "both restart Street", "anyway": True}],
             "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
             "steps": [{"name": "install main: gargoyle", "done": True, "by": "releaser", "given": True},
                       {"name": "install main: street", "done": False, "by": "releaser", "after": 1}],
             "state": "waiting", "waits_for": 1},
        ],
        "left": [
            {"number": 3, "id": "shell", "goal": "paste", "repo": "tofu", "title": "the shell bug",
             "issues": [{"repo": "tofu", "number": 8}], "how_hard": {"how": "hard", "why": "nobody knows the cause yet"},
             "runs": {"model": "opus", "effort": "high", "by": "picked"},
             "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}]},
            {"id": "bar", "goal": "paste", "repo": "tofu", "title": "the bar on a phone", "issues": [],
             "steps": [{"name": "start"}, {"name": "stop for you"}],
             "collides_with": [{"lane": "shell", "both": "both change the shell"}]},
            {"id": "tofu-out", "goal": "paste", "repo": "tofu", "title": "the release of Tofu", "issues": [],
             "steps": [{"name": "release", "by": "releaser"}],
             "needs_first": [{"lane": "shell"}, {"lane": "bar"}, {"what": "a quiet evening", "why": "it restarts every app"}]},
        ],
        "asks": [{"id": "street-install", "story": "Street has never been installed on this machine.",
                  "ask": "Install it in lane 2, or leave it out?", "say": ["install it", "leave it out"],
                  "lanes": [2, "tofu-out"]}],
        "waits": [{"terminal": "t7", "space": "street", "tab": "12-upload-page", "lane": 1,
                   "issues": [{"repo": "street", "number": 12}],
                   "story": "Reviewed, and 5 of its 6 findings are fixed. Not landed.",
                   "ask": "The sixth finding is yours to decide."}],
        "could": [{"id": "pasta-port", "about": "Pasta (lane 2)",
                   "text": "Its install prints a warning about its port. Not filed.", "say": ["file it"]}],
        "told": [{"id": "street-9", "title": "the phone page", "issue": {"repo": "street", "number": 9},
                  "decided": 4, "left": 3, "at": "2026-12-23 14:20"}],
        "notes": [{"id": "count-port", "terminal": "t9", "space": "the-count", "tab": "1-first-round", "lane": 1,
                   "issues": [{"repo": "the-count", "number": 1}],
                   "text": "The first round can be played while it is built."},
                  {"id": "tofu-out", "holds": "the release of Tofu 0.35.0", "text": "It is out, and on this machine."}],
        "issues": [{"repo": "street", "number": 12, "title": "the upload page"},
                   {"repo": "tofu", "number": 8, "title": "the shell bug"},
                   {"repo": "street", "number": 9, "title": "the phone page"},
                   {"repo": "the-count", "number": 1, "title": "play the first round"},
                   {"repo": "pasta", "number": 12, "title": "the paste goal"}],
        "plan": ["Once lane 1 lands: offer the release of Street 0.9.0."],
    }


def of_case(case):
    """The file at a step of the mock: the lanes a case names, with what landed no longer waited for."""
    there = set(case["under_way"]) | set(case["left"])
    b = board.empty()
    b["dial"]["lanes"] = case["dial"]
    if "swarm" in case:
        b["dial"]["swarm"] = case["swarm"]
    b["goals"] = [{"name": name, "issue": {"repo": "jackrabbit", "number": n}} for n, name in enumerate(case["goals"], 900)]
    for goal in b["goals"]:
        if goal["name"] in case.get("run", {}):
            goal.update(dict({"run": "swarm", "stops": "the end", "included": "landing only", "since": "x"}, **case["run"][goal["name"]]))

        if goal["name"] in case.get("night", {}):
            goal["night"] = {"lanes": case["night"][goal["name"]], "until": "2026-03-10 07:00", "since": "2026-03-09 22:00"}

    def lane(word):
        new = dict(copy.deepcopy(CASES["lanes"][word]), id=word)
        for key in board.TIES:
            new[key] = [tie for tie in new.get(key, []) if tie["lane"] in there]
            if not new[key]:
                del new[key]
        return new

    for word, now in case["under_way"].items():
        new = lane(word)
        new.pop("needs_first", None)
        if not now.get("anyway"):
            new.pop("collides_with", None)
        for tie in new.get("collides_with", []):
            tie["anyway"] = True
        new.update(number=now["number"], state=now["state"], picked=dict({"at": "x", "words": "go"}, **({"by": now["by"]} if "by" in now else {})),
                   steps=[dict(step, done=False, by="session") for step in new["steps"]])
        if now["state"] == "stopped":
            new["needs"] = "its item is not landed"
        if now.get("on_hold"):
            new["on_hold"] = True
        b["lanes"].append(new)
    b["left"] = [dict(lane(word), **({"later": True} if word in case.get("later", []) else {})) for word in case["left"]]
    named = {(i["repo"], i["number"]) for _, i in board._named_issues(b)}
    b["issues"] = [{"repo": repo, "number": number, "title": "x"} for repo, number in sorted(named)]
    board.settle(b)
    return b


def told_by(lanes, key):
    """The numbers of lanes, by their id."""
    return {lane["id"]: lane["number"] for lane in lanes if key(lane)}


def second():
    """The same board as it was written before it held the plan of the goals."""
    return {
        "version": 2,
        "lanes": [
            {"number": 1, "repo": "street", "title": "the upload page",
             "issues": [{"repo": "street", "number": 12}],
             "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
             "steps": [{"name": "review", "done": True, "by": "session", "given": True},
                       {"name": "fix", "done": False, "by": "session", "given": True},
                       {"name": "land", "done": False, "by": "session", "given": True}],
             "state": "stopped", "needs": "at the fix: the sixth finding is the person's", "terminal": "t7"},
            {"number": 2, "repo": "all apps", "title": "installs from main", "issues": [],
             "picked": {"at": "2026-12-22 21:40", "words": "1 and 2"},
             "steps": [{"name": "install main: gargoyle", "done": True, "by": "releaser", "given": True},
                       {"name": "install main: street", "done": False, "by": "releaser", "after": 1}],
             "state": "waiting", "waits_for": 1},
        ],
        "offers": [
            {"number": 3, "repo": "tofu", "title": "the shell bug",
             "issues": [{"repo": "tofu", "number": 8}],
             "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}],
             "why": "Nothing else touches Tofu.", "recommended": True},
        ],
        "asks": [{"id": "street-install", "story": "Street has never been installed on this machine.",
                  "ask": "Install it in lane 2, or leave it out?", "say": ["install it", "leave it out"],
                  "lanes": [2]}],
        "waits": [{"terminal": "t7", "space": "street", "tab": "12-upload-page", "lane": 1,
                   "issues": [{"repo": "street", "number": 12}],
                   "story": "Reviewed, and 5 of its 6 findings are fixed. Not landed.",
                   "ask": "The sixth finding is yours to decide."}],
        "could": [{"id": "pasta-port", "about": "Pasta (lane 2)",
                   "text": "Its install prints a warning about its port. Not filed.", "say": ["file it"]}],
        "told": [{"id": "street-9", "title": "the phone page", "issue": {"repo": "street", "number": 9},
                  "decided": 4, "left": 3, "at": "2026-12-23 14:20"}],
        "notes": [{"id": "count-port", "terminal": "t9", "space": "the-count", "tab": "1-first-round", "lane": 1,
                   "issues": [{"repo": "the-count", "number": 1}],
                   "text": "The first round can be played while it is built."},
                  {"id": "tofu-out", "holds": "the release of Tofu 0.35.0", "text": "It is out, and on this machine."}],
        "issues": [{"repo": "street", "number": 12, "title": "the upload page"},
                   {"repo": "tofu", "number": 8, "title": "the shell bug"},
                   {"repo": "street", "number": 9, "title": "the phone page"},
                   {"repo": "the-count", "number": 1, "title": "play the first round"}],
        "plan": ["Once lane 1 lands: offer the release of Street 0.9.0."],
    }


def lettered():
    """The same board as it was written before lanes had numbers."""
    return {
        "version": 1,
        "lanes": [
            {"letter": "A", "repo": "street", "title": "the upload page",
             "issues": [{"repo": "street", "number": 12}],
             "picked": {"at": "2026-12-22 21:40", "words": "A and B"},
             "steps": [{"name": "review", "done": True, "by": "session", "given": True},
                       {"name": "fix", "done": False, "by": "session", "given": True},
                       {"name": "land", "done": False, "by": "session", "given": True}],
             "state": "stopped", "needs": "at the fix: the sixth finding is the person's", "terminal": "t7"},
            {"letter": "B", "repo": "all apps", "title": "installs from main", "issues": [],
             "picked": {"at": "2026-12-22 21:40", "words": "A and B"},
             "steps": [{"name": "install main: gargoyle", "done": True, "by": "releaser", "given": True},
                       {"name": "install main: street", "done": False, "by": "releaser", "after": "A"}],
             "state": "waiting", "waits_for": "A"},
        ],
        "offers": [
            {"letter": "C", "repo": "tofu", "title": "the shell bug",
             "issues": [{"repo": "tofu", "number": 8}],
             "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}],
             "why": "Nothing else touches Tofu.", "recommended": True},
        ],
        "asks": [{"id": "street-install", "story": "Street has never been installed on this machine.",
                  "ask": "Install it in lane B, or leave it out?", "say": ["install it", "leave it out"],
                  "lanes": ["B"]}],
        "waits": [{"terminal": "t7", "space": "street", "tab": "12-upload-page", "lane": "A",
                   "issues": [{"repo": "street", "number": 12}],
                   "story": "Reviewed, and 5 of its 6 findings are fixed. Not landed.",
                   "ask": "The sixth finding is yours to decide."}],
        "could": [{"id": "pasta-port", "about": "Pasta (lane B)",
                   "text": "Its install prints a warning about its port. Not filed.", "say": ["file it"]}],
        "told": [{"id": "street-9", "title": "the phone page", "issue": {"repo": "street", "number": 9},
                  "lane": "Z", "decided": 4, "left": 3, "at": "2026-12-23 14:20"}],
        "goals": [{"name": "search", "issue": {"repo": "pasta", "number": 12}, "done": 2, "total": 5,
                   "note": "Lane C serves it."}],
        "issues": [{"repo": "street", "number": 12, "title": "the upload page"},
                   {"repo": "tofu", "number": 8, "title": "the shell bug"},
                   {"repo": "street", "number": 9, "title": "the phone page"},
                   {"repo": "pasta", "number": 12, "title": "the search goal"}],
        "plan": ["Once A lands: offer the release of Street 0.9.0."],
    }


class Check(unittest.TestCase):
    def test_a_whole_board_is_in_order(self):
        self.assertEqual(board.check(whole()), [])

    def test_an_issue_and_a_session_stand_in_one_lane(self):
        b = whole()
        b["left"][1]["issues"] = [{"repo": "Street", "number": 12}]
        b["issues"].append({"repo": "Street", "number": 12, "title": "x"})
        b["lanes"][1]["terminal"] = "t7"
        self.assertEqual(board.check(b), ["lanes.1 and lanes.2 both have the terminal t7: a session works on one lane",
                                          "lanes.1 and left.bar both have Street #12: an issue is worked on in one lane. Take it out of one of them"])
        # A lane that ended holds neither any more.
        b["lanes"][0].update(state="ended")
        del b["lanes"][0]["needs"]
        self.assertEqual([line for line in board.check(b) if "both have" in line], [])
        # The walkthrough's lane has the goal's own issue, which an item may have too.
        b = whole()
        b["left"][1]["issues"] = [{"repo": "pasta", "number": 12}]
        b["lanes"][1].update(id="walk-paste", issues=[{"repo": "pasta", "number": 12}])
        self.assertEqual([line for line in board.check(b) if "both have" in line], [])

    def test_an_empty_board_is_in_order(self):
        self.assertEqual(board.check(board.empty()), [])

    def refused(self, change, words):
        b = whole()
        change(b)
        errs = board.check(b)
        self.assertTrue(any(words in e for e in errs), errs)

    def test_a_number_is_used_once_among_the_picked_lanes(self):
        self.refused(lambda b: b["lanes"][1].update(number=1), "number 1 is there twice")

    def test_a_picked_lane_is_named_by_a_whole_number_from_1(self):
        for wrong in (0, -1, 1.5, True, "1", "A", None):
            self.refused(lambda b: b["lanes"][1].update(number=wrong), "must be a lane's number, 1 or more")
        self.refused(lambda b: b["lanes"][1].pop("number"), "number is missing")
        self.refused(lambda b: b["lanes"][1].update(letter="C"), "letter is not a field here")

    def test_a_lane_has_an_id_that_can_be_said_in_the_words_of_go(self):
        for wrong in ("", "3", "Rows", "the rows", "a.b", "-a", "all", "and", "anyway", 3, None, ["a"]):
            self.refused(lambda b: b["left"][1].update(id=wrong), "must be a word of small letters")
        self.refused(lambda b: b["left"][1].pop("id"), "id is missing")
        self.refused(lambda b: b["left"][1].update(id="shell"), "id shell is there twice")
        self.refused(lambda b: b["left"][1].update(id="upload"), "id upload is there twice")

    def test_a_lane_that_ended_may_have_the_id_of_one_that_is_left(self):
        b = whole()
        b["lanes"].append(dict(b["lanes"][0], number=4, id="shell", state="ended"))
        b["lanes"][-1].pop("needs")
        self.assertEqual(board.check(b, numbered=False), [])

    def test_the_dial_is_from_one_to_eight(self):
        for wrong in (0, 9, "3", True, None, 2.5):
            self.refused(lambda b: b["dial"].update(lanes=wrong), "dial.lanes: must be a whole number from 1 to 8")
        self.refused(lambda b: b.update(dial=3), "dial: must be an object")
        self.refused(lambda b: b.pop("dial"), "dial is missing")

    def test_as_many_goals_are_now_as_the_person_wants_and_each_has_its_issue(self):
        goal = {"name": "x", "issue": {"repo": "pasta", "number": 12}}
        b = whole()
        b["goals"].extend(dict(goal, name=n) for n in "abcdefghijk")
        b["left"][1]["goal"] = "k"
        self.assertEqual(board.check(b, numbered=False), [])
        self.refused(lambda b: b["goals"].append(dict(goal, name="paste")), "name paste is there twice")
        self.refused(lambda b: b["goals"][0].pop("issue"), "goals.paste: issue is missing")
        self.refused(lambda b: b["issues"].pop(), "goals.paste: names pasta #12, which is not in issues")

    def test_what_is_left_is_of_a_goal_that_is_now_or_of_none(self):
        self.refused(lambda b: b["left"][1].update(goal="kit"), "left.bar.goal: kit is not in goals")
        b = whole()
        b["left"][1].pop("goal")
        b["lanes"][0]["goal"] = "kit"
        self.assertEqual(board.check(b, numbered=False), [])

    def test_a_lane_names_what_it_needs_by_an_id_that_is_there(self):
        self.refused(lambda b: b["left"][2]["needs_first"].append({"lane": "gone"}), "names gone, which is neither under way nor left")
        self.refused(lambda b: b["left"][1]["collides_with"][0].update(lane="gone"), "left.bar.collides_with.0.lane: names gone")
        self.refused(lambda b: b["left"][1]["collides_with"][0].update(lane=1), "names 1, which is neither")
        self.refused(lambda b: b["left"][1]["collides_with"][0].update(lane="bar"), "a lane does not wait for itself")

    def test_what_a_lane_needs_is_a_lane_or_words_and_not_both(self):
        self.refused(lambda b: b["left"][2]["needs_first"][2].update(lane="bar"), "and not both")
        self.refused(lambda b: b["left"][2]["needs_first"][2].pop("what"), "and not both")
        self.refused(lambda b: b["left"][2].update(needs_first=[]), "is empty: leave it out")
        self.refused(lambda b: b["left"][2].update(needs_first="shell"), "must be a list")
        self.refused(lambda b: b["left"][2]["needs_first"][0].update(anyway=True), "anyway is not a field here")

    def test_a_collision_says_what_both_change(self):
        self.refused(lambda b: b["left"][1]["collides_with"][0].pop("both"), "both is missing")
        self.refused(lambda b: b["left"][1]["collides_with"][0].update(anyway="yes"), "must be true or false")
        self.refused(lambda b: b["lanes"][1]["collides_with"][0].pop("anyway"), "only which ones it was run beside anyway")

    def test_lanes_that_wait_for_each_other_are_refused(self):
        self.refused(lambda b: b["left"][0].update(collides_with=[{"lane": "bar", "both": "x"}]), "left: shell and bar wait for each other")
        self.refused(lambda b: b["left"][0].update(needs_first=[{"lane": "tofu-out"}]), "wait for each other")
        b = whole()
        b["left"][0]["collides_with"] = [{"lane": "bar", "both": "x", "anyway": True}]
        self.assertEqual(board.check(b), [])

    def test_a_lane_that_waits_as_a_whole_says_so_in_needs_first(self):
        self.refused(lambda b: b["left"][0]["steps"][0].update(after=1), "it is said in needs_first")

    def test_numbers_the_script_did_not_give_are_refused(self):
        self.refused(lambda b: b["left"][0].update(number=4), "has not the numbers this script gives")
        self.refused(lambda b: b["left"][0].pop("number"), "has not the numbers this script gives")
        self.refused(lambda b: b["left"][1].update(number=4), "has not the numbers this script gives")
        self.refused(lambda b: b["left"].insert(0, {"id": "loose", "repo": "x", "title": "x", "issues": [], "steps": [{"name": "start"}]}), "is not in the order")

    def test_a_lanes_number_as_text_is_refused_where_a_lane_is_named(self):
        self.refused(lambda b: b["lanes"][1].update(waits_for="1"), 'must be a lane\'s number (2, not "2")')
        self.refused(lambda b: b["lanes"][1]["steps"][1].update(after="1"), "must be a lane's number")
        self.refused(lambda b: b["asks"][0].update(lanes=["2"]), "2 is no lane that is left")
        self.refused(lambda b: b["waits"][0].update(lane="1"), "must be a lane's number")
        self.refused(lambda b: b["notes"][0].update(lane="1"), "must be a lane's number")

    def test_a_state_is_one_of_the_four(self):
        self.refused(lambda b: b["lanes"][1].update(state="in progress"), "must be one of running")

    def test_a_stopped_lane_says_what_it_needs(self):
        self.refused(lambda b: b["lanes"][0].pop("needs"), "a lane that is stopped says needs")

    def test_a_waiting_lane_says_what_for(self):
        self.refused(lambda b: b["lanes"][1].pop("waits_for"), "a lane that is waiting says waits_for")

    def test_needs_is_for_a_stopped_lane_only(self):
        self.refused(lambda b: b["lanes"][1].update(needs="x"), "is for a lane that is stopped")

    def test_only_a_lane_that_waits_for_the_person_is_on_hold(self):
        b = whole()
        b["lanes"][0]["on_hold"] = True
        self.assertEqual(board.check(b), [])
        self.refused(lambda b: b["lanes"][0].update(on_hold=False), "on_hold: is true, or left out")
        self.refused(lambda b: b["lanes"][1].update(on_hold=True), "only a lane that waits for the person")
        self.refused(lambda b: b["left"][0].update(on_hold=True), "on_hold is not a field here")

    def test_a_lane_waits_for_a_lane_that_is_there(self):
        self.refused(lambda b: b["lanes"][1].update(waits_for=7), "there is no lane 7")

    def test_a_step_and_a_session_name_a_lane_that_is_there(self):
        self.refused(lambda b: b["lanes"][1]["steps"][1].update(after=7), "there is no lane 7")
        self.refused(lambda b: b["waits"][0].update(lane=7), "there is no lane 7")
        self.refused(lambda b: b["notes"][0].update(lane=7), "there is no lane 7")

    def test_nothing_names_a_lane_that_is_left_by_a_number(self):
        # Its number is another lane's as soon as the dial is turned.
        self.refused(lambda b: b["left"][0]["steps"][1].update(after=3), "left.3.steps.1.after: there is no lane 3 under way")
        self.refused(lambda b: b["lanes"][1].update(waits_for=3), "there is no lane 3 under way")
        self.refused(lambda b: b["asks"][0].update(lanes=[3]), "there is no lane 3 under way")
        self.refused(lambda b: b["asks"][0].update(lanes=["upload"]), "upload is no lane that is left")
        self.refused(lambda b: b["plan"].append("Then lane 3."), "says lane 3, and no lane with that number was picked")

    def test_words_name_no_lane_that_is_gone(self):
        # Its number will be another lane's.
        for change in (lambda b: b["plan"].append("Then lane 7."), lambda b: b["notes"][0].update(text="Land it before lane 7."),
                       lambda b: b["asks"][0].update(say=["wait for lane 7"]), lambda b: b["left"][1]["collides_with"][0].update(both="both wait for lane 7"),
                       lambda b: b["left"][2]["needs_first"][2].update(what="Lane 7."), lambda b: b["left"][2]["needs_first"][2].update(why="lane 7"),
                       lambda b: b["lanes"][1]["steps"][1].update(after="once lane 7 lands"),
                       lambda b: b["could"][0].update(about="Pasta (lane 7)"), lambda b: b["waits"][0].update(story="After lane 7.")):
            self.refused(change, "no lane with that number was picked. Name its item")
        b = whole()
        b["lanes"][0]["picked"]["words"] = "lane 7"
        self.assertEqual(board.check(b), [])

    def test_a_lane_may_wait_for_words(self):
        b = whole()
        b["lanes"][1]["waits_for"] = "the release of Tofu 0.35.0"
        self.assertEqual(board.check(b), [])

    def test_a_lane_does_not_wait_for_itself(self):
        self.refused(lambda b: b["lanes"][1].update(waits_for=2), "does not wait for itself")

    def test_a_lane_has_a_step(self):
        self.refused(lambda b: b["lanes"][0].update(steps=[]), "at least one step")

    def test_a_step_says_whether_it_is_done(self):
        self.refused(lambda b: b["lanes"][0]["steps"][0].pop("done"), "done is missing")

    def test_done_is_true_or_false(self):
        self.refused(lambda b: b["lanes"][0]["steps"][0].update(done="yes"), "must be true or false")

    def test_a_step_says_who_runs_it(self):
        for by in ("session", "releaser", "runner", "planner"):
            b = whole()
            b["lanes"][1]["steps"][0]["by"] = by
            self.assertEqual(board.check(b), [], by)
        self.refused(lambda b: b["lanes"][1]["steps"][0].update(by="reviewer"), "by: must be one of session")

    def test_a_lane_that_is_left_has_no_state(self):
        self.refused(lambda b: b["left"][0].update(state="running"), "state is not a field here")
        self.refused(lambda b: b["left"][0].update(recommended=True), "recommended is not a field here")

    def test_a_field_that_is_not_known_is_refused(self):
        self.refused(lambda b: b["lanes"][0].update(status="running"), "status is not a field here")
        self.refused(lambda b: b.update(news=[]), "news is not a field here")

    def test_a_question_has_one_to_three_answers(self):
        self.refused(lambda b: b["asks"][0].update(say=[]), "1 to 3 answers")
        self.refused(lambda b: b["asks"][0].update(say=["a", "b", "c", "d"]), "1 to 3 answers")

    def test_a_question_names_lanes_that_are_there(self):
        self.refused(lambda b: b["asks"][0].update(lanes=[7]), "there is no lane 7")

    def test_an_id_is_used_once(self):
        self.refused(lambda b: b["asks"].append(copy.deepcopy(b["asks"][0])), "id street-install is there twice")

    def test_a_waiting_session_has_its_terminal(self):
        self.refused(lambda b: b["waits"][0].pop("terminal"), "terminal is missing")

    def test_an_issue_has_a_repo_and_a_number(self):
        self.refused(lambda b: b["lanes"][0].update(issues=[{"repo": "street", "number": "12"}]), "an issue's number")
        self.refused(lambda b: b["lanes"][0].update(issues=["street #12"]), "must be an object")

    def test_told_counts_something(self):
        self.refused(lambda b: b["told"][0].update(decided=0, left=0), "nothing to tell")
        self.refused(lambda b: b["told"][0].update(decided=True), "whole number")

    def test_told_names_no_lane_since_its_number_may_be_another_ones_by_then(self):
        self.refused(lambda b: b["told"][0].update(lane=1), "lane is not a field here")

    def test_a_note_says_which_session_it_is_about(self):
        self.refused(lambda b: b["notes"][0].pop("space"), "there together, or not at all")
        self.refused(lambda b: b["notes"][1].pop("holds"), "says of no session")
        self.refused(lambda b: b["notes"][0].update(say=["file it"]), "say is not a field here")
        self.refused(lambda b: b["notes"][0].pop("text"), "text is missing")
        self.refused(lambda b: b["notes"].append(dict(b["notes"][0])), "id count-port is there twice")
        b = whole()
        for k in ("terminal", "space", "tab"):
            b["notes"][0].pop(k)
        self.assertEqual(board.check(b), [])

    def test_what_the_planner_could_be_told_has_the_words_for_it(self):
        self.refused(lambda b: b["could"][0].pop("say"), "say is missing")
        self.refused(lambda b: b["could"][0].update(say=["a", "b"]), "one answer")

    def test_an_ended_lane_may_keep_a_step_that_never_ran(self):
        b = whole()
        b["lanes"][1].pop("waits_for")
        b["lanes"][1]["state"] = "ended"
        b["asks"], b["waits"] = [], []
        self.assertEqual(board.check(b), [])

    def test_an_issue_that_is_named_is_in_issues(self):
        self.refused(lambda b: b["issues"].pop(0), "lanes.1: names street #12, which is not in issues")
        self.refused(lambda b: b["issues"].pop(3), "notes.count-port: names the-count #1")
        self.refused(lambda b: b["issues"].pop(2), "told.street-9: names street #9")

    def test_an_issue_that_is_no_issue_is_refused_and_does_not_crash(self):
        self.refused(lambda b: b["issues"].append({"repo": [], "number": 1, "title": "x"}), "issues.5.repo")
        self.refused(lambda b: b["issues"].append({"repo": "x", "number": {}, "title": "x"}), "an issue's number")

    def test_an_issue_is_listed_once(self):
        self.refused(lambda b: b["issues"].append(dict(b["issues"][0])), "street #12 is there twice")

    def test_text_is_not_empty(self):
        self.refused(lambda b: b["lanes"][0].update(title=" "), "must be text, and not empty")

    def test_a_board_that_is_no_object_is_refused(self):
        self.assertTrue(board.check([]))

    def test_every_field_the_check_takes_is_in_fields(self):
        names = set()

        def walk(v):
            if isinstance(v, dict):
                for k, x in v.items():
                    names.add(k)
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)

        walk(whole())
        names.update(["written", "planner", "note", "on_hold"])
        self.assertLess({"anyway", "what", "why", "both", "dial", "goal"}, names)
        # Each has a line of its own, which starts with its name.
        for name in sorted(names):
            self.assertRegex(board.FIELDS, r"(?m)^ *%s\b" % name, name)
        for name in ("letter", "last_letter", "offers", "recommended", "from"):
            self.assertNotRegex(board.FIELDS, r"(?m)^ *%s  " % name, name)

    def test_the_example_in_the_rules_is_in_order(self):
        text = (SCRIPT.parent / "board.md").read_text(encoding="utf-8")
        example = text.split("```json\n", 1)[1].split("```", 1)[0]
        b = json.loads(example)
        b["version"] = board.VERSION
        self.assertEqual(board.check(b), [])
        self.assertEqual({board.held(b, lane)[0] for lane in b["left"]}, {None, "needs_first", "collides_with"})
        for part in board.empty():
            if part != "version":
                self.assertTrue(b[part], part)
        # What its lanes run on is what the script would write, with the settings there are at first.
        self.assertEqual(board.behind(b, models.START), [])
        by = {lane["runs"]["by"] for lane in b["lanes"] + b["left"]}
        self.assertEqual(by, set(board.BY_RULE + board.BY_PERSON))
        self.assertIn('"go" starts it on %s |' % board.runs_on(b["left"][0]), text)


class Paths(unittest.TestCase):
    def test_an_item_is_found_by_its_number_its_id_or_its_terminal(self):
        b = whole()
        self.assertEqual(board.get(b, "lanes.2.state"), "waiting")
        self.assertEqual(board.get(b, "left.3.repo"), "tofu")
        self.assertEqual(board.get(b, "left.shell.repo"), "tofu")
        self.assertEqual(board.get(b, "lanes.installs.number"), 2)
        self.assertEqual(board.get(b, "goals.paste.issue.number"), 12)
        self.assertEqual(board.get(b, "asks.street-install.say.0"), "install it")
        self.assertEqual(board.get(b, "waits.t7.tab"), "12-upload-page")
        self.assertEqual(board.get(b, "notes.count-port.lane"), 1)
        # A lane's number is no place in the list, and any other list still counts from 0.
        self.assertEqual(board.get(b, "lanes.1.steps.1.name"), "fix")
        b["lanes"].reverse()
        self.assertEqual(board.get(b, "lanes.1.steps.1.name"), "fix")

    def test_a_path_that_leads_nowhere_is_refused(self):
        for path in ("lanes.0.state", "lanes.3.state", "lanes.A.state", "lanes.1.steps.9.done", "lanes.1.colour", "lanes..1", "", "version.x"):
            with self.assertRaises(board.Refused, msg=path):
                board.get(whole(), path)

    def test_set_add_and_del(self):
        b = whole()
        board.put(b, "lanes.1.steps.1.done", True)
        self.assertTrue(b["lanes"][0]["steps"][1]["done"])
        board.add(b, "plan", "Then Tofu.")
        self.assertEqual(b["plan"][-1], "Then Tofu.")
        board.take(b, "asks.street-install")
        self.assertEqual(b["asks"], [])
        board.take(b, "lanes.1.terminal")
        self.assertNotIn("terminal", b["lanes"][0])
        with self.assertRaises(board.Refused):
            board.add(b, "lanes.1.state", "x")
        with self.assertRaises(board.Refused):
            board.take(b, "lanes.1.terminal")

    def test_pick_starts_a_lane_that_is_left(self):
        b = whole()
        b["asks"][0]["lanes"].append("shell")
        board.pick(b, "3", "go", "2026-12-24 10:00")
        self.assertEqual([lane["id"] for lane in b["left"]], ["bar", "tofu-out"])
        lane = b["lanes"][-1]
        self.assertEqual(lane["picked"], {"at": "2026-12-24 10:00", "words": "go"})
        self.assertEqual((lane["number"], lane["id"], lane["goal"], lane["state"]), (3, "shell", "paste", "running"))
        self.assertEqual(lane["steps"][0], {"name": "start", "done": False, "by": "session"})
        # It was named by its id, and is by its number now.
        self.assertEqual(b["asks"][0]["lanes"], [2, "tofu-out", 3])
        self.assertEqual(board.check(b), [])
        for name, words in (("3", "3 is under way already"), ("shell", "shell is under way already"),
                            ("1", "1 is under way already"), ("9", "9 is no lane that is left, with a number"), ("nothing", "nothing is no lane that is left")):
            with self.assertRaises(board.Refused) as e:
                board.pick(b, name, "go", "x")
            self.assertIn(words, str(e.exception))

    def test_pick_keeps_who_runs_a_step_and_what_it_waits_for(self):
        b = whole()
        b["left"][0]["steps"] = [{"name": "release", "by": "releaser"}, {"name": "install main: tofu", "by": "releaser", "after": 1}]
        board.pick(b, "shell", "3", "x")
        self.assertEqual(b["lanes"][-1]["steps"], [{"name": "release", "done": False, "by": "releaser"},
                                                   {"name": "install main: tofu", "done": False, "by": "releaser", "after": 1}])

    def test_pick_starts_one_more_than_the_dial_and_gives_it_a_number(self):
        b = whole()
        b["dial"]["lanes"] = 1
        board.settle(b)
        self.assertNotIn("number", b["left"][0])
        board.pick(b, "shell", "start the shell bug now", "x")
        self.assertEqual(b["lanes"][-1]["number"], 3)

    def test_a_lane_that_needs_another_first_never_starts(self):
        with self.assertRaises(board.Refused) as e:
            board.pick(whole(), "tofu-out", "run it anyway", "x")
        self.assertIn("tofu-out needs shell, bar and a quiet evening (it restarts every app) first. That cannot be overruled", str(e.exception))
        b = whole()
        del b["left"][2]["needs_first"][:2]
        with self.assertRaises(board.Refused) as e:
            board.pick(b, "tofu-out", "x", "x")
        self.assertIn("needs a quiet evening (it restarts every app) first", str(e.exception))

    def test_a_lane_that_would_collide_starts_once_the_person_said_anyway(self):
        b = whole()
        with self.assertRaises(board.Refused) as e:
            board.pick(b, "bar", "x", "x")
        self.assertIn("bar would collide with shell: both change the shell. It starts once", str(e.exception))
        self.assertIn("left.bar.collides_with.0.anyway", str(e.exception))
        board.put(b, "left.bar.collides_with.0.anyway", True)
        board.pick(b, "bar", "run the bar anyway", "x")
        board.settle(b)
        self.assertEqual(board.check(b), [])
        # It was started first, so the other one is the later of the two now. The person's word was for the
        # two of them, so that one can still start.
        self.assertNotIn("collides_with", b["lanes"][-1])
        self.assertEqual(board.get(b, "left.shell.collides_with"), [{"lane": "bar", "both": "both change the shell", "anyway": True}])
        self.assertEqual(board.held(b, board.get(b, "left.shell")), (None, []))
        board.pick(b, "shell", "go", "x")
        self.assertEqual(b["lanes"][-1]["collides_with"], [{"lane": "bar", "both": "both change the shell", "anyway": True}])

    def test_a_lane_run_beside_one_that_is_under_way_says_which(self):
        b = whole()
        b["dial"]["lanes"] = 5
        board.go(b, "go: shell, bar anyway. Five at once.", "x")
        self.assertEqual(b["lanes"][-1]["collides_with"], [{"lane": "shell", "both": "both change the shell", "anyway": True}])
        self.assertNotIn("collides_with", b["lanes"][-2])

    def test_a_lane_that_ended_and_is_taken_out_is_waited_for_no_more(self):
        b = whole()
        board.pick(b, "shell", "go", "x")
        with self.assertRaises(board.Refused):
            board.pick(b, "bar", "go", "x")
        board.put(b, "lanes.3.state", "ended")
        board.settle(b)
        self.assertEqual(board.held(b, board.get(b, "left.bar")), (None, []))
        board.take(b, "lanes.3")
        self.assertNotIn("collides_with", board.get(b, "left.bar"))
        self.assertEqual(board.get(b, "left.tofu-out.needs_first.0"), {"lane": "bar"})
        self.assertEqual(board.check(b, numbered=False), [])

    def test_a_lane_that_was_given_up_and_put_back_is_still_waited_for(self):
        b = whole()
        b["dial"]["lanes"] = 5
        again = copy.deepcopy(b["left"][0])
        board.pick(b, "shell", "go", "x")
        board.put(b, "lanes.3.state", "ended")
        board.add(b, "left", again)
        board.take(b, "lanes.3")
        self.assertEqual(board.why(b, board.get(b, "left.bar")), "would collide with shell: both change the shell")
        self.assertEqual(board.check(b, numbered=False), [])

    def test_a_lane_that_was_put_back_waits_for_the_one_that_was_run_beside_it(self):
        b = whole()
        b["dial"]["lanes"] = 5
        again = copy.deepcopy(b["left"][0])
        board.go(b, "go: shell, bar anyway. Five at once.", "x")
        board.put(b, "lanes.shell.state", "ended")
        board.add(b, "left", again)
        board.settle(b)
        self.assertEqual(board.check(b), [])
        self.assertEqual(board.why(b, board.get(b, "left.shell")), "would collide with bar: both change the shell")
        self.assertNotIn("number", board.get(b, "left.shell"))

    def test_the_last_need_taken_out_leaves_no_empty_list(self):
        b = whole()
        for _ in range(3):
            board.take(b, "left.tofu-out.needs_first.0")
        self.assertNotIn("needs_first", board.get(b, "left.tofu-out"))
        board.take(b, "left.bar.collides_with.0")
        board.settle(b)
        self.assertEqual(board.check(b), [])

    def test_a_picked_lane_keeps_its_number(self):
        b = whole()
        board.put(b, "lanes.1.number", 1)
        with self.assertRaises(board.Refused) as e:
            board.put(b, "lanes.1.number", 9)
        self.assertIn("a lane that was picked keeps its number", str(e.exception))

    def test_a_lane_under_way_that_others_wait_for_is_not_taken_out(self):
        b = whole()
        board.pick(b, "shell", "go", "x")
        board.take(b, "lanes.3")
        self.assertTrue(any("names shell, which is neither" in e for e in board.check(b, numbered=False)))

    def test_a_new_state_drops_what_only_the_old_one_had(self):
        b = whole()
        board.put(b, "lanes.1.state", "running")
        self.assertNotIn("needs", b["lanes"][0])
        board.put(b, "lanes.2.state", "ended")
        self.assertNotIn("waits_for", b["lanes"][1])
        board.put(b, "lanes.2.state", "waiting")
        board.put(b, "lanes.2.waits_for", 1)
        board.put(b, "lanes.2.state", "waiting")
        self.assertEqual(b["lanes"][1]["waits_for"], 1)


class Rule(unittest.TestCase):
    """What follows from the plan, held to what the mock the person picked from says at each step."""

    def cases(self):
        for case in CASES["cases"] + CASES["on_hold"]:
            yield "%s, step %d" % (case["scenario"], case["step"]), case

    def test_all_twelve_scenarios_are_there(self):
        said = [c["scenario"] for c in CASES["cases"]] + [x.rsplit(" ", 1)[0] for c in CASES["cases"] for x in c.get("also", [])]
        self.assertEqual((len(set(said)), len(said)), (12, 38))

    def test_what_follows_at_each_step(self):
        for name, case in self.cases():
            with self.subTest(name):
                b = of_case(case)
                self.assertEqual(board.check(b), [])
                plan = board.work_out(b)
                self.assertEqual(plan["free"], case["free"])
                self.assertEqual([lane["id"] for lane in b["left"]], case["left"])
                self.assertEqual([lane["id"] for lane in plan["can"]], case["can"])
                self.assertEqual(told_by(b["left"], lambda lane: "number" in lane), case["go"])
                self.assertEqual([lane["id"] for lane in plan["go"]], list(case["go"]))
                wait = {}
                for lane in plan["wait"]:
                    key, ties = board.held(b, lane)
                    wait[lane["id"]] = {key: [tie["lane"] for tie in ties]}
                self.assertEqual({k: {x: sorted(y) for x, y in v.items()} for k, v in wait.items()},
                                 {k: {x: sorted(y) for x, y in v.items()} for k, v in case["wait"].items()})

    def test_go_starts_what_is_up_to_the_cut_off_with_the_same_numbers(self):
        for name, case in self.cases():
            with self.subTest(name):
                b = of_case(case)
                if not case["go"]:
                    with self.assertRaises(board.Refused):
                        board.go(b, "go", "x")
                    continue
                board.go(b, "go", "x")
                self.assertEqual(told_by(b["lanes"], lambda lane: lane["id"] not in case["under_way"]), case["go"])
                board.settle(b)
                self.assertEqual(board.check(b), [])

    def test_what_a_page_sends_starts_with_the_numbers_the_page_showed(self):
        sent = 0
        for name, case in self.cases():
            if "page" not in case:
                continue
            with self.subTest(name):
                sent += 1
                b = of_case(case)
                board.go(b, case["page"]["words"], "x")
                started = [lane for lane in b["lanes"] if lane["id"] not in case["under_way"]]
                self.assertEqual({lane["id"]: lane["number"] for lane in started}, case["page"]["go"])
                self.assertEqual([lane["id"] for lane in started if "collides_with" in lane], case["page"].get("anyway", []))
                self.assertEqual(started[0]["picked"]["words"], case["page"]["words"])
                board.settle(b)
                self.assertEqual(board.check(b), [])
        self.assertEqual(sent, 2)

    def test_a_lane_that_ended_takes_no_place_and_keeps_its_number_while_it_is_shown(self):
        b = whole()
        board.put(b, "lanes.1.state", "ended")
        board.settle(b)
        self.assertEqual(board.work_out(b)["free"], 2)
        self.assertEqual(b["left"][0]["number"], 3)

    def test_more_under_way_than_the_dial_leaves_no_place(self):
        b = whole()
        b["dial"]["lanes"] = 1
        self.assertEqual(board.work_out(b)["free"], 0)

    def test_the_order_is_goal_after_goal_as_given_with_no_goal_at_the_end(self):
        b = whole()
        b["goals"].insert(0, {"name": "kit", "issue": {"repo": "pasta", "number": 12}})
        b["left"] = [dict(b["left"][1], id="loose")] + b["left"] + [dict(b["left"][0], id="first", goal="kit"), dict(b["left"][0], id="new")]
        b["left"][0].pop("goal")
        board.settle(b)
        self.assertEqual([lane["id"] for lane in b["left"]], ["first", "shell", "bar", "tofu-out", "new", "loose"])
        self.assertEqual(b["left"][0]["number"], 3)

    def test_a_lane_that_needs_all_the_others_says_so_in_few_words(self):
        b = of_case(CASES["cases"][0])
        self.assertEqual(board.why(b, board.get(b, "left.rel")), "needs the rest of its goal first")
        self.assertEqual(board.why(b, board.get(b, "left.kit")), "needs tofu first")

    def test_the_words_of_go(self):
        for words, want in (("go", ([], None)), ("Go.", ([], None)), ("go all", ([], None)), ("go 1 and 3", ([("1", False), ("3", False)], None)),
                            ("3", ([("3", False)], None)), ("1, 2 and 3", ([("1", False), ("2", False), ("3", False)], None)),
                            ("three at once", (None, 3)), ("Five at once.", (None, 5)), ("2 at once", (None, 2)),
                            ("Six at once.", (None, 6)), ("seven at once", (None, 7)), ("go: rows. Eight at once.", ([("rows", False)], 8)),
                            ("go: rows. One at once.", ([("rows", False)], 1)),
                            ("go: rows, views anyway, 51-lane-numbers. Three at once.",
                             ([("rows", False), ("views", True), ("51-lane-numbers", False)], 3))):
            self.assertEqual(board.read_go(words), want, words)
        for words in ("", ".", "nine at once", "9 at once", "0 at once", "3, and land it too", "2, it is done", "yes", "rows", "go for it now",
                      "one at once. two at once", "go. go", "go: rows,"):
            with self.assertRaises(board.Refused, msg=words):
                board.read_go(words)

    def test_go_by_number_keeps_the_numbers_the_person_read(self):
        b = of_case(next(c for c in CASES["cases"] if c["scenario"] == "The dial" and c["step"] == 2))
        board.go(b, "go 1 and 3", "x")
        self.assertEqual({lane["id"]: lane["number"] for lane in b["lanes"]}, {"rows": 1, "bugs": 3})

    def test_a_question_may_offer_three_goals(self):
        b = whole()
        b["asks"].append({"id": "goal-now", "ask": "You are on no goal. What are you after?",
                          "say": ["fixes now", "icon now", "count now"], "lanes": []})
        self.assertEqual(board.check(b), [])

    def test_a_number_that_no_lane_has_may_have_been_meant_for_the_dial(self):
        for words, said in (("go 5", True), ("5", True), ("go 8", True), ("go 9", False), ("go: gone", False)):
            with self.subTest(words), self.assertRaises(board.Refused) as e:
                board.go(whole(), words, "now")
            self.assertEqual("at once" in str(e.exception), said, str(e.exception))
        with self.assertRaisesRegex(board.Refused, 'is said "five at once"'):
            board.go(whole(), "go 5", "now")

    def test_go_turns_the_dial_first(self):
        b = of_case(CASES["cases"][0])
        board.go(b, "go. Five at once.", "x")
        self.assertEqual(len(b["lanes"]), 5)
        b = of_case(CASES["cases"][0])
        board.go(b, "two at once", "x")
        self.assertEqual((b["dial"], b["lanes"]), ({"lanes": 2}, []))

    def test_go_starts_all_or_nothing(self):
        for words, why in (("go: rows, page, bugs, views. Three at once.", "4 lanes, and 3 places are free with the dial at 3"),
                           ("go: rows, rows. Three at once.", "named twice"), ("go: rows, 1. Three at once.", "named twice"),
                           ("go: rows, gview. Three at once.", "gview would collide with rows"),
                           ("go: names anyway. Three at once.", "needs page (it uses what that one makes) first. That cannot be overruled"),
                           ("go: gone. Three at once.", "gone is no lane that is left"), ("go 4", "4 is no lane that is left, with a number")):
            with self.assertRaises(board.Refused, msg=words) as e:
                board.go(of_case(CASES["cases"][0]), words, "x")
            self.assertIn(why, str(e.exception))


def ready(but=()):
    """A checklist with every line that someone else than the script writes, each holding but those named."""
    return [{"line": line, "holds": line not in but, "says": "what is there"} for line in board.LINES if line != "how"]


def almanac():
    """A board with a goal that is ready for a swarm and one that is manual. Made up."""
    def item(word, title, number, goal="search", **more):
        return dict({"id": word, "repo": "almanac", "title": title, "issues": [{"repo": "almanac", "number": number}], "goal": goal,
                     "steps": [{"name": "start"}, {"name": "review"}, {"name": "fix"}, {"name": "stop for you"}]}, **more)

    b = board.empty()
    b["goals"] = [{"name": "search", "issue": {"repo": "almanac", "number": 12}, "ready": ready()},
                  {"name": "fixes", "issue": {"repo": "almanac", "number": 30}}]
    b["left"] = [
        item("box", "the search box", 14),
        item("dates", "search by date", 15),
        item("marks", "match marks", 16, collides_with=[{"lane": "box", "both": "the list's rows"}]),
        item("speed", "fast with many notes", 17, needs_first=[{"lane": "box", "why": "it measures the box"}]),
        {"id": "almanac-out", "repo": "almanac", "title": "the release of Almanac", "issues": [], "goal": "search",
         "steps": [{"name": "release 0.9.0", "by": "releaser"}], "needs_first": [{"lane": "speed"}, {"lane": "marks"}, {"lane": "dates"}]},
        item("typo", "a typo in the footer", 31, goal="fixes"),
    ]
    b["issues"] = [{"repo": "almanac", "number": n, "title": "x"} for n in (12, 14, 15, 16, 17, 30, 31)]
    board.settle(b)
    return b


class Swarm(unittest.TestCase):
    """A goal that a swarm runs: what the file may say of it, and what follows."""

    def test_what_follows_at_each_step(self):
        for case in CASES["swarm"]:
            with self.subTest("%s, step %d" % (case["scenario"], case["step"])):
                b = of_case(case)
                self.assertEqual(board.check(b), [])
                plan = board.work_out(b)
                self.assertEqual((plan["free"], plan["free_swarm"]), (case["free"], case["free_swarm"]))
                self.assertEqual([lane["id"] for lane in plan["can"]], case["can"])
                self.assertEqual([lane["id"] for lane in plan["auto"]], case["auto"])
                self.assertEqual(told_by(b["left"], lambda lane: "number" in lane), case["go"])
                wait = {lane["id"]: {board.held(b, lane)[0]: sorted(tie["lane"] for tie in board.held(b, lane)[1])} for lane in plan["wait"]}
                self.assertEqual(wait, {k: {x: sorted(y) for x, y in v.items()} for k, v in case["wait"].items()})

    def test_fill_starts_what_a_run_starts_by_itself_and_a_go_what_is_the_persons(self):
        for case in CASES["swarm"]:
            with self.subTest("%s, step %d" % (case["scenario"], case["step"])):
                b = of_case(case)
                new, why_not = board.fill(b, "x")
                self.assertEqual(len(new), len(case["auto"]))
                self.assertEqual(bool(why_not), bool(case["run"]) and not case["auto"])
                started = [lane for lane in b["lanes"] if lane["id"] in case["auto"]]
                self.assertEqual([lane["id"] for lane in sorted(started, key=lambda lane: lane["number"])], case["auto"])
                self.assertTrue(all(board.by_run(lane) for lane in started))
                board.settle(b)
                self.assertEqual(board.check(b), [])
                # What the run started took none of the person's places.
                self.assertEqual(board.work_out(b)["free"], case["free"])
                self.assertEqual(set(told_by(b["left"], lambda lane: "number" in lane)), set(case["go"]))
                self.assertEqual(board.fill(b, "x")[0], [])

    def test_a_board_with_no_run_says_nothing_of_a_swarm(self):
        b = whole()
        plan = board.work_out(b)
        self.assertEqual((plan["swarm"], plan["free_swarm"], plan["auto"]), (0, 0, []))
        self.assertEqual(board.fill(b, "x"), ([], ""))
        self.assertNotIn("swarm", board.summary(b))

    def test_a_run_is_refused_while_a_line_of_the_checklist_is_open(self):
        b = almanac()
        b["goals"][0]["ready"] = ready(but=("decided",))
        with self.assertRaises(board.Refused) as e:
            board.start_run(b, "search", "the end", "x")
        self.assertIn("Decided ahead: what is there", "\n".join(e.exception.lines))
        del b["goals"][0]["ready"]
        with self.assertRaises(board.Refused) as e:
            board.start_run(b, "search", "the end", "x")
        self.assertEqual(len([line for line in e.exception.lines if "nobody has looked" in line]), 6)
        self.assertNotIn("run", b["goals"][0])

    def test_a_run_needs_the_persons_word_on_what_they_see(self):
        b = almanac()
        with self.assertRaises(board.Refused) as e:
            board.start_run(b, "search", "run the search goal", "x")
        self.assertIn("each item, or only the end", e.exception.lines[0])
        with self.assertRaises(board.Refused):
            board.start_run(b, "fixes", "the end", "x")
        with self.assertRaises(board.Refused):
            board.start_run(b, "nothing", "the end", "x")

    def test_a_run_writes_what_the_person_said_and_the_steps_that_follow(self):
        b = almanac()
        said = board.start_run(b, "search", "Run search, the end, and at match marks. Releases included", "2026-12-25 21:10")
        goal = b["goals"][0]
        self.assertEqual((goal["run"], goal["stops"], goal["stops_at"], goal["included"], goal["since"]),
                         ("swarm", "the end", ["marks"], "releases", "2026-12-25 21:10"))
        self.assertEqual(goal["ready"][-1], {"line": "how", "holds": True, "says": "only the end, and a stop at marks, releases"})
        self.assertIn("runs as a swarm from now on", said)
        steps = {lane["id"]: [step["name"] for step in lane["steps"]] for lane in b["left"]}
        self.assertEqual(steps["box"], list(board.THE_END))
        self.assertEqual(steps["marks"], list(board.EACH_ITEM))
        self.assertEqual(steps["almanac-out"], ["release 0.9.0"])
        self.assertEqual(steps["typo"], list(board.EACH_ITEM))
        board.settle(b)
        self.assertEqual(board.check(b), [])
        plan = board.work_out(b)
        self.assertEqual([lane["id"] for lane in plan["auto"]], ["box", "dates"])
        self.assertEqual([lane["id"] for lane in plan["go"]], ["typo"])

    def test_the_words_of_a_run(self):
        b = almanac()
        goal = b["goals"][0]
        for words, want in (("each item", ("each item", [], None)), ("show me each item", ("each item", [], None)),
                            ("run search, only the end", ("the end", [], None)), ("the end, with the release included", ("the end", [], "releases")),
                            ("the end; releases and installs", ("the end", [], "releases and installs")),
                            ("the end, and at the box, at dates", ("the end", ["box", "dates"], None)),
                            ("the end, and at match marks", ("the end", ["marks"], None)),
                            ("the end, and at Fast with many notes", ("the end", ["speed"], None)),
                            ("only the end from now on", ("the end", [], None)), ("landing only", (None, [], "landing only"))):
            self.assertEqual(board.read_run(b, goal, words), want, words)
        for words in ("the end, and at the moon", "as fast as you can"):
            with self.assertRaises(board.Refused):
                board.read_run(b, goal, words)

    def test_a_run_is_changed_for_the_lanes_that_start_from_now_on(self):
        b = almanac()
        board.start_run(b, "search", "the end", "x")
        board.fill(b, "x")
        said = board.start_run(b, "search", "show me each item from now on", "y")
        self.assertIn("changed for the lanes that start from now on", said)
        self.assertEqual((b["goals"][0]["stops"], b["goals"][0]["since"]), ("each item", "x"))
        self.assertEqual([step["name"] for step in b["lanes"][0]["steps"]], list(board.THE_END))
        self.assertEqual([step["name"] for step in board.get(b, "left.marks")["steps"]], list(board.EACH_ITEM))
        with self.assertRaises(board.Refused):
            board.start_run(b, "search", "run search", "z")

    def test_hold_and_go_on(self):
        b = almanac()
        with self.assertRaises(board.Refused):
            board.hold(b, "search", True)
        board.start_run(b, "search", "the end", "x")
        self.assertIn("nothing new starts", board.hold(b, "search", True))
        self.assertEqual(board.work_out(b)["auto"], [])
        self.assertEqual(board.fill(b, "x")[0], [])
        self.assertIn("held", board.fill(b, "x")[1])
        board.settle(b)
        self.assertEqual(board.check(b), [])
        self.assertTrue(board.hold(b, "search", True).startswith("Nothing changed"))
        self.assertIn("filled again", board.hold(b, "search", False))
        self.assertNotIn("held", b["goals"][0])
        self.assertTrue(board.hold(b, "search", False).startswith("Nothing changed"))
        self.assertEqual(len(board.fill(b, "x")[0]), 2)

    def test_taking_a_goal_back_makes_it_manual_and_tells_the_lanes_that_would_have_landed(self):
        b = almanac()
        board.start_run(b, "search", "the end", "x")
        board.fill(b, "x")
        b["lanes"][0]["terminal"] = "t9"
        b["lanes"][1]["steps"][-1]["done"] = True
        said = board.take_back(b, "search")
        self.assertIn("lane 1 (t9)", said)
        self.assertNotIn("lane 2", said)
        self.assertEqual([k for k in b["goals"][0] if k in ("run",) + board.OF_A_RUN], [])
        self.assertEqual([line["line"] for line in b["goals"][0]["ready"]], [line for line in board.LINES if line != "how"])
        self.assertEqual(b["lanes"][0]["steps"][-1]["name"], "stop for you")
        self.assertEqual(b["lanes"][1]["steps"][-1]["name"], "land")
        self.assertEqual([step["name"] for step in board.get(b, "left.speed")["steps"]], list(board.EACH_ITEM))
        board.settle(b)
        self.assertEqual(board.check(b), [])
        plan = board.work_out(b)
        # What the run started is the person's now: each takes one of their places, and nothing starts by itself.
        self.assertEqual((plan["free"], plan["swarm"], plan["auto"]), (1, 0, []))
        self.assertEqual([board.by_run(lane) for lane in b["lanes"]], [False, False])
        with self.assertRaises(board.Refused):
            board.take_back(b, "search")

    def test_an_issue_that_comes_later_is_not_started_until_it_is_taken_in(self):
        b = almanac()
        board.start_run(b, "search", "the end", "x")
        lane = {"id": "phone", "repo": "almanac", "title": "search on a phone", "issues": [{"repo": "almanac", "number": 19}], "goal": "search",
                "steps": [{"name": "start"}, {"name": "stop for you"}]}
        b["issues"].append({"repo": "almanac", "number": 19, "title": "x"})
        b["left"].insert(0, lane)
        self.assertIn("python board.py in phone", board.came_in(b, lane))
        self.assertIs(lane["later"], True)
        self.assertEqual(board.came_in(b, lane), "")
        board.settle(b)
        self.assertEqual(board.check(b), [])
        plan = board.work_out(b)
        self.assertNotIn("phone", [x["id"] for x in plan["auto"] + plan["go"]])
        self.assertIn("take it in", board.all_left(b))
        self.assertIn("in the run of search", board.take_in(b, "phone"))
        self.assertEqual([step["name"] for step in lane["steps"]], list(board.THE_END))
        self.assertEqual(board.work_out(b)["auto"][0]["id"], "phone")
        with self.assertRaises(board.Refused):
            board.take_in(b, "phone")
        # Under a manual goal nothing comes later.
        other = dict(lane, id="footer", goal="fixes")
        self.assertEqual(board.came_in(b, other), "")
        self.assertNotIn("later", other)

    def test_past_the_line_on_the_week_nothing_starts_by_itself(self):
        b = almanac()
        board.start_run(b, "search", "the end", "x")
        self.assertEqual(board.fill(b, "x", week=70), ([], "the week is at 70%, and nothing new starts past 70%"))
        b["dial"]["week"] = 80
        self.assertEqual(len(board.fill(b, "x", week=79)[0]), 2)
        # The person's own "go" still starts a lane.
        board.settle(b)
        board.go(b, "go", "x")
        self.assertEqual([lane["id"] for lane in b["lanes"]], ["box", "dates", "typo"])

    def test_the_words_that_turn_what_a_swarm_may_take(self):
        b = almanac()
        board.go(b, "Two for the swarm", "x")
        board.go(b, "stop at 80%. four for the swarm", "x")
        self.assertEqual(b["dial"], {"lanes": 3, "swarm": 4, "week": 80})
        board.go(b, "nothing new past 65 %", "x")
        self.assertEqual(b["dial"]["week"], 65)
        self.assertEqual(b["lanes"], [])
        board.go(b, "go. One for the swarm", "x")
        self.assertEqual(([lane["id"] for lane in b["lanes"]], b["dial"]["swarm"]), (["box", "dates", "typo"], 1))
        board.go(b, "Eight for the swarm", "x")
        self.assertEqual(b["dial"]["swarm"], 8)
        with self.assertRaisesRegex(board.Refused, "a swarm runs from one to eight lanes at once"):
            board.go(almanac(), "nine for the swarm", "x")
        for words in ("0 for the swarm", "stop at 0%", "stop at 140%"):
            with self.assertRaises(board.Refused):
                board.go(almanac(), words, "x")

    def test_a_run_at_its_end_gets_its_walkthrough_once(self):
        b = almanac()
        b["left"] = [lane for lane in b["left"] if lane["id"] in ("box", "typo")]
        board.start_run(b, "search", "the end", "x")
        self.assertEqual(board.walk_due(b), [])
        self.assertEqual(board.fill(b, "x")[0], [1])
        self.assertEqual(board.fill(b, "x")[0], [])
        for step in b["lanes"][0]["steps"]:
            step["done"] = True
        b["lanes"][0]["state"] = "ended"
        board.gather(b)
        self.assertEqual(b["goals"][0]["landed"], [{"repo": "almanac", "number": 14}])
        board.gather(b)
        self.assertEqual(len(b["goals"][0]["landed"]), 1)
        self.assertEqual(board.fill(b, "x", week=99)[0], [])
        self.assertEqual(board.fill(b, "x", settings=models.START)[0], [2])
        walk = b["lanes"][-1]
        self.assertEqual((walk["id"], walk["title"], walk["issues"], walk["steps"], walk["picked"]["by"], walk["state"]),
                         ("walk-search", "the walkthrough of the search goal", [{"repo": "almanac", "number": 12}],
                          [{"name": "walk through", "done": False, "by": "walker"}], "run", "running"))
        self.assertEqual(walk["runs"], dict(models.START["kinds"]["reviewer"], by="always"))
        self.assertIs(b["goals"][0]["walked"], True)
        board.settle(b)
        self.assertEqual(board.check(b), [])
        self.assertEqual(board.fill(b, "x")[0], [])
        # "Not yet": what is missing is filed, comes later, and is taken in. Once it is done, another follows.
        walk["state"] = "ended"
        walk["steps"][0]["done"] = True
        lane = {"id": "phone", "repo": "almanac", "title": "search on a phone", "issues": [{"repo": "almanac", "number": 14}], "goal": "search",
                "steps": [{"name": "start"}, {"name": "stop for you"}]}
        b["left"].insert(0, lane)
        board.came_in(b, lane)
        self.assertEqual(board.fill(b, "x")[0], [])
        board.take_in(b, "phone")
        self.assertNotIn("walked", b["goals"][0])
        self.assertEqual(board.fill(b, "x")[0], [3])
        self.assertEqual(b["lanes"][-1]["id"], "phone")
        b["lanes"][-1]["state"] = "ended"
        self.assertEqual(board.fill(b, "x")[0], [4])
        # The row of the first one stays until it is taken out, as any lane's that ended.
        self.assertEqual([lane["id"] for lane in b["lanes"]], ["box", "walk-search", "phone", "walk-search-2"])
        board.settle(b)
        self.assertEqual(board.check(b), [])

    def test_a_run_that_is_held_or_has_a_lane_waiting_for_go_gets_no_walkthrough(self):
        b = almanac()
        b["left"] = [lane for lane in b["left"] if lane["id"] == "almanac-out"]
        del b["left"][0]["needs_first"]
        board.start_run(b, "search", "the end", "x")
        # The release is not included: it waits for "go", and the plan is not done.
        self.assertEqual(board.fill(b, "x")[0], [])
        b["left"] = []
        board.hold(b, "search", True)
        self.assertEqual(board.fill(b, "x")[0], [])
        board.hold(b, "search", False)
        b["dial"]["swarm"] = 1
        self.assertEqual(board.fill(b, "x")[0], [1])

    def test_what_the_file_may_say_of_a_run(self):
        def errs(change):
            b = almanac()
            board.start_run(b, "search", "the end, and at marks", "x")
            board.fill(b, "x")
            board.settle(b)
            change(b)
            return board.check(b)

        self.assertEqual(errs(lambda b: None), [])
        for change, word in (
                (lambda b: b["goals"][0].update(run="hive"), "goals.search.run"),
                (lambda b: b["goals"][0].update(stops="never"), "goals.search.stops"),
                (lambda b: b["goals"][0].pop("included"), "says included"),
                (lambda b: b["goals"][0].update(held=False), "goals.search.held"),
                (lambda b: b["goals"][0].update(stops_at=[]), "goals.search.stops_at"),
                (lambda b: b["goals"][0].update(stops_at=["Match Marks"]), "goals.search.stops_at.0"),
                (lambda b: b["goals"][1].update(stops="the end"), "this one is manual"),
                (lambda b: b["goals"][0]["ready"].append({"line": "plan", "holds": True, "says": "x"}), "plan is there twice"),
                (lambda b: b["goals"][0]["ready"][0].update(line="mood"), "ready.0.line"),
                (lambda b: b["goals"][0]["ready"][0].update(holds="yes"), "ready.0.holds"),
                (lambda b: b["goals"][0].update(landed=[{"repo": "almanac", "number": 99}]), "almanac #99"),
                (lambda b: b["dial"].update(swarm=0), "dial.swarm"),
                (lambda b: b["dial"].update(week=0), "dial.week"),
                (lambda b: b["lanes"][0]["picked"].update(by="me"), "picked.by"),
                (lambda b: b["lanes"][0].update(again=0), "again"),
                (lambda b: b["left"][0].update(later=False), "later")):
            said = "\n".join(errs(change))
            self.assertIn(word, said)
        self.assertEqual(errs(lambda b: b["goals"][0].update(landed=[{"repo": "almanac", "number": 14}])), [])
        self.assertEqual(errs(lambda b: b["lanes"][0].update(again=1)), [])

    def test_what_a_run_would_be_changes_nothing(self):
        b = almanac()
        before = copy.deepcopy(b)
        lines = "\n".join(board.would(b, "search", "the end, and at marks", week=12))
        self.assertEqual(b, before)
        self.assertIn("only the end, and a stop at marks, landing only", lines)
        self.assertIn("Ready: yes.", lines)
        self.assertIn("box (almanac): the search box. start → review by another → fix → land. starts by itself", lines)
        self.assertIn("marks (almanac): match marks. start → review → fix → stop for you. would collide with box", lines)
        self.assertNotIn("and not beside", lines)
        # One that needs another first says what it would collide with too.
        board.get(b, "left.marks")["needs_first"] = [{"lane": "dates"}]
        self.assertIn("needs dates first, and not beside box: they would collide", "\n".join(board.would(b, "search", "the end")))
        self.assertIn("two at once for the swarm, and nothing new once 70% of the week are used, which is at 12% now", lines)
        self.assertIn("Not by itself, each waits for the person's word: almanac-out.", lines)
        b["goals"][0]["ready"] = ready(but=("done-when",))
        lines = "\n".join(board.would(b, "search", ""))
        self.assertIn("Not ready. Open on its checklist:\n  Done when: what is there", lines)
        self.assertIn("what the person sees is not said yet", lines)


class Upgrade(unittest.TestCase):
    """A file of an older form, met by a planner of this one."""

    def test_what_was_on_offer_is_what_is_left(self):
        b = second()
        self.assertEqual(board.upgrade(b), {"picked": {}, "left": {"tofu-8": 3}, "go": ["tofu-8"]})
        board.settle(b)
        self.assertEqual(board.check(b), [])
        self.assertEqual([(lane["number"], lane["id"]) for lane in b["lanes"] + b["left"]],
                         [(1, "street-12"), (2, "installs-from-main"), (3, "tofu-8")])
        self.assertEqual((b["dial"], b["goals"]), ({"lanes": 3}, []))
        self.assertEqual(b["left"][0]["steps"], second()["offers"][0]["steps"])
        for part in ("asks", "waits", "could", "told", "notes", "issues", "plan"):
            self.assertEqual(b[part], second()[part], part)

    def test_what_named_a_lane_on_offer_by_its_number_names_it_otherwise(self):
        b = second()
        b["offers"][0]["steps"][0]["after"] = 1
        b["offers"] += [{"number": 4, "repo": "tofu", "title": "the release", "issues": [{"repo": "tofu", "number": 8}], "why": "x", "recommended": False,
                         "steps": [{"name": "release", "after": 3}, {"name": "install", "after": 3}]},
                        {"number": 5, "repo": "tofu", "title": "the demo", "issues": [], "why": "x", "recommended": False,
                         "steps": [{"name": "start", "after": "once 0.9.0 is out"}]}]
        b["lanes"][1]["waits_for"] = 3
        b["asks"][0]["lanes"] = [2, 3]
        b["notes"][0]["lane"] = 3
        b["plan"] = ["Lane 3 first, then lane 4, and lane 1."]
        board.upgrade(b)
        board.settle(b)
        # The release had the item's issue there. An issue stands in one lane now, so the planner takes it out.
        self.assertEqual(board.check(b), ["left.tofu-8 and left.tofu-8-2 both have tofu #8: an issue is worked on in one lane. Take it out of one of them"])
        b["left"][1]["issues"] = []
        self.assertEqual(board.check(b), [])
        self.assertEqual(b["left"][0]["needs_first"], [{"lane": "street-12"}])
        self.assertEqual(b["left"][1]["id"], "tofu-8-2")
        self.assertEqual(b["left"][1]["needs_first"], [{"lane": "tofu-8"}])
        self.assertEqual(b["left"][1]["steps"], [{"name": "release"}, {"name": "install", "after": 'the lane "the shell bug"'}])
        self.assertEqual(b["left"][2]["needs_first"], [{"what": "once 0.9.0 is out"}])
        self.assertEqual(b["lanes"][1]["waits_for"], 'the lane "the shell bug"')
        self.assertEqual(b["asks"][0]["lanes"], [2, "tofu-8"])
        self.assertNotIn("lane", b["notes"][0])
        self.assertEqual(b["plan"], ['The lane "the shell bug" first, then the lane "the release", and lane 1.'])

    def test_letters_become_numbers_everywhere(self):
        b = lettered()
        self.assertEqual(board.upgrade(b), {"picked": {"A": 1, "B": 2}, "left": {"tofu-8": "C"}, "go": ["tofu-8"]})
        board.settle(b)
        self.assertEqual(board.check(b), [])
        want = second()
        board.upgrade(want)
        board.settle(want)
        self.assertEqual([l["number"] for l in b["lanes"] + b["left"]], [1, 2, 3])
        # What the person said is what they said.
        self.assertEqual(b["lanes"][0]["picked"]["words"], "A and B")
        for lane in b["lanes"] + want["lanes"]:
            lane.pop("picked")
        for part in ("lanes", "left", "asks", "waits", "could", "told"):
            self.assertEqual(b[part], want[part], part)
        self.assertEqual((b["notes"], b["goals"]), ([], []))
        # The goal's own issue was named by the goals alone.
        self.assertEqual([(i["repo"], i["number"]) for i in b["issues"]], [("street", 12), ("tofu", 8), ("street", 9)])

    def test_a_goals_issue_that_a_lane_names_too_is_kept(self):
        b = lettered()
        b["offers"][0]["issues"].append({"repo": "pasta", "number": 12})
        board.upgrade(b)
        self.assertIn({"repo": "pasta", "number": 12, "title": "the search goal"}, b["issues"])
        self.assertEqual(board.check(b, numbered=False), [])

    def test_two_letters_and_what_only_the_old_form_had(self):
        b = lettered()
        b["last_letter"] = "DB"
        b["lanes"][0]["letter"], b["lanes"][1]["letter"], b["offers"][0]["letter"] = "CW", "CY", "DB"
        b["lanes"][1]["waits_for"] = b["lanes"][1]["steps"][1]["after"] = "CW"
        b["lanes"][1]["note"] = "after lane CW, not lane ZZ"
        b["offers"][0]["from"] = "the review of Tofu"
        b["offers"][0]["steps"][1]["after"] = "once lane CW is out"
        b["asks"][0].update(lanes=["CY"], say=["wait for lane CW", "leave it out"])
        b["waits"][0]["lane"] = "CW"
        b["could"].append({"id": "x", "about": "Tofu", "text": "its bar is tall, by lane DB"})
        self.assertEqual(board.upgrade(b), {"picked": {"CW": 1, "CY": 2}, "left": {"tofu-8": "DB"}, "go": ["tofu-8"]})
        self.assertEqual(board.check(b, numbered=False), [])
        self.assertEqual(b["lanes"][1]["note"], "after lane 1, not lane ZZ")
        self.assertEqual(b["asks"][0]["say"], ["wait for lane 1", "leave it out"])
        self.assertEqual(b["left"][0]["steps"][1]["after"], "once lane 1 is out")
        self.assertEqual(len(b["could"]), 1)
        self.assertEqual(b["plan"][-1], 'To sort: Tofu: its bar is tall, by the lane "the shell bug"')

    def test_a_board_of_this_version_is_left_as_it_is(self):
        b = whole()
        self.assertIsNone(board.upgrade(b))
        self.assertEqual(b, whole())

    def test_a_broken_one_does_not_crash(self):
        for b in ({"version": 1}, {"version": 1, "lanes": 3, "offers": [1], "could": "x", "plan": 2},
                  {"version": 1, "lanes": [{"letter": ["A"], "steps": "x"}], "asks": [{"lanes": 1, "say": 2}]},
                  {"version": 2}, {"version": 2, "lanes": 3, "offers": [1, {"number": [], "steps": [{"after": []}]}], "asks": [{"lanes": [[]]}], "plan": 2},
                  {"version": 3, "left": [{"id": [], "goal": [], "needs_first": [{"lane": []}, 2], "collides_with": 3}], "goals": [1, {"name": []}], "lanes": [{"id": {}}]}):
            board.upgrade(b)
            self.assertTrue(board.check(b))


class Values(unittest.TestCase):
    def test_json_is_json_and_anything_else_is_text(self):
        none = lambda: ""
        self.assertIs(board.value_of("true", none), True)
        self.assertEqual(board.value_of("3", none), 3)
        self.assertEqual(board.value_of("ended", none), "ended")
        self.assertEqual(board.value_of("at the review: a finding", none), "at the review: a finding")
        self.assertEqual(board.value_of('{"a": 1}', none), {"a": 1})

    def test_a_value_after_an_equals_sign_is_text(self):
        none = lambda: ""
        self.assertEqual(board.value_of("=12", none), "12")
        self.assertEqual(board.value_of("=true", none), "true")
        self.assertEqual(board.value_of("=@someone said so", none), "@someone said so")
        self.assertEqual(board.value_of("==", none), "=")

    def test_a_file_that_is_not_there_is_refused(self):
        with self.assertRaises(board.Refused) as e:
            board.value_of("@someone said so", lambda: "")
        self.assertIn("=@someone said so", str(e.exception))

    def test_a_value_from_the_input(self):
        self.assertEqual(board.value_of("-", lambda: '{"a": "é"}\n'), {"a": "é"})
        self.assertEqual(board.value_of("-", lambda: "plain words\n"), "plain words")
        with self.assertRaises(board.Refused):
            board.value_of("-", lambda: '{"a": 1')

    def test_a_value_from_a_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "lane.json"
            p.write_bytes('{"title": "the café"}'.encode("utf-8"))
            self.assertEqual(board.value_of("@" + str(p), lambda: ""), {"title": "the café"})


class OnDisk(unittest.TestCase):
    """A board file and the settings beside it, both of its own, and a way to run a command on them."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "dev" / "board.json"
        env = patch.dict(os.environ, {"DEV_BOARD": str(self.path), "HC_TERMINAL_ID": "t5",
                                      "DEV_MODELS": str(Path(self.dir.name) / "models" / "models.json")})
        env.start()
        self.addCleanup(env.stop)

    def run_it(self, *argv, stdin=""):
        out = io.BytesIO()
        with patch.object(board.sys, "stdout", type("O", (), {"buffer": out})()):
            status = board.main(list(argv), stdin=lambda: stdin)
        return status, out.getvalue().decode("utf-8")

    def read(self):
        return json.loads(self.path.read_bytes().decode("utf-8"))


class GoalNames(OnDisk):
    """A goal is found and run whatever its short name looks like, and one goal's fault is its own."""

    def ok(self, *argv, **more):
        status, said = self.run_it(*argv, **more)
        self.assertEqual(status, 0, said)
        return said

    def begin(self, change):
        b = almanac()
        b.pop("version")
        change(b)
        self.ok("write", stdin=json.dumps(b))

    def ids(self):
        return [lane["id"] for lane in self.read()["lanes"]]

    def two_goals(self):
        """Two goals with nothing left but an item each, both run by a swarm: "match day", then "other"."""
        def change(b):
            b["goals"] = [{"name": "match day", "issue": {"repo": "almanac", "number": 12}, "ready": ready()},
                          {"name": "other", "issue": {"repo": "almanac", "number": 30}, "ready": ready()}]
            b["left"] = [dict(b["left"][0], goal="match day"), dict(b["left"][-1], goal="other")]
        self.begin(change)
        self.ok("run", "match day", "the end")
        self.ok("run", "other", "the end")

    def test_a_goal_with_a_two_word_name_gets_its_walkthrough(self):
        def two_words(b):
            b["goals"][0]["name"] = "match day"
            b["left"] = [dict(b["left"][0], goal="match day")]
        self.begin(two_words)
        self.ok("run", "match day", "the end")
        self.ok("fill")
        self.ok("set", "lanes.1.state", "ended")
        self.ok("fill")
        self.assertEqual(self.ids(), ["box", "walk-match-day"])
        self.assertEqual(self.read()["lanes"][1]["goal"], "match day")
        # Taken back and held by the same name, whatever its capitals and spaces.
        self.ok("hold", "Match  Day")
        self.ok("back", "match day")

    def test_a_walkthroughs_id_is_the_word_of_the_goals_branch(self):
        import branches
        for name in ("search", "match day", "Match Day", "v2.0 & more", "all"):
            word = board.walk_id(board.empty(), {"name": name, "issue": {"repo": "almanac", "number": 12}})
            self.assertEqual(word, "walk-" + branches.branch_name(name)[len(branches.GOAL):])
            self.assertRegex(word, board.LANE_ID)
        # A name with no letter or digit of that kind has no word: the goal's issue stands in for it.
        self.assertEqual(board.walk_id(board.empty(), {"name": "\u65e5\u672c", "issue": {"repo": "almanac", "number": 12}}), "walk-12")

    def test_two_goals_whose_names_give_the_same_word_get_a_lane_each(self):
        def same_word(b):
            b["goals"] = [{"name": name, "issue": {"repo": "almanac", "number": n}, "ready": ready()} for name, n in (("match day", 12), ("match-day", 30))]
            b["left"] = []
        self.begin(same_word)
        self.ok("run", "match day", "the end")
        self.ok("run", "match-day", "the end")
        self.ok("fill")
        self.assertEqual([(lane["id"], lane["goal"]) for lane in self.read()["lanes"]], [("walk-match-day", "match day"), ("walk-match-day-2", "match-day")])

    def test_a_goal_that_cannot_be_filled_is_left_out_and_said_and_the_others_start(self):
        self.two_goals()
        self.ok("set", "dial.swarm", "1")
        self.ok("fill")
        self.ok("set", "lanes.1.state", "ended")
        # One place, and the goal that stands first takes it for a lane that the check refuses.
        with patch.object(board, "walk_id", lambda b, goal: "walk-match day"):
            self.ok("fill")
            self.assertEqual(self.ids(), ["box", "typo"])
            self.ok("set", "lanes.2.state", "ended", "dial.swarm", "2")
            was = self.read()
            said = self.ok("fill")
            self.assertIn("Left out, the match day goal: lanes.3.id: must be a word", said)
            self.assertIn("Left out, the other goal: ", said)
            self.assertIn("Nothing started by itself", said)
            self.assertEqual(self.read(), was)
        said = self.ok("fill")
        self.assertNotIn("Left out", said)
        self.assertEqual(self.ids(), ["box", "typo", "walk-match-day", "walk-other"])

    def test_a_lane_that_cannot_start_leaves_out_its_goal_alone(self):
        self.two_goals()
        start = board._start

        def not_box(b, lane, *more, **named):
            start(b, lane, *more, **named)
            if lane["id"] == "box":
                raise board.Refused(["box is of no use"])
        with patch.object(board, "_start", not_box):
            said = self.ok("fill")
        self.assertIn("Left out, the match day goal: box is of no use\n", said)
        b = self.read()
        self.assertEqual(([lane["id"] for lane in b["lanes"]], [lane["id"] for lane in b["left"]]), (["typo"], ["box"]))

    def test_a_second_walkthrough_while_something_names_the_first(self):
        self.begin(lambda b: b.update(left=b["left"][:1]))
        self.ok("run", "search", "the end")
        self.ok("fill")
        self.ok("set", "lanes.1.state", "ended")
        self.ok("fill")                                     # lane 2 is the walkthrough
        self.ok("set", "lanes.2.state", "stopped", "lanes.2.needs", "its answer")
        self.ok("add", "waits", json.dumps({"terminal": "t8", "space": "almanac", "tab": "walk-search", "lane": 2,
                                            "issues": [], "story": "the goal is built", "ask": "is it reached?"}))
        self.ok("add", "issues", '{"repo": "almanac", "number": 40, "title": "x"}')
        self.ok("add", "left", json.dumps(dict(almanac()["left"][0], id="phone", issues=[{"repo": "almanac", "number": 40}])))
        self.ok("in", "phone")
        self.ok("set", "lanes.2.state", "ended")
        self.ok("fill")
        self.ok("set", "lanes.3.state", "ended")
        self.ok("fill")
        self.assertEqual(self.ids(), ["box", "walk-search", "phone", "walk-search-2"])
        self.assertEqual(self.read()["lanes"][1]["state"], "ended")

    def test_a_goal_is_found_whatever_the_capitals(self):
        def capital(b):
            b["goals"][0]["name"] = "Search"
            b["left"] = [dict(b["left"][0], goal="Search")]
        self.begin(capital)
        self.ok("would", "search")
        self.ok("run", "search", "the end")
        self.ok("hold", "Search")
        self.ok("on", "SEARCH")
        self.ok("fill")
        self.assertEqual(self.ids(), ["box"])
        status, said = self.run_it("hold", "searches")
        self.assertEqual(status, 1)
        self.assertIn("searches is no goal that is now: Search, fixes", said)

    def test_two_goals_that_only_capitals_tell_apart_are_named_as_they_are_written(self):
        b = almanac()
        b["goals"][0]["name"], b["goals"][1]["name"] = "Search", "search"
        self.assertEqual([board._goal(b, name)["issue"]["number"] for name in ("Search", "search")], [12, 30])
        with self.assertRaises(board.Refused):
            board._goal(b, "SEARCH")


class Commands(OnDisk):
    def test_write_makes_the_file_and_its_folder_and_stamps_it(self):
        status, said = self.run_it("write", stdin=json.dumps(whole()))
        self.assertEqual(status, 0, said)
        b = self.read()
        self.assertEqual(b["planner"], "t5")
        self.assertRegex(b["written"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertIn("2 lanes: 1 stopped, 2 waiting", said)
        self.assertIn('3 at once, 1 free · "go" starts 3 shell (Opus high, hard) · 2 have to wait', said)
        self.assertIn("1 session waits: lane 1", said)
        self.assertIn("2 only to know", said)
        b = whole()
        b["waits"][0].pop("lane")
        self.assertIn("1 session waits: street #12", self.run_it("write", stdin=json.dumps(b))[1])
        b["waits"][0]["issues"] = []
        self.assertIn("1 session waits: 12-upload-page", self.run_it("write", stdin=json.dumps(b))[1])

    def test_write_fills_in_the_lists_that_were_left_out(self):
        status, said = self.run_it("write", stdin='{"plan": ["Start Tofu next."]}')
        self.assertEqual(status, 0, said)
        self.assertEqual(self.read()["lanes"], [])

    def test_a_first_add_starts_from_an_empty_board(self):
        status, said = self.run_it("add", "plan", "Start Tofu next.")
        self.assertEqual(status, 0, said)
        self.assertEqual(self.read()["plan"], ["Start Tofu next."])

    def test_a_change_that_fails_the_check_leaves_the_file_as_it_was(self):
        self.run_it("write", stdin=json.dumps(whole()))
        before = self.path.read_bytes()
        status, said = self.run_it("set", "lanes.2.state", "sleeping")
        self.assertEqual(status, 1)
        self.assertIn("the file is as it was", said)
        self.assertIn("lanes.2.state: must be one of", said)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["board.json"])

    def test_several_sets_are_one_change(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("set", "lanes.2.state", "stopped", "lanes.2.needs", "its releaser could not be opened")
        self.assertEqual(status, 0, said)
        lane = self.read()["lanes"][1]
        self.assertEqual((lane["state"], lane["needs"]), ("stopped", "its releaser could not be opened"))
        self.assertNotIn("waits_for", lane)
        before = self.path.read_bytes()
        status, said = self.run_it("set", "lanes.1.steps.1.done", "true", "lanes.1.state", "nonsense")
        self.assertEqual(status, 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_pick_as_a_command(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("pick", "3", "go")
        self.assertEqual(status, 0, said)
        self.assertIn("Lane 3 is shell: the shell bug (start → review → fix → stop for you). On Opus high, hard\n", said)
        b = self.read()
        self.assertEqual([l["number"] for l in b["lanes"]], [1, 2, 3])
        self.assertRegex(b["lanes"][2]["picked"]["at"], r"^\d{4}-\d\d-\d\d \d\d:\d\d$")
        self.assertEqual(self.run_it("pick", "3", "go")[0], 1)

    def test_go_as_a_command(self):
        self.run_it("write", stdin=json.dumps(whole()))
        before = self.path.read_bytes()
        status, said = self.run_it("go", "go: shell, bar. Five at once.")
        self.assertEqual(status, 1)
        self.assertIn("bar would collide with shell", said)
        self.assertEqual(self.path.read_bytes(), before)
        status, said = self.run_it("go", "go: shell, bar anyway. Five at once.")
        self.assertEqual(status, 0, said)
        self.assertIn("Lane 3 is shell", said)
        self.assertIn("Lane 4 is bar", said)
        self.assertIn("5 at once, 1 free · 1 has to wait · nothing can start", said)
        self.assertEqual(self.read()["dial"], {"lanes": 5})
        self.assertIn("4 at once, no place free", self.run_it("go", "four at once")[1])

    def test_left_as_a_command(self):
        self.run_it("write", stdin=json.dumps(whole()))
        before = self.path.read_bytes()
        status, said = self.run_it("left")
        self.assertEqual(status, 0, said)
        self.assertEqual(said.splitlines()[1:], [
            'shell (paste, tofu): the shell bug. lane 3, "go" starts it. On Opus high, hard',
            "bar (paste, tofu): the bar on a phone. would collide with shell: both change the shell. On Opus medium, usual",
            "tofu-out (paste, tofu): the release of Tofu. needs shell, bar and a quiet evening (it restarts every app) first. On Sonnet high, always"])
        self.run_it("set", "dial.lanes", "5", "left.bar.collides_with.0.anyway", "true")
        self.assertIn('bar (paste, tofu): the bar on a phone. lane 4, "go" starts it, beside shell anyway', self.run_it("left")[1])
        self.run_it("write", stdin="{}")
        self.assertIn("Nothing is left.", self.run_it("left")[1])
        self.assertNotEqual(before, self.path.read_bytes())

    def test_the_script_gives_every_number(self):
        self.run_it("write", stdin=json.dumps(whole()))
        lane = {"id": "phone", "repo": "street", "title": "the phone page", "issues": [], "steps": [{"name": "start", "done": False, "by": "session"}],
                "state": "running", "picked": {"at": "x", "words": "start street 9"}}
        status, said = self.run_it("add", "lanes", "-", stdin=json.dumps(lane))
        self.assertEqual(status, 0, said)
        # It takes the place, and what was on offer has no number any more.
        self.assertEqual([(l["number"], l["id"]) for l in self.read()["lanes"]], [(1, "upload"), (2, "installs"), (3, "phone")])
        self.assertNotIn("number", self.read()["left"][0])
        self.run_it("set", "dial.lanes", "5")
        self.assertEqual(self.read()["left"][0]["number"], 4)
        # One that is given for a lane that is left is the script's to put right.
        self.run_it("set", "left.bar.number", "1")
        self.assertNotIn("number", self.read()["left"][1])

    def test_a_goal_goes_with_its_lanes_in_one_change(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("set", "goals", "[]")
        self.assertEqual(status, 1)
        self.assertIn("paste is not in goals", said)
        status, said = self.run_it("set", "asks", "[]", "goals", "[]", "left", "[]")
        self.assertEqual(status, 0, said)

    def test_many_sets_in_one_call(self):
        self.run_it("write", stdin=json.dumps(whole()))
        args = ["plan.0", "=again"] * 60
        self.assertEqual(self.run_it("set", *args)[0], 0)

    def test_a_file_held_open_is_tried_again_then_refused(self):
        self.run_it("write", stdin=json.dumps(whole()))
        before = self.path.read_bytes()
        calls = []

        def held(tmp, path):
            calls.append(1)
            raise PermissionError("held")

        with patch.object(board.os, "replace", held), patch.object(board.time, "sleep", lambda s: None):
            status, said = self.run_it("add", "plan", "x")
        self.assertEqual(status, 1)
        self.assertIn("something holds it open", said)
        self.assertEqual(len(calls), 20)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["board.json"])

    def test_lanes_are_kept_in_the_order_of_their_numbers(self):
        b = whole()
        b["lanes"].reverse()
        self.assertEqual(self.run_it("write", stdin=json.dumps(b))[0], 0)
        self.assertEqual([l["number"] for l in self.read()["lanes"]], [1, 2])

    def test_what_the_line_says_of_the_plan(self):
        b = whole()
        for word in ("one", "two"):
            b["left"].append(dict(b["left"][0], id=word, issues=[]))
        self.assertIn('3 at once, 1 free · "go" starts 3 shell (Opus high, hard) · 2 more can start · 2 have to wait', self.run_it("write", stdin=json.dumps(b))[1])
        self.assertIn('4 at once, 2 free · "go" starts 3 shell (Opus high, hard) · 2 have to wait · nothing else can start', self.run_it("write", stdin=json.dumps(dict(whole(), dial={"lanes": 4})))[1])
        self.assertIn("3 at once, 3 free · nothing can start", self.run_it("write", stdin="{}")[1])

    def test_a_lane_is_put_on_hold_and_taken_up_again_as_it_was(self):
        b = whole()
        b["dial"]["lanes"] = 2
        b["left"][1]["collides_with"].append({"lane": "upload", "both": "both change the page"})
        self.run_it("write", stdin=json.dumps(b))
        before = self.read()
        status, said = self.run_it("set", "lanes.1.on_hold", "true")
        self.assertEqual(status, 0, said)
        self.assertIn('2 lanes: 1 on hold, 2 waiting · 2 at once, 1 free · "go" starts 3 shell', said)
        self.assertIn("1 question of the planner's · 0 sessions wait", said)
        self.assertEqual(self.read()["waits"], before["waits"])
        self.assertIn("0 sessions wait", self.run_it("del", "waits.t7.lane")[1])
        self.assertIn("0 questions", self.run_it("set", "asks.street-install.lanes", "[1]")[1])
        self.run_it("set", "waits.t7.lane", "1", "asks.street-install.lanes", "[2]")
        self.assertIn("upload: both change the page", self.run_it("left")[1])
        self.assertEqual(self.run_it("go", "go")[0], 0)
        self.assertEqual([lane["number"] for lane in self.read()["lanes"]], [1, 2, 3])
        status, said = self.run_it("del", "lanes.1.on_hold")
        self.assertIn("1 stopped, 2 waiting, 3 running · 2 at once, no place free", said)
        self.assertIn("1 session waits: lane 1", said)
        self.assertEqual(self.read()["lanes"][0], before["lanes"][0])

    def test_a_lane_that_goes_on_is_off_hold(self):
        self.run_it("write", stdin=json.dumps(whole()))
        self.run_it("set", "lanes.1.on_hold", "true")
        self.run_it("set", "lanes.1.state", "stopped", "lanes.1.needs", "something else")
        self.assertTrue(self.read()["lanes"][0]["on_hold"])
        self.run_it("set", "lanes.1.state", "running")
        self.assertNotIn("on_hold", self.read()["lanes"][0])
        self.assertEqual(self.run_it("set", "lanes.1.on_hold", "true")[0], 1)

    def test_a_lane_as_a_value_is_its_number(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("set", "lanes.1.state", "waiting", "lanes.1.waits_for", "2")
        self.assertEqual(status, 0, said)
        self.assertEqual(self.read()["lanes"][0]["waits_for"], 2)

    def test_set_needs_pairs(self):
        self.assertEqual(self.run_it("set", "lanes.1.state")[0], 2)
        self.assertEqual(self.run_it("set", "a", "1", "b")[0], 2)

    def test_a_set_that_depends_on_what_was_seen(self):
        self.run_it("write", stdin=json.dumps(whole()))
        before = self.path.read_bytes()
        # Lane 1 is stopped: what was to be done to a lane that runs is not done, and that has a status of its own.
        status, said = self.run_it("set", "--if", "lanes.1.state=running", "lanes.1.state", "ended")
        self.assertEqual(status, 3, said)
        self.assertEqual(said, "Not changed, and the file is as it was:\n  lanes.1.state is stopped, not running\n")
        # Each of them has to hold. After its = a value is read as any other: =t8 is the text t8.
        status, said = self.run_it("set", "--if", "lanes.1.state=stopped", "--if", "lanes.1.terminal==t8", "lanes.1.note", "x")
        self.assertEqual(status, 3, said)
        self.assertIn("lanes.1.terminal is t7, not t8", said)
        # With nothing after the =, nothing is to be at the path.
        status, said = self.run_it("set", "--if", "lanes.1.terminal=", "lanes.1.note", "x")
        self.assertEqual(status, 3, said)
        self.assertIn("lanes.1.terminal is t7, and nothing was to be there", said)
        status, said = self.run_it("set", "--if", "lanes.2.terminal==t9", "lanes.2.note", "x")
        self.assertEqual(status, 3, said)
        self.assertIn("there is nothing at lanes.2.terminal, not t9", said)
        # A lane that is not there any more is not as it was seen either.
        self.assertEqual(self.run_it("set", "--if", "lanes.9.state=running", "lanes.1.note", "x")[0], 3)
        self.assertEqual(self.path.read_bytes(), before)
        status, said = self.run_it("set", "--if", "lanes.1.state=stopped", "--if", "lanes.1.terminal==t7", "--if", "lanes.1.steps.0.done=true",
                                   "--if", "lanes.2.terminal=", "lanes.1.note", "x")
        self.assertEqual(status, 0, said)
        self.assertEqual(self.read()["lanes"][0]["note"], "x")
        # One that names no value is a mistake, not a change that was not made.
        status, said = self.run_it("set", "--if", "lanes.1.state", "lanes.1.note", "y")
        self.assertEqual(status, 1, said)
        self.assertIn("--if lanes.1.state: say it as <path>=<value>", said)

    def test_a_set_takes_a_field_away_in_the_same_change(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("set", "--del", "lanes.1.terminal", "lanes.1.again", "1")
        self.assertEqual(status, 0, said)
        lane = self.read()["lanes"][0]
        self.assertEqual((lane["again"], "terminal" in lane), (1, False))
        # All of it, or nothing: there is no terminal to take away any more.
        before = self.path.read_bytes()
        status, said = self.run_it("set", "--del", "lanes.1.terminal", "lanes.1.again", "2")
        self.assertEqual(status, 1, said)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.run_it("set", "--if", "lanes.1.again=2", "--del", "lanes.1.again")[0], 3)
        self.assertEqual(self.run_it("set", "--if", "lanes.1.again=1", "--del", "lanes.1.again")[0], 0)
        self.assertNotIn("again", self.read()["lanes"][0])
        self.assertEqual(self.run_it("set", "--del")[0], 2)
        self.assertEqual(self.run_it("del", "--if", "lanes.1.state=stopped")[0], 2)

    def test_del_and_get(self):
        self.run_it("write", stdin=json.dumps(whole()))
        self.assertEqual(self.run_it("del", "could.pasta-port")[0], 0)
        self.assertEqual(self.read()["could"], [])
        status, said = self.run_it("get", "lanes.1.steps.0")
        self.assertEqual(json.loads(said), whole()["lanes"][0]["steps"][0])
        status, said = self.run_it("get")
        self.assertEqual(json.loads(said)["version"], 3)

    def test_a_file_with_letters_is_told_and_then_written_with_numbers(self):
        self.path.parent.mkdir(parents=True)
        raw = json.dumps(dict(lettered(), last_letter="C")).encode("utf-8")
        self.path.write_bytes(raw)
        status, said = self.run_it("check")
        self.assertEqual(status, 0, said)
        self.assertIn("A is lane 1, B is lane 2.", said)
        self.assertIn("a number up to the cut-off only: C is lane 3.", said)
        self.assertEqual(json.loads(self.run_it("get", "lanes.2.waits_for")[1]), 1)
        self.assertEqual(self.path.read_bytes(), raw)
        status, said = self.run_it("set", "lanes.1.steps.1.done", "true")
        self.assertEqual(status, 0, said)
        self.assertIn("A is lane 1", said)
        b = self.read()
        self.assertEqual((b["version"], b["lanes"][0]["number"]), (3, 1))
        self.assertNotIn("letter", self.path.read_text(encoding="utf-8"))
        self.assertNotIn("A is lane 1", self.run_it("check")[1])

    def test_a_file_from_before_the_plan_is_told_and_then_written_with_it(self):
        self.path.parent.mkdir(parents=True)
        b = second()
        b["offers"].append(dict(b["offers"][0], number=4, issues=[], title="the bar"))
        raw = json.dumps(b).encode("utf-8")
        self.path.write_bytes(raw)
        status, said = self.run_it("check")
        self.assertEqual(status, 0, said)
        self.assertIn("a number up to the cut-off only: 4 is the-bar, with no number.", said)
        self.assertIn("put in the goals", said)
        self.assertEqual(json.loads(self.run_it("get", "left.3.id")[1]), "tofu-8")
        self.assertEqual(self.path.read_bytes(), raw)
        # Picking is the first change, and the numbers the person saw still hold.
        status, said = self.run_it("pick", "3", "3")
        self.assertEqual(status, 0, said)
        self.assertEqual((self.read()["version"], len(self.read()["lanes"])), (3, 3))
        self.assertNotIn("put in the goals", self.run_it("check")[1])

    def test_the_numbers_read_in_an_older_file_are_the_ones_that_count(self):
        def old(version, *names):
            b = second() if version == 2 else lettered()
            key = "number" if version == 2 else "letter"
            b["offers"] = [dict(b["offers"][0], issues=[], title="item " + word, recommended=word != "two", **{key: name})
                           for name, word in zip(names, ("one", "two", "three"))]
            # The first one waits, so the script gives the ones after it other numbers.
            b["offers"][0]["steps"] = [{"name": "start", "after": names[1]}]
            self.path.write_text(json.dumps(b), encoding="utf-8")

        self.path.parent.mkdir(parents=True)
        for command in (["go", "go 4"], ["go", "4"], ["pick", "4", "4"]):
            old(2, 3, 4, 5)
            status, said = self.run_it(*command)
            self.assertEqual(status, 0, said)
            self.assertIn("Lane 4 is item-two", said)
        old(1, "C", "D", "E")
        self.assertIn("is item-three", self.run_it("go", "go E")[1])
        old(2, 3, 4, 5)
        self.assertIn("no lane on offer had the number 6", self.run_it("go", "go 6")[1])
        self.assertIn("item-one needs item-two first", self.run_it("go", "go 3")[1])
        # "Go" is what was recommended there, with the numbers it had.
        b = second()
        b["offers"].insert(0, dict(b["offers"][0], number=4, issues=[], title="the bar", recommended=False))
        self.path.write_text(json.dumps(b), encoding="utf-8")
        status, said = self.run_it("go", "go")
        self.assertEqual(status, 0, said)
        self.assertEqual([(lane["number"], lane["id"]) for lane in self.read()["lanes"]][2:], [(3, "tofu-8")])

    def test_a_noticed_line_with_no_words_to_act_on_it_is_said_to_be_sorted(self):
        b = lettered()
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps(b), encoding="utf-8")
        self.assertNotIn("To sort", self.run_it("check")[1])
        b["could"][0].pop("say")
        self.path.write_text(json.dumps(b), encoding="utf-8")
        self.assertIn('start with "To sort:": 1.', self.run_it("check")[1])

    def test_a_lane_that_words_still_name_is_not_taken_out(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("del", "lanes.1")
        self.assertEqual(status, 1)
        self.assertIn("plan.0: says lane 1, and no lane with that number was picked", said)

    def test_check_says_when_there_is_no_file_and_when_one_is_broken(self):
        status, said = self.run_it("check")
        self.assertEqual(status, 0)
        self.assertIn("There is no board", said)
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'{"version": 1, "lanes": [')
        status, said = self.run_it("check")
        self.assertEqual(status, 1)
        self.assertIn("is not JSON", said)
        self.path.write_bytes(b'{"version": 1}')
        status, said = self.run_it("check")
        self.assertEqual(status, 1)
        self.assertIn("lanes is missing", said)

    def test_a_broken_file_is_not_written_over_by_a_change(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"not json")
        status, said = self.run_it("add", "plan", "x")
        self.assertEqual(status, 1)
        self.assertEqual(self.path.read_bytes(), b"not json")

    def test_what_is_no_command(self):
        for argv in ([], ["show"], ["get", "a", "b"], ["del"]):
            self.assertEqual(self.run_it(*argv)[0], 2, argv)
        self.assertEqual(self.run_it("--help")[0], 0)
        self.assertEqual(self.run_it("fields")[0], 0)

    def test_run_as_a_program_with_words_that_are_not_ascii(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        b = whole()
        b["lanes"][0]["title"] = "the café page →"
        done = subprocess.run([sys.executable, str(SCRIPT), "write"], input=json.dumps(b, ensure_ascii=False).encode("utf-8"),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read()["lanes"][0]["title"], "the café page →")
        done = subprocess.run([sys.executable, str(SCRIPT), "get", "lanes.1.title"], stdout=subprocess.PIPE, env=env)
        self.assertEqual(done.stdout.decode("utf-8").strip(), '"the café page →"')


    def test_the_line_on_the_week_is_said_only_when_it_holds_something_back(self):
        b = almanac()
        b["goals"][0].update(ready=ready(), run="swarm", stops="the end", included="landing only", since="2026-12-25 09:00")
        self.assertIn("nothing new starts past 70%", board.fill(b, "2026-12-25 09:01", week=75)[1])
        b["left"] = [lane for lane in b["left"] if lane.get("goal") != "search"]
        b["goals"][0]["walked"] = True
        self.assertNotIn("the week is at", board.fill(b, "2026-12-25 09:01", week=75)[1])

    def test_a_stopped_lane_of_a_run_is_started_over(self):
        b = almanac()
        b["goals"][0].update(ready=ready(), run="swarm", stops="the end", included="landing only", since="2026-12-25 09:00")
        board.fill(b, "2026-12-25 09:01")
        lane = b["lanes"][0]
        self.assertRaisesRegex(board.Refused, "has not stopped", board.start_over, b, "1")
        lane.update(state="stopped", needs="its session ended twice without a word", again=1, terminal="t9")
        self.assertIn("gets a new session at the next round", board.start_over(b, "1"))
        self.assertEqual((lane["state"], "needs" in lane, "again" in lane, "terminal" in lane), ("running", False, False, False))
        self.assertRaisesRegex(board.Refused, "no lane that is under way", board.start_over, b, "9")
        lane.update(state="stopped", needs="x")
        del lane["picked"]["by"]
        self.assertRaisesRegex(board.Refused, "was not started by a run", board.start_over, b, "1")

    def test_a_lane_on_hold_that_is_started_over_is_off_hold(self):
        b = almanac()
        b["goals"][0].update(ready=ready(), run="swarm", stops="the end", included="landing only", since="2026-12-25 09:00")
        board.fill(b, "2026-12-25 09:01")
        lane = b["lanes"][0]
        lane.update(state="stopped", needs="its session stopped twice without a word", on_hold=True, terminal="t9")
        self.assertIn("Lane 1 is off hold, and gets a new session", board.start_over(b, "1"))
        self.assertNotIn("on_hold", lane)
        board.settle(b)
        self.assertEqual(board.check(b), [])


class Night(unittest.TestCase):
    """A goal that is run for one night."""

    AT, UNTIL = "2026-03-09 22:00", "2026-03-10 07:00"

    def fixes(self):
        b = almanac()
        b["dial"]["swarm"] = 1
        typo = b["left"].pop()
        typo.pop("number", None)
        typo["how_hard"] = {"how": "light"}
        b["left"] += [typo] + [dict(copy.deepcopy(typo), id=word, issues=[{"repo": "almanac", "number": n}]) for n, word in ((32, "port"), (33, "date"))]
        b["left"][-1]["collides_with"] = [{"lane": "port", "both": "the footer"}]
        b["issues"] += [{"repo": "almanac", "number": n, "title": "x"} for n in (32, 33)]
        board.settle(b)
        self.assertEqual(board.check(b), [])
        return b

    def goal(self, b):
        return board._goal(b, "fixes")

    def test_what_follows_at_each_step(self):
        for case in CASES["night"]:
            with self.subTest("%s, step %d" % (case["scenario"], case["step"])):
                b = of_case(case)
                self.assertEqual(board.check(b), [])
                plan = board.work_out(b)
                self.assertEqual((plan["free"], plan["free_swarm"]), (case["free"], case["free_swarm"]))
                self.assertEqual([lane["id"] for lane in plan["can"]], case["can"])
                self.assertEqual([lane["id"] for lane in plan["auto"]], case["auto"])
                self.assertEqual(told_by(b["left"], lambda lane: "number" in lane), case["go"])

    def test_a_night_takes_light_issues_that_can_start_now_and_no_other(self):
        b = self.fixes()
        for ids, why in (("date", "would collide with port"), ("box", "is not of the fixes goal"), ("", "names no lane"), ("nothing", "is no lane that is left")):
            before = json.dumps(b)
            with self.assertRaises(board.Refused) as e:
                board.start_night(b, "fixes", ids, self.UNTIL, self.AT)
            self.assertIn(why, " ".join(e.exception.lines))
            self.assertEqual(json.dumps(b), before)
        b["left"][-3]["how_hard"]["how"] = "usual"
        self.assertEqual(board.not_tonight(b, b["left"][-3]), "is usual work")
        del b["left"][-3]["how_hard"]
        self.assertEqual(board.not_tonight(b, b["left"][-3]), "does not say how hard it is")
        for until in ("soon", "2026-03-09 21:59", self.AT):
            with self.assertRaises(board.Refused):
                board.start_night(b, "fixes", "port", until, self.AT)

    def test_one_that_waits_for_the_person_makes_room_until_the_list_is_through(self):
        b = self.fixes()
        # Whatever its steps were before, it stops before it lands.
        b["left"][-2]["steps"] = [{"name": "start"}, {"name": "land"}]
        said = board.start_night(b, "fixes", "port, typo", self.UNTIL, self.AT)
        self.assertEqual(said, "fixes has a night, until 2026-03-10 07:00: typo and port, each up to where it stops for the person.")
        board.settle(b)
        self.assertEqual(board.check(b), [])
        # Neither the listed ones nor the dial of the person is touched: date waits for port, and box is theirs to start.
        self.assertEqual([lane["id"] for lane in board.work_out(b)["go"]], ["box", "dates"])
        free = board.work_out(b)["free"]
        self.assertEqual(len(board.fill(b, self.AT)[0]), 1)
        self.assertEqual(board.fill(b, self.AT)[0], [])
        typo = b["lanes"][0]
        self.assertEqual((typo["id"], typo["picked"]["by"]), ("typo", "night"))
        self.assertEqual(board.end_nights(b, self.AT), [])
        typo.update(state="stopped", needs="its session waits for you")
        self.assertEqual(len(board.fill(b, self.AT)[0]), 1)
        self.assertEqual([step["name"] for step in b["lanes"][1]["steps"]], list(board.EACH_ITEM))
        self.assertEqual(board.work_out(b)["free"], free)
        self.assertEqual(board.end_nights(b, self.AT), ["The night of fixes starts nothing more: nothing of its list is left to start."])
        self.assertNotIn("night", self.goal(b))
        self.assertEqual([lane["picked"]["by"] for lane in b["lanes"]], ["night", "night"])
        board.settle(b)
        self.assertEqual(board.check(b), [])

    def test_in_the_morning_nothing_more_starts(self):
        b = self.fixes()
        b["left"][-2]["steps"] = self.steps_before = [{"name": "start"}, {"name": "land"}]
        board.start_night(b, "fixes", "typo, port", self.UNTIL, self.AT)
        board.fill(b, self.AT)
        self.assertEqual(board.end_nights(b, "2026-03-10 06:59"), [])
        self.assertEqual(board.end_nights(b, self.UNTIL), ["The night of fixes starts nothing more: its time is over. Not started, and ordinary again: port."])
        self.assertEqual(board.fill(b, self.UNTIL)[0], [])
        self.assertIn("port", [lane["id"] for lane in b["left"]])
        self.assertEqual(self.steps_before, b["left"][[lane["id"] for lane in b["left"]].index("port")]["steps"])
        self.assertEqual(b["lanes"][0]["state"], "running")

    def test_past_the_line_on_the_week_a_night_starts_nothing(self):
        b = self.fixes()
        board.start_night(b, "fixes", "typo", self.UNTIL, self.AT)
        new, why = board.fill(b, self.AT, week=70)
        self.assertEqual(new, [])
        self.assertIn("nothing new starts past 70%", why)

    def test_an_issue_that_comes_during_the_night_is_an_ordinary_one(self):
        b = self.fixes()
        board.start_night(b, "fixes", "typo", self.UNTIL, self.AT)
        new = dict(copy.deepcopy(b["left"][-2]), id="late")
        new.pop("number", None)
        b["left"].append(new)
        self.assertEqual(board.came_in(b, new), "")
        self.assertNotIn("later", new)
        self.assertFalse(board.of_run(b, new))

    def test_a_night_and_a_run_do_not_stand_side_by_side(self):
        b = self.fixes()
        board.start_night(b, "fixes", "typo", self.UNTIL, self.AT)
        self.goal(b)["ready"] = ready()
        for do in (lambda: board.would(b, "fixes", "the end"), lambda: board.start_run(b, "fixes", "the end", self.AT), lambda: board.hold(b, "fixes", True),
                   lambda: board.start_night(b, "fixes", "port", self.UNTIL, self.AT)):
            with self.assertRaises(board.Refused) as e:
                do()
            self.assertIn("night", " ".join(e.exception.lines))
        board.start_run(b, "search", "the end", self.AT)
        with self.assertRaises(board.Refused):
            board.start_night(b, "search", "box", self.UNTIL, self.AT)
        self.assertIn("a swarm runs search and fixes has a night until 2026-03-10 07:00: 1 at once", board._swarm_line(b))
        self.goal(b).update(run="swarm", stops="the end", included="landing only")
        self.assertIn("goals.fixes.night: a goal that a swarm runs has no night beside it", board.check(b, numbered=False))

    def test_the_night_is_ended_on_the_persons_word(self):
        b = self.fixes()
        board.start_night(b, "fixes", "typo, port", self.UNTIL, self.AT)
        board.fill(b, self.AT)
        number = b["lanes"][0]["number"]
        self.assertEqual(board.take_back(b, "fixes"), "The night of fixes is over: nothing more of it starts. What is under way goes on to where it stops for the person: lane %d." % number)
        self.assertNotIn("night", self.goal(b))
        self.assertTrue(board.by_night(b["lanes"][0]))
        # Said again, or once the list was through: the same, for as long as one of its lanes is under way.
        self.assertIn("goes on to where it stops for the person: lane %d." % number, board.take_back(b, "fixes"))
        b["lanes"][0]["state"] = "ended"
        with self.assertRaises(board.Refused):
            board.take_back(b, "fixes")

    def test_what_a_night_in_the_file_may_say(self):
        for night, why in (({"lanes": [], "until": self.UNTIL, "since": self.AT}, "names no lane"), ({"lanes": ["typo"], "until": "7", "since": self.AT}, "must be a time"),
                           ({"lanes": ["Typo!"], "until": self.UNTIL, "since": self.AT}, "must be a lane's id"), ({"lanes": ["typo"], "until": self.UNTIL}, "since")):
            b = self.fixes()
            self.goal(b)["night"] = night
            self.assertIn(why, " ".join(board.check(b, numbered=False)))


class SwarmCommands(OnDisk):
    def test_a_night_by_its_commands(self):
        b = Night().fixes()
        b.pop("version")
        self.assertEqual(self.run_it("write", stdin=json.dumps(b))[0], 0)
        status, said = self.run_it("night", "fixes", "typo, port", "2999-03-10 07:00")
        self.assertEqual(status, 0, said)
        self.assertIn("the night starts typo by itself", said)
        self.assertIn("typo (fixes, almanac): a typo in the footer. starts tonight by itself", self.run_it("left")[1])
        status, said = self.run_it("fill")
        self.assertIn("(start → review → fix → stop for you)", said)
        self.assertIn("night", self.read()["goals"][1])
        # Its time is over: that is written, also when nothing starts.
        self.assertEqual(self.run_it("set", "goals.fixes.night.until", "2020-03-10 07:00")[0], 0)
        status, said = self.run_it("fill")
        self.assertEqual(status, 0, said)
        self.assertIn("The night of fixes starts nothing more: its time is over. Not started, and ordinary again: port.", said)
        self.assertNotIn("night", self.read()["goals"][1])
        self.assertEqual(self.run_it("night", "fixes", "port", "2020-03-10 07:00")[0], 1)

    def start(self):
        b = almanac()
        b.pop("version")
        status, said = self.run_it("write", stdin=json.dumps(b))
        self.assertEqual(status, 0, said)

    def test_a_run_from_its_first_word_to_taking_it_back(self):
        self.start()
        status, said = self.run_it("would", "search", "the end")
        self.assertEqual(status, 0, said)
        self.assertIn("Ready: yes.", said)
        self.assertNotIn("run", self.read()["goals"][0])
        status, said = self.run_it("run", "search", "run search, the end")
        self.assertEqual(status, 0, said)
        self.assertIn("search runs as a swarm from now on: only the end, landing only.", said)
        self.assertIn("a swarm runs search: 2 at once, 2 free · the run starts box and dates by itself · nothing new past 70% of the week", said)
        self.assertIn('"go" starts 1 typo', said)
        status, said = self.run_it("fill", "--week", "12")
        self.assertEqual(status, 0, said)
        self.assertIn("Lane 1 is box: the search box (start → review by another → fix → land)", said)
        self.assertIn("Lane 2 is dates", said)
        b = self.read()
        self.assertEqual([(lane["id"], lane["picked"]["by"], lane["picked"]["words"]) for lane in b["lanes"]],
                         [("box", "run", "run the search goal"), ("dates", "run", "run the search goal")])
        self.assertEqual(b["left"][-1]["number"], 3)
        status, said = self.run_it("fill")
        self.assertEqual(status, 0, said)
        self.assertIn("Nothing started by itself: a swarm runs search: 2 at once, no place free", said)
        left = self.run_it("left")[1]
        self.assertIn("marks (search, almanac): match marks. would collide with box", left)
        self.assertIn('typo (fixes, almanac): a typo in the footer. lane 3, "go" starts it', left)
        status, said = self.run_it("go", "three for the swarm. Stop at 80%")
        self.assertEqual(status, 0, said)
        self.assertEqual(self.read()["dial"], {"lanes": 3, "swarm": 3, "week": 80})
        self.assertIn("a swarm runs search: 3 at once, 1 free · nothing of it can start · nothing new past 80% of the week", said)
        status, said = self.run_it("hold", "search")
        self.assertEqual(status, 0, said)
        self.assertIn("search is held", said)
        self.assertIn("a swarm runs search, held", said)
        self.assertIn("Nothing changed", self.run_it("hold", "search")[1])
        self.assertIn("search goes on", self.run_it("on", "search")[1])
        status, said = self.run_it("back", "search")
        self.assertEqual(status, 0, said)
        self.assertIn("search is manual again", said)
        self.assertIn("lane 1, lane 2", said)
        self.assertNotIn("swarm", said.split("\n")[-2])
        self.assertEqual(self.run_it("check")[0], 0)

    def test_fill_past_the_line_and_with_no_run(self):
        self.start()
        self.assertIn("Nothing started by itself: no goal is run by a swarm.", self.run_it("fill")[1])
        self.run_it("run", "search", "each item")
        before = self.path.read_bytes()
        status, said = self.run_it("fill", "--week", "71%")
        self.assertEqual(status, 0, said)
        self.assertIn("the week is at 71%, and nothing new starts past 70%", said)
        self.assertEqual(self.path.read_bytes(), before)

    def test_a_run_that_is_not_ready_is_refused_and_says_how_to_look_again(self):
        self.start()
        self.run_it("set", "goals.search.ready", json.dumps(ready(but=("proven",))))
        before = self.path.read_bytes()
        status, said = self.run_it("run", "search", "the end")
        self.assertEqual(status, 1)
        self.assertIn("An agent can use it: what is there", said)
        self.assertIn("look again: swarm.py ready \"search\"", said)
        self.assertEqual(self.path.read_bytes(), before)

    def test_a_lane_added_under_a_goal_that_runs_came_later(self):
        self.start()
        self.run_it("run", "search", "the end")
        self.run_it("add", "issues", '{"repo": "almanac", "number": 19, "title": "search on a phone"}')
        status, said = self.run_it("add", "left", json.dumps({"id": "phone", "repo": "almanac", "title": "search on a phone", "goal": "search",
                                                               "issues": [{"repo": "almanac", "number": 19}], "steps": [{"name": "start"}, {"name": "stop for you"}]}))
        self.assertEqual(status, 0, said)
        self.assertIn("phone came after the run of search began", said)
        self.assertIs(board.get(self.read(), "left.phone")["later"], True)
        self.assertNotIn("phone", self.run_it("fill")[1])
        status, said = self.run_it("in", "phone")
        self.assertEqual(status, 0, said)
        self.assertNotIn("later", board.get(self.read(), "left.phone"))

    def test_the_program_keeps_the_planners_name_on_the_file(self):
        self.start()
        self.run_it("run", "search", "the end")
        with patch.dict(os.environ, {"HC_TERMINAL_ID": "t40", "DEV_BOARD_KEEPS_PLANNER": "1"}):
            self.assertEqual(self.run_it("fill")[0], 0)
        self.assertEqual(self.read()["planner"], "t5")
        with patch.dict(os.environ, {"HC_TERMINAL_ID": "t40"}):
            self.run_it("hold", "search")
        self.assertEqual(self.read()["planner"], "t40")

    def test_a_change_waits_for_the_lock_and_takes_over_one_left_behind(self):
        self.start()
        lock = Path(str(self.path) + ".lock")
        lock.write_bytes(b"")
        self.assertEqual(board._lock(str(self.path), wait=0.2), "")
        old = lock.stat().st_mtime - 120
        os.utime(str(lock), (old, old))
        self.assertEqual(self.run_it("add", "plan", "Start Kiln next.")[0], 0)
        self.assertFalse(lock.exists())
        self.assertEqual(self.read()["plan"], ["Start Kiln next."])
        # Reading takes no lock.
        lock.write_bytes(b"")
        self.assertEqual(self.run_it("left")[0], 0)
        self.assertTrue(lock.exists())


class RunsOn(OnDisk):
    """What each lane runs on, as a planner writes and reads it."""

    def setUp(self):
        super().setUp()
        self.run_it("write", stdin=json.dumps(whole()))

    def runs(self, word):
        b = self.read()
        lane = next(lane for lane in b["left"] + b["lanes"] if lane["id"] == word)
        return tuple(lane["runs"][k] for k in ("model", "effort", "by")) if "runs" in lane else None

    def settings(self, *args):
        with patch.object(models.sys, "stdout", type("O", (), {"buffer": io.BytesIO()})()):
            self.assertEqual(models.main(["set"] + list(args)), 0)

    def argv(self, name):
        said, beside = io.BytesIO(), io.BytesIO()
        with patch.object(board.sys, "stdout", type("O", (), {"buffer": said})()), \
                patch.object(board.sys, "stderr", type("O", (), {"buffer": beside})()):
            status = board.main(["argv", name])
        return status, said.getvalue().decode("utf-8"), beside.getvalue().decode("utf-8")

    def test_the_script_picks_from_how_hard_the_issue_says_it_is(self):
        self.assertEqual(self.runs("shell"), ("opus", "high", "picked"))
        self.assertEqual(self.runs("bar"), ("opus", "medium", "picked"))
        self.assertEqual(self.runs("tofu-out"), ("sonnet", "high", "always"))
        # What was picked before has none, and gets none.
        self.assertIsNone(self.runs("installs"))
        self.run_it("set", "left.shell.how_hard", '{"how": "light", "why": "a wording fix"}')
        self.assertEqual(self.runs("shell"), ("sonnet", "medium", "picked"))
        # Written by hand it is the script's to put right.
        self.run_it("set", "left.shell.runs.model", "haiku")
        self.assertEqual(self.runs("shell"), ("sonnet", "medium", "picked"))
        self.assertEqual(self.run_it("set", "left.shell.how_hard", '{"how": "light", "why": null}')[0], 0)
        self.run_it("del", "left.shell.how_hard")
        self.assertEqual(self.runs("shell"), ("opus", "medium", "picked"))
        self.assertIn("lane 3, \"go\" starts it. On Opus medium, usual: its issue does not say", self.run_it("left")[1])
        self.run_it("set", "left.shell.steps", '[{"name": "file it", "by": "planner"}]')
        self.assertIsNone(self.runs("shell"))
        self.assertIn("no session is opened", self.run_it("runs", "3", "up")[1])

    def test_what_the_person_says_for_one_lane_changes_only_that_one(self):
        others = [self.runs("bar"), self.runs("tofu-out")]
        for words, want in (("on Fable", ("fable", "medium", "named")), ("on Fable at high", ("fable", "high", "named")),
                            ("at extra high.", ("fable", "xhigh", "named")), ("with Opus 5.6 at low", ("opus", "low", "named")),
                            ("up", ("opus", "medium", "cranked")), ("at max", ("opus", "max", "named")),
                            ("on claude-opus-5-5", ("claude-opus-5-5", "medium", "named")), ("crank it up", ("claude-opus-5-5", "high", "cranked")),
                            ("as the rule says", ("opus", "high", "picked"))):
            status, said = self.run_it("runs", "3", words)
            self.assertEqual(status, 0, said)
            self.assertIn("Only this one", said)
            self.assertEqual(self.runs("shell"), want, words)
        self.assertEqual([self.runs("bar"), self.runs("tofu-out")], others)
        self.assertIn("shell: Opus extra high, cranked up by you. Only this one.", self.run_it("runs", "3", "up")[1])
        # The settings change, and what the person said stays. So it does when the plan is written anew.
        self.settings("worker", "sonnet", "high")
        self.run_it("runs")
        self.assertEqual((self.runs("shell"), self.runs("bar")), (("opus", "xhigh", "cranked"), ("sonnet", "high", "always")))
        # And a lane that is changed after them is still the only one that changes.
        self.settings("worker", "haiku", "low")
        said = self.run_it("runs", "3", "on fable")[1]
        self.assertEqual((self.runs("shell"), self.runs("bar")), (("fable", "medium", "named"), ("sonnet", "high", "always")))
        self.assertIn("Behind the settings in what they run on: bar.", said)
        self.settings("worker", "sonnet", "high")
        self.run_it("runs", "3", "on opus at extra high")
        self.run_it("set", "left.shell.how_hard", '{"how": "light"}')
        self.assertEqual(self.runs("shell"), ("opus", "xhigh", "named"))
        self.run_it("runs", "3", "rule")
        self.assertEqual(self.runs("shell"), ("sonnet", "high", "always"))
        # A lane that is not on offer has no number, and is named by its id. A releaser's too.
        self.run_it("runs", "tofu-out", "on opus at high")
        self.assertEqual(self.runs("tofu-out"), ("opus", "high", "named"))

    def test_crank_it_up_stops_at_extra_high_and_does_nothing_on_fable(self):
        self.run_it("runs", "3", "up")
        before = self.path.read_bytes()
        status, said = self.run_it("runs", "3", "up again")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertNotIn("Written", said)
        self.assertEqual((status, self.runs("shell")), (0, ("opus", "xhigh", "cranked")))
        self.assertIn('Nothing changed: Opus 5.6 is at extra high, and "crank it up" goes no further. Max has to be named.', said)
        self.assertNotIn("Only this one", said)
        self.run_it("runs", "3", "on fable")
        said = self.run_it("runs", "3", "up")[1]
        self.assertEqual(self.runs("shell"), ("fable", "medium", "named"))
        self.assertIn("Fable 5.2 stays at medium", said)

    def test_how_hard_said_for_a_lane_is_picked_by_at_once(self):
        self.run_it("runs", "3", "on fable")
        self.assertIn("shell: Sonnet medium, light. Only this one.", self.run_it("runs", "3", "light")[1])
        self.assertEqual(self.read()["left"][0]["how_hard"], {"how": "light", "why": "the person said so"})
        self.assertIn("does not go by how hard it is", self.run_it("runs", "tofu-out", "light")[1])
        self.settings("worker", "opus", "high")
        self.assertIn("changes nothing now", self.run_it("runs", "3", "hard")[1])

    def test_a_lane_starts_on_what_its_row_said(self):
        self.settings("hard", "opus", "xhigh")
        self.assertIn("Behind the settings in what they run on: shell.", self.run_it("check")[1])
        # Another change of the file moves no row: "go" may be said to the one the person last saw.
        self.assertIn("Behind the settings in what they run on: shell.", self.run_it("add", "plan", "a note")[1])
        self.assertEqual(self.runs("shell"), ("opus", "high", "picked"))
        status, said = self.run_it("go", "go")
        self.assertIn("On Opus high, hard, as its row said. The settings give Opus extra high, hard by now", said)
        self.assertEqual(self.runs("shell"), ("opus", "high", "picked"))
        self.assertEqual(self.read()["lanes"][2]["how_hard"]["how"], "hard")
        self.assertEqual(self.argv("3"), (0, '["claude", "--model", "claude-opus-5-6", "--effort", "high"]\n', ""))
        self.assertNotIn("Behind", self.run_it("check")[1])
        # Not opened yet, it can still be changed. Once it was given to its session it cannot.
        self.run_it("runs", "3", "on fable at high")
        self.assertEqual(json.loads(self.argv("shell")[1])[2:], ["claude-fable-5-2", "--effort", "high"])
        self.run_it("set", "lanes.3.steps.0.given", "true")
        status, said = self.run_it("runs", "3", "up")
        self.assertEqual(status, 1)
        self.assertIn("lane 3 is under way, and a session that is open is not changed", said)

    def test_a_lane_from_before_has_what_the_rule_gives_once_it_starts(self):
        b = self.read()
        del b["left"][0]["runs"]
        self.path.write_text(json.dumps(b), encoding="utf-8")
        self.assertIn("Behind the settings in what they run on: shell.", self.run_it("check")[1])
        self.assertIn("On Opus high, hard\n", self.run_it("go", "3")[1])
        self.assertEqual(self.runs("shell"), ("opus", "high", "picked"))

    def test_a_lane_nobody_read_the_issue_of_does_not_say_that_it_says_nothing(self):
        self.path.write_text(json.dumps(second()), encoding="utf-8")
        said = self.run_it("go", "3")[1]
        self.assertIn("On Opus medium, as usual work, but nobody has read how hard its issue says it is.", said)
        self.assertNotIn("does not say", said)
        # What the script says to do is what puts it right.
        self.assertEqual(self.run_it("set", "lanes.3.how_hard", '{"how": "hard", "why": "nobody knows the cause yet"}')[0], 0)
        self.assertIn("Opus high, hard. Only this one.", self.run_it("runs", "3", "rule")[1])

    def test_runs_alone_writes_only_when_something_changed(self):
        before = self.path.read_bytes()
        self.assertIn("On Opus high, hard", self.run_it("runs")[1])
        self.assertEqual(self.path.read_bytes(), before)
        self.settings("worker", "haiku")
        self.assertIn("On Haiku medium, always", self.run_it("runs")[1])
        self.assertEqual(self.runs("shell"), ("haiku", "medium", "always"))

    def test_with_settings_that_cannot_be_read_the_board_goes_on(self):
        Path(os.environ["DEV_MODELS"]).write_text("{", encoding="utf-8")
        for args in (("set", "left.shell.how_hard.how", "light"), ("check",)):
            status, said = self.run_it(*args)
            self.assertEqual(status, 0, said)
            self.assertIn("the settings could not be read", said)
        self.assertEqual(self.runs("shell"), ("opus", "high", "picked"))
        self.assertEqual(self.run_it("runs", "3", "up")[0], 1)
        status, said, beside = self.argv("3")
        self.assertEqual((status, said), (1, ""))
        self.assertIn("is not JSON", beside)

    def test_words_and_lanes_that_are_not_there_are_refused(self):
        before = self.path.read_bytes()
        for args in (("3", "faster"), ("3", "on codex"), ("3", "at speed"), ("9", "up"), ("1", "up"), ("3", ".")):
            status, said = self.run_it("runs", *args)
            self.assertEqual(status, 1, args)
            self.assertIn("Refused", said)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.run_it("runs", "3")[0], 2)
        for name, why in (("9", "there is no lane 9"), ("2", "installs has no runs")):
            status, said, beside = self.argv(name)
            self.assertEqual((status, said), (1, ""))
            self.assertIn(why, beside)

    def test_what_is_not_in_order_is_said(self):
        for path, value, why in (("how_hard", '"hard"', "must be an object"), ("how_hard", '{"how": "easy"}', "must be one of light, usual, hard"),
                                 ("how_hard", '{"why": "x"}', "how is missing"), ("how_hard", '{"how": "hard", "why": ""}', "must be text"),
                                 ("runs", '{"model": "opus", "effort": "high", "by": "me"}', "must be one of picked, always, named, cranked"),
                                 ("runs", '{"model": 3, "effort": "high", "by": "named"}', "must be text")):
            status, said = self.run_it("set", "left.shell." + path, value)
            self.assertEqual(status, 1, said)
            self.assertIn(why, said)


if __name__ == "__main__":
    unittest.main()
