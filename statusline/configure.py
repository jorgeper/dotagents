#!/usr/bin/env python3
"""Turn the status line on in one agent's own settings file, and leave the rest of that file as it is.

install.sh runs this once per agent; it is not copied to a machine.

    configure.py --agent claude|copilot|codex --mode install|check|force
                 --home <home folder> --state <file> --python <the command that runs Python here>

Claude Code and Copilot CLI run statusline.py; Codex cannot run a script, so it gets the same things
from its own footer items. Only the keys named in WANTED are touched. What was set is remembered in
the state file, so a key that someone changed on this machine since is left alone, as install.sh does
with a copy that was edited. A file that cannot be read safely is never rewritten.

Exit status: 0 nothing to change, 10 changed (or would be), 20 left alone, 30 both.
Needs Python 3.7 or newer. Checking a TOML file after editing it needs 3.11; older ones skip the check.
"""
import argparse, json, os, re, sys, tempfile

try:
    import tomllib
except ImportError:  # Python older than 3.11
    tomllib = None

MISSING = object()

# What Codex shows in place of the script's parts: folder, branch, model and effort, context, usage limits.
CODEX_ITEMS = ["current-dir", "git-branch", "model-with-reasoning", "context-used", "five-hour-limit", "weekly-limit"]


def wanted(agent, home, python):
    """(the settings file, its kind, {key: value}) for one agent."""
    def command(folder):
        script = f"{home}/{folder}/statusline.py"
        if not re.match(r"^[A-Za-z0-9_./:@%+=~-]+$", script):
            script = f'"{script}"'
        return {"type": "command", "command": f"{python} {script}"}

    if agent == "claude":
        return f"{home}/.claude/settings.json", "json", {"statusLine": command(".claude")}
    if agent == "copilot":
        # showCustom shows the script's line. showQuota is Copilot's own usage figure: it does not
        # tell a script what is left of the plan, so the script has no usage part there.
        return f"{home}/.copilot/settings.json", "json", {
            "statusLine": command(".copilot"),
            "footer.showCustom": True,
            "footer.showQuota": True,
        }
    return f"{home}/.codex/config.toml", "toml", {"tui.status_line": CODEX_ITEMS}


# Keys that are a starting choice, not part of the setup: once someone turns one off in the agent's
# own picker, that is their answer, and it is neither changed back nor reported.
SOFT = {"footer.showCustom", "footer.showQuota"}


def say(verb, text):
    sys.stdout.buffer.write(f"{verb:<10} {text}\n".encode("utf-8"))


def read(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return None


def write(path, text):
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".dotagents-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        if os.path.exists(path):
            os.chmod(tmp, os.stat(path).st_mode & 0o777)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


class CannotEdit(Exception):
    """The file is not in a shape this script changes safely. The message says why."""


# --- JSON -------------------------------------------------------------------------------------------

def json_get(doc, key):
    cur = doc
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return MISSING
        cur = cur[part]
    return cur


def json_set(doc, key, value):
    parts = key.split(".")
    cur = doc
    for part in parts[:-1]:
        if part not in cur:
            cur[part] = {}
        if not isinstance(cur[part], dict):
            raise CannotEdit(f"{part} is not an object")
        cur = cur[part]
    cur[parts[-1]] = value


def json_load(text):
    if text is None or not text.strip():
        return {}
    try:
        doc = json.loads(text)
    except ValueError:
        raise CannotEdit("it is not plain JSON (it may have comments)")
    if not isinstance(doc, dict):
        raise CannotEdit("it does not hold a JSON object")
    return doc


def json_dump(doc, old):
    indent = 2
    if old:
        found = re.search(r"^([ \t]+)\S", old, re.M)
        if found:
            indent = found.group(1) if "\t" in found.group(1) else len(found.group(1))
    eol = "\r\n" if old and "\r\n" in old else "\n"
    return json.dumps(doc, indent=indent, ensure_ascii=False).replace("\n", eol) + eol


# --- TOML: one array of strings under one [table] -------------------------------------------------------

def toml_value(items):
    return "[" + ", ".join(json.dumps(i) for i in items) + "]"


def toml_lines(text):
    """Each line with the table it is in ('' before the first header), skipping multi-line strings."""
    table, inside = "", None
    for number, line in enumerate(text.split("\n")):
        if inside:
            if line.count(inside) % 2:
                inside = None
            yield number, line, None
            continue
        for quote in ('"""', "'''"):
            if line.count(quote) % 2:
                inside = quote
        header = re.match(r"^\s*\[\s*([^\[\]]+?)\s*\]\s*(#.*)?$", line.rstrip("\r"))
        if header:
            table = header.group(1)
            yield number, line, "header"
        elif re.match(r"^\s*\[\[", line):
            table = "[[]]"
            yield number, line, "header"
        else:
            yield number, line, table


def toml_array_end(lines, start, column):
    """Where the array that opens at lines[start][column] closes: (line, column after the ])."""
    depth, quote = 0, None
    for n in range(start, len(lines)):
        line = lines[n]
        i = column if n == start else 0
        while i < len(line):
            c = line[i]
            if quote:
                if c == "\\" and quote == '"':
                    i += 1
                elif c == quote:
                    quote = None
            elif c in "\"'":
                quote = c
            elif c == "#":
                break
            elif c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    return n, i + 1
            i += 1
        quote = None
    raise CannotEdit("an array in it is not closed")


def toml_find(text, table, key):
    """(current value or MISSING, a function that returns the text with the key set to a value)."""
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.split("\n")
    header_at = key_at = None
    for number, line, where in toml_lines(text):
        bare = line.rstrip("\r")
        if where == "" and re.match(rf"^\s*{re.escape(table)}\s*[.=]", bare):
            raise CannotEdit(f"{table} is set there without a [{table}] heading")
        if where == "header" and re.match(rf"^\s*\[\s*{re.escape(table)}\s*\]", bare):
            if header_at is not None:
                raise CannotEdit(f"it has [{table}] twice")
            header_at = number
        if where == table and re.match(rf"^\s*{re.escape(key)}\s*=", bare):
            key_at = number

    def line_for(value):
        return f"{key} = {toml_value(value)}"

    if key_at is not None:
        opens = lines[key_at].index("=") + 1
        rest = lines[key_at][opens:]
        if not rest.lstrip().startswith("["):
            raise CannotEdit(f"{table}.{key} is not a list")
        column = opens + len(rest) - len(rest.lstrip())
        end, after = toml_array_end(lines, key_at, column)
        body = "\n".join(lines[key_at:end + 1])
        body = body[column:len(body) - (len(lines[end]) - after)]
        current = [a or b for a, b in re.findall(r'"((?:[^"\\]|\\.)*)"|\'([^\']*)\'', re.sub(r"#.*", "", body))]

        def put(value):
            new = lines[:key_at] + [lines[key_at][:column] + toml_value(value) + lines[end][after:]] + lines[end + 1:]
            return "\n".join(new)
        return current, put

    if header_at is not None:
        def put(value):
            cr = "\r" if eol == "\r\n" else ""
            return "\n".join(lines[:header_at + 1] + [line_for(value) + cr] + lines[header_at + 1:])
        return MISSING, put

    def put(value):
        start = text
        if start and not start.endswith("\n"):
            start += eol
        if start.strip():
            start += eol
        return f"{start}[{table}]{eol}{line_for(value)}{eol}"
    return MISSING, put


def toml_checked(old, new, table, key, value):
    """Refuse an edit that changed anything but the one key. Without tomllib there is nothing to check with."""
    if not tomllib:
        return
    try:
        before = tomllib.loads(old) if old.strip() else {}
        after = tomllib.loads(new)
    except tomllib.TOMLDecodeError:
        raise CannotEdit("setting it there would not leave valid TOML")
    before.setdefault(table, {})[key] = value
    if before != after:
        raise CannotEdit("setting it there would change something else in the file")


# --- one agent ------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=["claude", "copilot", "codex"])
    ap.add_argument("--mode", required=True, choices=["install", "check", "force"])
    ap.add_argument("--home", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--python", required=True)
    a = ap.parse_args()

    path, kind, want = wanted(a.agent, a.home.rstrip("/\\").replace("\\", "/"), a.python)
    try:
        state = json.loads(read(a.state) or "{}")
    except ValueError:
        state = {}
    was = state.get(path, {})

    old = read(path)
    text = old or ""
    try:
        if kind == "json":
            doc = json_load(old)
            have = {k: json_get(doc, k) for k in want}
        else:
            parsed = None
            if tomllib:
                try:
                    parsed = tomllib.loads(text)
                except tomllib.TOMLDecodeError:
                    raise CannotEdit("it is not valid TOML")
            have = {}
            for k in want:
                table, key = k.split(".")
                have[k], _ = toml_find(text, table, key)     # also refuses a shape it cannot edit
                if parsed is not None:
                    in_table = parsed.get(table, {})
                    have[k] = in_table.get(key, MISSING) if isinstance(in_table, dict) else MISSING

        # Per key: already right, ours to set (not there, or still what was set last time), or someone's.
        to_set, theirs = [], []
        for k, v in want.items():
            if have[k] is not MISSING and have[k] == v:
                continue
            if have[k] is MISSING or (k in was and have[k] == was[k]):
                to_set.append(k)
            elif k not in SOFT:
                theirs.append(k)
        replaced = theirs if a.mode == "force" else []
        to_set += replaced
        left = [] if a.mode == "force" else theirs

        new = None
        if to_set:
            if kind == "json":
                for k in to_set:
                    json_set(doc, k, want[k])
                new = json_dump(doc, old)
            else:
                new = text
                for k in to_set:
                    table, key = k.split(".")
                    _, put = toml_find(new, table, key)
                    new = put(want[k])
                    toml_checked(text, new, table, key, want[k])
                    text = new
    except CannotEdit as why:
        say("EDITED", f"{path}  (the status line was not set: {why}; left alone)")
        return 20

    if to_set:
        keys = ", ".join(to_set)
        if replaced == to_set:
            say("overwrite", f"{path}  ({keys} was set differently on this machine)")
        elif replaced:
            say("overwrite", f"{path}  ({keys}; {', '.join(replaced)} was set differently on this machine)")
        else:
            say("install" if old is None else "update", f"{path}  ({keys})")
        if a.mode != "check":
            write(path, new)
    if left:
        say("EDITED", f"{path}  ({', '.join(left)} was set differently on this machine; left alone)")

    if a.mode != "check":
        now = dict(was)
        for k in want:
            if k in to_set or have[k] == want[k]:
                now[k] = want[k]
        if now != was:
            state[path] = now
            write(a.state, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    return (10 if to_set else 0) + (20 if left else 0)


if __name__ == "__main__":
    sys.exit(main())
