"""Check that every skill's frontmatter is YAML that each agent reads the same way.

    python check_skills.py [the repo's folder]

Claude Code and Codex load a skill whose frontmatter is not valid YAML; Copilot CLI drops the skill
without a word. So the check is stricter than YAML, and needs no YAML parser: the frontmatter is one
`key: value` line for each key, and a value is plain text that YAML cannot read as anything else, or
is quoted whole. It ends with status 1 when a skill fails, with a line for each thing that is wrong.
"""
from pathlib import Path
import re
import sys


KEY = re.compile(r"([A-Za-z][A-Za-z0-9_-]*):(?: (.*))?$")
NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*$")
STARTS = "-?:,[]{}#&*!|>'\"%@`"   # what a plain value cannot start with, kept wider than YAML's own rule
QUOTE_IT = "put single quotes around the whole value, and write a ' inside it as ''"


def value(text):
    """The string a YAML value on one line stands for. ValueError says why it is not one."""
    text = text.strip()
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
    if text[:1] and text[0] in STARTS:
        raise ValueError(f"starts with {text[0]}, which YAML reads as something else: {QUOTE_IT}")
    for mark, name in ((": ", "a colon followed by a space"), (" #", "a space followed by #")):
        if mark in text:
            raise ValueError(f"holds {name}, which ends a plain YAML value: {QUOTE_IT}")
    if text.endswith(":"):
        raise ValueError(f"ends with a colon: {QUOTE_IT}")
    return text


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
            wrong.append(f"not a `key: value` line: {line[:60]!r}")
            continue
        key = found.group(1)
        if key in fields:
            wrong.append(f"{key}: given twice")
        try:
            fields[key] = value(found.group(2) or "")
        except ValueError as err:
            fields[key] = None
            wrong.append(f"{key}: {err}")
    return fields, wrong


def check(path):
    """What is wrong with one SKILL.md: a list of lines, empty when nothing is."""
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return ["not UTF-8"]
    fields, wrong = frontmatter(text.replace("\r\n", "\n"))
    if wrong and not fields:
        return wrong
    for key in ("name", "description"):
        if key not in fields:
            wrong.append(f"{key}: missing")
        elif fields[key] == "":
            wrong.append(f"{key}: empty")
    name = fields.get("name")
    if name and not NAME.match(name):
        wrong.append(f"name: {name!r} is not kebab-case")
    elif name and name != path.parent.name:
        wrong.append(f"name: {name!r} is not the folder's name, {path.parent.name!r}")
    return wrong


def main(root):
    paths = sorted(root.glob("skills/*/SKILL.md"))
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
        print(f"ok         {len(paths)} skills: the frontmatter of each is YAML every agent reads")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent))
