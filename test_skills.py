from pathlib import Path
import tempfile
import unittest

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
]


def skill(folder, text):
    path = Path(folder) / "skills" / "one" / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


class SkillsTest(unittest.TestCase):
    def test_every_skill_in_the_repo_passes(self):
        for path in sorted(HERE.glob("skills/*/SKILL.md")):
            self.assertEqual(check_skills.check(path), [], path.parent.name)

    def test_taken_and_refused(self):
        for text in TAKEN:
            check_skills.value(text)
        for text in REFUSED:
            with self.assertRaises(ValueError, msg=text):
                check_skills.value(text)

    @unittest.skipUnless(yaml, "PyYAML is not installed")
    def test_what_it_takes_is_what_yaml_reads(self):
        for text in TAKEN:
            self.assertEqual(yaml.safe_load("k: " + text), {"k": check_skills.value(text)}, text)
        for path in sorted(HERE.glob("skills/*/SKILL.md")):
            text = path.read_bytes().decode("utf-8")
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
            "---\nname: one\ndescription:\n---\n": ["description: empty"],
            "---\nname: one\ndescription: x\ndescription: y\n---\n": ["description: given twice"],
            "---\nname: one\ndescription: >\n  folded\n---\n": None,
        }
        with tempfile.TemporaryDirectory() as tmp:
            for text, wrong in cases.items():
                found = check_skills.check(skill(tmp, text))
                if wrong is None:
                    self.assertTrue(found, text)
                else:
                    self.assertEqual(found, wrong, text)

    def test_the_line_names_the_skill_and_the_status_is_1(self):
        import io
        from unittest.mock import patch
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


if __name__ == "__main__":
    unittest.main()
