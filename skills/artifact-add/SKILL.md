---
name: artifact-add
description: Save a document to Artifact Store when the person says "add this to Artifact Store as an artifact", "put this HTML page on Artifact Store", or asks to publish a generated report there and get a link. For finding existing artifacts use artifact-ask.
---

# Save to Artifact Store

1. **Choose the destination.** Use the Artifact Store MCP connection and the requested space (`home` or `work`). If the conversation or an explicit single-space grant already identifies the space, use it. Otherwise ask "Home or Work?" before sending anything. Never switch spaces on a refusal.
2. **Resolve "this".** Use the named file, attachment or document just produced. If several fit, ask which. Read the whole document as UTF-8 without running it. Keep an existing HTML or Markdown file intact and use its basename (`.html`, `.htm`, `.md` or `.markdown`). For an answer without a file, use a short descriptive `.md` name unless asked for standalone HTML. Flag missing external assets: the preview blocks network requests.
3. **Check the exact upload** against the global secrets and personal data rules, including embedded scripts, comments and data. If sensitive, stop and report where, without quoting the values. If the complete JSON request would exceed 1 MiB, suggest the file picker for documents up to 8 MiB. Never truncate or split a document to make it fit.
4. **Save once.** Call `artifact_add` on that server with `space`, `name` and the full text as `content`, not a path or a fenced excerpt. A repeated name creates another copy. If the result is uncertain, check `artifact_list` in that space if permitted and report the uncertainty rather than retrying blindly.
5. **Return the private link** using the result's `name`, `space` and `url`. Only confirm success for a matching result. If the tool is unavailable or access is refused, say which connection, space or permission needs attention. Use the configured MCP authorization, never a pasted token or an alternative upload site.
