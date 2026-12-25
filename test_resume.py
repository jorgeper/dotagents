import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

sys.dont_write_bytecode = True
STATUSLINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statusline")
sys.path.insert(0, STATUSLINE)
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
        self.folder = os.path.join(self.tmp.name, "cache", "told")
        self.kept = os.path.join(self.tmp.name, "kept.jsonl")
        open(self.kept, "w").close()
        self.env = {"OSC7577_TOKEN": TOKEN, "CLAUDE_PID": "4711"}     # and the id of the session, in report()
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
        env = dict({"CLAUDE_CODE_SESSION_ID": d.get("session_id")}, **self.env)
        return resume.report(d, now, env=env, write=write, folder=self.folder)

    def kept_files(self):
        found = {}
        for name in os.listdir(self.folder):
            with open(os.path.join(self.folder, name), encoding="utf-8") as f:
                found[name] = f.read()
        return found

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

    def test_the_terminal_is_kept_for_dev_restart(self):
        self.report(self.given())
        self.env["HC_TERMINAL_ID"] = "t7"
        self.report(self.given(effort="low"))
        self.assertEqual(self.kept_files()["4711"].split()[1:], ["1000", "t7", "aaaa-1"])

    def test_the_token_is_not_sent_or_written_down(self):
        self.report(self.given())
        self.assertNotIn(TOKEN, "".join(self.kept_files().values()) + self.told[0][1])

    def test_a_broken_file_of_what_was_told(self):
        os.makedirs(self.folder)
        for text in ("", "x", "x y", "x 1 2"):
            with open(os.path.join(self.folder, "4711"), "w") as f:
                f.write(text)
            self.assertTrue(self.report(self.given()))

    def test_a_change_and_back_is_told_when_nothing_can_be_kept(self):
        self.assertTrue(self.report(self.given()))
        with unittest.mock.patch.object(resume, "keep_told"):
            self.assertTrue(self.report(self.given(effort="low")))
        self.assertTrue(self.report(self.given()))
        self.assertIn("high", decoded(self.told[-1][1])["argv"])

    def test_a_made_up_session_in_the_shell_of_a_real_one_is_not_told(self):
        self.env["CLAUDE_CODE_SESSION_ID"] = "the-real-one"
        self.assertFalse(self.report(self.given()))
        self.assertEqual(self.told, [])

    def test_sessions_that_ended_long_ago_are_dropped(self):
        self.report(self.given())
        self.env["CLAUDE_PID"] = "4712"
        self.report(self.given(), now=1000 + resume.FORGET)
        self.assertEqual(list(self.kept_files()), ["4712"])

    @unittest.skipIf(os.name == "nt", "a pseudo terminal is made with pty, which Windows does not have")
    def test_a_program_with_no_terminal_of_its_own_reaches_claudes(self):
        # In the pseudo terminal runs a claude that is this python; its status line is in a session of its own.
        import pty
        env = {"OSC7577_TOKEN": TOKEN, "CLAUDE_CODE_SESSION_ID": "aaaa-1"}
        line = ("import json, os, sys, time; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
                "import statusline_resume as r; r.report(json.loads(sys.argv[2]), time.time(), folder=sys.argv[3])")
        pid, fd = pty.fork()
        if pid == 0:
            try:
                subprocess.call([sys.executable, "-c", line, STATUSLINE, json.dumps(self.given()), self.folder],
                                env=dict(os.environ, CLAUDE_PID=str(os.getpid()), **env), start_new_session=True,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            finally:
                os._exit(0)
        out = b""
        while True:
            try:
                got = os.read(fd, 4096)
            except OSError:     # how Linux says that the other end is closed
                break
            if not got:
                break
            out += got
        os.waitpid(pid, 0)
        os.close(fd)
        self.assertEqual(decoded(out.decode("ascii"))["argv"][:3], ["claude", "--resume", "aaaa-1"])


if __name__ == "__main__":
    unittest.main()
