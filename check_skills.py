"""Check that every skill's frontmatter is YAML that each agent reads the same way.

    python check_skills.py [the repo's folder]

Claude Code and Codex load a skill whose frontmatter is not valid YAML; Copilot CLI drops the skill
without a word. So the check is stricter than YAML, and needs no YAML parser: the frontmatter is one
`key: value` line for each key, and a value is plain text that YAML cannot read as anything else, or
is quoted whole. Copilot CLI also drops a skill whose description is too long, and Copilot CLI and Codex
one whose name is: `LONGEST` has how long. It ends with status 1 when a skill fails, with a line for each
thing that is wrong.
"""
from pathlib import Path
import re
import sys


KEY = re.compile(r"([A-Za-z][A-Za-z0-9_-]*):(?: (.*))?$")
NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*$")
NOT_PLAIN_START = "-?:,[]{}#&*!|>'\"%@`=<"   # kept wider than YAML's own rule
NOT_TEXT = {"null", "true", "false", "yes", "no", "on", "off", "y", "n"}   # YAML 1.1 reads these as no string
# The longest value that is loaded, and by whom: Copilot CLI 1.0.129 and Codex were tried, see #50.
LONGEST = {"name": (64, "Copilot CLI and Codex load"), "description": (1024, "Copilot CLI loads")}
QUOTE_IT = "put single quotes around the whole value, and write a ' inside it as ''"


def yaml_value(text):
    """The string a YAML value on one line stands for. ValueError says why it is not one."""
    text = text.strip(" ")
    for c in text:
        if c == "\t":
            raise ValueError("holds a tab, which YAML reads as the end of a key or the start of a comment")
        if ord(c) < 32 or 127 <= ord(c) < 160 or c in "\u2028\u2029\ufeff":
            raise ValueError(f"holds the character U+{ord(c):04X}, which YAML does not take in a value")
    if text[:1] == "'":
        inner = text[1:-1]
        if len(text) < 2 or text[-1] != "'" or "'" in inner.replace("''", ""):
            raise ValueError("starts with ' but is not single-quoted whole: write a ' inside it as ''")
        return inner.replace("''", "'")
    if text[:1] == '"':
        inner = text[1:-1]
        rest = inner.replace("\\\\", "").replace('\\"', "")
        if len(text) < 2 or text[-1] != '"' or inner.endswith("\\") and not inner.endswith("\\\\") \
                or '"' in rest or "\\" in rest:
            raise ValueError('starts with " but is not double-quoted whole, with no escape but \\" and \\\\')
        return re.sub(r"\\(.)", r"\1", inner)
    if not text:
        raise ValueError("has no value, which YAML reads as null")
    if text[0] in NOT_PLAIN_START:
        raise ValueError(f"starts with {text[0]}, which YAML reads as something else: {QUOTE_IT}")
    for mark, name in ((": ", "a colon followed by a space"), (" #", "a space followed by #")):
        if mark in text:
            raise ValueError(f"holds {name}, which ends a plain YAML value: {QUOTE_IT}")
    if text.endswith(":"):
        raise ValueError(f"ends with a colon: {QUOTE_IT}")
    if " " not in text and (text.lower() in NOT_TEXT or text[0] in "0123456789.+~"
                            or not any(c.isalpha() for c in text)):
        raise ValueError(f"is read by YAML as a number, a date, a yes or no, or nothing, not as text: {QUOTE_IT}")
    return text


def utf16_length(text):
    """How long Copilot CLI finds a text: it counts UTF-16 units, so a character past U+FFFF is two."""
    return len(text.encode("utf-16-le")) // 2


def skill_files(root):
    return sorted(Path(root).glob("skills/*/SKILL.md"))


def skill_text(path):
    """A SKILL.md as text, with one kind of line ending. UnicodeDecodeError when it is not UTF-8."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def frontmatter(text):
    """The keys and values of a SKILL.md, and what is wrong with its frontmatter."""
    lines = text.split("\n")
    if lines[0] != "---":
        return {}, ["the first line is not ---"]
    if "---" not in lines[1:]:
        return {}, ["the frontmatter has no closing ---"]
    fields, wrong = {}, []
    for line in lines[1:lines.index("---", 1)]:
        found = KEY.match(line)
        if not found:
            wrong.append(f"not a `key: value` line: {line[:60]!r} (a value is on one line: no list under a key, "
                         "no > or | block, no comment and no blank line)")
            continue
        key = found.group(1)
        if key in fields:
            wrong.append(f"{key}: given twice")
        try:
            fields[key] = yaml_value(found.group(2) or "")
        except ValueError as err:
            fields[key] = None
            wrong.append(f"{key}: {err}")
    return fields, wrong


def check(path):
    """What is wrong with one SKILL.md: a list of lines, empty when nothing is."""
    try:
        fields, wrong = frontmatter(skill_text(path))
    except UnicodeDecodeError:
        return ["not UTF-8"]
    if wrong and not fields:
        return wrong
    for key in ("name", "description"):
        if key not in fields:
            wrong.append(f"{key}: missing")
        elif fields[key] == "":
            wrong.append(f"{key}: empty")
        elif fields[key]:
            (most, who), found = LONGEST[key], utf16_length(fields[key])
            if found > most:
                wrong.append(f"{key}: {found} characters, and {most} is the most {who}: {found - most} too many")
    name = fields.get("name")
    if name and not NAME.match(name):
        wrong.append(f"name: {name!r} is not kebab-case")
    elif name and name != path.parent.name:
        wrong.append(f"name: {name!r} is not the folder's name, {path.parent.name!r}")
    return wrong


def main(root):
    paths = skill_files(root)
    failed = 0
    for path in paths:
        wrong = check(path)
        failed += bool(wrong)
        for line in wrong:
            print(f"CHECK      skills/{path.parent.name}/SKILL.md: {line}")
    if not paths:
        print(f"CHECK      no skills in {root}")
        return 1
    if not failed:
        print(f"ok         {len(paths)} skills: the frontmatter of each is YAML every agent reads, and short enough")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent))
