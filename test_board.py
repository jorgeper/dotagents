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

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("board", str(SCRIPT))
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


def whole():
    """A board with every part in it."""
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

    def test_an_empty_board_is_in_order(self):
        self.assertEqual(board.check(board.empty()), [])

    def refused(self, change, words):
        b = whole()
        change(b)
        errs = board.check(b)
        self.assertTrue(any(words in e for e in errs), errs)

    def test_a_number_is_used_once_among_lanes_and_offers(self):
        self.refused(lambda b: b["offers"][0].update(number=1), "number 1 is there twice")

    def test_a_lane_is_named_by_a_whole_number_from_1(self):
        for wrong in (0, -1, 1.5, True, "1", "A", None):
            self.refused(lambda b: b["offers"][0].update(number=wrong), "must be a lane's number, 1 or more")
        self.refused(lambda b: b["offers"][0].pop("number"), "number is missing")
        self.refused(lambda b: b["offers"][0].update(letter="C"), "letter is not a field here")

    def test_a_lanes_number_as_text_is_refused_where_a_lane_is_named(self):
        self.refused(lambda b: b["lanes"][1].update(waits_for="1"), 'must be a lane\'s number (2, not "2")')
        self.refused(lambda b: b["lanes"][1]["steps"][1].update(after="1"), "must be a lane's number")
        self.refused(lambda b: b["asks"][0].update(lanes=["2"]), "must be a lane's number")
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

    def test_a_lane_waits_for_a_lane_that_is_there(self):
        self.refused(lambda b: b["lanes"][1].update(waits_for=7), "there is no lane 7")

    def test_a_step_and_a_session_name_a_lane_that_is_there(self):
        self.refused(lambda b: b["lanes"][1]["steps"][1].update(after=7), "there is no lane 7")
        self.refused(lambda b: b["waits"][0].update(lane=7), "there is no lane 7")
        self.refused(lambda b: b["notes"][0].update(lane=7), "there is no lane 7")

    def test_a_lane_on_offer_names_a_lane_that_is_there(self):
        self.refused(lambda b: b["offers"][0]["steps"][0].update(after=7), "offers.3.steps.0.after: there is no lane 7")
        self.refused(lambda b: b["offers"][0]["steps"][0].update(after=3), "offers.3.steps.0.after: a lane does not wait for itself")

    def test_words_name_no_lane_that_is_gone(self):
        # Its number will be another lane's.
        for change in (lambda b: b["plan"].append("Then lane 7."), lambda b: b["notes"][0].update(text="Land it before lane 7."),
                       lambda b: b["asks"][0].update(say=["wait for lane 7"]), lambda b: b["offers"][0].update(why="Lane 7 is done."),
                       lambda b: b["lanes"][1]["steps"][1].update(after="once lane 7 lands"),
                       lambda b: b["could"][0].update(about="Pasta (lane 7)"), lambda b: b["waits"][0].update(story="After lane 7.")):
            self.refused(change, "which is not there. Name its item")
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

    def test_an_offer_has_no_state(self):
        self.refused(lambda b: b["offers"][0].update(state="running"), "state is not a field here")

    def test_a_field_that_is_not_known_is_refused(self):
        self.refused(lambda b: b["lanes"][0].update(status="running"), "status is not a field here")
        self.refused(lambda b: b.update(news=[]), "news is not a field here")

    def test_a_question_has_one_or_two_answers(self):
        self.refused(lambda b: b["asks"][0].update(say=[]), "one or two answers")
        self.refused(lambda b: b["asks"][0].update(say=["a", "b", "c"]), "one or two answers")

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

    def test_a_lane_on_offer_does_not_say_where_it_came_from(self):
        self.refused(lambda b: b["offers"][0].update({"from": "the review"}), "from is not a field here")

    def test_an_ended_lane_may_keep_a_step_that_never_ran(self):
        b = whole()
        b["lanes"][1].pop("waits_for")
        b["lanes"][1]["state"] = "ended"
        b["asks"], b["waits"] = [], []
        self.assertEqual(board.check(b), [])

    def test_an_issue_that_is_named_is_in_issues(self):
        self.refused(lambda b: b["issues"].pop(0), "lanes.1: names street #12, which is not in issues")
        self.refused(lambda b: b["issues"].pop(), "notes.count-port: names the-count #1")
        self.refused(lambda b: b["issues"].pop(2), "told.street-9: names street #9")

    def test_an_issue_that_is_no_issue_is_refused_and_does_not_crash(self):
        self.refused(lambda b: b["issues"].append({"repo": [], "number": 1, "title": "x"}), "issues.4.repo")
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
        names.update(["written", "planner", "note"])
        # Each has a line of its own, which starts with its name.
        for name in sorted(names):
            self.assertRegex(board.FIELDS, r"(?m)^ *%s\b" % name, name)
        for name in ("letter", "last_letter", "goals", "from"):
            self.assertNotRegex(board.FIELDS, r"(?m)^ *%s  " % name, name)

    def test_the_example_in_the_rules_is_in_order(self):
        text = (SCRIPT.parent / "board.md").read_text(encoding="utf-8")
        example = text.split("```json\n", 1)[1].split("```", 1)[0]
        b = json.loads(example)
        b["version"] = board.VERSION
        self.assertEqual(board.check(b), [])
        for part in board.empty():
            if part != "version":
                self.assertTrue(b[part], part)


class Paths(unittest.TestCase):
    def test_an_item_is_found_by_its_number_its_id_or_its_terminal(self):
        b = whole()
        self.assertEqual(board.get(b, "lanes.2.state"), "waiting")
        self.assertEqual(board.get(b, "offers.3.repo"), "tofu")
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

    def test_pick_moves_an_offer_to_the_lanes(self):
        b = whole()
        board.pick(b, "3", "go", "2026-12-24 10:00")
        self.assertEqual(b["offers"], [])
        lane = b["lanes"][-1]
        self.assertEqual(lane["picked"], {"at": "2026-12-24 10:00", "words": "go"})
        self.assertEqual(lane["state"], "running")
        self.assertEqual(lane["steps"][0], {"name": "start", "done": False, "by": "session"})
        self.assertNotIn("why", lane)
        self.assertEqual(board.check(b), [])
        with self.assertRaises(board.Refused):
            board.pick(b, "3", "go", "x")
        with self.assertRaises(board.Refused):
            board.pick(b, "1", "go", "x")

    def test_pick_keeps_who_runs_a_step_and_what_it_waits_for(self):
        b = whole()
        b["offers"][0]["steps"] = [{"name": "install main: tofu", "by": "releaser", "after": 1}]
        board.pick(b, "3", "3", "x")
        self.assertEqual(b["lanes"][-1]["steps"], [{"name": "install main: tofu", "done": False, "by": "releaser", "after": 1}])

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


class Upgrade(unittest.TestCase):
    """A file whose lanes have letters, met by a planner that names them by number."""

    def test_letters_become_numbers_everywhere(self):
        b = lettered()
        self.assertEqual(board.upgrade(b), {"A": 1, "B": 2, "C": 3})
        self.assertEqual(board.check(b), [])
        want = whole()
        self.assertEqual([l["number"] for l in b["lanes"] + b["offers"]], [1, 2, 3])
        # What the person said is what they said.
        self.assertEqual(b["lanes"][0]["picked"]["words"], "A and B")
        for lane in b["lanes"] + want["lanes"]:
            lane.pop("picked")
        for part in ("lanes", "offers", "asks", "waits", "could", "told"):
            self.assertEqual(b[part], want[part], part)
        self.assertEqual(b["notes"], [])
        self.assertNotIn("goals", b)
        # The goal's own issue was named by the goals alone.
        self.assertEqual([(i["repo"], i["number"]) for i in b["issues"]], [("street", 12), ("tofu", 8), ("street", 9)])

    def test_a_goals_issue_that_a_lane_names_too_is_kept(self):
        b = lettered()
        b["offers"][0]["issues"].append({"repo": "pasta", "number": 12})
        board.upgrade(b)
        self.assertIn({"repo": "pasta", "number": 12, "title": "the search goal"}, b["issues"])
        self.assertEqual(board.check(b), [])

    def test_two_letters_and_what_only_the_old_form_had(self):
        b = lettered()
        b["last_letter"] = "DB"
        b["lanes"][0]["letter"], b["lanes"][1]["letter"], b["offers"][0]["letter"] = "CW", "CY", "DB"
        b["lanes"][1]["waits_for"] = b["lanes"][1]["steps"][1]["after"] = "CW"
        b["lanes"][1]["note"] = "after lane CW, not lane ZZ"
        b["offers"][0]["from"] = "the review of Tofu"
        b["asks"][0].update(lanes=["CY"], say=["wait for lane CW", "leave it out"])
        b["waits"][0]["lane"] = "CW"
        b["could"].append({"id": "x", "about": "Tofu", "text": "its bar is tall, by lane DB"})
        self.assertEqual(board.upgrade(b), {"CW": 1, "CY": 2, "DB": 3})
        self.assertEqual(board.check(b), [])
        self.assertEqual(b["lanes"][1]["note"], "after lane 1, not lane ZZ")
        self.assertEqual(b["asks"][0]["say"], ["wait for lane 1", "leave it out"])
        self.assertEqual(len(b["could"]), 1)
        self.assertEqual(b["plan"][-1], "To sort: Tofu: its bar is tall, by lane 3")

    def test_a_board_of_this_version_is_left_as_it_is(self):
        b = whole()
        self.assertIsNone(board.upgrade(b))
        self.assertEqual(b, whole())

    def test_a_broken_one_does_not_crash(self):
        for b in ({"version": 1}, {"version": 1, "lanes": 3, "offers": [1], "could": "x", "plan": 2},
                  {"version": 1, "lanes": [{"letter": ["A"], "steps": "x"}], "asks": [{"lanes": 1, "say": 2}]}):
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


class Commands(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "dev" / "board.json"
        env = patch.dict(os.environ, {"DEV_BOARD": str(self.path), "HC_TERMINAL_ID": "t5"})
        env.start()
        self.addCleanup(env.stop)

    def run_it(self, *argv, stdin=""):
        out = io.BytesIO()
        with patch.object(board.sys, "stdout", type("O", (), {"buffer": out})()):
            status = board.main(list(argv), stdin=lambda: stdin)
        return status, out.getvalue().decode("utf-8")

    def read(self):
        return json.loads(self.path.read_bytes().decode("utf-8"))

    def test_write_makes_the_file_and_its_folder_and_stamps_it(self):
        status, said = self.run_it("write", stdin=json.dumps(whole()))
        self.assertEqual(status, 0, said)
        b = self.read()
        self.assertEqual(b["planner"], "t5")
        self.assertRegex(b["written"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertIn("2 lanes: 1 stopped, 2 waiting", said)
        self.assertIn("1 on offer: 3", said)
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
        b = self.read()
        self.assertEqual([l["number"] for l in b["lanes"]], [1, 2, 3])
        self.assertRegex(b["lanes"][2]["picked"]["at"], r"^\d{4}-\d\d-\d\d \d\d:\d\d$")
        self.assertEqual(self.run_it("pick", "3", "go")[0], 1)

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

    def test_the_next_lane_takes_the_lowest_number_that_is_free(self):
        self.assertIn("the next lane is 4", self.run_it("write", stdin=json.dumps(whole()))[1])
        self.assertIn("the next lane is 3", self.run_it("del", "offers.3")[1])
        b = whole()
        b["lanes"][0]["number"] = 5
        b["lanes"][1].update(state="running")
        b["lanes"][1].pop("waits_for")
        b["lanes"][1]["steps"][1].pop("after")
        b["waits"], b["notes"], b["plan"] = [], [], []
        self.assertIn("the next lane is 1", self.run_it("write", stdin=json.dumps(b))[1])
        self.assertIn("the next lane is 1", self.run_it("write", stdin="{}")[1])

    def test_lanes_are_kept_in_the_order_of_their_numbers(self):
        b = whole()
        b["lanes"].reverse()
        b["offers"].insert(0, dict(b["offers"][0], number=4))
        self.run_it("write", stdin=json.dumps(b))
        self.assertEqual([l["number"] for l in self.read()["lanes"]], [1, 2])
        self.assertEqual([l["number"] for l in self.read()["offers"]], [3, 4])

    def test_a_board_of_five_says_to_offer_no_more_lanes(self):
        b = whole()
        self.assertNotIn("offer no more", self.run_it("write", stdin=json.dumps(b))[1])
        for number in (4, 5):
            b["offers"].append(dict(b["offers"][0], number=number))
        said = self.run_it("write", stdin=json.dumps(b))[1]
        self.assertIn("the next lane is 6 · offer no more lanes: 5 are on the board", said)

    def test_a_lane_as_a_value_is_its_number(self):
        self.run_it("write", stdin=json.dumps(whole()))
        status, said = self.run_it("set", "lanes.1.state", "waiting", "lanes.1.waits_for", "2")
        self.assertEqual(status, 0, said)
        self.assertEqual(self.read()["lanes"][0]["waits_for"], 2)

    def test_set_needs_pairs(self):
        self.assertEqual(self.run_it("set", "lanes.1.state")[0], 2)
        self.assertEqual(self.run_it("set", "a", "1", "b")[0], 2)

    def test_del_and_get(self):
        self.run_it("write", stdin=json.dumps(whole()))
        self.assertEqual(self.run_it("del", "could.pasta-port")[0], 0)
        self.assertEqual(self.read()["could"], [])
        status, said = self.run_it("get", "lanes.1.steps.0")
        self.assertEqual(json.loads(said), whole()["lanes"][0]["steps"][0])
        status, said = self.run_it("get")
        self.assertEqual(json.loads(said)["version"], 2)

    def test_a_file_with_letters_is_told_and_then_written_with_numbers(self):
        self.path.parent.mkdir(parents=True)
        raw = json.dumps(dict(lettered(), last_letter="C")).encode("utf-8")
        self.path.write_bytes(raw)
        status, said = self.run_it("check")
        self.assertEqual(status, 0, said)
        self.assertIn("A is lane 1, B is lane 2, C is lane 3", said)
        self.assertEqual(json.loads(self.run_it("get", "lanes.2.waits_for")[1]), 1)
        self.assertEqual(self.path.read_bytes(), raw)
        status, said = self.run_it("set", "lanes.1.steps.1.done", "true")
        self.assertEqual(status, 0, said)
        self.assertIn("A is lane 1", said)
        b = self.read()
        self.assertEqual((b["version"], b["lanes"][0]["number"]), (2, 1))
        self.assertNotIn("letter", self.path.read_text(encoding="utf-8"))
        self.assertNotIn("A is lane 1", self.run_it("check")[1])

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
        self.run_it("set", "plan.0", "Once lane 3 is picked: Tofu's release.")
        status, said = self.run_it("del", "offers.3")
        self.assertEqual(status, 1)
        self.assertIn("plan.0: says lane 3, which is not there", said)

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


if __name__ == "__main__":
    unittest.main()
