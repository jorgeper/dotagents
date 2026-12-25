import copy
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SKILL = HERE / "skills" / "dev-dispatch"
SCRIPT = SKILL / "models.py"

# No __pycache__ beside the script: install.sh copies the whole folder to a machine.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("models", str(SCRIPT))
models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(models)

OPUS, SONNET, FABLE, HAIKU = "claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2", "claude-haiku-5-5"


def opened(model, effort):
    return ["claude", "--model", model, "--effort", effort]


def with_codex():
    """The settings with a second family, as a later version would have it."""
    s = copy.deepcopy(models.START)
    s["families"]["codex"] = {
        "name": "Codex", "efforts": ["low", "medium", "high"],
        "models": {"luna": {"id": "luna-1", "name": "Luna"}, "sol": {"id": "sol-1", "name": "Sol"}},
        "light": models.on("luna", "medium"), "usual": models.on("sol", "medium"), "hard": models.on("sol", "high")}
    return s


class Rules(unittest.TestCase):
    def setUp(self):
        self.s = copy.deepcopy(models.START)

    def test_what_it_starts_with(self):
        self.assertEqual(models.check(self.s), [])
        for args, want in ((("planner",), opened(OPUS, "high")), (("thinker",), opened(OPUS, "high")),
                           (("reviewer",), opened(OPUS, "high")), (("releaser",), opened(SONNET, "high")),
                           (("worker",), opened(OPUS, "medium")), (("worker", "light"), opened(SONNET, "medium")),
                           (("worker", "usual"), opened(OPUS, "medium")), (("worker", "hard"), opened(OPUS, "high"))):
            self.assertEqual(models.argv(self.s, *args)[0], want, args)

    def test_a_fixed_worker_is_the_same_for_all_work_and_the_table_is_kept(self):
        models.change(self.s, "worker", "opus", "high")
        for level in (None,) + models.LEVELS:
            self.assertEqual(models.argv(self.s, "worker", level)[0], opened(OPUS, "high"))
        self.assertEqual(self.s["families"], models.START["families"])
        models.change(self.s, "worker", "picked")
        self.assertEqual(self.s, models.START)

    def test_only_workers_are_picked(self):
        for what in ("reviewer", "light"):
            with self.assertRaises(models.Refused):
                models.change(self.s, what, "picked")
        with self.assertRaises(models.Refused):
            models.argv(self.s, "thinker", "light")

    def test_a_model_named_alone_has_the_effort_the_table_gives_it(self):
        models.change(self.s, "releaser", "sonnet")
        self.assertEqual(self.s["kinds"]["releaser"], models.on("sonnet", "medium"))
        models.change(self.s, "usual", "opus", "high")
        models.change(self.s, "reviewer", "opus")
        self.assertEqual(self.s["kinds"]["reviewer"], models.on("opus", "high"))
        models.change(self.s, "light", "haiku")
        self.assertEqual(self.s["families"]["claude"]["light"], models.on("haiku", "medium"))

    def test_a_setting_never_has_fable_above_medium(self):
        for what in models.KINDS + models.LEVELS:
            besides = models.change(self.s, what, "fable", "max")
            self.assertIn("Fable 5.2 stops at medium", besides)
        self.assertEqual(models.check(self.s), [])
        self.assertEqual(models.change(self.s, "planner", "fable", "low"), "")
        self.s["kinds"]["planner"]["effort"] = "high"
        self.assertEqual(models.check(self.s), ["kinds.planner has Fable 5.2 at high, and a setting has it at medium at most"])

    def test_one_session_has_what_the_person_named(self):
        for kind, model, effort, want in (
                ("worker", "fable", None, opened(FABLE, "medium")), ("worker", "fable", "high", opened(FABLE, "high")),
                ("worker", None, "extra high", opened(OPUS, "xhigh")), ("thinker", "Opus 5.6", None, opened(OPUS, "medium")),
                ("reviewer", "sonnet", "max", opened(SONNET, "max")), ("releaser", None, "low", opened(SONNET, "low")),
                ("worker", HAIKU, None, opened(HAIKU, "medium")), ("worker", "claude-opus-5-5", None, opened("claude-opus-5-5", "medium"))):
            self.assertEqual(models.argv(self.s, kind, None, model, effort)[0], want)
        self.assertEqual(self.s, models.START)

    def test_crank_it_up_is_one_step_more_on_the_same_model(self):
        for setting, want in ((("opus", "medium"), ("opus", "high")), (("opus", "high"), ("opus", "xhigh")), (("haiku", "low"), ("haiku", "medium")),
                              (("claude-opus-5-5", "medium"), ("claude-opus-5-5", "high"))):
            self.assertEqual(models.cranked(self.s, models.on(*setting)), (models.on(*want), ""))
        for setting, why in ((("opus", "xhigh"), "Opus 5.6 is at extra high, and \"crank it up\" goes no further. Max has to be named."),
                             (("opus", "max"), "Opus 5.6 is at max, and \"crank it up\" goes no further."),
                             (("fable", "low"), "Fable 5.2 stays at low"), (("fable", "medium"), "Fable 5.2 stays at medium")):
            same, said = models.cranked(self.s, models.on(*setting))
            self.assertEqual(same, models.on(*setting))
            self.assertTrue(said.startswith(why), said)
            self.assertEqual("Max" in said, setting[1] == "xhigh")
        # A family without extra high goes to its last.
        self.assertEqual(models.cranked(with_codex(), models.on("sol", "medium"))[0], models.on("sol", "high"))
        self.assertIn("goes no further", models.cranked(with_codex(), models.on("sol", "high"))[1])

    def test_what_is_no_model_or_no_effort_is_refused(self):
        for model, effort in (("gemini", None), ("opus", "very"), ("--opus", None)):
            with self.assertRaises(models.Refused):
                models.argv(self.s, "worker", None, model, effort)
            with self.assertRaises(models.Refused):
                models.change(self.s, "worker", model, effort)
        # A rule only has a model that is listed: the words of the file are the listed ones.
        with self.assertRaises(models.Refused):
            models.change(self.s, "worker", "claude-opus-5-5")

    def test_there_is_room_for_another_family(self):
        s = with_codex()
        self.assertEqual(models.check(s), [])
        models.change(s, "light", "luna", "low")
        self.assertEqual(s["families"]["codex"]["light"], models.on("luna", "low"))
        self.assertEqual(s["families"]["claude"]["light"], models.on("sonnet", "medium"))
        self.assertIn("Light work of Codex: Luna, low", models.show(s))
        models.change(s, "reviewer", "sol", "high")
        self.assertEqual(models.check(s), [])
        with self.assertRaises(models.Refused):
            models.argv(s, "reviewer")
        s["families"]["claude"]["light"] = models.on("sol", "medium")
        self.assertEqual(len(models.check(s)), 1)

    def test_what_is_wrong_is_said(self):
        def bad(change):
            s = with_codex()
            change(s)
            errs = models.check(s)
            self.assertTrue(errs)
            return "\n".join(errs)

        self.assertIn("version", bad(lambda s: s.update(version=2)))
        self.assertIn("kinds.thinker", bad(lambda s: s["kinds"].pop("thinker")))
        self.assertIn("kinds.thinker", bad(lambda s: s["kinds"].update(thinker={"picked": True})))
        self.assertIn("kinds.cook", bad(lambda s: s["kinds"].update(cook=models.on("opus", "low"))))
        self.assertIn("kinds.worker.model", bad(lambda s: s["kinds"].update(worker=models.on(["opus"], "low"))))
        self.assertIn("kinds.worker.effort", bad(lambda s: s["kinds"].update(worker=models.on("sol", "max"))))
        self.assertIn("families.claude.hard", bad(lambda s: s["families"]["claude"].pop("hard")))
        self.assertIn("families.codex", bad(lambda s: s["families"].update(codex=[])))
        self.assertIn("medium", bad(lambda s: s["families"]["codex"].update(efforts=["low", "high"])))
        self.assertIn("another family", bad(lambda s: s["families"]["codex"]["models"].update(opus={"id": "x", "name": "X"})))
        self.assertIn("claude", bad(lambda s: s["families"].pop("claude")))
        for junk in ([], None, "x", {"version": 1}, {"version": 1, "families": {"claude": 3}, "kinds": {}}):
            self.assertTrue(models.check(junk), junk)

    def test_the_skill_says_what_the_file_starts_with(self):
        # Jackrabbit reads both lists out of the skill's text, by these two patterns, until it reads the file.
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        item = re.search(r'^\s*\|\s*Claude Code\s*\|\s*`(\["claude"[^`]*\])`', text, re.M)
        think = re.search(r'A thinker\b[\s\S]{0,240}?`(\["claude"[^`]*\])`', text)
        self.assertEqual(json.loads(item.group(1)), models.argv(self.s, "worker")[0])
        self.assertEqual(json.loads(think.group(1)), models.argv(self.s, "thinker")[0])


class File(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "dev" / "models.json"

    def run_it(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT)] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=dict(os.environ, DEV_MODELS=str(self.path), PYTHONIOENCODING="ascii"))

    def held(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def put(self, value):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def test_the_first_command_makes_it(self):
        ran = self.run_it("argv", "worker")
        self.assertEqual((ran.returncode, json.loads(ran.stdout)), (0, opened(OPUS, "medium")))
        self.assertEqual(self.held(), models.START)
        self.assertIn(b"one that does not is usual", self.run_it("show").stdout)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["models.json"])

    def test_a_change_holds_for_the_next_one(self):
        ran = self.run_it("set", "releaser", "sonnet")
        self.assertIn(b"Releasers and the other runners always run on Sonnet 5.6, medium, from the next one on. It was Sonnet 5.6, high.", ran.stdout)
        self.assertNotIn(b"It was", self.run_it("set", "releaser", "sonnet").stdout)
        self.assertEqual(json.loads(self.run_it("argv", "releaser").stdout), opened(SONNET, "medium"))
        said = self.run_it("set", "light", "haiku", "extra", "high").stdout
        self.assertIn(b"Haiku 5.5, extra high. It was Sonnet 5.6, medium. It holds from the next worker on.", said)
        self.assertEqual(json.loads(self.run_it("argv", "worker", "light").stdout), opened(HAIKU, "xhigh"))
        self.assertIn(b"from the next worker on", self.run_it("set", "usual", "sonnet").stdout)
        self.assertIn(b"Light work: Haiku 5.5, extra high", self.run_it("show").stdout)
        said = self.run_it("set", "planner", "fable", "max").stdout
        self.assertIn(b"The next planner is to run on Fable 5.2, medium", said)
        self.assertIn(b"with: claude --model claude-fable-5-2 --effort medium\n", said)
        self.assertIn(b"+ Start", said)
        for what, follows in (("thinker", False), ("usual", False), ("worker", False), ("reviewer", True), ("light", True)):
            self.assertEqual(b"+ Start" not in self.run_it("set", what, "opus", "low").stdout, follows, what)
        self.run_it("set", "worker", "picked")
        self.assertIn(b"It was picked.", self.run_it("set", "worker", "opus", "high").stdout)
        self.assertIn(b"not used now", self.run_it("set", "hard", "opus", "xhigh").stdout)
        self.assertIn(b"not used", self.run_it("show").stdout)

    def test_one_session_changes_nothing(self):
        self.run_it("show")
        before = self.path.read_bytes()
        self.assertEqual(json.loads(self.run_it("argv", "thinker", "--model", "fable", "--effort", "high").stdout), opened(FABLE, "high"))
        ran = self.run_it("argv", "thinker", "--up")
        self.assertEqual((json.loads(ran.stdout), ran.stderr), (opened(OPUS, "xhigh"), b""))
        self.assertEqual(json.loads(self.run_it("argv", "worker", "--model", "sonnet", "--up").stdout), opened(SONNET, "high"))
        # Where it does nothing the session is opened all the same, and why is beside the list.
        ran = self.run_it("argv", "thinker", "--model", "fable", "--up")
        self.assertEqual((ran.returncode, json.loads(ran.stdout)), (0, opened(FABLE, "medium")))
        self.assertIn(b"Fable 5.2 stays at medium", ran.stderr)
        self.assertEqual(self.run_it("argv", "thinker", "--effort", "high", "--up").returncode, 2)
        self.assertEqual(self.path.read_bytes(), before)

    def test_refused_prints_nothing_that_would_be_given_on(self):
        for value in ("{", {"version": 9}, {}):
            self.put(value)
            before = self.path.read_bytes()
            for args in (("argv", "worker"), ("set", "worker", "opus"), ("show",)):
                ran = self.run_it(*args)
                self.assertEqual((ran.returncode, ran.stdout), (1, b""), args)
                self.assertIn(b"Refused", ran.stderr)
            self.assertEqual(self.path.read_bytes(), before)

    def test_a_newer_model_reaches_a_file_that_is_there(self):
        old = copy.deepcopy(models.START)
        old["families"]["claude"]["models"]["opus"].update(id="claude-opus-5-5", name="Opus 5.5")
        old["kinds"]["reviewer"] = models.on("haiku", "low")
        self.put(old)
        self.assertEqual(json.loads(self.run_it("argv", "worker").stdout), opened(OPUS, "medium"))
        want = copy.deepcopy(models.START)
        want["kinds"]["reviewer"] = models.on("haiku", "low")
        self.assertEqual(self.held(), want)

    def test_what_someone_else_wrote_meanwhile_is_kept(self):
        path = str(self.path)
        models.load(path)
        save, theirs = models.save, []

        def overtaken(settings, at, read):
            if not theirs:
                other, held = models.load(at)
                models.change(other, "thinker", "sonnet", "low")
                theirs.append(save(other, at, held))
            return save(settings, at, read)

        with patch.object(models, "save", overtaken):
            models.put_in(path, "reviewer", "haiku", "low")
        self.assertEqual(self.held()["kinds"]["thinker"], models.on("sonnet", "low"))
        self.assertEqual(self.held()["kinds"]["reviewer"], models.on("haiku", "low"))
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["models.json"])

    def test_words_that_are_no_command(self):
        for args in ((), ("argv", "cook"), ("set", "worker"), ("argv", "worker", "easy"), ("argv", "worker", "--mod", "opus"), ("sets",)):
            self.assertEqual(self.run_it(*args).returncode, 2, args)
        self.assertFalse(self.path.exists())
        self.assertIn(b"kinds", self.run_it("fields").stdout)


if __name__ == "__main__":
    unittest.main()
