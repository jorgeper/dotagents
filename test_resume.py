import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "statusline"))
import statusline_resume as resume  # noqa: E402

TOKEN = "dummy-token-replace-me"
FOLDER = "C:\\src\\app" if os.name == "nt" else "/src/app"


def decoded(text):
    """What a terminal reads in a report: its keys, checked against the token as the sequence says."""
    body, mac = re.match(r"\x1b\]7577;(.*):mac=([0-9a-f]{64})\x1b\\$", text).groups()
    assert mac == hashlib.sha256(("%s:%s" % (body, TOKEN)).encode()).hexdigest()
    pairs = dict(pair.split("=", 1) for pair in body.split(":"))
    b64 = lambda value: base64.b64decode(value, validate=True).decode("utf-8")
    pairs["argv"] = [b64(a) for a in pairs["argv"].split(",")]
    pairs["cwd"] = b64(pairs["cwd"])
    return pairs


class ResumeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "cache", "said.json")
        self.kept = os.path.join(self.tmp.name, "kept.jsonl")
        open(self.kept, "w").close()
        self.env = {"OSC7577_TOKEN": TOKEN, "CLAUDE_PID": "4711"}
        self.told = []
        self.works = True

    def given(self, session="aaaa-1", effort="high", model="claude-opus-5-6", kept=True, **more):
        d = {"session_id": session, "model": {"id": model}, "workspace": {"project_dir": FOLDER},
             "cwd": os.path.join(FOLDER, "sub"), "transcript_path": self.kept if kept else self.kept + ".none"}
        if effort:
            d["effort"] = {"level": effort}
        return dict(d, **more)

    def report(self, d, now=1000):
        def write(pid, text):
            if self.works:
                self.told.append((pid, text))
            return self.works
        return resume.report(d, env=self.env, write=write, now=now, path=self.path)

    def test_the_conversation_the_model_and_the_effort(self):
        self.assertTrue(self.report(self.given()))
        pid, text = self.told[0]
        said = decoded(text)
        self.assertEqual((pid, said["pid"], said["time"]), (4711, "4711", "1000"))
        self.assertEqual(said["argv"], ["claude", "--resume", "aaaa-1", "--model", "claude-opus-5-6", "--effort", "high"])
        self.assertEqual(said["cwd"], FOLDER)   # where the conversation is kept, not the folder it is in now

    def test_a_session_with_nothing_said_in_it_is_opened_anew(self):
        self.report(self.given(kept=False))
        self.assertEqual(decoded(self.told[0][1])["argv"], ["claude", "--model", "claude-opus-5-6", "--effort", "high"])

    def test_a_model_without_effort(self):
        self.report(self.given(effort=None))
        self.assertNotIn("--effort", decoded(self.told[0][1])["argv"])

    def test_the_same_is_told_once_and_again_after_a_while(self):
        self.assertTrue(self.report(self.given()))
        self.assertFalse(self.report(self.given(), now=1001))
        self.assertTrue(self.report(self.given(), now=1000 + resume.AGAIN))

    def test_each_change_is_told(self):
        for d in (self.given(), self.given(effort="low"), self.given(effort="low", model="claude-sonnet-5-6"),
                  self.given(session="bbbb-2")):     # the last: /clear, or another conversation
            self.assertTrue(self.report(d))
        self.assertIn("bbbb-2", decoded(self.told[-1][1])["argv"])

    def test_a_process_id_used_again_in_another_terminal_is_told(self):
        self.report(self.given())
        self.env["OSC7577_TOKEN"] = "another-token-of-22-ch"
        self.assertTrue(self.report(self.given(), now=1001))

    def test_what_was_not_told_is_tried_again(self):
        self.works = False
        self.assertFalse(self.report(self.given()))
        self.works = True
        self.assertTrue(self.report(self.given(), now=1001))

    def test_nothing_is_told_without_a_token_or_claude(self):
        for name in ("OSC7577_TOKEN", "CLAUDE_PID"):
            env, self.env = self.env, {k: v for k, v in self.env.items() if k != name}
            self.assertFalse(self.report(self.given()))
            self.env = env
        self.assertEqual(self.told, [])

    def test_what_cannot_be_told_is_left(self):
        for d in ({}, {"session_id": None}, self.given(session="--help"), self.given(session="a\nb"),
                  self.given(workspace={"project_dir": "app"}), self.given(workspace={"project_dir": FOLDER + "x" * 2000})):
            self.assertFalse(self.report(d))
        self.assertEqual(self.told, [])

    def test_the_token_is_not_sent_or_written_down(self):
        self.report(self.given())
        with open(self.path, encoding="utf-8") as f:
            kept = f.read()
        self.assertNotIn(TOKEN, kept + self.told[0][1])

    def test_a_broken_file_of_what_was_told(self):
        os.makedirs(os.path.dirname(self.path))
        for text in ("{", "[]", '{"4711": 1}', '{"4711": ["x", "y"]}'):
            with open(self.path, "w") as f:
                f.write(text)
            self.assertTrue(self.report(self.given()))
            os.remove(self.path)

    def test_sessions_that_ended_long_ago_are_dropped(self):
        self.report(self.given())
        self.env["CLAUDE_PID"] = "4712"
        self.report(self.given(), now=1000 + 86400)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(list(json.load(f)), ["4712"])


if __name__ == "__main__":
    unittest.main()
