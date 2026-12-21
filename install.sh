#!/usr/bin/env bash
# Copy the global rules and the skills in this repo to where Claude Code, Codex and Copilot CLI look.
# Copies, not links, so it is the same on macOS, Linux and Windows (Git Bash).
# It also turns the status line on, in each agent's own settings file (see "The status line" below).
#
#   bash install.sh                     install what this checkout holds, as it is now (for trying a change)
#   bash install.sh --release           install the newest release: the newest vX.Y.Z tag this clone has
#   bash install.sh --release v0.3.0    install that release
#   add --check                         say what would change, and change nothing
#   add --doctor                        check the copies and ask installed agents what they see
#   add --force                         also replace copies that were edited on this machine
#
# A release is read from the tag, not from the files in this folder, so the checkout is not touched.
# It is installed by its own copy of this script, so a release lays its files out its own way.
# Fetch first (git fetch --tags) to know about releases cut on another machine.
#
# It remembers what it copied (~/.config/dotagents/installed). A copy that was edited on this machine
# since is left alone and reported, and the script ends with status 2. Edit skills in this clone, not
# where they are installed.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$HERE"          # the clone: what ~/.config/dotagents/source names
SRC="$HERE"           # where the rules and skills are read from
TMP=""                # a throwaway folder to remove at the end
FROM_TAG=""           # set when this copy of the script was taken out of a release to install it
if [ -n "${DOTAGENTS_RELEASE:-}" ]; then
  FROM_TAG="$DOTAGENTS_RELEASE"
  ROOT="$DOTAGENTS_ROOT"
  TMP="$HERE"
fi
STATE="$HOME/.config/dotagents"
MANIFEST="$STATE/installed"
MODE=install
DOCTOR=no
RELEASE=""          # empty: this checkout. "newest": the newest release. Or a tag.
while [ $# -gt 0 ]; do
  case "$1" in
    --check) MODE=check ;;
    --doctor) DOCTOR=yes ;;
    --force) MODE=force ;;
    --release)
      RELEASE=newest
      case "${2:-}" in v[0-9]*) RELEASE=$2; shift ;; esac ;;
    *) echo "usage: bash install.sh [--release [vX.Y.Z]] [--check | --doctor | --force]" >&2; exit 64 ;;
  esac
  shift
done
if [ "$DOCTOR" = yes ]; then
  if [ "$MODE" = force ]; then echo "--doctor cannot be used with --force" >&2; exit 64; fi
  MODE=check
fi

# A release is taken out of git into a throwaway folder and read from there.
if [ -n "$FROM_TAG" ]; then
  RELEASE="$FROM_TAG"
elif [ -n "$RELEASE" ]; then
  if [ "$RELEASE" = newest ]; then
    RELEASE="$(git -C "$ROOT" tag --list 'v*' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' \
      | sort -t. -k1.2,1n -k2,2n -k3,3n | tail -1 || true)"
    if [ -z "$RELEASE" ]; then
      echo "There is no release yet (no vX.Y.Z tag in $ROOT). Nothing was changed." >&2
      echo "Run git fetch --tags there, or bash install.sh with no --release to install the checkout." >&2
      exit 3
    fi
  elif ! git -C "$ROOT" rev-parse -q --verify "refs/tags/$RELEASE" >/dev/null; then
    echo "There is no release $RELEASE in $ROOT. Nothing was changed." >&2
    exit 3
  fi
  if [ "$DOCTOR" = yes ] && ! git -C "$ROOT" cat-file -e "refs/tags/$RELEASE:doctor.py" 2>/dev/null; then
    echo "$RELEASE does not have a doctor. Use --check to compare the copies." >&2
    exit 3
  fi
  TMP="$(mktemp -d)"
  git -C "$ROOT" archive "$RELEASE" | tar -x -C "$TMP"
  SRC="$TMP"
  # A release that carries this hand-over installs itself. An older one is installed by this script.
  if grep -q DOTAGENTS_RELEASE "$TMP/install.sh" 2>/dev/null; then
    flag=""
    if [ "$MODE" = check ]; then flag=--check; elif [ "$MODE" = force ]; then flag=--force; fi
    if [ "$DOCTOR" = yes ]; then flag=--doctor; fi
    DOTAGENTS_ROOT="$ROOT" DOTAGENTS_RELEASE="$RELEASE" exec bash "$TMP/install.sh" $flag
  fi
fi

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

if [ "$MODE" != check ]; then mkdir -p "$STATE"; fi
STAGE="$(mktemp -d)"
NEW="$STAGE/manifest"
trap 'rm -rf "$STAGE"; [ -z "$TMP" ] || rm -rf "$TMP"' EXIT
conflicts=0
changed=0

# Use the machine's MCP name without publishing it in skill descriptions.
server=""
if [ -f "$STATE/artifact-server" ]; then
  server="$(cat "$STATE/artifact-server")"
  server="${server%$'\r'}"
  if [[ ! "$server" =~ ^[a-z][a-z0-9]*(-[a-z0-9]+)*$ ]] || [ "${#server}" -gt 60 ]; then
    echo "Expected a lowercase MCP name in $STATE/artifact-server (letters, digits and hyphens)." >&2
    exit 1
  fi
  for action in add ask; do
    if [ "$server" != artifact ] && [ -e "$SRC/skills/$server-$action" ]; then
      echo "Cannot rename artifact-$action: $server-$action already exists." >&2
      exit 1
    fi
    mkdir "$STAGE/$server-$action"
    sed -E "s/artifact-(add|ask)/$server-\\1/g; s/Artifact Store/$server/g" \
      "$SRC/skills/artifact-$action/SKILL.md" > "$STAGE/$server-$action/SKILL.md"
  done
fi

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
# The folder was called global/ before v0.2.0.
RULES="$SRC/instructions/AGENTS.md"
[ -f "$RULES" ] || RULES="$SRC/global/AGENTS.md"
put "$RULES" "$HOME/.claude/CLAUDE.md"
put "$RULES" "$HOME/.codex/AGENTS.md"
put "$RULES" "$HOME/.copilot/copilot-instructions.md"

# Skills: every folder in skills/ that has a SKILL.md.
skills=()
for d in "$SRC"/skills/*/; do
  [ -f "$d/SKILL.md" ] || continue
  s="$(basename "$d")"
  if [ -n "$server" ] && [[ "$s" = artifact-add || "$s" = artifact-ask ]]; then
    s="$server-${s#artifact-}"
    d="$STAGE/$s"
  fi
  skills+=("$s")
  put "${d%/}" "$HOME/.agents/skills/$s"   # Codex and Copilot CLI
  put "${d%/}" "$HOME/.claude/skills/$s"   # Claude Code
done

# The status line. Claude Code and Copilot CLI run one script; Codex cannot run one, so it gets the
# same things from its own footer items. The script is copied like a skill. Turning it on is a few
# keys in each agent's own settings file, set by statusline/configure.py, which leaves the rest of
# the file alone and reports a key that was set differently on this machine as EDITED.
native() {  # a path as a program that is not Git Bash reads it: C:/Users/me, not /c/Users/me
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi
}
if [ -f "$SRC/statusline/statusline.py" ]; then
  put "$SRC/statusline/statusline.py" "$HOME/.claude/statusline.py"
  put "$SRC/statusline/statusline.py" "$HOME/.copilot/statusline.py"
  PY=""
  for c in python3 python "py -3"; do   # the first that is really Python 3.7 or newer, not a stub
    if $c -c 'import sys; sys.exit(sys.version_info < (3, 7))' >/dev/null 2>&1; then PY=$c; break; fi
  done
  if [ -z "$PY" ]; then
    say "skip" "the status line  (it needs Python 3.7 or newer, and this machine has none; nothing was set)"
  else
    for agent in claude copilot codex; do
      rc=0
      $PY "$(native "$SRC/statusline/configure.py")" --agent "$agent" --mode "$MODE" \
        --home "$(native "$HOME")" --state "$(native "$STATE/settings")" --python "$PY" || rc=$?
      case $rc in
        0) ;;
        10) changed=$((changed + 1)) ;;
        20) conflicts=$((conflicts + 1)) ;;
        30) changed=$((changed + 1)); conflicts=$((conflicts + 1)) ;;
        *) say "FAILED" "the status line for $agent  (statusline/configure.py ended with status $rc)"
           conflicts=$((conflicts + 1)) ;;
      esac
    done
  fi
fi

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

if [ -n "$RELEASE" ]; then
  what="the release $RELEASE"
else
  what="the checkout $ROOT at $(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo "no commit")"
  if [ -n "$(git -C "$ROOT" status --porcelain 2>/dev/null)" ]; then what="$what, with changes not committed"; fi
fi

if [ "$MODE" = check ]; then
  echo "$changed would change, $conflicts edited on this machine, to have $what. Nothing was changed."
  echo "Installed now: $(cat "$STATE/version" 2>/dev/null || echo "not known")"
else
  cp "$NEW" "$MANIFEST"
  printf '%s\n' "$ROOT" > "$STATE/source"
  if [ "$conflicts" -eq 0 ]; then
    printf '%s\n' "$what" > "$STATE/version"
    echo "$changed changed. This machine has $what."
  else
    printf '%s, but %s copies edited on this machine were left alone\n' "$what" "$conflicts" > "$STATE/version"
    echo "$changed changed, $conflicts left alone. This machine has $what, but for the copies marked EDITED."
  fi
fi
if [ "$DOCTOR" = yes ]; then
  if [ -z "${PY:-}" ]; then echo "Cannot check agents without Python 3.7 or newer." >&2; exit 1; fi
  rc=0
  $PY "$(native "$SRC/doctor.py")" "$(native "$HOME")" "${skills[@]}" || rc=$?
  [ "$conflicts" -eq 0 ] || exit 2
  [ "$changed" -eq 0 ] && [ "$rc" -eq 0 ] || exit 1
fi
[ "$conflicts" -eq 0 ] || exit 2
