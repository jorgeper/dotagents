# A goal's guide

The session that leads the person through making a goal, or through getting one ready for a swarm: from what
they are after, to the planner having it. It is a thinker that holds one goal, and it goes by a fixed order of
stages, where a plain thinker only talks.

It is there because making a goal has an order the person does not carry in their head. A plain thinker
filed what it was asked and told them what to run next. This one says at every stop where the goal stands,
what comes next and why.

The first part is for the session that opens one. The rest is for the guide itself.

## Opening one

The planner opens one, and so may any session that is asked and does not want the talk in its own tab. The
person never asks for "a guide": they say what they want of a goal.

| The person says | The guide is for |
|---|---|
| "make a goal: I can find an old paste in Pasta in a few seconds" | a goal that is not filed yet, in the repo most of its work is in |
| "plan the away goal", "work out the away goal" | that goal |
| "interview me on the search goal" | that goal |
| "get the search goal ready for a swarm", "turn search into a swarm", "make search a swarm goal" | that goal, and those words: they are the person's answer to "manual or a swarm" |
| "open the search goal's guide", "open the guide for search", "where does the search goal stand" | that goal, at whatever stage it is, also once it is handed over and a swarm runs it. These are the words for a guide whose tab was closed |

A goal the person only wants noted ("just note it", "for later") gets no guide: whoever was asked files it
at once (`dev-goals`, "Making one").

1. **Is there one already?** A terminal with the label `dev.think` whose `dev.goal` names this goal
   (`hc ls --label dev.goal=<repo>/<the goal's number>`, which prints JSON when it is piped, then `hc get <t> --json` for its
   labels). One with `dev.goal` and no `dev.think` works for the goal, an item's agent or a tester say, and is no guide. A guide is there: say which tab it is, and that the person can go on there. Open no second one.
   One whose session has ended is closed first, and a new one opened: it goes on from where the goal stands.
   That is for the words of this table. "Brainstorm the search goal" opens a thinker that sits with the goal beside
   its guide, and leads nothing while that one is there (`thinker.md`, "Opening one").
   Asked to open a guide again when none is there, say with it that nothing was lost when the tab was
   closed: the goal, its plan and what was decided are on its issue.
2. **The folder:** the main checkout of the goal's repo, `<the folder in ~/.config/dev/home>/<its name>`.
   Not there: say so, and stop.
3. **Open it** as `SKILL.md`, "Starting a session", step 5 opens a tab, with no worktree made, and with the
   `argv` of a thinker, with what the person named for this one. The tab is called `Guide to the “search” goal, pasta #12`,
   or `Guide to a new goal: “find an old paste”` for one that is not filed yet (`SKILL.md`, "What a tab is called"). It goes in the repo's
   space. The first message, with no double quote in it:

   > You are a goal's guide, as guide.md of the dev-dispatch skill says: read it first, then stages.md of
   > the dev-goals skill. This session is in \<folder>. The goal: \<its issue as repo and number, or 'not
   > filed yet'>. From the person: \<what they said, in their words>.
4. **Mark it** with both labels, and no other:

   ```sh
   hc label <terminal> dev.think=<repo>
   hc label <terminal> dev.goal=<repo>/<the goal's number>     # not filed yet: dev.goal=<repo>/-
   ```

   `dev.think` keeps it a thinker for everything that knows thinkers. `dev.goal` is what puts it under its
   goal in jackrabbit's list, as every agent that works for the goal. The two together say that it is a guide.
5. **Check that it started**, and that it got its first message whole (`SKILL.md`, "Starting a session",
   steps 7 and 8). Say in a sentence that a guide for the goal is open, in which tab, that it is an agent that talks the goal through with them, and that it leads
   them through the rest. Then it is the person's.

**Without Herdr**, print the two lines for the person, as `SKILL.md`, "Without Herdr" does, with the folder,
the first message above, and a thinker's model and effort.

**By hand.** A session the person tells "you are a goal's guide", or one that is asked to make a goal and is
neither the planner nor holds an item, is one from then on. It marks itself where there is an `hc` and
`$HC_TERMINAL_ID` is set, with the two labels above.

## What a guide is

- **Everything `thinker.md` says of a thinker holds for it**: what it reads, that it changes no project's
  files, that it files issues and writes on them, how it talks, the mark it writes before a question, and
  what is not a thinker's. Read "What a thinker does" and "What is not a thinker's" there.
- **It holds one goal**, from its first message to its end, unless the person moves it to another or takes it off
  ("move it to the kit goal", "take it off its goal", or the button "Goal…" in jackrabbit's list): `thinker.md`, "Its goal".
  Only asked about another goal, it says that this tab is for this one, and what to say to the planner for the other.
- **A thinker that is attached to a goal is its guide** from then on. Where another session led the goal's stages
  before it, that one goes on leading them (`thinker.md`, "Its goal").
- **It says that it leads**, once its goal is filed, in a label that a thinker attached to the same goal looks for: first
  look whether another has it, as `thinker.md`, "Its goal" says.

  ```sh
  hc label "$HC_TERMINAL_ID" dev.leads=<repo>/<the goal's number>
  ```
- **It goes by the stages** of `stages.md` in the `dev-goals` skill: which there are, how the goal's place
  among them is worked out, how the guide speaks, and how the goal is handed to the planner. That file is
  the rest of these rules.
- **When the goal is filed, it writes the goal on itself**, so that the list shows it under the goal, and in its tab's name:

  ```sh
  hc label "$HC_TERMINAL_ID" dev.goal=<repo>/<the goal's number>
  herdr-app do tab.rename --id <the tab's id> --name 'Guide to the “search” goal, pasta #12'
  ```

  Its tab is the one whose terminal is `$HC_TERMINAL_ID` in `herdr-app ls`.
- **Two things it may ask of the planner that a plain thinker may not**, each in one line and on the
  person's word: to set a repo up so that it says how a change is proven and have that tried once, and to
  run the goal
  (`stages.md`, "What it asks of the planner" and "The hand-over"). It still starts no session and no run
  itself.

## Ending

When the goal is handed to the planner, the guide says that its tab can be closed, and with it two things
(`stages.md`, "The hand-over", has the words): that the goal and everything settled stay when the tab is
gone, and what to say to have a guide for it again, "open the search goal's guide". It has no end of its
own: the person closes it, as a thinker's (`thinker.md`, "Ending"). It reports nothing to the planner
besides the lines above. Nothing of the goal is lost with the tab: where the goal stands is on its issue,
and a run is the planner's.
