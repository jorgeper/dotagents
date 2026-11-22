# Global guidance (applies in every project, for every agent)

One file, read by Claude Code, Codex and GitHub Copilot CLI. Each tool's global instructions path is a symlink to it.

## Secrets stay on this machine

Treat these as sensitive by default: `.env*`, `*.pem`, `*.key`, `id_*`,
`*.p12`, `*.pfx`, `*.tfvars`, `credentials*`, `secrets*`, `*.kdbx`,
`~/.ssh`, `~/.aws`, `~/.config/gh`, `~/.netrc`, keychain and browser data.

Before any action that sends content off this machine (git commit, git push,
`gh pr create`, `gh gist`, issue or PR comments, publishing an artifact,
uploading a file, POSTing to a third-party API):

1. Read the exact content that will leave. For commits, run `git diff --cached`
   and read the whole diff, including new files.
2. Scan it for API keys, tokens, passwords, private keys, connection strings,
   session cookies, hostnames with embedded credentials, and personal data
   (emails, phone numbers, home addresses) that is not already public.
3. If anything sensitive is present, stop and report what you found and where.
   Leave the working tree and index untouched. I decide how to handle it.

Secrets live in gitignored `.env` files or the OS keychain, and code reads
them from the environment. In a new project, add `.env*` and key files to
`.gitignore` before the first commit. Commit a `.env.example` with placeholder
values instead of real ones.

If you discover a secret already in git history, report it before doing
anything else. Rotating the key and rewriting history are my call.

When you need to show me a secret's value while debugging, show only its
first four and last four characters.

## Large uploads need my OK

Before a commit, push or upload that would send more than 100 MB in total,
or any single file over 25 MB, stop and tell me first. Measure what will
actually leave, not just the working tree: a push carries every commit not
yet on the remote, and Git LFS pushes every version of a file in that
history, so old versions count too. Report the total and the biggest
contributors (which files, how many versions), and wait for me to decide.

## My brain

When I refer to "my brain" (e.g., "add to my brain", "search my brain", "update my brain"), I mean my Obsidian vault, the GitHub repo jorgeper/brain.

Use the `brain-add` skill to save or change something in it, and the `brain-ask` skill to find or answer something from it. Both are global skills from jorgeper/brain-os, and both follow the vault's own `AGENTS.md`.

If the vault is not on this machine (for example in a cloud session), work on jorgeper/brain through the connected GitHub tools instead: read `skills/brain-add/SKILL.md` or `skills/brain-ask/SKILL.md` from jorgeper/brain-os and the vault's `AGENTS.md`, both on the main branch, and follow them, committing to the vault's main branch. Do not just describe what to do; carry out the request.
