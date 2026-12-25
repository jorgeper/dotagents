import io
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import check_skills

try:
    import yaml
except ImportError:
    yaml = None

HERE = Path(__file__).resolve().parent

# Values the check takes, and values it refuses. Each refused one is not the string it looks like in
# YAML, or is not YAML at all.
TAKEN = [
    'Use when the person asks ("show me the goals", "how far is it"). Not for filing (dev-issues).',
    "'Use when asked (\"make a goal: I can find an old paste\"), or it''s reached.'",
    '"Says \\"make a goal: this\\" and a back\\\\slash."',
    "a time like 10:30 and a url like https://example.com/#top are plain",
    "ends with a hash#",
]
REFUSED = [
    'Use when asked ("make a goal: I can find an old paste").',
    "runs it # and says so",
    "ends with a colon:",
    '"starts quoted" and goes on',
    "'it's not closed right'",
    "'never closed",
    '"an escape \\n it does not take"',
    '"ends in a backslash\\"',
    "[a, list]",
    "{a: map}",
    "> folded",
    "| literal",
    "- an item",
    "*alias",
    "&anchor text",
    "!tag text",
    "@at",
    "`tick",
    "%percent",
    "=",
    "<<",
    "",
    "null",
    "~",
    "True",
    "yes",
    "No",
    "123",
    "1.5",
    "1e5",
    "0x1F",
    ".inf",
    "+1",
    "2026-12-24",
    "12:30:00",
    "a key:\tand a tab",
    "a tab\t#and a hash",
    "a bell \x07 in it",
    "a vertical tab \x0b in it",
    "a next line \x85 in it",
    "a line separator \u2028 in it",
]


def skill(folder, text):
    path = Path(folder) / "skills" / "one" / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


class SkillsTest(unittest.TestCase):
    def test_every_skill_in_the_repo_passes(self):
        for path in check_skills.skill_files(HERE):
            self.assertEqual(check_skills.check(path), [], path.parent.name)

    def test_taken_and_refused(self):
        for text in TAKEN:
            check_skills.yaml_value(text)
        for text in REFUSED:
            with self.assertRaises(ValueError, msg=text):
                check_skills.yaml_value(text)

    @unittest.skipUnless(yaml, "PyYAML is not installed")
    def test_what_it_takes_is_what_yaml_reads(self):
        for text in TAKEN:
            self.assertEqual(yaml.safe_load("k: " + text), {"k": check_skills.yaml_value(text)}, text)
        for text in REFUSED:
            try:
                read = yaml.safe_load("k: " + text)
            except yaml.YAMLError:
                continue
            # A quoted value the check refuses is one it is stricter about. So is 1e5: a number in YAML 1.2,
            # which PyYAML does not follow.
            if text[:1] not in ("'", '"') and text != "1e5":
                self.assertNotEqual(read, {"k": text}, text)
        for path in check_skills.skill_files(HERE):
            text = check_skills.skill_text(path)
            fields, wrong = check_skills.frontmatter(text)
            self.assertEqual(wrong, [])
            self.assertEqual(yaml.safe_load(text.split("\n---\n")[0][4:]), fields, path.parent.name)

    def test_the_file_around_the_values(self):
        cases = {
            "---\nname: one\ndescription: Does a thing.\n---\nbody\n": [],
            "---\r\nname: one\r\ndescription: Does a thing.\r\n---\r\nbody\r\n": [],
            "\ufeff---\nname: one\ndescription: x\n---\n": ["the first line is not ---"],
            "---\nname: one\ndescription: x\n": ["the frontmatter has no closing ---"],
            "---\nname: two\ndescription: x\n---\n": ["name: 'two' is not the folder's name, 'one'"],
            "---\nname: One Skill\ndescription: x\n---\n": ["name: 'One Skill' is not kebab-case"],
            "---\nname: one\n---\n": ["description: missing"],
            "---\nname: one\ndescription:\n---\n": ["description: has no value, which YAML reads as null"],
            "---\nname: one\ndescription: ''\n---\n": ["description: empty"],
            "---\nname: one\ndescription: x\nmodel:\n---\n": ["model: has no value, which YAML reads as null"],
            "---\nname: one\ndescription: x\ndescription: z\n---\n": ["description: given twice"],
            "---\nname: one\ndescription: >\n  folded\n---\n": None,
        }
        with tempfile.TemporaryDirectory() as tmp:
            for text, wrong in cases.items():
                found = check_skills.check(skill(tmp, text))
                if wrong is None:
                    self.assertTrue(found, text)
                else:
                    self.assertEqual(found, wrong, text)

    def test_a_description_or_a_name_too_long_for_an_agent(self):
        cases = {
            ("one", "x" * 1024): [],
            ("one", "x" * 1025): ["description: 1025 characters, and 1024 is the most Copilot CLI loads: 1 too many"],
            # Counted as Copilot CLI counts: bytes do not matter, and a character past U+FFFF is two.
            ("one", "x" * 1000 + "\u00e9" * 24): [],
            ("one", "x" * 1016 + "\U0001F600" * 4): [],
            ("one", "x" * 1018 + "\U0001F600" * 4): ["description: 1026 characters, and 1024 is the most Copilot CLI "
                                                     "loads: 2 too many"],
            # The value is counted, not how it is written: the quotes and a doubled ' are not part of it.
            ("one", "'" + "x" * 1020 + "it''s'"): [],
            ("one", "'" + "x" * 1021 + "it''s'"): ["description: 1025 characters, and 1024 is the most Copilot CLI "
                                                 "loads: 1 too many"],
            ("n" * 64, "x"): [],
            ("n" * 65, "x"): ["name: 65 characters, and 64 is the most Copilot CLI and Codex load: 1 too many"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            for (name, description), wrong in cases.items():
                path = Path(tmp) / "skills" / name / "SKILL.md"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f"---\nname: {name}\ndescription: {description}\n---\n".encode("utf-8"))
                self.assertEqual(check_skills.check(path), wrong, (name, description[-12:]))

    def test_the_line_names_the_skill_and_the_status_is_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill(tmp, '---\nname: one\ndescription: Use when ("make a goal: x").\n---\n')
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                self.assertEqual(check_skills.main(Path(tmp)), 1)
            self.assertIn("CHECK      skills/one/SKILL.md: description: holds a colon followed by a space",
                          out.getvalue())
            skill(tmp, "---\nname: one\ndescription: 'Use when (\"make a goal: x\").'\n---\n")
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                self.assertEqual(check_skills.main(Path(tmp)), 0)
            self.assertIn("ok         1 skills", out.getvalue())


class HowHard(unittest.TestCase):
    def test_both_commands_that_read_the_line_have_the_same_pattern(self):
        found = {}
        for skill in ("dev-issues", "dev-goals"):
            text = (HERE / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            found[skill] = re.findall(r'gsub\("\\r";""\) \| split\("\\n"\)\[\] \| (capture\("\^How hard: .+?\$"\))', text)
        self.assertEqual(len(found["dev-issues"]), 1)
        self.assertEqual(found["dev-goals"], found["dev-issues"])


if __name__ == "__main__":
    unittest.main()
