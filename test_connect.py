import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "skills" / "librarian-connect" / "connect.py"

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("connect", str(SCRIPT))
connect = importlib.util.module_from_spec(spec)
spec.loader.exec_module(connect)

TOKEN = "sm_" + "x" * 40
RUNNING = "Librarian 0.2.0 is running, since 2026-12-24T03:14:21.090Z.\nCore: http://127.0.0.1:4980\n"
STOPPED = "Librarian is not running. Start it with `librarian start`.\n"
NO_TOKEN = "Give the access token in LIBRARIAN_MCP_TOKEN: in the environment, or in the .env."
REFUSED = "Whatever answers on port 4980 did not accept the token. Is it another app's core?"
GOT = ("librarian:\n  Scope: User config (available in all your projects)\n  Status: ok\n  Type: stdio\n"
       "  Command: librarian\n  Args: mcp\n")


def answers(text, is_error=False, tools=10):
    """What `librarian mcp` writes for connect.ASK."""
    lines = [
        {"jsonrpc": "2.0", "id": 1, "result": {"serverInfo": {"name": "librarian"}}},
        {"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "t%d" % i} for i in range(tools)]}},
        {"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": text}], "isError": is_error}},
    ]
    return "".join(json.dumps(l) + "\n" for l in lines)


class Machine:
    """A made-up machine: a Librarian that runs or not, with its tokens, and Claude Code's connections."""

    def __init__(self, home, running=True, installed=True, claude=True):
        self.home = home
        self.running = running
        self.installed = installed
        self.claude = claude
        self.tokens = {}          # name -> value, in Librarian
        self.connection = None    # what `claude mcp get librarian` prints
        self.made = 0
        self.calls = []
        self.environ = {"LIBRARIAN_HOME": home}
        with open(os.path.join(home, ".env"), "wb") as f:
            f.write(b"LIBRARIAN_TOKEN=owner\n")

    def which(self, name):
        return name if (name == "librarian" and self.installed) or (name == "claude" and self.claude) else None

    def kept(self):
        with open(os.path.join(self.home, ".env"), "rb") as f:
            for line in f.read().splitlines():
                if line.startswith(b"LIBRARIAN_MCP_TOKEN="):
                    return line.split(b"=", 1)[1].decode()
        return None

    def run(self, argv, feed=None):
        self.calls.append(list(argv))
        if argv[0] == "claude":
            if argv[1:4] == ["mcp", "get", "librarian"]:
                return (0, self.connection, "") if self.connection else (1, "", 'No MCP server named "librarian".')
            if argv[1:3] == ["mcp", "add"]:
                self.connection = GOT
                return 0, "Added stdio MCP server librarian", ""
        if argv[:2] == ["librarian", "status"]:
            return (0, RUNNING, "") if self.running else (1, "", STOPPED)
        if argv[:2] == ["librarian", "mcp"]:
            if self.kept() is None:
                return 1, "", NO_TOKEN
            if not self.running:
                return 0, answers(STOPPED.strip(), True), ""
            if self.kept() not in self.tokens.values():
                return 0, answers(REFUSED, True), ""
            return 0, answers('{"name": "librarian"}'), ""
        if argv[:3] == ["librarian", "token", "create"]:
            if not self.running:
                return 1, "", STOPPED
            if argv[3] in self.tokens:
                return 1, "", "There is already a token named %s." % argv[3]
            self.made += 1
            self.tokens[argv[3]] = "%s%d" % (TOKEN, self.made)
            return 0, self.tokens[argv[3]] + "\n", ""
        if argv[:3] == ["librarian", "token", "revoke"]:
            self.tokens.pop(argv[3], None)
            return 0, "The token %s no longer works." % argv[3], ""
        raise AssertionError("not expected: %r" % (argv,))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.m = Machine(self.tmp.name)
        self.out = io.BytesIO()
        fake = type("Out", (), {"buffer": self.out})()
        p = patch.object(connect.sys, "stdout", fake)
        p.start()
        self.addCleanup(p.stop)

    def said(self):
        return self.out.getvalue().decode("utf-8")

    def look(self):
        return dict((p[0], p) for p in connect.look(self.m.run, self.m.which, self.m.environ))

    def setup(self, name="claude-code", renew=False):
        return connect.setup(name, renew, self.m.run, self.m.which, self.m.environ)


class EnvFile(unittest.TestCase):
    def test_a_token_is_a_line_with_a_value(self):
        self.assertTrue(connect.has_token(b"A=1\nLIBRARIAN_MCP_TOKEN=sm_x\n"))
        self.assertTrue(connect.has_token(b"  LIBRARIAN_MCP_TOKEN = \"sm_x\"\r\n"))
        self.assertFalse(connect.has_token(b"A=1\n"))
        self.assertFalse(connect.has_token(b"LIBRARIAN_MCP_TOKEN=\n"))
        self.assertFalse(connect.has_token(b"LIBRARIAN_MCP_TOKEN=''\n"))
        self.assertFalse(connect.has_token(b"# LIBRARIAN_MCP_TOKEN=sm_x\n"))
        self.assertFalse(connect.has_token(b"OTHER_LIBRARIAN_MCP_TOKEN=sm_x\n"))

    def test_the_line_is_added_at_the_end_and_the_rest_is_kept(self):
        self.assertEqual(connect.with_token(b"A=1\n# note\nB=2", "sm_x"), b"A=1\n# note\nB=2\nLIBRARIAN_MCP_TOKEN=sm_x\n")
        self.assertEqual(connect.with_token(b"", "sm_x"), b"LIBRARIAN_MCP_TOKEN=sm_x\n")

    def test_the_line_takes_the_place_of_the_one_there(self):
        self.assertEqual(connect.with_token(b"A=1\nLIBRARIAN_MCP_TOKEN=old\nB=2\nLIBRARIAN_MCP_TOKEN=older\n", "sm_x"),
                         b"A=1\nLIBRARIAN_MCP_TOKEN=sm_x\nB=2\n")

    def test_windows_line_ends_are_kept(self):
        self.assertEqual(connect.with_token(b"A=1\r\nB=2\r\n", "sm_x"), b"A=1\r\nB=2\r\nLIBRARIAN_MCP_TOKEN=sm_x\r\n")

    def test_the_file_is_written_whole_and_nothing_is_left_beside_it(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, ".env")
            with open(path, "wb") as f:
                f.write(b"A=1\n")
            connect.keep_token(path, "sm_x")
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b"A=1\nLIBRARIAN_MCP_TOKEN=sm_x\n")
            self.assertEqual(os.listdir(d), [".env"])


class Answers(unittest.TestCase):
    def test_a_good_answer_counts_the_tools(self):
        self.assertEqual(connect.read_answers(0, answers("{}", tools=7), ""), (True, "Librarian accepts the kept token: 7 tools."))

    def test_a_refused_token_is_said_as_that(self):
        ok, sentence = connect.read_answers(0, answers(REFUSED, True), "")
        self.assertFalse(ok)
        self.assertIn("refuses the kept token", sentence)

    def test_another_refusal_is_given_in_its_own_words(self):
        ok, sentence = connect.read_answers(0, answers("Librarian is not running.", True), "")
        self.assertFalse(ok)
        self.assertIn("Librarian is not running.", sentence)

    def test_no_answer_gives_what_the_command_said(self):
        ok, sentence = connect.read_answers(1, "", NO_TOKEN + "\n")
        self.assertFalse(ok)
        self.assertIn("exit 1", sentence)
        self.assertIn("Give the access token", sentence)

    def test_what_is_not_json_is_passed_over(self):
        self.assertTrue(connect.read_answers(0, "a warning\n" + answers("{}"), "")[0])


class ClaudeHolds(unittest.TestCase):
    def test_the_connection_this_script_adds(self):
        self.assertTrue(connect.claude_holds(GOT))

    def test_a_full_path_and_a_shell_in_front(self):
        self.assertTrue(connect.claude_holds("  Command: C:\\Users\\me\\.bun\\bin\\librarian.cmd\n  Args: mcp\n"))
        self.assertTrue(connect.claude_holds("  Command: cmd\n  Args: /c librarian mcp\n"))

    def test_something_else_under_the_name(self):
        self.assertFalse(connect.claude_holds("  Type: http\n  URL: http://127.0.0.1:4980/mcp\n"))
        self.assertFalse(connect.claude_holds("  Command: node\n  Args: server.mjs\n"))
        self.assertFalse(connect.claude_holds("  Command: librarian\n  Args: serve\n"))


class Look(Base):
    def test_not_installed_is_the_only_thing_said(self):
        self.m.installed = False
        parts = self.look()
        self.assertEqual(list(parts), ["command"])
        self.assertFalse(parts["command"][1])
        self.assertEqual(self.m.calls, [])

    def test_stopped_and_nothing_made(self):
        self.m.running = False
        parts = self.look()
        self.assertFalse(parts["running"][1])
        self.assertIn("librarian start", parts["running"][3])
        self.assertFalse(parts["token"][1])
        self.assertNotIn("accepted", parts)
        self.assertFalse(parts["claude"][1])

    def test_everything_there(self):
        self.setup()
        parts = self.look()
        self.assertEqual([k for k, p in parts.items() if not p[1]], [])
        self.assertEqual(list(parts), ["command", "running", "token", "accepted", "claude"])

    def test_a_revoked_token(self):
        self.setup()
        self.m.tokens.clear()
        parts = self.look()
        self.assertFalse(parts["accepted"][1])
        self.assertIn("--renew", parts["accepted"][3])

    def test_a_token_in_the_environment_counts(self):
        self.m.environ["LIBRARIAN_MCP_TOKEN"] = "sm_y"
        self.assertTrue(connect.token_kept(self.m.environ))

    def test_a_connection_that_launches_something_else(self):
        self.m.connection = "  Type: http\n  URL: http://127.0.0.1:1/mcp\n"
        parts = self.look()
        self.assertFalse(parts["claude"][1])
        self.assertIn("left as it is", parts["claude"][3])

    def test_no_claude_command(self):
        self.m.claude = False
        self.assertFalse(self.look()["claude"][1])


class Setup(Base):
    def test_it_makes_the_token_and_the_connection_and_never_says_the_token(self):
        self.assertEqual(self.setup(), 0)
        self.assertEqual(self.m.kept(), self.m.tokens["claude-code"])
        self.assertIn(["claude", "mcp", "add", "--scope", "user", "librarian", "--", "librarian", "mcp"], self.m.calls)
        self.assertNotIn("sm_", self.said())
        self.assertFalse(any("sm_" in w for call in self.m.calls for w in call))
        self.assertIn("Claude Code reaches Librarian", self.said())

    def test_a_second_time_makes_nothing(self):
        self.setup()
        kept, calls = self.m.kept(), len(self.m.calls)
        self.assertEqual(self.setup(), 0)
        self.assertEqual(self.m.kept(), kept)
        self.assertEqual(self.m.made, 1)
        self.assertFalse([c for c in self.m.calls[calls:] if c[1:3] in (["mcp", "add"], ["token", "create"])])

    def test_stopped_makes_nothing(self):
        self.m.running = False
        self.assertEqual(self.setup(), 1)
        self.assertIsNone(self.m.kept())
        self.assertIsNone(self.m.connection)
        self.assertIn("librarian start", self.said())

    def test_a_name_that_is_taken_is_refused_and_nothing_is_revoked(self):
        self.m.tokens["claude-code"] = "sm_elsewhere"
        self.assertEqual(self.setup(), 1)
        self.assertEqual(self.m.tokens["claude-code"], "sm_elsewhere")
        self.assertIsNone(self.m.kept())
        self.assertIn("--name", self.said())
        self.assertNotIn("sm_", self.said())

    def test_another_name(self):
        self.m.tokens["claude-code"] = "sm_elsewhere"
        self.assertEqual(self.setup(name="laptop"), 0)
        self.assertEqual(self.m.kept(), self.m.tokens["laptop"])

    def test_a_refused_token_is_left_without_renew(self):
        self.setup()
        old = self.m.kept()
        self.m.tokens.clear()
        self.assertEqual(self.setup(), 1)
        self.assertEqual(self.m.kept(), old)
        self.assertEqual(self.m.made, 1)

    def test_renew_puts_a_new_token_in_its_place(self):
        self.setup()
        old = self.m.kept()
        self.m.tokens["claude-code"] = "sm_other"
        self.assertEqual(self.setup(renew=True), 0)
        self.assertNotEqual(self.m.kept(), old)
        self.assertEqual(self.m.kept(), self.m.tokens["claude-code"])

    def test_renew_leaves_a_token_that_works(self):
        self.setup()
        old = self.m.kept()
        self.assertEqual(self.setup(renew=True), 0)
        self.assertEqual(self.m.kept(), old)
        self.assertNotIn(["librarian", "token", "revoke", "claude-code"], self.m.calls)

    def test_a_connection_that_launches_something_else_is_left(self):
        self.m.connection = "  Type: http\n  URL: http://127.0.0.1:1/mcp\n"
        self.assertEqual(self.setup(), 1)
        self.assertFalse([c for c in self.m.calls if c[1:3] == ["mcp", "add"]])

    def test_no_home_makes_no_token(self):
        os.remove(os.path.join(self.m.home, ".env"))
        self.assertEqual(self.setup(), 1)
        self.assertEqual(self.m.tokens, {})
        self.assertIn("librarian setup", self.said())


class Main(Base):
    def test_a_name_that_is_not_one(self):
        self.assertEqual(connect.main(["setup", "--name", "a b; rm"]), 2)

    def test_no_command_prints_how(self):
        self.assertEqual(connect.main([]), 2)
        self.assertIn("connect.py check", self.said())

    def test_the_script_is_python_3_7(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn(":=", source)
        self.assertNotIn("removeprefix", source)


if __name__ == "__main__":
    unittest.main()
