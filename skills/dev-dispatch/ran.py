#!/usr/bin/env python3
"""What an item was worked on with, in one line for the comment its issue is closed with:

    Ran on Sonnet 5.6 at high. Light work, cranked up by the person.

    python ran.py <the worktree's folder> <level> [<level> ...]

<level>   light, usual or hard, as an issue of the item says, or "unsaid" for one that does not say. One
          for each of its issues.

Run it before the item is on main: the item's commits are the ones that main does not have yet.

Nobody is asked, since a session may not know: the person can type /model in it. It is read from what Claude
Code keeps of each session on this machine, where every answer has the model and the effort it was given
with. The sessions named are the ones that made the item's commits: a commit belongs to the session that was
running a command in that second, on that branch or with the worktree's name in the command. A rebase keeps
that second. A reviewer commits nothing, so it is not named. Commits that no session is found for, made in another
harness or by hand, are counted in the line: "Not known for 2 of its 3 commits."

Why a session did not run as the rule says is in its first message, in one of the sentences of BY_PERSON. With no
such sentence there, after a /clear too, the line gives no reason.

It prints nothing on the output when no session is found (another harness did the work, say), and says why on
the error output. It writes nothing but the file of models.py, when that is not there yet.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # no __pycache__ in the installed skill's folder
import models

UNSAID = "unsaid"
# What the first message of a session ends with when the person said what this one runs on, and what the line
# says of it. SKILL.md has the same sentences ("Starting a session", step 5).
BY_PERSON = {
    "The person cranked this session up.": "cranked up by the person",
    "The person named what this session runs on.": "put on that by the person",
}


class Unknown(Exception):
    """It cannot be told what the item ran on."""


# ---- the item ----

def git(folder, *args):
    try:
        ran = subprocess.run(["git", "-C", folder] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as e:
        raise Unknown("git cannot be run: %s" % e)
    if ran.returncode:
        raise Unknown(ran.stderr.decode("utf-8", "replace").strip())
    return ran.stdout.decode("utf-8", "replace").strip()


def item(folder):
    """(its branch, the worktree's name, when each of its commits was made)"""
    slug = os.path.basename(git(folder, "rev-parse", "--show-toplevel"))
    made = [int(at) for at in git(folder, "log", "--format=%at", "main..HEAD").split()]
    if not made:
        raise Unknown("%s has no commits that main does not have" % slug)
    return git(folder, "rev-parse", "--abbrev-ref", "HEAD"), slug, made


# ---- the sessions ----

def seconds(stamp):
    """A time as a session's file has it, "2026-12-24T20:43:10.123Z", in seconds."""
    at = datetime.datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S")
    return at.replace(tzinfo=datetime.timezone.utc).timestamp()


def files(since):
    """The files of the sessions that did anything since then."""
    root = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    for path in glob.glob(os.path.join(glob.escape(root), "projects", "*", "*.jsonl")):
        try:
            if os.path.getmtime(path) >= since:
                yield path
        except OSError:
            pass


def read(path, branch, slug):
    """What one session did on the item, or None when it has nothing of it:
      first     its first message
      answers   (when, (the model's id, the effort or None)) for each answer it gave on the branch
      commands  (from, to, the same pair) for each command that may have made a commit of the item"""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    if slug.encode("utf-8") not in raw:
        return None
    first, answers, commands, running = None, [], [], {}
    for line in raw.splitlines():
        try:
            entry = json.loads(line.decode("utf-8", "replace"))
            message, at = entry["message"], seconds(entry["timestamp"])
            content = message["content"]
        except (ValueError, KeyError, TypeError):
            continue  # not an answer and not a message, or cut short while it was written
        parts = [{"type": "text", "text": content}] if isinstance(content, str) else content
        parts = [part for part in parts if isinstance(part, dict)] if isinstance(parts, list) else []
        if entry.get("type") == "user":
            if first is None and not entry.get("isMeta"):
                first = " ".join(str(part.get("text")) for part in parts if part.get("type") == "text")
            for part in parts:
                if part.get("tool_use_id") in running:
                    began, ran = running.pop(part["tool_use_id"])
                    commands.append((began, at, ran))
        elif entry.get("type") == "assistant" and re.match(r"^claude-[a-z0-9.-]+$", str(message.get("model"))):
            # Any other name is no model of Claude's ("<synthetic>"), or one that is not for an issue to show.
            ran = message["model"], entry.get("effort")
            here = entry.get("gitBranch") == branch
            if here:
                answers.append((at, ran))
            for part in parts:
                command = str((part.get("input") or {}).get("command", "")) if part.get("type") == "tool_use" else ""
                if "commit" in command and (here or slug in command):
                    running[part.get("id")] = at, ran
    return {"first": first or "", "answers": answers, "commands": commands} if commands else None


def sessions(branch, slug, made):
    """(the sessions that made the commits, the first one first, how many commits no session was found for).
    Of each session: what it ran on, in order and each once, and its first message."""
    known, last = [s for s in (read(path, branch, slug) for path in files(min(made))) if s], {}
    for at in made:
        # A commit's time is in whole seconds. Of two commands around it, the shorter one.
        hits = [(to - began, i, began, ran) for i, s in enumerate(known) for began, to, ran in s["commands"]
                if began - 1 <= at <= to + 1]
        if hits:
            _, i, began, ran = min(hits, key=lambda hit: hit[0])
            last.setdefault(i, []).append((began, ran))
    got = []
    for i, commits in last.items():
        until = max(began for began, _ in commits)
        # What it did after its last commit, a question the person asked say, is not the item's.
        did = sorted([a for a in known[i]["answers"] if a[0] <= until] + commits, key=lambda a: a[0])
        ran = []
        for _, on in did:
            if on not in ran:
                ran.append(on)
        got.append({"at": min(began for began, _ in commits), "first": known[i]["first"], "ran": ran})
    return sorted(got, key=lambda s: s["at"]), len(made) - sum(len(commits) for commits in last.values())


# ---- words ----

def in_words(settings, on):
    """ "Opus 5.6 at high" """
    model, effort = on
    known = model_word(settings, model)
    name = models.name_of(settings, known) if known else model
    return "%s at %s" % (name, models.in_words(effort)) if effort else name


def model_word(settings, model):
    found = models.model_named(settings, model)
    return found and found[1]


def why(session):
    """Why a session ran on that, when that is known to be no rule's: "cranked up by the person"."""
    said = [words for sentence, words in BY_PERSON.items() if sentence in session["first"]][:1]
    return " and ".join(said + (["changed while it was open"] if len(session["ran"]) > 1 else []))


def work(levels):
    """How hard the work was said to be, in words."""
    by = [models.LEVELS.index("usual" if level == UNSAID else level) for level in levels]
    level = models.LEVELS[max(by)]
    if len(set(by)) > 1:
        return "%s work (the hardest of its %d issues)" % (level.capitalize(), len(levels))
    if set(levels) == {UNSAID}:
        return "Usual work (the issue%s not say)" % (" does" if len(levels) == 1 else "s do")
    return "%s work" % level.capitalize()


def line(settings, got, levels, commits, unplaced=0):
    """The line for the comment. `unplaced`: how many of the item's commits no session was found for."""
    says = work(levels)
    if len(got) == 1:
        reason = why(got[0])
        text = "Ran on %s. %s%s." % (runs(settings, got[0]), says, ", " + reason if reason else "")
    else:
        text = "Ran in %d sessions: %s. %s." % (len(got), "; ".join(
            "on " + runs(settings, s) + (", " + why(s) if why(s) else "") for s in got), says)
    if unplaced:
        text += " Not known for %d of its %d commits." % (unplaced, commits)
    elif settings["kinds"]["worker"] != models.PICKED and all(as_always(settings, s) for s in got):
        text += " Workers always run on that."
    return text


def as_always(settings, session):
    """Whether a session ran on what the workers are fixed on, all the time and with nothing said by the person."""
    rule = settings["kinds"]["worker"]
    return not why(session) and session["ran"] == [(models.model_id(settings, rule["model"]), rule["effort"])]


def runs(settings, session):
    return ", then ".join(in_words(settings, on) for on in session["ran"])


def main(args):
    if len(args) < 2 or any(level not in models.LEVELS + (UNSAID,) for level in args[1:]):
        models.say(__doc__.strip(), sys.stderr)
        return 2
    try:
        settings, _ = models.load(models.models_path())
        branch, slug, made = item(args[0])
        got, unplaced = sessions(branch, slug, made)
        if not got:
            raise Unknown("no session of Claude Code on this machine made its commits")
        models.say(line(settings, got, args[1:], len(made), unplaced))
        return 0
    except (Unknown, models.Refused, OSError) as e:
        models.say("Not known what it ran on: %s" % e, sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
