#!/usr/bin/env bash
# Link the global rules and skills in this repo into place for Claude Code, Codex and Copilot CLI.
# Safe to run again: it only creates or re-points symlinks, and skips real files and folders.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

link() {  # link <source> <destination>
  local src=$1 dst=$2
  mkdir -p "$(dirname "$dst")"
  if [ -e "$dst" ] && [ ! -L "$dst" ]; then
    echo "skip    $dst  (a real file or folder is there; move it away and run again)"
    return
  fi
  ln -sfn "$src" "$dst"
  echo "linked  $dst"
}

# Global rules: one file, read by each agent under a different name.
link "$ROOT/global/AGENTS.md" ~/.claude/CLAUDE.md
link "$ROOT/global/AGENTS.md" ~/.codex/AGENTS.md
link "$ROOT/global/AGENTS.md" ~/.copilot/copilot-instructions.md

# Skills: every folder in skills/ that has a SKILL.md.
for d in "$ROOT"/skills/*/; do
  [ -f "$d/SKILL.md" ] || continue
  s=$(basename "$d")
  link "${d%/}" ~/.agents/skills/"$s"   # Codex and Copilot CLI
  link "${d%/}" ~/.claude/skills/"$s"   # Claude Code
done
