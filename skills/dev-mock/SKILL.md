---
name: dev-mock
description: Use in any repo, or in none, whenever this session makes, changes or shows a mock - an HTML page the person looks at to pick from or say yes to before the real thing is built ("make a mock of the settings page", "mock up three versions", "show me how it could look", "a new round of the mock", "option B, but wider", "give me the link to that mock"), also when the session itself decides that a mock is the way to ask. Says where the file is kept, what is read before it leaves this machine, how it is published as a private Claude artifact in Claude Code so that the person has one link to press, the same for every round, and what is given in Codex, Copilot CLI or where publishing is refused. Not for building the real page, and not for a report or a document to keep (street-add).
---

# Showing a mock

A mock is an HTML file the person looks at before anything is built. In Claude Code it is shown as a Claude
artifact, so that they press a link. **The file is where it is kept, and the artifact is only how it is
looked at:** every change is made in the file first, and the artifact is then published from it.

## The file

- **Where:** the repo's own folder for mocks, `mocks/<what it shows>.html` when it has none, in the item's
  worktree, committed there as any work is. A session that changes no project's files (a thinker) keeps
  it in its scratch folder. A later round is the same file, not a second one.
- **Several versions to pick from** are one page, each with a letter and a name in sight, so that there is
  one link and the person can answer "B".
- **Its `<title>`** is `<repo>: <what it shows>` ("pasta: the search box"), and never changes: a later
  session finds the artifact by it.
- **It is one whole document that needs nothing beside it**, from `<!DOCTYPE html>` on. Style, script and data
  are in it, and pictures are inline SVG or `data:` URIs. An artifact's page runs in a closed frame, where a
  file beside it, a `file:` or `localhost` address and a picture from the web do not load, and `alert`,
  `prompt` and `window.open` do nothing. This finds most of them, and each line it prints is looked at:

  ```sh
  grep -nEi "(src|href|srcset|poster)=|url\(|@import|import |fetch\(|file:|localhost|127\.0\.0\.1|[a-z]:[\\/]|/(users|home)/|alert\(|prompt\(|window\.open" <file> | cut -c1-200
  ```
- **What it shows is made up:** names, messages, addresses, numbers. The person's own data is in it only when they
  ask for that, and the mock then stays a local file (below).

Look at it in a browser the agent drives, when there is one, before the person does.

## Before it leaves this machine

An artifact is private, and publishing it still sends the file off this machine. So before the first round and before
every later one, read the whole file that would leave, comments and script too, and look at each picture
in it. It is **not published** when it holds any of these:

- a secret, or anything else the global rules name under "Secrets stay on this machine";
- personal data: a real person's name with what is theirs, an email or home address, a phone number, a
  path with the person's user name in it;
- a photo of people;
- anything from a repo or a folder the person said stays on this computer. They may have said it here, on the issue or in
  the repo's `AGENTS.md`.

Then the mock stays a local file, and the answer says so and which of these it was, without repeating it
("Without an artifact"). It is not committed either: a commit is pushed later. Do not take the thing out
and publish on your own: offer the version without it, and the person decides.

## Publishing it

1. **Find the tool.** In Claude Code: the one that publishes an artifact from a file on disk (`Artifact`, or
   `publish_files` of the `claude-artifacts` server). It may have to be looked up first (`ToolSearch`). None there,
   as in Codex and Copilot CLI: "Without an artifact".
2. **Is it published already?** When this session did it, it has the link. Otherwise search the artifacts
   for the whole title (`list_artifacts` with `query`). This mock is the one that is the person's own (`mine`)
   and whose title is exactly the file's: the search also finds titles that only hold the words, and publishing
   over one of those would replace something else of theirs. Several such: the one that changed last.
3. **Publish the file itself, as an ordinary page.** A tool's guide may offer to start from a type (a design, a
   deck): not for a mock, since the repo's file would then not be what is shown. What the guide wants in the page
   itself, such as a `<meta>` tag, is put in the file, never in the published copy alone.
   - **The first time:** a new artifact, with the file's title.
   - **A later round:** the same artifact, named by its link or slug, with the version that is live now. The
     link stays the same, and a page the person has open shows the new round. Never a new
     artifact for a new round. A session that did not publish the round that is live reads it first
     (`read_artifact`): when it holds something no round of the file had, say what, and ask before replacing it.
4. **It stays private.** Never share it, and never suggest it. Before a later round, look who can see the
   artifact (`read` in what `get_artifact` gives). When it is not `owner`, the person shared it: do not publish
   the round, since those people would see it too. Say so, and ask.
5. **Check that it is there:** the result has a link, and for a later round the same link with a new version.

A publish that is refused, by the person, by a rule or by the server, is not tried by another way: no gist, no
Street, no other site. A conflict of versions is no refusal: read what is live, and publish again
when it is an earlier round of this file.

## In the answer

- **The link to press, beside what it asks**, as a Markdown link with the mock's name: "Which one, A, B or C?
  [The search box, three versions](https://claude.ai/...)". In the answer's parts it is in the one that
  asks (👉), and with nothing asked in 💬. No path beside it.
- **Every answer that asks about the mock has the link again**, for a later round with a few words on what
  changed.
- **In a report to the planner** the bare address is the last thing: `Mock: <url>`.
- **The link is not written in the repo or on an issue.** It opens for the person alone, and the title finds it.
- **What was picked goes on the issue in words**, with the mock's file: a session that builds it reads
  those. One made by a thinker is in no repo: name its title there, and the item's session reads the
  page from the artifact and puts it in the repo.

## Without an artifact

No tool, a refused publish, or something in it that stays here: the file's full path, in one line where the
link would be, in the form this machine opens it, and why in a few words when it is not simply that there is no tool:

> The mock: Z:\src\pasta-work\18-search-box\mocks\search-box.html. Not published: it shows a photo of people.
