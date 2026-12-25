import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "skills" / "dev-restart" / "restart.py"

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("restart", str(SCRIPT))
restart = importlib.util.module_from_spec(spec)
spec.loader.exec_module(restart)


def terminal(address, state=None, app="claude-code", front="claude.exe", pid=1, cwd="/src/a", msg="", **labels):
    return {"address": address, "state": "live", "cwd": cwd, "title": "a title",
            "status": {"app": app, "state": state, "msg": msg} if state else None,
            "foreground": {"name": front, "pid": pid},
            "labels": dict({"where": "a / " + address}, **{k.replace("_", "."): v for k, v in labels.items()})}


def claude(pid, status="idle", cwd="/src/a", session=None, name="a name"):
    return {"pid": pid, "status": status, "cwd": cwd, "sessionId": session or "id-%s" % pid, "name": name}


def facts(found=(), listed=(), me=None, mine=None, changes=(), unseen=(), blind=False, programs=(), shells=0, told={}):
    with mock.patch.object(restart, "effort", lambda session: None), \
            mock.patch.object(restart, "told", lambda entry: told.get(entry["pid"])):
        return restart.Facts(restart.sessions(list(found), list(listed), me, mine), list(programs), shells,
                             list(changes), list(unseen), blind)


def said(*args, **kw):
    return "\n".join(restart.lines(facts(*args, **kw)))


class Answer(unittest.TestCase):
    def first(self, *args, **kw):
        return said(*args, **kw).splitlines()[0][len("Restart now: "):]

    def test_yes_with_nothing_at_work(self):
        self.assertEqual("yes", self.first())
        self.assertEqual("yes", self.first([terminal("t1", "done"), terminal("t2", "idle", pid=2)]))

    def test_the_one_that_asks_leaves_itself_out(self):
        self.assertEqual("yes", self.first([terminal("t1", "working")], [claude(1, "busy")], me="t1"))
        self.assertEqual("yes", self.first([], [claude(1, "busy", session="me")], mine="me"))
        self.assertEqual("wait", self.first([terminal("t1", "working")], me="t2"))

    def test_wait_for_one_at_work_and_at_what(self):
        got = said([terminal("t1", "working", msg="Running the tests")])
        self.assertIn("Restart now: wait", got)
        self.assertIn("a / t1 (t1): working, now: Running the tests", got)

    def test_one_at_a_question_is_said_as_that(self):
        got = said([terminal("t1", "blocked")])
        self.assertIn("Restart now: wait", got)
        self.assertIn("stands at a question", got)

    def test_no_while_a_release_or_an_install_runs(self):
        for run in ("a/release", "a/release-1.2.0", "a/install-main", "a/rollback"):
            for state in ("working", "blocked"):
                self.assertEqual("no", self.first([terminal("t1", state, dev_run=run), terminal("t2", "working", pid=2)]))

    def test_a_releaser_that_is_asked_is_told_to_look_at_itself(self):
        got = said([terminal("t1", "working", dev_run="a/release-1.2.0")], me="t1")
        self.assertIn("Half way in one is a no, and only it knows:\n- a / t1 (t1): a/release-1.2.0", got)

    def test_a_cleanup_or_a_setup_is_waited_for(self):
        for run in ("a/cleanup", "a/setup"):
            self.assertEqual("wait", self.first([terminal("t1", "working", dev_run=run)]))

    def test_a_releaser_that_stopped_or_ended_holds_up_nothing(self):
        got = said([terminal("t1", "done", dev_run="a/release-1.2.0")])
        self.assertIn("Restart now: yes", got)
        self.assertIn("Stopped with steps left, nothing to cut off:\n- a / t1 (t1): a/release-1.2.0", got)
        got = said([terminal("t1", "done", dev_ran="a/release-1.2.0")])
        self.assertNotIn("steps left", got)
        self.assertIn("has ended and is not needed again", got)

    def test_not_committed_is_no_reason_to_wait(self):
        got = said(changes=[("/src/a", 1), ("/src/b", 12)])
        self.assertIn("Restart now: yes", got)
        self.assertIn("/src/a: 1 change\n- /src/b: 12 changes", got)

    def test_never_a_yes_when_the_sessions_were_not_read(self):
        self.assertEqual("cannot tell", self.first(blind=True, unseen=["Herdr"]))
        self.assertEqual("wait", self.first([], [claude(1, "busy")], blind=True))


class Sessions(unittest.TestCase):
    def test_one_in_both_lists_is_one_with_its_own_conversation(self):
        got = said([terminal("t1", "done", pid=7)], [claude(7, session="abc")])
        self.assertEqual(1, got.count("type  "))
        self.assertIn("in /src/a type  claude --resume abc", got)

    def test_claude_codes_own_word_counts_when_herdr_says_done(self):
        self.assertIn("Restart now: wait", said([terminal("t1", "done", pid=7)], [claude(7, "busy")]))

    def test_a_word_that_is_not_known_is_taken_for_work(self):
        self.assertIn("Restart now: wait", said([], [claude(7, "compacting")]))

    def test_one_outside_herdr_is_seen(self):
        got = said([], [claude(7, "busy", name="in a window")])
        self.assertIn("in a window, not in Herdr: working", got)
        self.assertNotIn("Open Herdr", got)
        self.assertIn("open a terminal in its folder", got)

    def test_a_background_session_with_no_program_is_nothing_to_cut_off(self):
        entry = dict(claude(None), state="blocked")
        del entry["pid"], entry["status"]
        self.assertNotIn("a name", said([], [entry]))
        self.assertIn("Restart now: yes", said([], [entry]))

    def test_with_another_program_in_front_the_folder_tells_which(self):
        got = said([terminal("t1", "done", front="node", pid=1)], [claude(9, session="abc")])
        self.assertIn("claude --resume abc", got)
        self.assertNotIn("not in Herdr", got)

    def test_two_in_one_folder_are_not_guessed_at(self):
        got = said([terminal("t1", "done", pid=1), terminal("t2", "done", pid=2)])
        self.assertEqual(2, got.count("claude --resume"))
        self.assertNotIn("--continue", got)
        self.assertIn("claude --continue", said([terminal("t1", "done")]))

    def test_an_agent_that_ended_is_a_shell(self):
        for front in ("powershell.exe", "-zsh", "/bin/bash"):
            self.assertIsNone(restart.harness(terminal("t1", "working", front=front)))
        self.assertIsNone(restart.harness(terminal("t1", None, front="node")))

    def test_a_script_in_a_shell_is_seen_and_an_empty_shell_is_not(self):
        for front, argv, want in (
                ("bash.exe", ["bash", "Z:/src/x/install.sh", "--release"], "bash install.sh"),
                ("bash", ["bash", "/src/x/install.sh"], "bash install.sh"),
                ("bash", ["bash", "-c", "TOKEN=s3cret ./x.sh"], "bash with a command"),
                ("wsl.exe", ["C:\\Windows\\system32\\bash.EXE", "install.sh"], "bash install.sh"),
                ("cmd.exe", ["cmd", "/c", "setup.bat"], "cmd setup.bat"),
                ("cmd.exe", ["cmd", "/k"], None), ("bash", ["bash"], None), ("zsh", ["-zsh"], None), ("bash", ["bash", "-l"], None),
                ("powershell.exe", ["powershell.exe", "-NoExit", "-Command", "$global:x = 1"], None),
                ("powershell.exe", None, None)):
            t = terminal("t1", None, front=front)
            t["foreground"]["argv"] = argv
            self.assertEqual(want, restart.script(t))

    def test_the_other_harnesses(self):
        self.assertEqual("copilot", restart.harness(terminal("t1", "done", app="github-copilot", front="copilot.exe")))
        self.assertEqual("codex", restart.harness(terminal("t1", "done", app="codex", front="codex")))
        self.assertEqual("pi", restart.harness(terminal("t1", "done", app="pi", front="node")))
        self.assertIn("what opens pi again", said([terminal("t1", "done", app="pi", front="node")]))


class ComesBack(unittest.TestCase):
    def test_the_words_follow_the_one_place(self):
        found = [terminal("t1", "done"), terminal("t2", "done", app="codex", front="codex")]
        with mock.patch.dict(restart.COMES_BACK, claude=restart.BY_HAND, codex=restart.UNTRIED):
            got = said(found, [claude(1)], told={1: "t1"})
        self.assertIn("Does not come back by itself:\n- a / t1", got)
        self.assertIn("has not been tried. If not:\n- a / t2", got)
        self.assertIn("The tabs of Claude Code listed above hold a plain shell", got)
        self.assertIn("Every other session of Codex should be there", got)
        with mock.patch.dict(restart.COMES_BACK, claude=restart.BY_ITSELF, codex=restart.BY_ITSELF):
            got = said(found, [claude(1)], told={1: "-"})
        self.assertNotIn("type  ", got)
        self.assertNotIn("plain shell", got)
        self.assertIn("Every session of Claude Code and Codex should be there", got)

    def test_a_claude_session_the_terminal_was_not_told_of_does_not_come_back(self):
        got = said([terminal("t1", "done"), terminal("t2", "done", pid=2)], [claude(1), claude(2)], told={1: "t1"})
        self.assertNotIn("a / t1", got)
        self.assertIn("Does not come back by itself:\n- a / t2 (t2), which should once it has answered something more: in "
                      "/src/a type  claude --resume id-2", got)

    def test_told_is_of_this_process_and_not_of_an_earlier_one(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(restart.os.path, "expanduser", lambda path: home):
            folder = Path(home) / ".claude" / "cache" / "statusline-resume"
            folder.mkdir(parents=True)
            (folder / "7").write_text("x 1")
            os.utime(str(folder / "7"), (1000, 1000))
            self.assertEqual("-", restart.told({"pid": 7, "startedAt": 999000}))
            self.assertIsNone(restart.told({"pid": 7, "startedAt": 1001000}))
            self.assertIsNone(restart.told({"pid": 8, "startedAt": 999000}))

    def test_two_in_one_folder_that_herdr_opened_again_are_told_apart(self):
        found = [terminal("t1", "done", front="hc.exe", pid=91), terminal("t2", "done", front="hc.exe", pid=92)]
        got = said(found, [claude(7, session="abc"), claude(8, "busy", session="def")], told={7: "t2", 8: "t1"})
        self.assertNotIn("type  ", got)
        self.assertNotIn("not in Herdr", got)
        self.assertIn("Would be cut off:\n- a / t1", got)

    def test_outside_herdr_nothing_comes_back(self):
        with mock.patch.dict(restart.COMES_BACK, claude=restart.BY_ITSELF):
            self.assertIn("Does not come back by itself:", said([], [claude(7)]))


class Reading(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def git(self, folder, *args):
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=a", "-c", "user.email=a@example.com"] + list(args),
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def test_the_effort_is_the_last_answers(self):
        folder = self.home / "projects" / "x"
        folder.mkdir(parents=True)
        rows = [{"type": "assistant", "effort": "low"}, {"type": "assistant", "effort": "high"}, {"type": "user"}]
        (folder / "abc.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + '\n{"type":"assistant","eff', "utf-8")
        with mock.patch.dict(os.environ, CLAUDE_CONFIG_DIR=str(self.home)):
            self.assertEqual("claude --resume abc --effort high", restart.resume({"sessionId": "abc"}))
            self.assertEqual("claude --resume other", restart.resume({"sessionId": "other"}))

    def test_changes_in_clones_and_worktrees_and_nothing_is_written(self):
        clean, dirty = self.home / "clean", self.home / "dirty"
        for repo in (clean, dirty):
            repo.mkdir()
            self.git(repo, "init", "-b", "main")
            (repo / "f").write_text("1")
            self.git(repo, "add", "f")
            self.git(repo, "commit", "-m", "f")
        tree = self.home / "dirty-work" / "1-x"
        self.git(dirty, "worktree", "add", "-b", "work/1-x", str(tree))
        (tree / "new").write_text("1")
        (dirty / "f").write_text("22")
        os.utime(str(clean / "f"), (1, 1))  # what makes git status refresh the index, when it may
        before = (clean / ".git" / "index").read_bytes()
        trees = restart.checkouts(str(self.home), [str(tree), str(self.home / "gone")])
        self.assertEqual(3, len(trees))
        changed, unread = restart.changes(trees)
        self.assertEqual([("dirty", 1), ("1-x", 1)], [(name.split("/")[-1], n) for name, n in changed])
        self.assertEqual([], unread)
        self.assertEqual(before, (clean / ".git" / "index").read_bytes())

    def test_a_stopped_herdr_is_not_started(self):
        asked = []

        def run(*argv):
            asked.append(argv)
            raise restart.Failed('{"error":{"kind":"unavailable"}}')
        with mock.patch.object(restart, "run", run), self.assertRaises(restart.Failed):
            restart.terminals()
        self.assertEqual([("hc", "server", "status")], asked)

    def test_terminals_elsewhere_and_closed_ones_are_left_out(self):
        def run(*argv):
            if argv[1] == "server":
                return "{}"
            if argv[1] == "ls":
                return json.dumps({"terminals": [{"address": a} for a in ("t1", "t2", "box/t3")]})
            if argv[2] == "t2":
                raise restart.Failed('{"error":{"kind":"not_found"}}')
            return json.dumps(terminal(argv[2], "done"))
        with mock.patch.object(restart, "run", run):
            self.assertEqual(["t1"], [t["address"] for t in restart.terminals()])

    def read(self, terminals, agents, installed=("hc", "claude"), **env):
        def listed(*argv):
            if isinstance(agents, Exception):
                raise agents
            return agents

        def found():
            if isinstance(terminals, Exception):
                raise terminals
            return terminals
        with mock.patch.object(restart, "terminals", found), mock.patch.object(restart, "data", listed), \
                mock.patch.object(restart.shutil, "which", lambda name: name if name in installed else None), \
                mock.patch.object(restart, "clones_home", lambda: None), mock.patch.dict(os.environ, env):
            if "HC_TERMINAL_ID" not in env:
                os.environ.pop("HC_TERMINAL_ID", None)
            return restart.read()

    def test_what_could_not_be_read_is_said(self):
        broken, gone = restart.Failed("it broke"), restart.Failed("unavailable")
        self.assertTrue(self.read(broken, []).blind)
        self.assertTrue(self.read(gone, [], HC_TERMINAL_ID="t1").blind)  # this session is in it, so it runs
        self.assertFalse(self.read(gone, []).blind)
        self.assertFalse(self.read(broken, [], installed=("claude",)).blind)
        self.assertTrue(self.read(gone, broken).blind)
        got = self.read([terminal("t1", "done")], broken)
        self.assertFalse(got.blind)
        self.assertIn("Claude Code did not say", got.unseen[0])

    def test_a_program_is_named_without_its_command_line(self):
        t = terminal("t1", None, front="bun.exe")
        t["foreground"]["argv"] = ["bun", "--token", "s3cret"]
        got = "\n".join(restart.lines(self.read([t, terminal("t2", None, front="bash")], [])))
        self.assertIn("a / t1 (t1): bun", got)
        self.assertNotIn("s3cret", got)
        self.assertNotIn("a / t2", got)
        self.assertIn("Open Herdr", got)


if __name__ == "__main__":
    unittest.main()
