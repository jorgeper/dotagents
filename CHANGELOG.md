# Changelog

What changed for the people who use dotagents, newest first.

## Unreleased

### Added

- "Start 1 over" also takes up a lane that is on hold.

### Changed

- An item that was still being built when you said "land the search goal" does not go on `main` by itself any more. It stops, and you say whether it goes on a new branch of the goal or on `main`. The planner holds a run while its goal lands.
- An item that was started before its goal had a branch goes on that branch when it is done, and not on `main`. One whose issue you moved to another goal lands where that goal says, and you are asked before one goes on `main` that was not built for it.
- Every agent that works for a goal now says which one, from the moment its tab is opened: the one that builds an item, its reviewer and its tester, the walkthrough, and the runner or releaser that was opened for the goal. The terminal app can so show each of them under its goal.
- The names of the tabs say what is done there, in words: Build “the search box”, pasta #14, Review “the search box”, pasta #14, Put the “search” goal on main, pasta #12. A thinker renames its tab when your talk turns to something else.
- What the planner, a goal's guide and a swarm's run say to you speaks of "agents" and no longer of "sessions". You can say either: "have an agent try it" is "have a session try it".

### Fixed

- A swarm can run a goal whose short name has two words ("match day") to its end. Before, every run stood still once such a goal was built.
- When something of one goal cannot start, only that goal is left out of the run. The others go on, and the planner says which goal it is and why.
- A second walkthrough of a goal starts also while the planner still has something written down about the first one.
- A goal is found whether its name is written with capitals or not.
- A run no longer builds an item twice: it counts as landed only when its issue on GitHub says so, and is not started when it was built or closed somewhere else. One that you gave up in its own tab stays given up, and the planner is told.
- A run never puts a second session in a folder where somebody is at work, you included, and never moves the branch under them. The lane does not start, and the planner says which tab has the item.
- "Start 1 over" leaves one session on the item: the old one is told that another goes on, and you hear that its tab can be closed. One that is still at work is waited for first.
- A run that was cut off while it opened a session, or whose terminal app answered late, finds that session again and opens no second one.
- A commit that names several issues on one line ("Refs #14, #15") counts for each of them, when an item lands, is reviewed or is listed. An issue filed in another repo is named to the session that builds it.
- One issue can no longer stand in two lanes of the planner's board, nor one session on two.
- The planner notices when the program behind a run was killed, and starts it again before its next answer.
- "It is done" is only said to be on `main` when `main` has it, here and on GitHub, looked up after the push. With the main checkout on another branch or on none, nothing is landed, closed or removed, and you are told what it is on.
- Several agents can land, start items and take `main` in at the same moment: one waits for the other, and no goal's folder is left half done.
- One goal in a bad state no longer keeps what lands on `main` out of all the others.
- The branch of an item that was on GitHub is removed after it lands.
- An item whose worktree is gone, or a goal whose folder was deleted by hand, is put back. Before, no item of it could be started.
- What stands in the way of a landing or of starting an item is said by name, a file that git does not track too.
- The branch of a goal that was given up on another computer does not come back, and an item starts from the newest state that GitHub has of its goal.
- An item no longer goes on `main` without a word when its repo's address on GitHub is written in a way that was not understood.
- Two goals whose names give the same branch, "C++" and "c#" say, no longer share it.
- A goal that corrects a word under a released version in the changelog can take `main` in.
- An agent of a swarm's run whose labels could not be written when it was opened gets them a round later. Before, it stood under no item and no goal for as long as it lived. When they cannot be written for three rounds, the planner is told.

## 1.8.0 - 2026-12-25

### Added

- A goal can have a branch of its own, so that half a goal never gets into a release. Its items are started from that branch, several at once, and "it is done" puts an item there and not on `main`: its issue stays open, with the label `built`. A goal that a swarm runs always has one, a goal you work yourself is asked about once, and a fixes goal never has one.
- "How far is the search goal" says both what is built and what is on `main`: "9 of 12 built, none on `main`". The status line of an item says which branch it lands on.
- "Land the search goal" puts the whole goal on `main`, as one merge in each repo it touches, and closes its issues. Every repo is checked before any of them lands. Nothing else is a yes for it, and it releases nothing.
- "Drop the search goal's branch" gives all of it up, after showing what is lost. `main` never had any of it.
- What lands on `main`, a release too, goes into each goal's branch right after, so that conflicts come in small pieces. One that has to be decided is left for the next item of that goal, and you are told.
- "Try the search goal" installs all of a goal that is built so far, in a project that is tried by installing it.
- After a restart the planner's first answer says which sessions came back, which did not, and which were cut off in the middle of something. Say "set them going again" once: each one that is missing is opened in its own tab with its conversation, and each one that was cut off goes on.
- Ask any session "what did the restart cut off?" for the same list, with what to type for each session that is not back.
- A thinker can sit with a goal: say "attach this to the search goal" to it, in any repo, and its row in the terminal app is under that goal, and it knows where the goal stands. "Move it to the kit goal" and "take it off its goal" change that. "Brainstorm the search goal", said to the planner, opens one that is attached from the start, and a thinker whose talk turns out to be about one goal attaches itself and says so once.
- A swarm can run a goal: say "run the search goal" to the planner. It says what is missing, or shows once what the run would be and asks what you want to see of it. Your answer starts it: the goal's lanes then start by themselves and land without you. A plain "go" still starts lanes by hand. Your other goals stay manual.
- Say what you see of a run when you start it: "show me each item" stops each one for you before it lands, "only the end" lands them all on the goal's own branch, and "the end, and at match marks" stops at the lanes you name. "Releases included" lets the run cut the releases its plan names, once you put the goal on `main`.
- "Interview me on the search goal" asks you ahead what a swarm would otherwise stop to ask, one question at a time, each with a proposal: what "done" means, what is not included, and the choices it sees coming. Your answers are written on the goal and on each item, where the lanes read them.
- Making a goal has a session of its own, which leads you through it: what you are after, whether you work it or a swarm does, its items and plan, and for a swarm how an agent tries the app and the interview, then whether it is for now or next, and the hand-over to the planner. At every stop it says where the goal stands, what comes next and why, and what each thing you could say would do. "Make a goal: ...", "plan the away goal", "interview me on the search goal" and "turn search into a swarm" all open it, and closed and opened again it goes on where the goal stands.
- Where a goal's plan is written, the session that leads you says how it came out: how many items and lanes, what you left out that made it so, and that nothing is broken down further later. A goal meant for a swarm that came out as one item gets a question: whether you want it wider, with what could come back in, or "it is fine as it is".
- Change your mind about a step of making a goal that was settled ("I want it wider after all", "ask me that again"), and the session that leads you goes back to that step with you. The goal counts as being at that step from then on, in the row of steps too, until it is settled anew, also when the tab was closed and opened again in between.
- In the terminal app, each finished step of making a goal has "Change this". Press it, and the session that leads you goes back to that step, says what is there now and asks what you want to change; "leave it as it is" settles it as it was.
- "Open the search goal's guide", "open the guide for search" or "where does the search goal stand", said to the planner or to any session, gets a goal's guide back after its tab was closed, at any stage, also while a swarm runs the goal. It begins by saying that nothing was lost and where the goal stands, and for a goal that runs, what you can say to the planner: "hold search", "go on with search", "take search back". A guide that says its tab can be closed also says that the goal and everything settled stay, and the words that open a guide again.
- You can say that a goal is meant for a swarm long before one runs it, when you make it or later ("turn search into a swarm"). That starts nothing: a run still starts only on your word for what you want to see of it. "Take search back" makes it manual again.
- The session that got a goal ready hands it to the planner for you, on your word: you no longer go to another tab to say "run the search goal".
- An install says which rules and skills changed under the sessions that are open, in its last line. The planner is told, reads its rules again, and passes it on to each session with the next thing it sends there. "Read your rules again" does the same in any tab.
- A goal has a checklist of seven lines that says whether a swarm can run it, and what closes each open line. A run is refused until none is open.
- Before a swarm may run a goal, the way an agent uses the app by itself is run once, in a copy, and it is looked at that nothing of yours changed: your data folder, your port. The project's "Prove a change" row then ends with the day ("Tried on 2026-12-25."), and a row without it keeps the goal from running. Setting a project up tries its row too.
- Where an app cannot be run apart from yours yet, the session that leads you through a goal says what stands in the way and asks how to go on: an item that makes it runnable apart, built first; you look yourself, and each item stops for you; or the goal stays manual.
- A walkthrough of a run that showed you only the end says in its first lines what nobody tried, and not only in its list.
- A swarm has places of its own, beside yours: "two for the swarm". You go on working while a goal runs, and neither waits for the other. A lane of a run that you put on hold frees its place, and the run fills it.
- A line on the week: "stop at 80%". Past that share of the week's limit a run starts nothing new, what is under way finishes, and your own "go" still works.
- "Hold search" stops a run from starting anything new, "go on with search" takes that back, and "take search back" makes the goal manual again, with nothing lost.
- A run ends with a walkthrough: a session that built none of it uses the whole thing on the goal's branch, line by line of the goal's "done when" list, gathers what the lanes decided without you, and asks whether the goal goes on `main`. "Walk me through the search goal" gives you one for any goal.
- A session that did not build an item can use it before it reviews it, with the issue alone to go by: "have another session try it and review it", "try and review it with codex". What it could not make work comes back as a finding. A lane's step "review by another" now does this.
- A run goes on while the planner is at its limit or closed: a small program in a tab of its own fills the places, tells a session that stopped without a word to go on, and opens a new one for a session that ended. A session that waits for its reviewer or its tester is left alone. After a restart the planner starts that program again, and a session that is not back is opened again in its own tab: nothing is typed into the shell that is there in its place.
- When a lane of a run and your own work change the same file, the planner is told once, before either lands.
- Have small bugs worked on while you sleep: say "run the fixes goal tonight" to the planner, or "three bugs tonight". It shows the light issues it would take, five when you say no number, and you strike what you don't want. Nothing starts before your yes. In the morning each one waits for you in a tab of its own, built, reviewed and used by a second session, and nothing has landed. One that waits for you makes room for the next.
- Nothing new of a night starts after 7:00, or the hour you say ("until nine"). What was not started is an ordinary issue again. "End the night" stops it earlier.

### Changed

- An install that would end another item's try no longer happens without a word where you are. A lane does not do it by itself: it stops, and the planner tells you whose try it is and since when. Where the planner offers a lane whose steps install, it says "this would end the try of ..." first. Asked directly ("try it"), a session installs as before, and its first line says which item's try ends. The session whose try was replaced is told, so it does not report on something that is no longer installed.
- A goal that said `Run: by hand` is manual. Nothing else about it changes.
- Your own work wins over a swarm's lane: a lane of a run takes in what you landed and never changes it back, and asks you where both cannot be had.
- An issue filed under a goal that runs is not started by the run: it was not in the plan you said yes to. "Take it in" adds it.
- What a run landed without you is not told item by item for a "got it": the goal counts it, and the walkthrough tells it once.
- A session no longer uses what it built before it gives the item back: it would see its own reading of the issue work. It runs the checks, says that nobody has used the item yet, and offers a tester. Say "have a session try it", or "try it with a tester", and a second session that did not build the item uses it from its issue alone, in a copy of its own where nothing of yours is touched, and writes what it saw on the issue. "Fix what the tester found" deals with what it could not make work. "Try it" alone is still your own try on this machine, and "review it" the session's own review.
- In a goal that a swarm runs every item is used by such a second session, also where each item stops for you. In a lane you pick it is a step you ask for: "3, tried by another".

## 1.7.0 - 2026-12-25

### Added

- Ask any session "can I restart now?", which changes nothing, and you get a yes, or what to wait for: which sessions are at work and at what, and a plain no while a release or an install runs. It also says what is not committed, which sessions you have to open again and what to type for each, and what to do after the restart.
- After the computer restarts, open Herdr and each Claude Code session is back in its own tab, with its conversation, its model and its effort. One that was cut off in the middle of its work waits for you, and one you quit stays quit.

## 1.6.0 - 2026-12-25

### Added

- Say "put lane 4 on hold" to the planner, of a lane that waits for you: its place is free for something else, and its session, its worktree and its question stay as they are. The planner keeps a line for what is on hold. "Take lane 4 up again", or an answer in its tab, brings it back.

### Changed

- A thinker you opened with nothing to think about renames its tab once you tell it, so jackrabbit's list shows what each one is about. A name that already says so stays.
- The planner runs up to eight lanes at once, where it stopped at five: say "six at once", "seven at once" or "eight at once". Three is still the usual number.

## 1.5.0 - 2026-12-25

### Added

- A mock made in Claude Code comes with a link to press: it is shown as a Claude artifact that only you can see. A new round has the same link, and a page you have open shows it. The planner gives you the link too.
- A mock that holds a secret, personal data, a photo of people or anything you said stays on this computer is not published. You get the file's path and why, and in Codex and Copilot CLI the path as before.

## 1.4.0 - 2026-12-24

### Added

- Say which goals you are on, to any session: "count now", "icon first", "fixes later". As many are now as you want, in an order, and the others are next or later; the goals you have today are later until you say otherwise.
- "Show me my goals" gives the ones that are now, in order, then the next ones, and only counts the later ones.
- A goal can have a plan: say "plan the away goal", and a session works out its lanes with you, in order, with which one needs another first and which would collide. One yes files the issues and writes the plan on the goal's issue.
- "Show me the plan of the away goal" says what can start and what has to wait, and why.
- A goal may now be vague, an idea kept until you work it out, or a bucket with no end, such as the fixes of one app.
- The planner's board now holds all that is left in the goals you are on, in order, and for each lane that has to wait, what it needs first or which lane it would collide with. One that would only collide starts when you say "run it anyway".
- Say "three at once" to the planner to set how many lanes run at once, from one to five: "go 5" is lane 5. "Go" starts the first ones that can start, as many as there are free places, and a lane that waits for you takes a place too.
- What each kind of agent runs on is now yours to set, in one place, and holds from the next session on: say "releasers are always Sonnet", "workers are always Opus" or "light work runs on Haiku at high", and "what runs on what" to see it all. Fable stays at medium there, and goes higher only for one session you name it for.
- Every issue that is filed or planned says whether its work is light, usual or hard, with the reason in a few words, and one that does not say counts as usual. Say "18 is light" or "lane 2 is hard" to change it.
- A session that writes code now runs on what its work needs, unless you fixed the workers on one model: light work on Sonnet 5.6 at medium, usual work on Opus 5.6 at medium, hard work on Opus 5.6 at high.
- Each lane the planner offers says what it will run on and why, before you say "go": "Opus high, hard". "Go" opens it on exactly that.
- Change what one lane runs on in words, and only that one changes: "crank lane 2 up", "lane 2 at extra high", "lane 2 on Fable", "lane 2 is light", and "lane 2 as the rule says" to take it back. The same goes for one thinker or one item: "brainstorm the limits strip on Fable", "start 5, cranked up".
- An issue that is closed when its item lands says what the item ran on, how hard the work was said to be, and why it ran on something else than usual: "Ran on Sonnet 5.6 at high. Light work, cranked up by the person." It names each session that made the item's commits and a model changed on the way, and counts the commits it cannot know it of, as for work done in Codex.

### Changed

- The planner steers by the goals you are on: its plan opens with them and how far each is, and what it offers comes from them alone, the first goal before the second.
- The planner's plan is one table with what is under way and what "go" would start, and a line that counts the rest. "Show me the whole plan" gives all of it, with why each lane has to wait.
- When a lane lands, the planner offers what could take its place and waits for your "go". When it has nothing to offer it says why, and leads you to the lanes that wait for you or to the goal that comes next.
- With everything under a goal done, the planner says so and what to say when it is reached. For a vague goal that is now, it offers a thinker.
- With no goal now, the planner asks what you are after and suggests up to three. Say "no goal today" and the goals that are now become next, and it does not ask again that day.
- A lane you run anyway says what it will cost: whichever of the two lands second takes the other's work in, as a step of its own, and you try that one again.
- Ask the planner to start something that needs another thing first, and it says what, keeps your wish, and tells you once it can start.
- "What else could I add?" is gone, since the whole plan is there. Said all the same, it gives you the whole plan.
- What you ask for lands under the goal it fits, and a small fix that fits none under that app's fixes goal, which is made when there is none. You are told which, and asked only about something bigger and new: whether to start a goal for it.
- Work outside the goals that are now is done when you ask for it, and a few words say that it is outside. The planner offers nothing from a goal that is later.
- You are no longer warned about having more than three goals open.
- "Where am I" shows the goals that are now and next, and only counts the later ones.
- A lane has a number of its own once it is started. Lanes on offer have the lowest numbers that are free, which may change when one lands, and the lanes after them have none.
- A session opened in Claude Code no longer runs on whatever the machine was last set to: a thinker and a reviewer run on Opus 5.6 at high, and a releaser, a cleanup or a setup on Sonnet 5.6 at high. "+ Start" in jackrabbit opens every item as usual work, and does not follow your own settings until it is updated.
- The planner no longer picks which lanes to recommend, and "Why now" is gone: on offer are the first ones that can start.
- The planner's board file has a new form, version 3, and a board of the form before is carried over at the planner's next change. A terminal app's panel that does not know the new form shows the planner's own answer until it is updated.

## 1.3.0 - 2026-12-24

### Added

- Say "clean up jackrabbit" or "set street up" to the planner, and a session of its own does it there, reports to the planner and closes its tab, as a releaser does. A cleanup removes only what you named or said yes to, and never work that is not on `main` or a worktree a session is in.
- Ask the planner "what else could I add?", or press "What else?" on its page in jackrabbit, and it looks again at the open issues, the open goals and what is in progress, and adds up to five things to what is on offer. What was on offer stays, under the same numbers, and nothing is started. With five lanes on the board already, what it finds is a line with the words that start it ("start pasta 18"). When it finds nothing more, it says so and what it looked at. Ask again for another round.

### Changed

- A releaser that has ended now says so in its label, `dev.ran`, and says what it ran. A terminal app's list can then tell it from one that stopped half way, and offer to close it.
- The planner names its lanes by number, 1 to 5, in place of letters. You answer a lane with its number: "2, it is done", "go", "1 and 3". A new lane takes the lowest number that is free, and a number is free once its lane was shown to you as ended. A bare number said to the planner means a lane and nothing else: it numbers no options, and an issue always has its `#` or its repo. A board whose lanes still have letters gets numbers at the planner's next answer, which says once which letter is which number.
- The planner now sorts what it noticed in two. What you could tell it to do, an issue to file too, is under 💡 **You could add**, with the words that do it. What happened in a session is a line with 👀 under 🟠 **Other sessions**, at that session. What the planner itself asks is now headed 👉 **You decide**. A lane on offer has its issues beside its title and no longer a column "From".
- The planner's answer no longer lists your open goals. "Show me the goals" gives them, and when everything under a goal is done the planner says so under "You could add", with what to say.
- The planner's board file has a new form, version 2, with the lanes' numbers and the lines about sessions, and without the goals. A terminal app's panel that reads the file has to know that form.
- An issue that serves a goal now goes straight under the goal, and never under one of its items, so how far a goal is counts all of it. A session that finds one under an item says so and offers to move it, and a goal with something open there is not called done.
- A thinker that ends its answer with a question for you now says that it waits, so its row in jackrabbit's list is orange until you answer. When it only stops, it says nothing.
- A releaser that you gave no version writes the version in its label and its tab's name once you said yes to it. Its row in jackrabbit's list then says "Release 1.3.0", and keeps saying it after it has ended.
- You can also say that a goal is reached by pressing "It is reached" in jackrabbit's list: a session takes that as your word, and tells you the goal is closed when you say it again.

## 1.2.0 - 2026-12-24

### Added

- Ask Claude Code what is in Librarian, or a simple question of its data. "What dashboards are in Librarian?" gives them by name, and so do the charts, the sources and a source's tables. "How many requests per service yesterday?" gives the answer, the window it covers and the query that ran. When the data asked for is in no table, the answer says so and names the tables that are there. When Librarian is not running, or the session has no connection to it, the answer says which and what to do, and never "nothing is there". It saves nothing in Librarian.
- Charts and dashboards in Librarian, from Claude Code. Say "chart p95 latency by region" and the chart is in Librarian, on the dashboard you named if you named one. Say "create me a dashboard called X that shows interesting statistics about Y" and Claude looks at what the sources hold, picks the charts itself, runs each query before saving it, and tells you what it put on the dashboard and why. A query is written so that it stays "In sync" in Librarian's editor where that is possible. When the data you asked for is in no source, it says so, names the tables that are there, and saves nothing. A chart or a dashboard that is there already is never replaced without your word, and nothing is deleted.

### Changed

- The check of the skills now refuses a description over 1024 characters and a name over 64, and says by how many it is over. A skill that Copilot CLI or Codex would drop for its length no longer lands.

### Fixed

- Copilot CLI loads `dev-dispatch` again. Its description had grown past the 1024 characters Copilot CLI takes, so the skill was dropped there without a word. It still names every kind of session the skill is for.

## 1.1.0 - 2026-12-24

### Added

- A review by a session that did not write the code. Say "review it with codex", "review it with opus" or "have another session review it" to an item's session, and a tab called `review-…` opens in the item's worktree, on the harness or model you named, or the session's own when you named none. That reviewer changes nothing, writes its findings on the item's issue as every review does, tells the item's session, and closes its own tab. The item's session then shows you the findings, and "address" works as before. A lane can hold it as the step "review by another" or "review with codex": say "C, reviewed by another" when you pick. A plain "review it" is still the item's own session. Without Herdr, the session prints the two lines that start a reviewer by hand.
- The planner now keeps its board as data, in `~/.config/dev/board.json`: the lanes you picked with their steps and state, the lanes on offer, what the planner asks, the sessions that wait, what waits for your "got it", the open goals and the planner's plan. It writes the file before each answer, through a script that checks every change and refuses one that is not in order. The terminal app's panel can draw from that file, and no longer has to read the planner's text. `~/.config/dev/board.md` and `told.md` are carried over into it and deleted.
- Goals, worked by hand. Say "make a goal: I can find an old paste in Pasta in a few seconds" to the planner or to a thinker, and a thinker writes it with you: your two sentences, a "done when" list you can check by using the thing, what is not included, and a short name of one or two words ("search"). It is filed as an issue with the label `goal`, in the repo most of its work is in, and its items are its sub-issues, in whatever repo they are in. Nothing runs by itself: you pick each item and say "done" as before.
- An issue that is filed is put under the open goal it plainly serves, and the session says so in one line, or says that it serves none. It is never forced under one. "Put pasta 18 under the search goal" does it for an issue that is there already, and "take 18 out of the search goal" undoes it.
- The planner's answer has a new part, 🎯 **Goals:**, with one line for each open goal and how far it is ("**search** `pasta #12`: 2 of 5 done."). It offers first what is under a goal and blocked by nothing, and "Why now" of such a lane names the goal. "Where am I" says the goals too, and "show me the search goal" says its "done when" list and its items.
- "The search goal is reached" closes the goal, after naming what is still open under it. That is your word alone: when the last item under a goal lands, you are told so and what to say, and the goal stays open until you say it.
- An item's session now uses what it built before it gives the item back to you: it opens the page, runs the command, installs into a throwaway home, or has a fresh session follow a changed skill, and never touches what you use. What it saw, and what it could not try and why, is on the item's issue as one comment headed "Tried", and passing tests never count. Landing does not wait for it, and its report says whether the item was used. Say "show me it works" to ask for it, and give a project its own way in a new row of its table, **Prove a change**.
- Claude Code can reach Librarian. Say "connect Librarian" in Claude Code, once on each machine where Librarian runs: it makes an access token, keeps it in Librarian's own `.env` and adds a connection named `librarian`, so a new session has Librarian's tools (the library, a source's tables, queries, saving a chart or a dashboard). Claude Code's settings hold no token. "Is Librarian connected" says which part is missing when the tools are not there: Librarian not running, no token, a token Librarian refuses, or no connection.

### Changed

- The planner's answer is now written for you alone, and is shorter. When a session reports while you are reading, the answer says only what changed: the news, a session that began to wait, what the planner asks, and the last line that counts it all. It no longer says the whole board and your last answer again, and 🆕 is gone. Say "show me the board" to see everything in the terminal. An answer to your own words is whole, as before.
- A planner whose context is full no longer writes notes before you clear it: what it offered, asked and noticed is in the board's file as it goes. It still tells you at about 80%, and what to type.

## 1.0.0 - 2026-12-24

### Added

- A thinker: a session to think with, that holds no item and changes no project's files. Say "brainstorm jackrabbit", "start a session under dotagents for some brainstorming", "look into the panel error in jackrabbit" or "what next in jackrabbit" to the planner, or to any session, and a tab called `think-…` opens in that repo, on Fable 5.2 at high effort. "You are a thinker" makes one of the session you are in. It reads code and issues, and files issues. Asked to build something, it writes what was decided on an issue and says the planner can start it; on your word it asks the planner itself. Asked to land or release, it sends you to the planner. The planner does not track it: it is never said to wait for you, and you close its tab when you are done.

### Changed

- An answer now ends with its issues: 🏷️ **Issues:** is the last part, after the options under 👉 **Next:** or 💡 **You could:**, and it is one line, so the options stay on the screen above it. The planner's answer keeps its own order.
- The planner's answer now has two clear halves. **Planning** is the planner's own: 📋 **Planning** with the board, then 👉 what the planner asks, then 💡 what you could start. **Other sessions** are only pointed to: 🟠 **Other sessions** has one short line for each session that waits, with its lane, its tab, its issue, where it stands and what it asks. You answer each in its tab: the text no longer offers "or here". Jackrabbit's answer panel draws the same two halves.
- The part 👀 **Worth a look** is gone. What a session decided by itself and what a review left alone are no longer told by the planner: they are on the item's issue and in its tab. For an item that landed by itself, the news has one line that says how many there are and the issue to read them on, and it stays until you say "got it". Something noticed and not filed, and any other offer with words to say, are now lines under 💡.
- A lane on offer now says where it comes from and why it is offered now, in two new columns of its table, **From** and **Why now**. The line under the table only says which lanes are recommended and what "Go" runs. The planner files an item's issue before offering a lane for it.
- The answer's last line now counts the two halves: 🧭 **For you:** 👉 1 question about the plan · 💡 AS on offer · 🟠 2 sessions wait: BA, AR.

### Fixed

- The planner now sees a session that waits for you from its labels. A session writes its turn before an answer that ends with 👉, and Herdr moves the turn on by one when the session stops, so the rule as written, label and turn the same, never held for a stopped session. The planner now reads one past the label, on a session that has stopped, as waiting, and anything further as answered. A session that stopped with a shell still running is read as stopped too. Jackrabbit reads the label the same way.
- A release's checks no longer fail at first because the main checkout still has older packages than the lockfile says. Before the checks, a release now runs the project's **After making a worktree** command in the main checkout, and says nothing when it worked. When that command fails, leaves a file behind, or is an install that may rewrite the lockfile, the release stops and says so. Landing an item does the same in its worktree, when `main` moved under it.

## 0.20.0 - 2026-12-23

### Changed

- The planner's answer now goes from what needs you most to what needs you least, in three levels. What waits for you: 👉 what the planner asks and 🟠 the sessions that need you. What is worth a look, where nothing stops but a decision is yours if you want it: a new part, 👀 **Worth a look**, and 💡 the lanes you could start, which now come after 🟠. What is only to know: 📣 the news and 🏷️ the issues.
- 👀 **Worth a look** holds what used to sit in the news and was easy to miss: what a session decided without you, a review's finding it left alone, something noticed and not filed, an offer with words to say. Each line names its item and its lane, so it reads alone. What waits for your "got it" is there too, and the sentence about "got it" now ends that part.
- A line that asks you something now tells its story first: where its item stands, then **It asks:** and the decision. What is worth a look about that same item is set in under it, with 👀. The news no longer has a line for an item that needs you.
- When the planner says an answer again after a session's report, the label names the question it answers, cut to about a dozen words: 💬 **Result, from before**, to "start jackrabbit 25…".
- Every answer of the planner now ends with a line that counts, 🧭 **For you**: how many wait and which, and how many are worth a look and which. It is what stays on the screen.

## 0.19.0 - 2026-12-23

### Changed

- When a session reports to the planner while you are reading, its new answer is the one before brought up to date. The answer to your last question is said again, as 💬 **Answer, from before**. The news has one line for each item, which says where it is now, with 🆕 on the lines that are new or changed: a line that a newer one overtakes is no longer repeated. What you may still want to act on stays under it: what was decided without you, findings left alone, what was filed or noticed. What is still open keeps its words and its place.
- What a lane decided and landed without stopping for you now stays in the planner's news until you say "got it" or say what to change. It is written down in `~/.config/dev/told.md`, so a new planner still tells you.
- The planner now tells you when its context is about 80% full, in one line of its news. It holds the line back while it asks you something, until 90%. By then it has written what only it knows in `~/.config/dev/board.md`: what it offered and you have not answered, what it noticed and did not file, and its plan. Type `/clear`, then say "you are the planner", in the same tab: the new planner shows the same board and the same offers, and the sessions' reports still reach it.
- A session opened for an item in Claude Code now runs Claude Fable 5.2 at medium effort, in every repo, whatever model or effort was last picked on the machine. Name another for one item ("start 5 with opus", "start 5 at high effort"). A releaser, and sessions in Codex and Copilot CLI, open as before.

## 0.18.0 - 2026-12-23

### Changed

- The planner's answer now has two halves, the plan first and the sessions after it. Its order: 💬 the answer, when you asked something; 📋 the board; 👉 what the planner itself asks you, or ℹ️ **Nothing needed from you** when neither it nor a session needs you; 💡 lanes you could start; 🟠 the sessions that need you; 📣 the news; 🏷️ every issue it named with what it is, as the very last line.
- The board is now a table: a row for each lane, with its letter, its repo, the item, its steps joined with arrows (✓ on a finished one), and its state. The state is a coloured dot, always one of four: 🟠 needs you, 🔵 in progress, 🟣 waits for another lane or whatever else holds it up, 🟢 done. Lanes you could start are a table of the same form.
- What the planner asks you is now apart from what the sessions ask. 👉 **The planner asks** holds only its own questions, each with what to say. 🟠 **These sessions need you** has a line for each session that waits: its lane, its tab, and a sentence on what it is about. The session's options are no longer repeated as if they were the planner's; you answer in its tab, or from the planner with the lane's letter first ("I, fix it").
- The planner's tab now counts as waiting on you only when the planner itself asks. A session that waits is marked in its own tab, so one question shows once.
- The planner no longer cuts releases or installs anything itself. Each one you pick runs in a session of its own, a releaser, in that repo's main checkout, in a tab called `release-0.34.0` or `install-main`. A release and its install are one session; installs of several apps are one each, one after another. A release asked for in any other session still runs in that session.
- A releaser stops and asks you when a check fails, the version is not the one you picked, a push is refused, or an install would change the data's tables. After a clean run that the planner has heard about, it closes its own tab without asking.

### Fixed

- A session the planner opens on Windows now gets its first message whole: double quotes in it used to cut it short, so a session could miss the steps you left out of its lane ("Not included: landing it"). Messages for a session are now written with single quotes in their place, and the planner checks that a new session got what it was sent, and sends it again when it did not.

## 0.17.0 - 2026-12-22

### Changed

- An answer at the end of a step now has the same parts every time, in one order: 💬 **Answer** or **Result** (what you asked for), 📣 **News** (what happened that you did not ask about), 🚧 **Still open**, 🏷️ **Issues**, then 💡 **You could** or 👉 **Next**. Your move is always the last part, where the screen ends. Nothing is said outside a part, and nothing twice.
- The planner's answer has the same order, with 📋 **Board** for the lanes that run, and ends with 👉 **Needs you** or ℹ️ **Nothing needed from you**, which used to open it. What a waiting session needs is said under 👉 only: its lane on the board says just "needs you", and the issues line leaves out what the board already names.
- A long list is told in short: with more than three entries, you get how many there are, the one you would most likely overrule, and where the rest is. A session now writes what it decided on the way as a comment on its issue, so the rest has a place.

## 0.16.0 - 2026-12-22

### Changed

- 👉 now means one thing in every session: it is your move. An answer ends with 👉 **Next** only when something waits on your answer: the session holds an item that is not landed, or it asks you something. When nothing waits, the same options come under 💡 **You could**, as an offer.
- The planner opens every answer by saying whether it needs you: 👉 **Needs you**, with what each thing needs and what to say, or ℹ️ **Nothing needed from you**, with what is running. Lanes it offers new come under 💡 and hold nothing up.

### Fixed

- A session that stopped with options on an item that is not landed is no longer taken for a finished one. With Herdr it marks its terminal when it ends with 👉, and the planner counts it among the sessions waiting on you, with what it asks. The mark goes stale by itself when you answer. Jackrabbit's list still shows such a session as done until it reads the mark, which is Jackrabbit's issue 14.
- Copilot CLI loads the `dev-start` skill again. A colon in its description kept Copilot from reading the file, so "work on 22" there had no skill to follow.

## 0.15.0 - 2026-12-22

### Added

- The planner now ends with a board: up to five lanes that run at the same time, each a row of steps such as "review again, fix the clear findings, land". Say "go", "go all" or "A and C", or change a lane as you pick it ("C, and land it too").
- While lanes run, the board shows where each one is, and what is offered new comes after them, marked as new. "Go" then starts only the new ones.
- "Start jackrabbit 7", said to the planner while a board runs, becomes a lane of that board.
- Picking a lane is your yes for every step it shows, landing included, and for nothing else. It stops when a step fails or something is yours to decide, while the other lanes go on.
- When an item lands, the planner tells you what its session decided where the issue did not say.
- What you picked and how far it is are written down on the machine, so a new planner can take over a running board.

## 0.14.0 - 2026-12-22

### Fixed

- A session you started by hand is now found by the item it works on, also when it sits in the main checkout or in a tab called after the repo. It marks its own terminal with what it holds, and takes the mark off when the item lands or is given up. Jackrabbit's list and the planner no longer say "no session" for an item someone is on. Where there is no Herdr nothing changes.

## 0.13.0 - 2026-12-22

### Added

- In any project whose table has an Install row, say "install the release", "install 1.4.0", "install main", "try it" or "install 22", "roll back", or "what is installed". The agent says what is on this machine and what would be before it changes anything, and rolls back only on a yes. The project's own command does the installing. A Space Monkey app is installed as before.
- dotagents itself is installed this way. Its script can now install `main` (`bash install.sh --main`), put back what was installed before (`--rollback`), and say what this machine has and since when (`--installed`). `--plan` is a second name for `--check`.
- Setting a project up now writes an Install row when the project has an install command, and says which of the four things the command lacks: taking a release, `main` or a worktree, showing a plan, remembering what it installed, rolling back.
- After an item lands or a release is cut, "install the release" and "cut <version> and install it" are offered in every project with an Install row, and "where am I" says what is installed there.
- Say "start gargoyle 5" in any session, with a harness when it matters ("with codex"): the item gets its worktree and a session of its own, with the issue as its first message, and the session you asked goes on with what it was doing. With Herdr the session opens in a new tab in the repo's space without taking the screen, and you are told when it stopped at a question before reading its first message. Without Herdr you get the two lines that open it. "Work on 5" still means the session you are in.
- Tell one session "you are the planner" and keep it open. It lists issues, says where things stand in every repo, starts sessions and passes your words on ("tell daemon 385 it is done"). It says first, without being asked, which sessions are waiting on you and for what, and never answers their questions unless you say so for that question. It changes no project's files, and when you say an item is done it reads the repo before saying what is next.
- A session that was started for one item ends when the item lands: it reports a line to the planner, says it is finished, and offers to close its own tab. It no longer offers to take the next issue, and a bug or an idea raised on the way that needs a worktree of its own is handed to the planner to start.

## 0.12.0 - 2026-12-22

### Added

- The status line now shows where the work stands, under its first line: in an item's worktree, each issue with its title, how many commits it holds and that it is not landed; in the main checkout, what `main` holds since the newest release, what is not pushed and which worktrees are open, by name. In Claude Code and Copilot CLI.
- In a Space Monkey app the status line has one more line: the version installed on this machine, whether it runs the release, `main` or a worktree, whether it is up, and how its page is reached.
- Each percentage in the status line has a small bar in front of it.
- An item left open is no longer easy to forget. When an agent starts a second item while one it started is not landed, it says which. From then on each closing has a 🚧 line naming what else is still open, until nothing is.
- Ask "where am I everywhere" or "what did I forget": the agent reads every clone in your clones folder and lists each open worktree, and anything not pushed or not committed.
- Under the numbered options the agent now says which one it recommends, and why in a few words. It still runs nothing until you say.
- Raise an idea while an item is open and the agent no longer decides silently where it goes. It says whether it would add it to the open item or file a new issue, and why, and asks once. "Just add it" or "file it" skips the question.
- One of the options that close a piece of work may now do several steps in a row, such as "it is done, release and install". It names every step and the version, stops at the first that fails or needs you, and runs nothing it did not name.

### Changed

- In every project, the agent says what it is referring to in a few words (the item with its issue number, the repo, the version, the app) and keeps the rest short.
- The agent offers at most two things to do next when a piece of work ends, not three. Each one names what it acts on: the item with its issue number, the version, the app.
- The lines that close a piece of work now look the same every time: 👉 what you could do next, then 🏷️ what each issue named is. Where you are is no longer said there: the status line shows it. The options are numbered, and typing just the number picks one.
- An issue is written as a few words and its number, such as the pages `#8`, with the number in the terminal's code colour so it stands out. An issue in another repo has that repo's name in the colour too, such as `dotagents #8`.

## 0.11.0 - 2026-12-22

### Changed

- Making a new Space Monkey app no longer makes its repo and pushes without a word: the agent says which repo it would make and what the first commit holds, and asks once. Say "and make its repo" up front to skip the question.
- Asking for a change that no issue covers now gets one question first: the agent says there is no issue, gives the title it would file, and asks. On a no it works in a worktree named for the change.
- When a piece of work ends or pauses, the agent says where you are in one line, then up to three things you could do next, each with what to say. It used to name one next step.
- Designing an icon uses only the two sheets that come with the skill and the app's own folder. It no longer reads your other apps' icons unless you name one.

### Added

- Ask to work on an issue in another repo from the session you are in ("work on tofu issue 12"): it is started in that repo's own worktree, as that repo's own item, and the session stays where it is.

## 0.10.0 - 2026-12-21

### Added

- Ask for a new Space Monkey app (`spacemonkey-new`): the agent makes it from the kit's template with its repo, checks it, and offers the icon and the first install.
- Ask to install a Space Monkey app, try a worktree, roll back, change how its page is reached, or what it is running (`spacemonkey-install`). The agent runs the app's own commands, looks at the plan first, and asks only what you alone can answer: the network and start at sign-in the first time, and a backup when the data's tables would change.
- Ask "check my apps" (`spacemonkey-doctor`): the tools on this machine, whether each installed app runs and can be reached, and where an app's code departs from the standard. It changes nothing.

### Changed

- `spacemonkey-deploy` is gone. "Try it" in a Space Monkey app installs the worktree; in any other project it follows the project's Try a change row, as `dev-start` now says. "Deploy it" is "install the release".
- A project's "How work is done here" table no longer has a Deploy row. `dev-status` reads what is installed from a Space Monkey app itself.

## 0.9.1 - 2026-12-21

### Fixed

- Copilot CLI now sees the `dev-issues` and `valheim-backup` skills: a colon in their descriptions kept it from reading them.
- A copy made on Windows is now the same, line for line, as one made from a release, so a refresh no longer reports copies as changed when nothing was.

### Added

- "Check my agents" now also says when this machine has a checkout in place of a release or is behind the newest one, and names skills that did not come from dotagents and which agents lack them.

### Changed

- In the repo, the global rules are now `instructions/global-rules.md`, so there is one `AGENTS.md` and it is the one for working on dotagents. Nothing changes on a machine.

## 0.9.0 - 2026-12-21

### Changed

- The skills for how work is done are now `dev-start`, `dev-review`, `dev-address`, `dev-done`, `dev-issues`, `dev-release` and `dev-setup`; the `spacemonkey-` names are kept for what only a Space Monkey app has. What you say to start them is the same.
- "It is done" now does everything: the item is checked, put on `main`, `main` is pushed, its issues are closed and its worktree and branch are removed. It stops where something fails and says where. It no longer asks about a missing review; it says so in its report. "Land it, do not push" keeps it local.
- There is one kind of release: `X.Y.Z`, with no alpha, beta or candidate. "Cut a release" also makes the GitHub release with that version's notes.
- A project's "How work is done here" table no longer has Kind and Channels rows.

### Added

- Ask "where am I" or "what did I forget" (`dev-status`): what is in progress, what was left lying (a `main` not pushed, commits on no remote, a landed worktree still there, an issue still open), what is released, and what to do next.
- Ask for an issue to be filed, and the agent files it after looking for one that already says it.
- Put the folder your clones live in in `~/.config/dev/home`, and the agent says so before working in a clone anywhere else.
- Each piece of work ends with the one next step and what to say for it.
- Ask for an app icon in the Space Monkey family, with a quiet color design for the home screen and a simplified monochrome version for the tray or menu bar. When adding the icon to an app, the agent centers it below the README title.
- Every machine gets the `stock-quote`, `valheim-backup` and `valheim-restore` skills: ask for a stock price, or to back up or restore the Valheim world. The Valheim skills read the FTP login and backup folder from the environment or daemon's `.env`.
- Ask to save an HTML or Markdown artifact to Street in Home or Work, list recent artifacts or find a private link.

## 0.8.0 - 2026-12-19

### Added

- Say "check my agents" to see whether Claude Code, Codex and Copilot CLI can find your skills. After a refresh the agent offers to install Matt Pocock's review plugin wherever it is missing.

### Fixed

- On Windows, a refresh from PowerShell now uses Git Bash even when another Bash comes first on the path.

## 0.7.0 - 2026-12-06

### Added

- Every machine now gets the status line under the prompt when dotagents is installed or refreshed: folder, branch, model and effort, context used and usage limits. Claude Code shows all of it. Copilot CLI shows the same line with its own quota figure beside it, and Codex shows the same things with its own footer items. It works on Windows as well as macOS and Linux, and needs Python on the machine.
- A status line that was set by hand on a machine is left alone and reported, like an edited skill.

## 0.6.0 - 2026-12-05

### Added

- After an item is done, the agent ends by saying how many commits on `main` are not pushed yet, and offers to push them. It still pushes only when asked.

## 0.5.0 - 2026-12-05

### Changed

- "It is done", "land it" and "complete it" now mean the same, and do all of it in one go: the item's commits go on the local `main`, its worktree is removed, and its issues are closed with a comment. There is no longer a second step of confirming that it works, and no "waits for confirmation" label. "#21 is still broken" reopens an issue.

## 0.4.0 - 2026-12-05

### Added

- "Review this" in an item's worktree reviews its commits against the issue and the project's written rules, shows the findings as a short numbered list, and writes them on the issue. The reviewing is done by Matt Pocock's `code-review` skill: when it is not installed, the agent says so and how to install it, and reviews nothing in its place.
- "Address" deals with the newest review: the agent checks each finding, fixes the real ones in the worktree, leaves alone the ones that are wrong and says why, and asks only about a fix that would change what the project does or is much larger than the finding. "Address 1 and 3" and "leave 2 alone" work. What became of each finding is written on the issue.

### Changed

- "It is done" now says first whether the item was reviewed and which findings are still open, and asks once whether to land it anyway. It never keeps an item from landing.

### Fixed

- Installing dotagents on a new machine no longer asks for a GitHub sign-in first: the repo is public.

## 0.3.0 - 2026-12-05

### Removed

- The `tools/` folder, with the script that made the Desktop and Dropbox folder links. It was never installed on a machine, so nothing changes there; the repo now holds only the instructions, the skills and the installer.

## 0.2.0 - 2026-12-05

### Changed

- In the repo, the rules installed for every agent are now in `instructions/AGENTS.md` (the folder was `global/`), so they are not taken for a copy of the repo's own `AGENTS.md`. Nothing changes on a machine.
- A release is installed by its own copy of the installer, so an older or a newer release can be put on a machine whatever the clone holds.

### Removed

- The `docs/` folder of old design notes.

## 0.2.0-rc.1 - 2026-12-05

### Removed

- The `diagram-design` skill is gone. Asking for a diagram no longer loads its editorial HTML and SVG style.

## 0.1.0 - 2026-12-05

### Added

- The Space Monkey skills: one way of working in every project. Say "set this project up", "let's work on issue 22", "it is done", "show me the issues", "cut a release" or "deploy it", and the agent follows the same steps everywhere, with each project's own commands read from its `AGENTS.md`.
- "Refresh dotagents" brings a machine up to the newest release and says what changed. A machine gets releases only: what is landed on `main` and not released yet reaches no machine. "What version of dotagents is installed" has an answer.
- "My GitHub" means the account `jorgeper`.

### Changed

- This repo is now called dotagents. It was brain-os.
- The rules and skills are copied to where each agent looks, not linked, so a machine with Windows can have them too. A copy that was edited on a machine is reported and left alone.
