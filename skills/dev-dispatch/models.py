#!/usr/bin/env python3
"""What each kind of agent runs on, as data: ~/.config/dev/models.json.

A setting is a model with an effort. The workers, the sessions that write the code, may be picked in its
place, from how hard the work is: light, usual or hard.

    python models.py show                      what every kind runs on, in words
    python models.py argv <kind> [<level>]     what a session of that kind is opened with in Claude Code,
                                               as a JSON list: the model and the effort are always named
    python models.py argv <kind> --model <model> --effort <effort>
                                               the same for one session the person named something for.
                                               Either may be left out, and nothing is written
    python models.py argv <kind> [<level>] --up
                                               the same for one session they said "crank it up" for: the
                                               same model, one step more effort. A --model may stand beside it
    python models.py set <kind> <model> [<effort>]     "releasers are always Sonnet"
    python models.py set <level> <model> [<effort>]    "light work runs on Haiku at high"
    python models.py set worker picked                 "workers are picked for me"
    python models.py fields                    what the file holds

<kind>    planner, thinker, worker, reviewer, or releaser, which stands for the other runners too.
<level>   light, usual or hard. For argv: of a worker, as its issue says. Left out, the work is usual.
<model>   opus, "Opus 5.6" or claude-opus-5-6. For argv also the whole id of one that is not listed.
<effort>  low, medium, high, xhigh ("extra high") or max. Left out beside a model, it is the one that usual,
          light or hard work gives that model, the first in that order, and medium when none of them does.

A setting never has Fable above medium: set brings it down and says so. For one session argv takes what
the person named. "Crank it up" stops at extra high and leaves Fable as it is: argv then says so beside
the list, on the error output.

The file is made by the first command that needs it. A page may write it too: whole, and in one step. One
that is not in order is refused and left as it is. The file is $DEV_MODELS when that is set, for a try
that must not touch the real one.

Python 3.7, the standard library only. Read and written as UTF-8 bytes, whatever the code page.
"""
import argparse
import copy
import json
import os
import re
import sys
import tempfile
import time

VERSION = 1
KINDS = ("planner", "thinker", "worker", "reviewer", "releaser")
LEVELS = ("light", "usual", "hard")
PICKED = {"picked": True}
# The one family there is a way to open a session for.
CLAUDE = "claude"
# The id of one of its models, also of one that is not listed.
CLAUDE_ID = re.compile(r"^claude-[a-z0-9.-]+$")


def on(model, effort):
    return {"model": model, "effort": effort}


# What the file starts with. The models of a family and its efforts are this script's: a newer model is
# changed here, and every file that names it by its word goes along.
START = {
    "version": VERSION,
    "kinds": {
        "planner": on("opus", "high"),
        "thinker": on("opus", "high"),
        "worker": PICKED,
        "reviewer": on("opus", "high"),
        "releaser": on("sonnet", "high"),
    },
    "families": {
        CLAUDE: {
            "name": "Claude Code",
            "light": on("sonnet", "medium"),
            "usual": on("opus", "medium"),
            "hard": on("opus", "high"),
            "efforts": ["low", "medium", "high", "xhigh", "max"],
            "models": {
                "fable": {"id": "claude-fable-5-2", "name": "Fable 5.2", "most": "medium",
                          "best": "the hardest and longest work; a weekly limit of its own"},
                "opus": {"id": "claude-opus-5-6", "name": "Opus 5.6", "best": "most work on code"},
                "sonnet": {"id": "claude-sonnet-5-6", "name": "Sonnet 5.6", "best": "quick, for work that is clear"},
                "haiku": {"id": "claude-haiku-5-5", "name": "Haiku 5.5", "best": "the quickest, for small checks"},
            },
        },
    },
}
SCRIPTS_OWN = ("name", "efforts", "models")

FIELDS = """\
version    1.

kinds      what each kind of agent runs on: planner, thinker, worker, reviewer and releaser, which stands
           for the other runners too. All five are there. Each is a setting:
  model      a model of one of the families, by its word ("opus").
  effort     one of that family's efforts, and not above the model's "most".
           The worker's may be {"picked": true} in its place: from how hard the work is.

families   the families of models, by a word of their own. "claude" is the one that is filled in. Each:
  light, usual, hard
             a setting each, with a model of this family: what a worker that is picked runs on. They are
             kept while the workers are fixed.
  name       "Claude Code".            }  These three are the script's own for the family claude, which it
  efforts    the least first, with     }  puts right when it has newer ones. Whoever else writes the file
             medium among them.        }  leaves them as they are.
  models     by their word. Each:      }
    id         what the harness takes ("claude-opus-5-6").
    name       "Opus 5.6".
    best       what it is best at, in a few words.
    most       the highest effort it may have in a setting. Left out when it may have any. One session may
               have more, when the person named it for that one.

A word names one model over all families. Whoever writes the file reads it right before, and changes only
what the person changed.
"""


class Refused(Exception):
    pass


class Overtaken(Exception):
    """Someone else, the settings page say, wrote the file since it was read."""


# ---- the file ----

def models_path():
    return os.environ.get("DEV_MODELS") or os.path.join(os.path.expanduser("~"), ".config", "dev", "models.json")


def raw_of(path):
    """What the file holds, or None when there is none."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None
    except OSError as e:
        raise Refused("%s cannot be read: %s" % (path, e))


def load(path):
    """The settings, in order, and what the file held. One that is not there is made, and one with older
    models put right."""
    raw = raw_of(path)
    if raw is None:
        settings, was = copy.deepcopy(START), None
    else:
        try:
            settings = json.loads(raw.decode("utf-8-sig"))
        except ValueError as e:
            raise Refused("%s is not JSON: %s" % (path, e))
        was = copy.deepcopy(settings)
        try:
            settings["families"][CLAUDE].update((k, copy.deepcopy(START["families"][CLAUDE][k])) for k in SCRIPTS_OWN)
        except (KeyError, TypeError, AttributeError):
            pass  # check says what is wrong with it
    errs = check(settings)
    if errs:
        raise Refused("%s is not in order:\n  %s" % (path, "\n  ".join(errs)))
    if settings != was:
        try:
            raw = save(settings, path, raw)
        except Overtaken:
            return load(path)
        except (OSError, Refused) as e:
            # What was asked can be answered all the same.
            say("The file could not be written: %s" % e, sys.stderr)
    return settings, raw


def check(settings):
    """What is wrong with it, a line each."""
    if not isinstance(settings, dict):
        return ["it does not hold an object"]
    if settings.get("version") != VERSION:
        return ["version is %s, and this script knows %d" % (json.dumps(settings.get("version")), VERSION)]
    families, kinds = settings.get("families"), settings.get("kinds")
    if not isinstance(families, dict) or CLAUDE not in families:
        return ["families has to hold claude"]
    if not isinstance(kinds, dict):
        return ["kinds has to be an object"]
    errs, words = [], set()
    for word, family in families.items():
        where = "families.%s" % word
        if not _family(family):
            errs.append("%s has to have a name, efforts with medium among them, and models that each have an id and a name" % where)
            continue
        errs += ["%s.models.%s is in another family too" % (where, model) for model in family["models"] if model in words]
        words.update(family["models"])
    if errs:
        return errs
    for word, family in families.items():
        for level in LEVELS:
            errs += _setting("families.%s.%s" % (word, level), family.get(level), {word: family})
    for kind in KINDS:
        if kind != "worker" or kinds.get(kind) != PICKED:
            errs += _setting("kinds.%s" % kind, kinds.get(kind), families)
    errs += ["kinds.%s is no kind of agent" % kind for kind in kinds if kind not in KINDS]
    return errs


def _family(family):
    """Whether its name, its efforts and its models can be read."""
    if not isinstance(family, dict) or not isinstance(family.get("name"), str):
        return False
    efforts, models = family.get("efforts"), family.get("models")
    return (isinstance(efforts, list) and "medium" in efforts and all(isinstance(e, str) for e in efforts)
            and isinstance(models, dict) and bool(models)
            and all(isinstance(m, dict) and isinstance(m.get("id"), str) and isinstance(m.get("name"), str)
                    and m.get("most", efforts[-1]) in efforts for m in models.values()))


def _setting(where, setting, families):
    if not isinstance(setting, dict) or set(setting) != {"model", "effort"}:
        return ["%s has to be a model and an effort%s" % (where, ', or {"picked": true}' if where == "kinds.worker" else "")]
    family = next((f for f in families.values() if isinstance(setting["model"], str) and setting["model"] in f["models"]), None)
    if family is None:
        return ["%s.model is %s, and has to be one of %s" % (
            where, json.dumps(setting["model"]), ", ".join(m for f in families.values() for m in f["models"]))]
    if setting["effort"] not in family["efforts"]:
        return ["%s.effort is %s, and has to be one of %s" % (where, json.dumps(setting["effort"]), ", ".join(family["efforts"]))]
    if capped(family, setting["model"], setting["effort"]) != setting["effort"]:
        model = family["models"][setting["model"]]
        return ["%s has %s at %s, and a setting has it at %s at most" % (where, model["name"], in_words(setting["effort"]), model["most"])]
    return []


def save(settings, path, read):
    """Write it whole, or not at all: beside the file, then put in its place in one step. `read`: what the
    file held when the settings were read. Overtaken when it holds something else by now. Gives what was written."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    raw = (json.dumps(settings, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".models-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        if raw_of(path) != read:
            raise Overtaken()
        _replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return raw


def _replace(tmp, path, tries=20, wait=0.1):
    """On Windows this fails while a reader has the old file open: try again for a couple of seconds."""
    for left in range(tries - 1, -1, -1):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as e:
            if not left:
                raise Refused("%s could not be written, something holds it open: %s" % (path, e))
            time.sleep(wait)


# ---- models and efforts ----

def capped(family, model, effort):
    """The effort a setting may have for a model: the one asked for, or the most it may have."""
    most = family["models"][model].get("most", family["efforts"][-1])
    return min(effort, most, key=family["efforts"].index)


def model_named(settings, named):
    """(the family's word, the model's word) for "opus", "Opus 5.6" or "claude-opus-5-6". None for no such."""
    low = named.strip().lower()
    for word, family in settings["families"].items():
        for model, about in family["models"].items():
            if low in (model.lower(), about["name"].lower(), about["id"].lower()):
                return word, model
    return None


def effort_named(family, named):
    effort = re.sub(r"[\s-]+", " ", named.strip().lower())
    effort = "xhigh" if effort in ("extra high", "x high") else effort
    if effort not in family["efforts"]:
        raise Refused("%s is no effort of %s: %s" % (named, family["name"], ", ".join(family["efforts"])))
    return effort


def effort_of(family, model):
    """The effort of a model that was named alone."""
    return next((family[level]["effort"] for level in ("usual", "light", "hard") if family[level]["model"] == model),
                capped(family, model, "medium"))


def rule(settings, kind, level=None):
    """The setting a session of a kind goes by."""
    if level and kind != "worker":
        raise Refused("only a worker is picked by how hard the work is, and no %s" % kind)
    setting = settings["kinds"][kind]
    return settings["families"][CLAUDE][level or "usual"] if setting == PICKED else setting


def no_such_model(settings, named):
    return Refused("%s is no model that is known: %s" % (
        named, ", ".join(about["name"] for family in settings["families"].values() for about in family["models"].values())))


def found(settings, named):
    """(the family's word, the model's word) of a model that is named for one session. One that is not
    listed, an older one say, is named by its whole id, which then stands for its word."""
    if model_named(settings, named):
        return model_named(settings, named)
    if not CLAUDE_ID.match(named):
        raise no_such_model(settings, named)
    return CLAUDE, named


def for_one(settings, setting, model=None, effort=None):
    """What one session runs on: `setting`, with what the person named for it in its place."""
    word, short = found(settings, model or setting["model"])
    family = settings["families"][word]
    if effort:
        return on(short, effort_named(family, effort))
    if not model:
        return on(short, setting["effort"])
    return on(short, effort_of(family, short) if short in family["models"] else "medium")


def cranked(settings, setting):
    """(the setting with the same model and one step more effort, ""), or (it as it is, why) where "crank it
    up" does nothing: on a model that has a most in a setting, and from extra high on."""
    word, short = found(settings, setting["model"])
    family = settings["families"][word]
    name, efforts, at = name_of(settings, short), family["efforts"], in_words(setting["effort"])
    if "most" in family["models"].get(short, {}):
        return setting, "%s stays at %s: it runs on more only when the person names the effort." % (name, at)
    step = efforts.index(effort_named(family, setting["effort"])) + 1
    if step > efforts.index("xhigh" if "xhigh" in efforts else efforts[-1]):
        more = " Max has to be named." if step < len(efforts) else ""
        return setting, '%s is at %s, and "crank it up" goes no further.%s' % (name, at, more)
    return on(short, efforts[step]), ""


def opened_on(settings, setting):
    """What Claude Code is started with for a session that runs on `setting`."""
    word, short = found(settings, setting["model"])
    family = settings["families"][word]
    if word != CLAUDE:
        raise Refused("a session on %s cannot be opened from here yet" % family["name"])
    return ["claude", "--model", model_id(settings, short), "--effort", effort_named(family, setting["effort"])]


def argv(settings, kind, level=None, model=None, effort=None, up=False):
    """(what a session is opened with, why "crank it up" did nothing or ""). `model` and `effort`: what the
    person named for this one. `up`: they said to crank it up."""
    setting, why_not = for_one(settings, rule(settings, kind, level), model, effort), ""
    if up:
        setting, why_not = cranked(settings, setting)
    return opened_on(settings, setting), why_not


def place(settings, what, model):
    """Where the setting of a kind stands, or of a level: in the family that the model is of."""
    if what not in LEVELS:
        return settings["kinds"]
    return settings["families"][(model_named(settings, model) or (CLAUDE,))[0]]


def change(settings, what, model, effort=None):
    """Set a kind or a level, in place. Gives what to say of it besides, or an empty text."""
    if model.strip().lower() == "picked":
        if what != "worker" or effort:
            raise Refused("only the workers can be picked, and then without an effort: set worker picked")
        settings["kinds"]["worker"] = dict(PICKED)
        return ""
    found = model_named(settings, model)
    if not found:
        raise no_such_model(settings, model)
    word, short = found
    family = settings["families"][word]
    asked = effort_named(family, effort) if effort else effort_of(family, short)
    setting = on(short, capped(family, short, asked))
    place(settings, what, model)[what] = setting
    if setting["effort"] == asked:
        return ""
    return "%s stops at %s in a setting: more is only for one session that the person names it for." % (
        family["models"][short]["name"], in_words(setting["effort"]))


# ---- words ----

def in_words(effort):
    return "extra high" if effort == "xhigh" else effort


def name_of(settings, model):
    """What a model is called: "Opus 5.6". One that is not listed is called by its id."""
    return next((f["models"][model]["name"] for f in settings["families"].values() if model in f["models"]), model)


def model_id(settings, model):
    """What the harness takes for a model. One that is not listed is named by its id already."""
    return next((f["models"][model]["id"] for f in settings["families"].values() if model in f["models"]), model)


def setting_in_words(settings, setting):
    """A setting in words: "Opus 5.6, high"."""
    return "%s, %s" % (name_of(settings, setting["model"]), in_words(setting["effort"]))


def show(settings):
    kinds, picked = settings["kinds"], settings["kinds"]["worker"] == PICKED
    lines = []
    for kind in KINDS:
        also = " and the other runners" if kind == "releaser" else ""
        lines.append("%s%s: %s" % (kind.capitalize(), also, "picked, from how hard the work is" if kinds[kind] == PICKED
                                   else setting_in_words(settings, kinds[kind])))
        if kind == "worker":
            lines.append("  An issue says which it is, and one that does not is usual:" if picked else
                         "  Kept, and not used while the workers are fixed:")
            for word, family in settings["families"].items():
                of = "" if len(settings["families"]) == 1 else " of %s" % family["name"]
                lines += ["  %s work%s: %s" % (level.capitalize(), of, setting_in_words(settings, family[level])) for level in LEVELS]
    return "\n".join(lines)


# True until jackrabbit reads the file: it goes with the last lists in SKILL.md.
PLUS_START = '"+ Start" in jackrabbit does not follow this yet.'


def answer(settings, what, setting, was):
    """What to say of a change: the setting there is now, and the one before it."""
    before = "" if was == setting else " It was %s." % ("picked" if was == PICKED else setting_in_words(settings, was))
    if what in LEVELS:
        line = "%s work is set to %s.%s" % (what.capitalize(), setting_in_words(settings, setting), before)
        if settings["kinds"]["worker"] != PICKED:
            return line + " It is kept and not used now: the workers are fixed on %s." % setting_in_words(settings, settings["kinds"]["worker"])
        return line + " It holds from the next worker on. " + PLUS_START
    if setting == PICKED:
        return "Workers are picked from how hard the work is, from the next one on.%s %s" % (before, PLUS_START)
    if what == "planner":
        line = "The next planner is to run on %s.%s The one that is open keeps what it started with." % (setting_in_words(settings, setting), before)
        if setting["model"] in settings["families"][CLAUDE]["models"]:
            line += " No session opens a planner, so start it in a new tab with: %s" % " ".join(argv(settings, "planner")[0])
        return line + "\n" + PLUS_START
    also = " and the other runners" if what == "releaser" else ""
    line = "%ss%s always run on %s, from the next one on.%s One that is open keeps what it started with." % (
        what.capitalize(), also, setting_in_words(settings, setting), before)
    return line + " " + PLUS_START if what in ("thinker", "worker") else line


def say(text, to=None):
    to = to or sys.stdout
    to.buffer.write((text + "\n").encode("utf-8"))
    to.buffer.flush()


def put_in(path, what, model, effort, tries=10):
    """Make one change in the file, and give what to say of it. Made again on what the file holds by then
    when someone else wrote it meanwhile, so that neither change is lost."""
    for _ in range(tries):
        settings, read = load(path)
        at = place(settings, what, model)
        was = at[what]
        besides = change(settings, what, model, effort)
        try:
            save(settings, path, read)
        except Overtaken:
            continue
        return " ".join(filter(None, [answer(settings, what, at[what], was), besides]))
    raise Refused("%s is written by something else all the time" % path)


def main(args):
    if not args or args[0] in ("-h", "--help", "help"):
        say(__doc__.strip())
        return 0 if args else 2
    parser = argparse.ArgumentParser(prog="models.py", add_help=False)
    commands = parser.add_subparsers(dest="command", metavar="show, argv, set or fields")
    commands.add_parser("show", add_help=False)
    commands.add_parser("fields", add_help=False)
    opened = commands.add_parser("argv", add_help=False, allow_abbrev=False)
    opened.add_argument("kind", choices=KINDS)
    opened.add_argument("level", nargs="?", choices=LEVELS)
    opened.add_argument("--model")
    more = opened.add_mutually_exclusive_group()
    more.add_argument("--effort")
    more.add_argument("--up", action="store_true")
    put = commands.add_parser("set", add_help=False)
    put.add_argument("what", choices=KINDS + LEVELS)
    put.add_argument("model")
    put.add_argument("effort", nargs="*")
    got = parser.parse_args(args)
    if got.command == "fields":
        say(FIELDS.rstrip())
        return 0
    path = models_path()
    try:
        if got.command == "set":
            say(put_in(path, got.what, got.model, " ".join(got.effort)))
            return 0
        settings, _ = load(path)
        if got.command == "show":
            say(show(settings))
        else:
            opened_with, why_not = argv(settings, got.kind, got.level, got.model, got.effort, got.up)
            if why_not:
                say(why_not, sys.stderr)
            say(json.dumps(opened_with))
        return 0
    except (Refused, OSError) as e:
        # Not on the output: what argv prints there is given on as it is.
        say("Refused, and nothing was changed: %s" % e, sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
