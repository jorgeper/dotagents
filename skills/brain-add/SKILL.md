---
name: brain-add
description: Use when the person wants something saved or changed in their brain vault — a to-do or reminder, something to watch or read later, an idea, a project, a wishlist item, a trip, a recipe, or any note ("add to my brain", "remind me to…", "save this for later", "mark that done").
---

# brain-add

Write to the person's **vault**: an Obsidian folder of Markdown notes organized by properties.

## Find the vault

`$BRAIN_VAULT` if set, else the path stored in `~/.config/brain/vault`. If neither exists, ask the
person for the vault's folder and write it to `~/.config/brain/vault`.

## Steps

1. **Read the rules.** Read `<vault>/AGENTS.md` in full, then list `<vault>/categories/`,
   `<vault>/topics/` and `<vault>/templates/`. Those are the single source of truth for
   categories, topics, properties and naming, and they change. Follow them over anything
   remembered from an earlier session.

2. **Split the request into items.** One note holds one thing. "Remind me to buy X and call Y"
   is two to-dos, so two notes. Done when every item in the request is listed.

3. **For each item, look for an existing note.** Search `<vault>/notes/` by name and by text for
   the same subject. A match means update it (step 6). No match means create (steps 4–5).

4. **Classify.** Pick the category from the pages in `categories/`, or none for a plain note. Add
   every topic with a page in `topics/` that the item is about. When a page's name does not make
   its scope clear, read the page. Use only categories and topics
   that already have a page; if the item seems to need a new one, create the note without it and
   tell the person.

5. **Create the note** at `<vault>/notes/<name>.md`:
   - Name: short kebab-case, per `AGENTS.md`'s naming rules.
   - Frontmatter: copy it from `<vault>/templates/<category>-template.md`, or from
     `note-template.md` for a plain note. Replace the `{{date:...}}` placeholder in `created` with
     the current local date and time as `YYYY-MM-DDTHH:mm:ss` (run `date +%Y-%m-%dT%H:%M:%S`). Fill every
     property the request gives a value for (`url`, `due`, `price`, `start`, …) and leave the
     rest blank. Add `topics` if step 4 found any.
   - Body: the person's own words, kept as they said them. Put anything you add (a summary,
     fetched details) under its own heading so the two stay distinguishable.

6. **Update an existing note.** Read it first. Change only what was asked: tick `done: true`,
   change `status`, fill a property, or append to the body. Keep everything else as it is.

7. **Check and report.** For each note written, confirm:
   - the name is kebab-case and matches no page in `categories/`, `topics/` or `by-date/`
   - the frontmatter has `created`
   - every `categories` and `topics` link names a page that exists

   Then go to step 8, and tell the person each note's path and its category and topics.

8. **Commit and push.** Do this by default, without asking. Skip only the push, never the
   commit, when the person said not to push ("don't push it", "keep it local").
   - Commit only the files you created or changed in this run, by path
     (`git -C <vault> add -- <paths>`). Never `git add -A` or `git commit -a`.
   - Commit message: short and plain, e.g. `Add to-do: call the dentist`.
   - Push straight to the vault's `main` branch: `git -C <vault> push origin main`. No branch,
     no pull request.
   - If the push is rejected because the remote has new commits: when
     `git -C <vault> status --porcelain` shows no other uncommitted changes, run
     `git -C <vault> pull --rebase origin main`, then push again. If there are uncommitted
     changes that are not yours, stop. Do not stash, reset or discard anything. Tell the
     person the note is committed locally but not pushed, and why.
   - If the rebase hits a conflict, or the push fails again, run `git -C <vault> rebase --abort`
     if a rebase is in progress, leave the commit in place, and tell the person.
   - Report whether the change was pushed, or only committed and why.

## Guardrails

- Credentials stay out of the vault. If the request contains a password, key or token, save the
  note without it and say where you left it out.
- Git: commit and push to `main` by default (step 8). Skip the push only when the person
  explicitly says not to. Never commit files you did not change, and never stash or discard
  the person's own uncommitted work.
