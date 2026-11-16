---
name: brain-ask
description: Use when the person asks what is in their brain vault or wants something found in it — open to-dos, things saved for later, a how-to they wrote, trip details, what they noted about a subject, what they added in a given month ("what's in my brain about…", "what are my to-dos", "find my note on…"). Read-only.
---

# brain-ask

Answer from the person's **vault**: an Obsidian folder of Markdown notes organized by properties.
This skill reads. A request to change a note goes to `brain-add`.

## Find the vault

`$BRAIN_VAULT` if set, else the path stored in `~/.config/brain/vault`. If neither exists, ask the
person for the vault's folder and write it to `~/.config/brain/vault`.

## Steps

1. **Read the rules.** List `<vault>/categories/` and `<vault>/topics/` for the categories and
   topics that exist, and read `<vault>/templates/<category>-template.md` for the properties a
   kind of note carries. Use the names found there, not remembered ones.

2. **Search before reading.** The vault is too large to load whole. Search `<vault>/notes/` and
   build the list of notes that could answer the question, using every route that applies:

   | The question is about | Search for |
   |---|---|
   | a kind of note (to-dos, recipes, trips…) | the category link in frontmatter: `"[[to-dos]]"` |
   | a subject that is a topic | the topic link in frontmatter: `"[[valheim]]"` |
   | what is still open | `done: false`, or a project `status:` value, combined with the category |
   | a period of time | `created: 2026-11` for a month, `created: 2026` for a year (the value may carry a time after the date) |
   | a named thing | file names, then the text of notes |

   ```bash
   grep -l '"\[\[to-dos\]\]"' "$V"/notes/*.md | xargs grep -l '^done: false'   # open to-dos
   grep -l '"\[\[valheim\]\]"' "$V"/notes/*.md                                  # one topic
   grep -l '^created: 2026-11' "$V"/notes/*.md                                  # one month
   grep -ril 'backup' "$V"/notes/                                               # free text
   ```

   A subject with no topic page is found by name and text search only. Try the person's word
   and its obvious variants before concluding nothing is there.

3. **Read every match.** Read each note on the list in full before answering. For a list
   question ("what are my open to-dos") the answer covers every match, not a sample.

4. **Answer from the notes.** Give the answer, then the names of the notes it came from. Quote
   the note for specifics such as commands, dates and reservation details. When the notes
   disagree or look out of date, say so. When nothing matches, say that and list what you
   searched for.
