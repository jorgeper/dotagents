#!/usr/bin/env bash
# Copy the global rules and the skills in this repo to where Claude Code, Codex and Copilot CLI look.
# Copies, not links, so it is the same on macOS, Linux and Windows (Git Bash).
#
#   bash install.sh            install, or bring this machine up to date with this clone
#   bash install.sh --check    say what would change, and change nothing
#   bash install.sh --force    also replace copies that were edited on this machine
#
# It remembers what it copied (~/.config/dotagents/installed). A copy that was edited on this machine
# since is left alone and reported, and the script ends with status 2. Edit skills in this clone, not
# where they are installed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE="$HOME/.config/dotagents"
MANIFEST="$STATE/installed"
MODE=install
case "${1:-}" in
  "") ;;
  --check) MODE=check ;;
  --force) MODE=force ;;
  *) echo "usage: bash install.sh [--check | --force]" >&2; exit 64 ;;
esac

if command -v sha256sum >/dev/null 2>&1; then sum() { sha256sum; }; else sum() { shasum -a 256; }; fi

# One line that changes when anything in a file or a folder changes.
hash_of() {
  if [ -d "$1" ]; then
    (cd "$1" && find . -type f ! -name .DS_Store | LC_ALL=C sort | while IFS= read -r f; do
      printf '%s\n' "$f"; sum < "$f"
    done) | sum | cut -d' ' -f1
  else
    sum < "$1" | cut -d' ' -f1
  fi
}

recorded() {  # the hash this script last installed at <destination>, or nothing
  [ -f "$MANIFEST" ] || return 0
  awk -F'\t' -v d="$1" '$2 == d { print $1 }' "$MANIFEST" | tail -1
}

mkdir -p "$STATE"
NEW="$(mktemp)"
trap 'rm -f "$NEW"' EXIT
conflicts=0
changed=0

say() { printf '%-10s %s\n' "$1" "$2"; }

put() {  # put <source> <destination>
  local src=$1 dst=$2 new cur rec
  new="$(hash_of "$src")"
  if [ -L "$dst" ]; then                      # a link from the old installer
    say "replace" "$dst  (was a link)"
    if [ "$MODE" != check ]; then rm "$dst"; copy "$src" "$dst"; fi
    changed=$((changed + 1))
  elif [ ! -e "$dst" ]; then
    say "install" "$dst"
    if [ "$MODE" != check ]; then copy "$src" "$dst"; fi
    changed=$((changed + 1))
  else
    cur="$(hash_of "$dst")"
    rec="$(recorded "$dst")"
    if [ "$cur" = "$new" ]; then
      :                                       # already what this clone has
    elif [ -n "$rec" ] && [ "$cur" = "$rec" ]; then
      say "update" "$dst"
      if [ "$MODE" != check ]; then copy "$src" "$dst"; fi
      changed=$((changed + 1))
    elif [ "$MODE" = force ]; then
      say "overwrite" "$dst  (was edited on this machine)"
      copy "$src" "$dst"
      changed=$((changed + 1))
    else
      say "EDITED" "$dst  (changed on this machine; left alone)"
      conflicts=$((conflicts + 1))
      if [ -n "$rec" ]; then printf '%s\t%s\n' "$rec" "$dst" >> "$NEW"; fi
      return
    fi
  fi
  printf '%s\t%s\n' "$new" "$dst" >> "$NEW"
}

copy() {
  mkdir -p "$(dirname "$2")"
  rm -rf "$2"
  cp -R "$1" "$2"
}

# Global rules: one file, read by each agent under a different name.
put "$ROOT/global/AGENTS.md" "$HOME/.claude/CLAUDE.md"
put "$ROOT/global/AGENTS.md" "$HOME/.codex/AGENTS.md"
put "$ROOT/global/AGENTS.md" "$HOME/.copilot/copilot-instructions.md"

# Skills: every folder in skills/ that has a SKILL.md.
for d in "$ROOT"/skills/*/; do
  [ -f "$d/SKILL.md" ] || continue
  s="$(basename "$d")"
  put "${d%/}" "$HOME/.agents/skills/$s"   # Codex and Copilot CLI
  put "${d%/}" "$HOME/.claude/skills/$s"   # Claude Code
done

# What an earlier run installed and this clone no longer has (a skill that was removed or renamed).
if [ -f "$MANIFEST" ]; then
  while IFS=$'\t' read -r rec dst; do
    [ -n "$dst" ] || continue
    if awk -F'\t' -v d="$dst" '$2 == d { found = 1 } END { exit !found }' "$NEW"; then continue; fi
    if [ ! -e "$dst" ]; then continue; fi
    if [ "$(hash_of "$dst")" = "$rec" ] || [ "$MODE" = force ]; then
      say "remove" "$dst  (no longer in dotagents)"
      if [ "$MODE" != check ]; then rm -rf "$dst"; fi
      changed=$((changed + 1))
    else
      say "EDITED" "$dst  (no longer in dotagents, but changed on this machine; left alone)"
      conflicts=$((conflicts + 1))
      printf '%s\t%s\n' "$rec" "$dst" >> "$NEW"
    fi
  done < "$MANIFEST"
fi

if [ "$MODE" != check ]; then
  cp "$NEW" "$MANIFEST"
  printf '%s\n' "$ROOT" > "$STATE/source"
fi

commit="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo "no commit")"
if [ "$MODE" = check ]; then
  echo "$changed would change, $conflicts edited on this machine. This clone is at $commit. Nothing was changed."
else
  echo "$changed changed, $conflicts left alone. Installed from $ROOT at $commit."
fi
[ "$conflicts" -eq 0 ] || exit 2
