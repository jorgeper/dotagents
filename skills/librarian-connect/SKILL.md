---
name: librarian-connect
description: Use when the person asks to connect Claude Code to Librarian or asks about that connection ("connect Librarian", "set up Librarian's MCP", "is Librarian connected", "why can't you reach Librarian"), and when another librarian skill finds Librarian's tools missing or refused. Says which part is missing and makes it. For Claude Code only.
---

# Claude Code's connection to Librarian

Librarian is a Space Monkey app that keeps dashboards and charts over data sources. A Claude Code
session reaches it through the MCP connection named `librarian`: its tools are `mcp__librarian__*`
(`library_get`, `source_tables`, `query_build`, `query_parse`, `query_run`, `chart_save`,
`dashboard_save`, and `status`, `about` and `me`, which every Space Monkey app has). The other
`librarian-*` skills work through those tools and send here when they cannot.

The connection has three parts, and `connect.py`, beside this file, looks at each:

| Part | Where it is |
|---|---|
| Librarian, running | the `librarian` command; `librarian status` |
| An access token | the line `LIBRARIAN_MCP_TOKEN=…` in the `.env` of Librarian's home (`~/.librarian`) |
| The connection in Claude Code | named `librarian`, for every project, launching `librarian mcp` over stdio |

**The token is a secret.** It lives in that `.env` and nowhere else: `librarian mcp` reads it there,
so Claude Code's settings hold none. Let `connect.py` make and keep it, which it does without
printing it. Leave `.env` unread, and keep the token out of commands, answers, the repo and any skill.

## Which part is it

From what the session already has, before running anything:

| What Claude gets | It is |
|---|---|
| No `mcp__librarian__*` tool in the session | the connection or the token: run the check |
| A tool answers "Librarian is not running. Start it with `librarian start`." | Librarian is stopped |
| A tool answers "… did not accept the token …" | the token was revoked, or is another Librarian's |

Then, for all three and whenever the person asks how the connection is:

```sh
python <this skill's folder>/connect.py check
```

It prints one line a part, `ok` or `NO`, with what to do under each `NO`, and exits 0 only when
Claude Code reaches Librarian. Tell the person which part it is and what puts it right, in their
words and not the script's. A missing tool is never "there is nothing in Librarian".

## Setting it up

On the person's ask ("connect Librarian"), or their yes after a check:

```sh
python <this skill's folder>/connect.py setup
```

It makes only what is missing: a token named `claude-code` in Librarian, its line in `.env`, and the
connection in Claude Code (`claude mcp add --scope user librarian -- librarian mcp`). Then it checks.
Report each line it prints. Done when the last line says Claude Code reaches Librarian.

- **A session has the tools it started with.** After a setup, say that a new Claude Code session
  has Librarian's tools and this one does not.
- **Librarian stopped, or not installed:** the script says so and makes nothing. Starting it is
  `librarian start`; installing it is `spacemonkey-install`'s. Ask before either, then run setup again.
- **The kept token is refused:** `setup --renew` revokes the token named `claude-code` and keeps a
  new one. Anything else holding a token of that name stops working, so run it on the person's yes.
- **The name `claude-code` is taken and no token is kept:** the script says so, and revokes
  nothing. The person picks: another name (`setup --name <name>`), or they revoke that token
  (`librarian token revoke claude-code`) and setup is run again.
- **A connection named `librarian` that launches something else:** left as it is. Show it
  (`claude mcp get librarian`) and ask.

## Another machine

The same command, on that machine, once Librarian is installed and running there: a token belongs
to one Librarian, so each machine makes its own. Nothing is copied from this one.

## Taking the access back

Only when the person asks. `librarian token revoke claude-code` ends the token, and
`claude mcp remove librarian -s user` takes the connection out of Claude Code. Say that the line in
`.env` is left, and that it no longer opens anything.
