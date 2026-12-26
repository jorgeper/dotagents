import copy
import datetime
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SKILL = HERE / "skills" / "dev-dispatch"
SCRIPT = SKILL / "ran.py"

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL))
spec = importlib.util.spec_from_file_location("ran", str(SCRIPT))
ran = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ran)
models = ran.models
import board

OPUS, SONNET, FABLE = "claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2"
CRANKED, NAMED = ran.BY_PERSON
BRANCH, SLUG = "work/5-bar", "5-bar"
T = 1790000000


def session(*settings, first=""):
    return ran.Worked(first, [ran.Setting(*setting) for setting in settings])


class Line(unittest.TestCase):
    def setUp(self):
        self.s = copy.deepcopy(models.START)

    def line(self, got, *levels):
        return ran.line(self.s, got, levels, 3)

    def test_as_the_rule_says(self):
        self.assertEqual(self.line([session((SONNET, "medium"))], "light"), "Ran on Sonnet 5.6 at medium. Light work.")
        self.assertEqual(self.line([session((OPUS, "medium"))], "unsaid"), "Ran on Opus 5.6 at medium. Usual work (the issue does not say).")

    def test_why_it_did_not(self):
        self.assertEqual(self.line([session((SONNET, "high"), first="Work on #5. " + CRANKED)], "light"),
                         "Ran on Sonnet 5.6 at high. Light work, cranked up by the person.")
        self.assertEqual(self.line([session((FABLE, "xhigh"), first=NAMED)], "hard"),
                         "Ran on Fable 5.2 at extra high. Hard work, put on that by the person.")
        self.assertEqual(self.line([session((SONNET, "medium"), (OPUS, "high"))], "light"),
                         "Ran on Sonnet 5.6 at medium, then Opus 5.6 at high. Light work, changed while it was open.")
        self.assertEqual(self.line([session((SONNET, "high"), (OPUS, "high"), first=CRANKED)], "light"),
                         "Ran on Sonnet 5.6 at high, then Opus 5.6 at high. Light work, cranked up by the person, then changed while it was open.")

    def test_a_reason_that_is_not_known_is_not_guessed(self):
        self.assertEqual(self.line([session((OPUS, "high"))], "light"),
                         "Ran on Opus 5.6 at high. Light work.")

    def test_workers_that_are_fixed(self):
        models.change(self.s, "worker", "opus", "high")
        self.assertEqual(self.line([session((OPUS, "high"))], "light"), "Ran on Opus 5.6 at high. Light work. Workers always run on that.")
        # Said of all of it, or not at all.
        for got in ([session((OPUS, "high")), session((FABLE, "medium"), first=NAMED)], [session((OPUS, "high"), first=CRANKED)],
                    [session((OPUS, "medium"))], [session((OPUS, "high"), (FABLE, "low"))]):
            self.assertNotIn("always", self.line(got, "light"))

    def test_each_session_is_named(self):
        self.assertEqual(self.line([session((SONNET, "medium")), session((OPUS, "high"), first=NAMED)], "light"),
                         "Ran in 2 sessions: on Sonnet 5.6 at medium; on Opus 5.6 at high, put on that by the person. Light work.")

    def test_several_issues_go_by_the_hardest(self):
        self.assertEqual(self.line([session((OPUS, "high"))], "light", "hard", "unsaid"), "Ran on Opus 5.6 at high. Hard work (the hardest of its 3 issues).")
        self.assertEqual(self.line([session((OPUS, "medium"))], "unsaid", "unsaid"), "Ran on Opus 5.6 at medium. Usual work (the issues do not say).")

    def test_a_model_that_is_not_listed_and_an_effort_that_is_not_there(self):
        self.assertTrue(self.line([session(("claude-opus-4-1", None))], "usual").startswith("Ran on claude-opus-4-1. Usual work."))
        self.assertEqual(self.line([session((OPUS, None))], "usual"), "Ran on Opus 5.6. Usual work.")

    def test_the_skill_names_the_rows_as_the_board_writes_them(self):
        for name in ("SKILL.md", "board.md"):
            text = " ".join((SKILL / name).read_text(encoding="utf-8").split())
            rows = ['"%s"' % board.because({"runs": {"by": by}}) for by in ("cranked", "named")]
            self.assertTrue("row says " + " or ".join(rows) in text, name)

    def test_the_skill_has_the_sentences_that_are_looked_for(self):
        text = " ".join((SKILL / "SKILL.md").read_text(encoding="utf-8").split())
        for sentence in ran.BY_PERSON:
            self.assertTrue("`%s`" % sentence in text, sentence)


class Item(unittest.TestCase):
    """A worktree with commits, and what Claude Code would have kept of the sessions."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / SLUG
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.root / "claude"), DEV_MODELS=str(self.root / "models.json"),
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        for who in ("AUTHOR", "COMMITTER"):
            self.env.update({"GIT_%s_NAME" % who: "a", "GIT_%s_EMAIL" % who: "a@example.com"})
        self.folder.mkdir()
        self.git("init", "-q")
        self.git("checkout", "-q", "-b", "main")
        self.commit(T - 1000)
        self.git("checkout", "-q", "-b", BRANCH)

    def git(self, *args, **env):
        subprocess.run(["git"] + list(args), cwd=str(self.folder), env=dict(self.env, **env), check=True, stdout=subprocess.DEVNULL)

    def commit(self, at):
        self.git("commit", "-q", "--allow-empty", "-m", "x", GIT_AUTHOR_DATE="%d +0200" % at)

    def keep(self, name, *entries, project="Z--src-bar"):
        """Entries: ("said", text), or (at, model, effort, command, branch), a command that took 10 seconds."""
        def stamp(at):
            return datetime.datetime.fromtimestamp(at, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.5Z")

        lines = ['{"type":"mode"}']
        for n, entry in enumerate(entries):
            if entry[0] == "said":
                lines.append(json.dumps({"type": "user", "timestamp": stamp(T), "message": {"content": entry[1]}}))
                continue
            at, model, effort, command, branch = entry
            part = {"type": "tool_use", "id": str(n), "input": {"command": command}} if command else {"type": "text", "text": "é"}
            lines.append(json.dumps({"type": "assistant", "timestamp": stamp(at), "effort": effort, "gitBranch": branch,
                                     "message": {"model": model, "content": [part]}}))
            if command:
                lines.append(json.dumps({"type": "user", "timestamp": stamp(at + 10), "message": {
                    "content": [{"type": "tool_result", "tool_use_id": str(n)}]}}))
        at = self.root / "claude" / "projects" / project / (name + ".jsonl")
        at.parent.mkdir(parents=True, exist_ok=True)
        at.write_text("\n".join(lines) + '\n{"type":"assis', encoding="utf-8")

    def run_it(self, *levels):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.folder)] + list(levels), env=self.env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def says(self, want, *levels):
        got = self.run_it(*levels)
        self.assertEqual((got.stdout.decode("utf-8").strip(), got.stderr, got.returncode), (want, b"", 0))

    def test_the_session_that_made_the_commits(self):
        self.commit(T + 105)
        self.keep("a", ("said", "Work on issue #5. " + CRANKED), (T + 50, SONNET, "high", "", BRANCH), (T + 100, SONNET, "high", "git commit -m x", BRANCH),
                  (T + 200, FABLE, "medium", "", BRANCH))
        # One that only read here, a reviewer, and one at work elsewhere in the same second.
        self.keep("b", (T + 300, OPUS, "high", "git log # commits", BRANCH))
        self.keep("c", ("said", NAMED), (T + 100, OPUS, "max", "git commit -m y", "work/9-foo"), (T + 400, OPUS, "max", "ls " + SLUG, "main"))
        self.says("Ran on Sonnet 5.6 at high. Light work, cranked up by the person.", "light")

    def test_a_model_changed_before_the_last_commit(self):
        self.commit(T + 105)
        self.keep("a", (T + 50, SONNET, "medium", "", BRANCH), (T + 80, OPUS, "high", "", BRANCH), (T + 100, OPUS, "high", "git commit", BRANCH))
        self.says("Ran on Sonnet 5.6 at medium, then Opus 5.6 at high. Light work, changed while it was open.", "light")

    def test_two_sessions_one_of_them_in_the_main_checkout(self):
        self.commit(T + 105)
        self.commit(T + 505)
        self.keep("z", (T + 100, SONNET, "medium", "git commit", BRANCH))
        self.keep("a", (T + 450, FABLE, "low", "", "main"), (T + 500, OPUS, "high", "git -C ../bar-work/5-bar commit", "main"), project="other")
        self.says("Ran in 2 sessions: on Sonnet 5.6 at medium; on Opus 5.6 at high. Light work.", "light")

    def test_a_rebase_changes_nothing(self):
        self.commit(T + 105)
        self.keep("a", (T + 100, SONNET, "medium", "git commit", BRANCH))
        self.git("checkout", "-q", "main")
        self.commit(T + 300)
        self.git("checkout", "-q", BRANCH)
        self.git("rebase", "-q", "main")
        self.says("Ran on Sonnet 5.6 at medium. Light work.", "light")

    def test_what_landed_on_its_goals_branch_before_it_is_not_its_own(self):
        self.commit(T + 5)
        self.git("branch", "goal/search")
        self.git("config", "branch.%s.dev-base" % BRANCH, "goal/search")
        self.commit(T + 105)
        self.keep("a", (T + 100, SONNET, "medium", "git commit", BRANCH))
        self.says("Ran on Sonnet 5.6 at medium. Light work.", "light")

    def test_commits_of_something_else_are_not_spoken_for(self):
        for at in (105, 505, 905):
            self.commit(T + at)
        self.keep("a", (T + 100, SONNET, "medium", "git commit", BRANCH))
        self.says("Ran on Sonnet 5.6 at medium. Light work. Not known for 2 of its 3 commits.", "light")

    def test_a_commit_made_in_the_command_that_asks(self):
        self.commit(T + 105)
        self.keep("a", (T + 100, SONNET, "medium", "git commit", BRANCH))
        path = self.root / "claude" / "projects" / "Z--src-bar" / "a.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(line for line in lines if "tool_result" not in line), encoding="utf-8")
        # Of any other session it is not known when that command ended.
        self.env["CLAUDE_CODE_SESSION_ID"] = "b"
        self.assertEqual(self.run_it("light").stdout, b"")
        self.env["CLAUDE_CODE_SESSION_ID"] = "a"
        self.says("Ran on Sonnet 5.6 at medium. Light work.", "light")

    def test_nothing_is_said_when_it_is_not_known(self):
        def nothing(why):
            got = self.run_it("light")
            self.assertEqual((got.stdout, got.returncode), (b"", 1))
            self.assertIn(why, got.stderr)

        nothing(b"has no commits")
        self.commit(T + 105)
        nothing(b"no session of Claude Code")
        self.keep("a", (T + 100, "arn:aws:some/thing", "high", "git commit", BRANCH), (T + 300, OPUS, "high", "git commit", BRANCH))
        nothing(b"no session of Claude Code")

    def test_words_that_are_no_level(self):
        for levels in ((), ("easy",)):
            got = self.run_it(*levels)
            self.assertEqual((got.returncode, got.stdout), (2, b""))


if __name__ == "__main__":
    unittest.main()
