# What each kind of agent runs on

A setting for each kind of agent, a model with an effort, which the person chooses. It is kept in one file,
`~/.config/dev/models.json` on this machine, and every session is opened by it ("Starting a session" in
`SKILL.md`, step 5). The person changes it in words, to any session, or on the settings page of the
terminal app, once that has one.

```sh
python <this folder>/models.py show                       # what every kind runs on, in words
python <this folder>/models.py set releaser sonnet high   # a kind, or light, usual or hard work
python <this folder>/models.py set worker picked          # from how hard the work is
python <this folder>/models.py argv thinker               # what a session of a kind is opened with
python <this folder>/models.py argv worker light          # a worker's, with how hard its issue says the work is
python <this folder>/models.py fields                     # what the file holds, for whoever reads or writes it
```

The first command makes the file. It is changed through the script and never with an editor: the script
checks a change and writes the file whole, in one step.

## The kinds

| Kind | Which sessions |
|---|---|
| `planner` | the one the person talks to about all of their items |
| `thinker` | a brainstorm or a question |
| `worker` | an item's session: it writes the code |
| `reviewer` | one that reads another session's code, and a tester, which uses another session's item |
| `releaser` | a release or an install, and the other runners: a cleanup, a setup |

**The workers may be picked**, and start so: light, usual and hard work each have a setting of their own,
and the issue says how hard it is (`dev-issues`, "How hard it is"). One that does not say is usual. The table of
the three is kept while the workers are fixed on one model.

## What was said, and what is done

| Said | Run |
|---|---|
| "what runs on what", "what do reviewers run on" | `show`, and say it, as a table when it is all of them |
| "releasers are always Sonnet" | `set releaser sonnet` |
| "reviewers on Opus at extra high" | `set reviewer opus xhigh` |
| "workers are always Opus" | `set worker opus` |
| "workers are picked for me" | `set worker picked` |
| "light work runs on Haiku at high" | `set light haiku high` |
| "start 5 with opus", "brainstorm this on Fable" | one session, and no setting: `argv` with `--model`. Nothing is written |
| "brainstorm this, cranked up" | the same, with `--up`: one step more effort on the same model |
| "crank lane 2 up", "lane 2 on Fable" | one lane of the planner's board, and no setting: `board.md`, "What a lane runs on" |

- **What they say is the yes.** Run it, and say what the script answered: which kind runs on what now, and
  what it was when that changed.
- **A model named alone comes with an effort**, which the script gives: the one that usual, light or hard
  work has for that model, the first of them in that order, and medium when none of them does. It may be
  lower than what the kind had. Say the effort, since they did not.
- **Fable never goes above medium in a setting.** The script brings it down and says so: say it too. For
  one session it may, when the person names the effort for that one.
- **A planner with a board** runs `board.py runs` after a change: the lanes that are left then say what they
  will run on now.
- **An open session is not changed**, the planner too: a new planner setting is for the next one. No session
  opens a planner, the person does: the script gives the command for it, so pass that on.
- **"+ Start" in jackrabbit does not follow a change** for as long as `SKILL.md` has the section "What
  jackrabbit still reads here", and a planner it opens has the machine's default. An item it opens counts as usual
  work. Say so when the planner, the thinkers, the workers or the table of the three were changed.
- **It holds for this machine**, for every repo and goal. For one repo or one goal there is no setting: say so.
- Codex and Copilot CLI have their own models, and none is set here.

## What an item ran on

The issue of an item that landed says it, in one line of the comment it was closed with: "Ran on Sonnet 5.6 at high.
Light work, cranked up by the person." Asked what an item ran on, read it there (`gh issue view <n> --comments`).
`ran.py`, beside this file, makes the line, and `dev-done` runs it. It reads what Claude Code keeps of its sessions, so
a model that was changed in an open session is in it. Work done in Codex, or by hand, is counted there as not known. An issue without the line: it is not known, so say that.

## When the settings and another text differ

**No other text counts.** A memory or a note that says what sessions run on is from before this file. Go by
the file, tell the person once what the note says and what the file says, and offer to take the note away.

**Refused:** the script says why. A file that is not in order, since someone wrote it by hand, is not
written over: say what the script said, and ask. Open no Claude Code session meanwhile.
