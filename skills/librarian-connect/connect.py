#!/usr/bin/env python3
"""Claude Code's connection to Librarian: what stands in its way, and making what is missing.

Librarian (a Space Monkey app) offers its tools over MCP. Claude Code launches `librarian mcp` over
stdio, as a connection named `librarian`. The access token is kept in the `.env` of Librarian's home,
as LIBRARIAN_MCP_TOKEN, where `librarian mcp` reads it: Claude Code's own settings hold no secret.

    python connect.py check              each part, one line: ok, or NO with what to do. Exit 0
                                         when Claude Code reaches Librarian, 1 when it does not
    python connect.py setup              make what is missing (the token, its line in `.env`, the
                                         connection in Claude Code), then check
    python connect.py setup --renew      also when Librarian refuses the kept token: a new one
                                         takes its place, and a token of the same name is revoked
    setup --name <name>                  the token's name in Librarian. Left out: claude-code

The token is never printed, and never passed on a command line. Nothing here starts Librarian,
installs it, or takes a connection away.

Librarian's home is $LIBRARIAN_HOME when that is set, as it is for Librarian itself: for a try
that must not touch the real one. Claude Code's settings are where $CLAUDE_CONFIG_DIR says.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

APP = "librarian"
VARIABLE = "LIBRARIAN_MCP_TOKEN"
TOKEN_NAME = "claude-code"
# Librarian's own rule for a token's name (the kit's).
A_NAME = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
# What Librarian's core answers to a token it does not know (the kit's sentence).
REFUSED = "did not accept the token"
TIMEOUT = 60

# One part of the connection, as `look` found it: `why` says which way it is not ok, for `setup`.
Part = collections.namedtuple("Part", "key ok says todo why")


def part(key, ok, says, todo=None, why=""):
    return Part(key, ok, says, todo, why)


def env_of(environ):
    return os.environ if environ is None else environ


def say(text):
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def home(environ=None):
    environ = env_of(environ)
    return os.path.normpath(environ.get("LIBRARIAN_HOME") or os.path.join(os.path.expanduser("~"), "." + APP))


def env_path(environ=None):
    return os.path.join(home(environ), ".env")


def run(argv, feed=None):
    """A command's exit code, output and errors, as text. 127 when there is no such command."""
    found = shutil.which(argv[0])
    if found is None:
        return 127, "", "There is no `%s` command." % argv[0]
    try:
        done = subprocess.run([found] + list(argv[1:]), input=None if feed is None else feed.encode("utf-8"),
                              stdin=subprocess.DEVNULL if feed is None else None,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124, "", "`%s` gave no answer in %d seconds." % (" ".join(argv), TIMEOUT)
    except OSError as e:
        return 126, "", "`%s` could not be run: %s" % (argv[0], e)
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


# The `.env` file: one NAME=value a line, as the kit reads it.

def name_of(line):
    """The variable a line of `.env` sets, or None."""
    t = line.strip()
    if t == b"" or t.startswith(b"#") or b"=" not in t:
        return None
    return t.split(b"=", 1)[0].strip().decode("utf-8", "replace")


def has_token(data):
    """Whether the bytes of a `.env` hold a token: a line for it, with a value."""
    for line in data.splitlines():
        if name_of(line) == VARIABLE and line.split(b"=", 1)[1].strip().strip(b"\"'") != b"":
            return True
    return False


def with_token(data, token):
    """The bytes of a `.env` with the token's line in it: in place of the one there, or at the end."""
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    mine = ("%s=%s" % (VARIABLE, token)).encode("utf-8")
    out, put = [], False
    for line in data.splitlines():
        if name_of(line) == VARIABLE:
            if not put:
                out.append(mine)
                put = True
        else:
            out.append(line)
    if not put:
        out.append(mine)
    return eol.join(out) + eol


def replace(tmp, path, tries=20, wait=0.1):
    """Put the new file in place. On Windows that fails while a reader has the old one open: try
    again for a couple of seconds, then give the error."""
    for left in range(tries - 1, -1, -1):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if not left:
                raise
            time.sleep(wait)


def keep_token(path, token):
    """Write the token's line into the file whole: the file as it was, or the file with the line.
    An OSError when it cannot be written, with the file as it was."""
    with open(path, "rb") as f:
        data = f.read()
    mode = os.stat(path).st_mode & 0o777
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".env.")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(with_token(data, token))
        os.chmod(tmp, mode)
        replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def token_kept(environ=None):
    """Whether the token is in `.env`, where a session Claude Code starts finds it whatever its
    own environment holds."""
    try:
        with open(env_path(environ), "rb") as f:
            return has_token(f.read())
    except OSError:
        return False


# What `librarian mcp` answers.

ASK = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize",
     "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "librarian-connect", "version": "1"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "status", "arguments": {}}},
]


def read_answers(code, out, err):
    """(ok, sentence, why) from what `librarian mcp` gave to ASK: the tools it has, or why it has
    none. `why` is "refused" for a token Librarian does not know."""
    by_id = {}
    for line in out.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if isinstance(m, dict) and "id" in m:
            by_id[m["id"]] = m
    tools = ((by_id.get(2) or {}).get("result") or {}).get("tools")
    call = (by_id.get(3) or {}).get("result")
    if not isinstance(tools, list) or not isinstance(call, dict):
        why = (err.strip() or out.strip() or "it gave no answer").splitlines()[-1]
        return False, "`librarian mcp` does not answer as an MCP server (exit %d): %s" % (code, why), "silent"
    if call.get("isError"):
        text = " ".join(c.get("text", "") for c in call.get("content", []) if isinstance(c, dict)).strip()
        if REFUSED in text:
            return False, "Librarian refuses the kept token: it was revoked, or it is another Librarian's.", "refused"
        return False, "Librarian's tools answer with a refusal: %s" % (text or "with no words"), "other"
    return True, "Librarian accepts the kept token: %d tools." % len(tools), ""


def probe(run=run):
    feed = "".join(json.dumps(m) + "\n" for m in ASK)
    return read_answers(*run([APP, "mcp"], feed))


def claude_holds(out):
    """Whether what `claude mcp get librarian` printed is a connection that launches `librarian mcp`."""
    command = re.search(r"^\s*Command:\s*(.*)$", out, re.M)
    args = re.search(r"^\s*Args:\s*(.*)$", out, re.M)
    words = ((command.group(1) if command else "") + " " + (args.group(1) if args else "")).split()
    if not words or words[-1] != "mcp":
        return False
    stem = os.path.splitext(os.path.basename(words[-2].replace("\\", "/")))[0].lower() if len(words) > 1 else ""
    return stem == APP


# The parts, in the order they depend on each other.

def look(run=run, which=shutil.which, environ=None):
    """Each part of the connection, as a Part. A part that cannot be looked at yet is left out."""
    env = env_of(environ)
    parts = []
    if which(APP) is None:
        return [part("command", False, "Librarian is not installed on this machine: there is no `librarian` command.",
                     "Install it (the Space Monkey app jorgeper/librarian: `spacemonkey-install` says how), then run this again.")]
    parts.append(part("command", True, "Librarian is installed."))

    code, out, err = run([APP, "status"])
    running = code == 0
    first = (out.strip() or err.strip() or "`librarian status` said nothing.").splitlines()[0]
    if running:
        parts.append(part("running", True, first))
    elif "is not running" in out + err:
        parts.append(part("running", False, "Librarian is not running.", "Start it with `librarian start`.", "stopped"))
    else:
        parts.append(part("running", False, "Librarian does not say whether it runs: %s" % first,
                          "Put that right first: `librarian status` says the same.", "unknown"))

    kept = token_kept(environ)
    if kept:
        says = "An access token is kept."
        if env.get(VARIABLE):
            says += " The variable %s is also set in this environment, and comes first here." % VARIABLE
        parts.append(part("token", True, says))
    else:
        says = "No access token is kept: there is no %s in %s." % (VARIABLE, env_path(environ))
        if env.get(VARIABLE):
            says += " It is set in this environment only, which a session Claude Code starts may not have."
        parts.append(part("token", False, says, "`python connect.py setup` makes one and keeps it." if running
                          else "Once Librarian runs, `python connect.py setup` makes one and keeps it."))

    if running and kept:
        ok, says, why = probe(run)
        todo = None
        if why == "refused":
            todo = "`python connect.py setup --renew` puts a new token in its place, on the person's yes."
        elif not ok:
            todo = "Read `librarian status` and Librarian's log."
        parts.append(part("accepted", ok, says, todo, why))

    if which("claude") is None:
        parts.append(part("claude", False, "There is no `claude` command here, so Claude Code's connections cannot be read.",
                          "Run this where Claude Code is installed.", "unknown"))
        return parts
    code, out, err = run(["claude", "mcp", "get", APP])
    if code != 0 and "No MCP server named" in out + err:
        parts.append(part("claude", False, "Claude Code has no connection named `librarian`.",
                          "`python connect.py setup` adds it, for every project.", "none"))
    elif code != 0:
        parts.append(part("claude", False, "Claude Code did not say whether it has the connection: %s" % a_sentence(err),
                          "Try `claude mcp get librarian`.", "unknown"))
    elif not claude_holds(out):
        parts.append(part("claude", False, "Claude Code has a connection named `librarian` that does not launch `librarian mcp`.",
                          "Look at it with `claude mcp get librarian`. It is left as it is: replacing it is the person's to say.", "other"))
    else:
        scope = re.search(r"^\s*Scope:\s*(.*)$", out, re.M)
        where = scope.group(1).strip() if scope else ""
        parts.append(part("claude", True, "Claude Code has the connection `librarian`, which launches `librarian mcp`%s." % (
            ", for every project" if where.startswith("User") or not where
            else ", in one place only (%s): other projects may not have it" % where)))
    return parts


def report(parts):
    for p in parts:
        say("%s  %s" % ("ok" if p.ok else "NO", p.says))
        if p.todo:
            say("    %s" % p.todo)
    bad = [p for p in parts if not p.ok]
    if bad:
        say("Claude Code does not reach Librarian: %d to put right, the first one first." % len(bad))
        return 1
    say("Claude Code reaches Librarian. A session started from now has its tools, as mcp__librarian__*.")
    return 0


def a_sentence(err):
    """The first line of what a command said on its errors. Never its output, where a token is."""
    lines = [l.strip() for l in err.splitlines() if l.strip()]
    return lines[0] if lines else "it said nothing"


def make_token(name, replace_taken, run=run, environ=None):
    """Make a token in Librarian and keep it. None when done, or the sentence that says why not.
    `replace_taken` revokes a token of that name first: only for a kept token Librarian refuses."""
    path = env_path(environ)
    if not os.path.isfile(path):
        return "Librarian has no home at %s: `librarian setup` makes it." % home(environ)
    code, out, err = run([APP, "token", "create", name])
    if code != 0 and replace_taken and "already" in err:
        run([APP, "token", "revoke", name])
        code, out, err = run([APP, "token", "create", name])
    token = out.strip()
    if code != 0 or not token or len(token.split()) != 1:
        if "already" in err:
            return ("Librarian already has a token named %s, and its value is not kept here. Give another name with "
                    "--name, or have the person revoke that one (`librarian token revoke %s`) and run this again." % (name, name))
        return "Librarian made no token: %s" % a_sentence(err)
    try:
        keep_token(path, token)
    except OSError as e:
        # Nobody has the new token: take it back, so that its name is free for the next try.
        run([APP, "token", "revoke", name])
        return "The token could not be written to %s, and was revoked again: %s" % (path, e)
    return None


def setup(name, renew, run=run, which=shutil.which, environ=None):
    found = look(run, which, environ)
    parts = dict((p.key, p) for p in found)
    if not parts["command"].ok:
        return report(found)
    refused = "accepted" in parts and parts["accepted"].why == "refused"
    if not parts["token"].ok or (refused and renew):
        if not parts["running"].ok:
            say("NO  %s So no token can be made. %s Then run this again." % (parts["running"].says, parts["running"].todo))
            return 1
        if refused and env_of(environ).get(VARIABLE):
            say("NO  The refused token is in the variable %s of this environment, which comes first. Take it out there." % VARIABLE)
            return 1
        why = make_token(name, refused and renew, run, environ)
        if why:
            say("NO  %s" % why)
            return 1
        say("made  A token named %s, kept in %s." % (name, env_path(environ)))
    if parts["claude"].why == "none":
        code, out, err = run(["claude", "mcp", "add", "--scope", "user", APP, "--", APP, "mcp"])
        if code != 0:
            say("NO  Claude Code did not add the connection: %s" % a_sentence(err))
            return 1
        say("made  The connection `librarian` in Claude Code, for every project.")
    return report(look(run, which, environ))


def main(argv):
    args = list(argv)
    name, renew, named = TOKEN_NAME, False, False
    if "--renew" in args:
        args.remove("--renew")
        renew = True
    if "--name" in args:
        i = args.index("--name")
        if i + 1 >= len(args):
            say("Give the name after --name.")
            return 2
        name, named = args[i + 1], True
        del args[i:i + 2]
    if not A_NAME.match(name):
        say("A token's name is lower-case letters, digits and -, starting with a letter, up to 32 characters: %s is not." % name)
        return 2
    if args == ["check"] and not renew and not named:
        return report(look())
    if args == ["setup"]:
        return setup(name, renew)
    say(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
