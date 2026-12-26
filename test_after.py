import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / "skills" / "dev-restart"))
import after  # noqa: E402

MADE, LOST = 1000000, 1900000    # when each terminal was made, and when Herdr brought it back

PROMPT = {"type": "user", "message": {"content": "Build it"}}
TOOL = {"type": "assistant", "message": {"stop_reason": "tool_use", "content": [{"type": "tool_use", "name": "Bash"}]}}
RESULT = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}
DONE = {"type": "assistant", "message": {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Done"}]}}
TIMED = {"type": "system", "subtype": "turn_duration"}


def said(text, **more):
    return dict({"type": "user", "message": {"content": text}}, **more)


class Case(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.root = Path(held.name)
        env = {"CLAUDE_CONFIG_DIR": str(self.root / "claude"), "HOME": str(self.root), "USERPROFILE": str(self.root)}
        patched = mock.patch.dict(os.environ, env)
        patched.start()
        self.addCleanup(patched.stop)

    def conversation(self, name, *entries, folder="a", at=LOST - 100):
        """A conversation that was opened in a folder, and that folder, with a repo in it."""
        place = self.root / folder
        (place / ".git").mkdir(parents=True, exist_ok=True)
        kept = self.root / "claude" / "projects" / after.re.sub(r"[^A-Za-z0-9]", "-", str(place))
        kept.mkdir(parents=True, exist_ok=True)
        path = kept / (name + ".jsonl")
        path.write_text("".join(json.dumps(dict(e, cwd=str(place))) + "\n" for e in entries), encoding="utf-8")
        os.utime(str(path), (at, at))
        return str(path)

    def told(self, terminal, session, at=LOST - 100, pid=7):
        folder = self.root / ".claude" / "cache" / "statusline-resume"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / str(pid)).write_text("mark %d %s %s" % (at, terminal, session), encoding="utf-8")

    def terminal(self, address, state=None, app="claude-code", folder="a", front=None, **labels):
        return {"address": address, "created_ms": MADE * 1000, "cwd": str(self.root / folder), "pid": 1,
                "status": {"app": app, "state": state} if state else None,
                "foreground": {"name": front or ("hc.exe" if state else "powershell.exe"), "pid": 5},
                "labels": dict({"where": "a / " + address}, **{k.replace("_", "."): v for k, v in labels.items()})}

    def lost(self, *terminals, listed=(), since=0, me=None, when=LOST):
        again = after.brought_back(terminals, since, me, lambda pid: when)
        return after.lost(again, terminals, list(listed), after.recorded())

    def one(self, *args, **kw):
        found = self.lost(*args, **kw)
        self.assertEqual(1, len(found))
        return found[0]


class Turn(Case):
    def how(self, *entries):
        return after.turn(self.conversation("x", *entries))

    def test_a_turn_with_no_end_was_cut_off(self):
        self.assertEqual(after.CUT, self.how(PROMPT))
        self.assertEqual(after.CUT, self.how(PROMPT, TOOL))
        self.assertEqual(after.CUT, self.how(PROMPT, TOOL, RESULT))
        self.assertEqual(after.CUT, self.how(PROMPT, DONE, TIMED, said("<task-notification>")))

    def test_a_turn_that_ended(self):
        self.assertEqual(after.ENDED, self.how(PROMPT, TOOL, RESULT, DONE, TIMED))
        self.assertEqual(after.ENDED, self.how(PROMPT, DONE))
        self.assertEqual(after.ENDED, self.how(PROMPT, TOOL, said("[Request interrupted by user for tool use]")))
        self.assertEqual(after.ENDED, self.how(PROMPT, dict(DONE, isApiErrorMessage=True)))

    def test_what_is_written_after_a_turn_does_not_count(self):
        later = [{"type": "system", "subtype": "away_summary"}, {"type": "mode"}, {"type": "last-prompt"}]
        self.assertEqual(after.ENDED, self.how(PROMPT, DONE, TIMED, *later))
        self.assertEqual(after.CUT, self.how(PROMPT, TOOL, *later))
        typed = [said("<command-name>/model</command-name>"), said("<local-command-stdout>Set"), said("x", isMeta=True)]
        self.assertEqual(after.ENDED, self.how(PROMPT, DONE, *typed))
        self.assertEqual(after.CUT, self.how(PROMPT, TOOL, dict(DONE, isSidechain=True)))

    def test_one_that_was_made_shorter_is_told_by_what_was_before_it(self):
        def shorter(trigger):
            return [{"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": trigger}},
                    said("This session is being continued", isCompactSummary=True)]
        for trigger in ("auto", "manual"):
            self.assertEqual(after.ENDED, self.how(PROMPT, DONE, TIMED, *shorter(trigger)))
            self.assertEqual(after.CUT, self.how(PROMPT, TOOL, RESULT, *shorter(trigger)))

    def test_a_line_that_was_cut_off_is_left(self):
        path = self.conversation("x", PROMPT, TOOL)
        with open(path, "ab") as f:
            f.write(b'{"type":"assis')
        self.assertEqual(after.CUT, after.turn(path))

    def test_nothing_known(self):
        self.assertEqual(after.UNKNOWN, self.how({"type": "mode"}))
        self.assertEqual(after.UNKNOWN, after.turn(str(self.root / "none")))


class BroughtBack(Case):
    def test_only_one_that_began_long_after_it_was_made(self):
        t = self.terminal("t1", "idle")
        self.assertEqual([], after.brought_back([t], 0, None, lambda pid: MADE + 1))
        self.assertEqual([], after.brought_back([t], 0, None, lambda pid: None))
        self.assertEqual([(t, LOST)], after.brought_back([t], 0, None, lambda pid: LOST))

    def test_not_the_one_that_asks_and_not_what_was_told(self):
        t = self.terminal("t1", "idle")
        self.assertEqual([], after.brought_back([t], 0, "t1", lambda pid: LOST))
        self.assertEqual([], after.brought_back([t], LOST + 1, None, lambda pid: LOST))

    def test_when_this_process_began(self):
        self.assertLess(abs(time.time() - after.began(os.getpid())), 600)
        self.assertIsNone(after.began(None))


class Back(Case):
    def test_cut_off_or_not_by_its_conversation(self):
        self.conversation("x", PROMPT, TOOL)
        self.conversation("y", PROMPT, DONE)
        listed = [{"pid": 5, "sessionId": "x"}]
        got = self.one(self.terminal("t1", "idle"), listed=listed)
        self.assertEqual((True, after.CUT), (got.back, got.how))
        listed = [{"pid": 5, "sessionId": "y"}]
        self.assertEqual(after.ENDED, self.one(self.terminal("t1", "idle"), listed=listed).how)

    def test_what_the_status_line_kept_says_which_conversation(self):
        self.conversation("x", PROMPT, TOOL)
        self.told("t1", "x")
        self.assertEqual(after.CUT, self.one(self.terminal("t1", "idle")).how)

    def test_one_at_work_again_needs_nothing(self):
        self.conversation("x", PROMPT, TOOL)
        self.told("t1", "x")
        self.assertEqual(after.AGAIN, self.one(self.terminal("t1", "working")).how)

    def test_one_that_is_back_is_never_a_tab_to_close(self):
        (self.root / "gone").mkdir()
        self.conversation("x", PROMPT, DONE, folder="gone")
        self.told("t1", "x")
        (self.root / "gone" / ".git").rmdir()
        for t in (self.terminal("t1", "idle", folder="gone", dev_item="r/gone"), self.terminal("t1", "idle", dev_ran="r/x")):
            self.assertEqual((after.ENDED, False), (self.one(t).how, self.one(t).over))

    def test_another_agent_is_not_known(self):
        got = self.one(self.terminal("t1", "idle", app="copilot"))
        self.assertEqual((after.UNKNOWN, "Copilot CLI"), (got.how, got.note))


class NotBack(Case):
    def test_its_own_conversation_when_that_was_kept(self):
        self.conversation("x", PROMPT, TOOL)
        self.conversation("newer", PROMPT, DONE, at=LOST - 1)
        self.told("t1", "x")
        got = self.one(self.terminal("t1"))      # also with no label
        self.assertEqual((False, after.CUT, "claude --resume x"), (got.back, got.how, got.typed))

    def test_else_the_newest_of_its_folder(self):
        self.conversation("old", PROMPT, DONE, at=LOST - 200)
        self.conversation("x", PROMPT, TOOL)
        got = self.one(self.terminal("t1", dev_item="r/a"))
        self.assertEqual("claude --resume x", got.typed)
        self.assertIn("newest of 2", got.note)

    def test_not_a_reviewers_nor_one_that_is_open_nor_one_from_before(self):
        self.conversation("x", PROMPT, TOOL, at=LOST - 300)
        self.conversation("review", said("You are a reviewer, as reviewer.md says"), TOOL)
        self.conversation("before", PROMPT, TOOL, at=MADE - 5)
        got = self.one(self.terminal("t1", dev_item="r/a"))
        self.assertEqual(("claude --resume x", ""), (got.typed, got.note))
        self.assertEqual("claude --resume review", self.one(self.terminal("t1", dev_review="r/a")).typed)
        # A tester's is no more the item's own than a reviewer's, and is found by its own label.
        self.conversation("try", said("You are a tester, as reviewer.md says"), TOOL)
        self.assertEqual("claude --resume x", self.one(self.terminal("t1", dev_item="r/a")).typed)
        self.assertEqual("claude --resume try", self.one(self.terminal("t1", dev_try="r/a")).typed)
        self.assertEqual("", self.one(self.terminal("t1", dev_item="r/a"), listed=[{"pid": 9, "sessionId": "x"}]).typed)

    def test_two_lost_in_one_folder_are_not_guessed(self):
        self.conversation("x", said("You are a releaser, as"), TOOL)
        self.conversation("y", said("You are a releaser, as"), TOOL)
        got = self.lost(self.terminal("t1", dev_run="r/release-1"), self.terminal("t2", dev_run="r/install-1"))
        self.assertEqual(["", ""], [s.typed for s in got])
        self.assertIn("one of 2", got[0].note)

    def test_opened_in_another_folder(self):
        self.conversation("x", PROMPT, TOOL, folder="b")
        self.told("t1", "x")
        self.assertRegex(self.one(self.terminal("t1")).typed, r"^cd '.*/b'; claude --resume x$")

    def test_one_that_was_worked_in_since_is_left_out(self):
        self.conversation("x", PROMPT, DONE, at=LOST + 50)
        self.assertEqual([], self.lost(self.terminal("t1", dev_item="r/a")))
        self.told("t1", "x", at=LOST + 50)
        self.assertEqual([], self.lost(self.terminal("t1")))

    def test_lost_beside_one_that_came_back_and_was_used(self):
        def began(entry, at):
            return dict(entry, timestamp=time.strftime("%Y-%m-%dT%H:%M:%S.120Z", time.gmtime(at)))
        self.conversation("x", PROMPT, TOOL)
        listed = [{"pid": 9, "sessionId": "other"}]
        self.conversation("other", began(PROMPT, LOST - 500), TOOL, at=LOST + 50)
        self.assertEqual("claude --resume x", self.one(self.terminal("t1", dev_item="r/a"), listed=listed).typed)
        self.conversation("other", began(PROMPT, LOST + 20), TOOL, at=LOST + 50)     # a new one, for the same item
        self.assertEqual([], self.lost(self.terminal("t1", dev_item="r/a"), listed=listed))

    def test_a_plain_shell_beside_it_does_not_count(self):
        self.conversation("x", PROMPT, TOOL)
        self.assertEqual("claude --resume x", self.one(self.terminal("t1", dev_item="r/a"), self.terminal("t2")).typed)

    def test_a_folder_inside_the_worktree(self):
        (self.root / "a" / ".git").mkdir(parents=True)
        (self.root / "a" / "web").mkdir()
        self.assertFalse(self.one(self.terminal("t1", folder="a/web", dev_item="r/a")).over)
        (self.root / "a" / ".git").rmdir()
        self.assertTrue(self.one(self.terminal("t1", folder="a/web", dev_item="r/a")).over)

    def test_the_first_words_are_those_that_dev_dispatch_gives(self):
        for kind in ("releaser", "runner", "reviewer", "thinker"):
            text = (HERE / "skills" / "dev-dispatch" / (kind + ".md")).read_text(encoding="utf-8")
            self.assertRegex(text, "> *You are a %s\\b" % kind)
        self.assertRegex((HERE / "skills" / "dev-dispatch" / "reviewer.md").read_text(encoding="utf-8"), "> *You are a tester\\b")

    def test_a_walkthrough_and_a_goals_guide_are_known_by_their_labels_and_first_words(self):
        self.conversation("x", PROMPT, TOOL, at=LOST - 300)
        self.conversation("walk", said("You are the walkthrough of the search goal, issue #12 of almanac: a session that holds no "
                                       "item and changes no file. Read walkthrough.md in the dev-dispatch skill's folder"), TOOL)
        # A walkthrough that did not come back is listed, with what it walks through and the line that opens it again.
        got = self.one(self.terminal("t1", dev_walk="almanac/search", dev_swarm="search"))
        self.assertEqual(("almanac/search", after.CUT, "claude --resume walk", ""), (got.holds, got.how, got.typed, got.note))
        # Its conversation is not an item's, though it was opened in the same folder.
        self.assertEqual("claude --resume x", self.one(self.terminal("t1", dev_item="r/a")).typed)
        # A goal's guide is a thinker by its label, and has first words of its own.
        self.conversation("guide", said("You are a goal's guide, as guide.md of the dev-dispatch skill says: read it first"), TOOL)
        self.assertEqual("claude --resume guide", self.one(self.terminal("t1", dev_think="almanac", dev_goal="almanac/12")).typed)
        self.assertEqual("claude --resume x", self.one(self.terminal("t1", dev_item="r/a")).typed)
        # With both kinds in the folder each is taken for what its labels say, and said to be a guess.
        self.conversation("think", said("You are a thinker, as thinker.md of the dev-dispatch skill says: read it first"), TOOL, at=LOST - 10)
        self.assertEqual("claude --resume think", self.one(self.terminal("t1", dev_think="almanac")).typed)
        self.assertEqual("claude --resume guide", self.one(self.terminal("t1", dev_think="almanac", dev_goal="almanac/-")).typed)
        self.assertEqual(("guide", "walkthrough", "thinker", ""),
                         tuple(after.first(self.conversation(str(n), said(words), TOOL))[0] for n, words in enumerate((
                             "You are a goal's guide, as", "You are the walkthrough of the search goal", "You are a thinker, as",
                             "You are the walkthrough.", ))))

    def test_a_thinker_attached_to_a_goal_and_a_guide_taken_off_keep_their_first_words(self):
        thinker = said("You are a thinker, as thinker.md of the dev-dispatch skill says: read it first")
        attached = self.terminal("t1", dev_think="almanac", dev_goal="almanac/12")
        plain = self.terminal("t2", dev_think="almanac")
        self.conversation("think", thinker, TOOL)
        self.assertEqual(("claude --resume think", ""), (self.one(attached).typed, self.one(attached).note))
        # Two that were lost there, whichever kind: not guessed, for either.
        self.conversation("other", thinker, TOOL)
        for got in self.lost(attached, plain):
            self.assertEqual(("", "one of 2 conversations of its folder, where 2 tabs were lost"), (got.typed, got.note))
        # An older guide whose tab was closed: a guide's words are likelier, and it is said that it is a guess.
        self.conversation("guide", said("You are a goal's guide, as guide.md of the dev-dispatch skill says"), TOOL, at=LOST - 60)
        got = self.one(attached)
        self.assertEqual("claude --resume guide", got.typed)
        self.assertIn("a guess: 3 conversations", got.note)

    def test_a_guide_that_was_taken_off_its_goal_is_found(self):
        self.conversation("guide", said("You are a goal's guide, as guide.md of the dev-dispatch skill says"), TOOL)
        self.assertEqual("claude --resume guide", self.one(self.terminal("t1", dev_think="almanac")).typed)

    def test_the_first_words_of_a_guide_and_a_walkthrough_are_those_that_are_given(self):
        folder = HERE / "skills" / "dev-dispatch"
        self.assertRegex((folder / "guide.md").read_text(encoding="utf-8"), "> *You are a goal's guide\\b")
        self.assertRegex((folder / "walkthrough.md").read_text(encoding="utf-8"), "> *You are the walkthrough of\\b")
        # The program that fills a run's places opens a walkthrough with the same words.
        self.assertIn('"You are the walkthrough of the %s goal', (folder / "swarm.py").read_text(encoding="utf-8"))
        self.assertIn('"dev.walk"', (folder / "swarm.py").read_text(encoding="utf-8"))

    def test_a_shell_that_was_always_one_is_left_out(self):
        self.conversation("x", PROMPT, TOOL)
        self.assertEqual([], self.lost(self.terminal("t1", dev_planner="t9")))

    def test_nothing_to_have_back(self):
        (self.root / "gone").mkdir()
        self.assertTrue(self.one(self.terminal("t1", folder="gone", dev_item="r/gone")).over)
        self.assertTrue(self.one(self.terminal("t1", dev_ran="r/release-1")).over)


class Said(Case):
    def lines(self, *terminals, now=LOST + 1000, me="t9", **kw):
        return "\n".join(after.lines(self.lost(*terminals, **kw), now, me))

    def test_nothing(self):
        self.assertEqual("Nothing was cut off.", self.lines())

    def test_each_in_its_part(self):
        self.conversation("x", PROMPT, TOOL)
        self.told("t1", "x")
        self.conversation("y", PROMPT, TOOL, folder="b")
        got = self.lines(self.terminal("t1", "idle", dev_item="r/a"), self.terminal("t2", folder="b", dev_item="r/b"))
        self.assertIn("Back, and cut off in the middle of something:\n- a / t1 (t1), r/a\n", got)
        self.assertIn("Not back, and cut off in the middle of something:\n- a / t2 (t2), r/b: in its tab type  "
                      "claude --resume y", got)
        self.assertIn("hc label t9 dev.restart=%d" % (LOST + 1), got)
        self.assertNotIn("TOO EARLY", got)

    def test_too_early(self):
        self.conversation("x", PROMPT, TOOL)
        self.assertIn("TOO EARLY", self.lines(self.terminal("t1", dev_item="r/a"), now=LOST + 5))


if __name__ == "__main__":
    unittest.main()
