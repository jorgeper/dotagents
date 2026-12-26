#!/usr/bin/env bash
# Copy the global rules and the skills in this repo to where Claude Code, Codex and Copilot CLI look.
# Copies, not links, so it is the same on macOS, Linux and Windows (Git Bash).
# It also turns the status line on, in each agent's own settings file (see "The status line" below).
#
#   bash install.sh                     install what this checkout holds, as it is now (for trying a change)
#   bash install.sh --main              install what is on this clone's main branch
#   bash install.sh --release           install the newest release: the newest vX.Y.Z tag this clone has
#   bash install.sh --release v0.3.0    install that release
#   bash install.sh --rollback          install what was installed before the last install
#   bash install.sh --installed         say what is installed, and change nothing
#   add --plan                          say what would change, and change nothing (--check is the same)
#   add --doctor                        check the copies and ask installed agents what they see
#   add --force                         also replace copies that were edited on this machine
#
# A release, main and a roll back are read from git, not from the files in this folder, so the checkout
# is not touched. Each is installed by its own copy of this script, so it lays its files out its own way.
# Fetch first (git fetch --tags) to know about releases cut on another machine.
#
# It remembers what it copied (~/.config/dotagents/installed). A copy that was edited on this machine
# since is left alone and reported, and the script ends with status 2. Edit skills in this clone, not
# where they are installed.
#
# It remembers what it installed (~/.config/dotagents/install.json: the source, the version, the commit,
# and whether the checkout had changes not committed) and what was installed before that
# (previous.json), which is what --rollback installs. Installing the same checkout again is one try,
# tried again: a roll back still goes to what was there before the try. A checkout that had changes
# not committed cannot be put back, since only git keeps what was installed.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$HERE"          # the clone: what ~/.config/dotagents/source names
SRC="$HERE"           # where the rules and skills are read from
TMP=""                # a throwaway folder to remove at the end
FROM_TAG=""           # set when this copy of the script was taken out of git to install it
if [ -n "${DOTAGENTS_RELEASE:-}" ]; then
  FROM_TAG="$DOTAGENTS_RELEASE"
  ROOT="$DOTAGENTS_ROOT"
  TMP="$HERE"
fi
STATE="$HOME/.config/dotagents"
MANIFEST="$STATE/installed"
RECORD="$STATE/install.json"     # what is installed
BEFORE="$STATE/previous.json"    # what was installed before it: what --rollback installs
MODE=install
DOCTOR=no
SOURCE=checkout     # what to install: checkout, main, release or rollback. installed: only say what is.
RELEASE=""          # with --release: "newest", or a tag
picked=0
usage() {
  echo "usage: bash install.sh [--main | --release [vX.Y.Z] | --rollback | --installed] [--plan | --doctor | --force]" >&2
  exit 64
}
while [ $# -gt 0 ]; do
  case "$1" in
    --plan|--check) MODE=check ;;
    --doctor) DOCTOR=yes ;;
    --force) MODE=force ;;
    --main) SOURCE=main; picked=$((picked + 1)) ;;
    --rollback) SOURCE=rollback; picked=$((picked + 1)) ;;
    --installed) SOURCE=installed; picked=$((picked + 1)) ;;
    --release)
      SOURCE=release; RELEASE=newest; picked=$((picked + 1))
      case "${2:-}" in v[0-9]*|[0-9]*) RELEASE="v${2#v}"; shift ;; esac ;;
    *) usage ;;
  esac
  shift
done
[ "$picked" -le 1 ] || usage
if [ "$DOCTOR" = yes ]; then
  if [ "$MODE" = force ]; then echo "--doctor cannot be used with --force" >&2; exit 64; fi
  MODE=check
fi

# The record: what was installed, one value a line, so it is read here without a JSON parser.
clean() { printf '%s' "$1" | tr '\\"' "/'"; }

record_json() {  # record_json <source> <ref> <commit> <dirty> <left alone> <from> <at>
  local version=null
  if [ "$1" = release ]; then version="\"${2#v}\""; fi
  printf '{\n  "name": "dotagents",\n  "source": "%s",\n  "version": %s,\n  "ref": "%s",\n' "$1" "$version" "$2"
  printf '  "commit": "%s",\n  "dirty": %s,\n  "left_alone": %s,\n  "from": "%s",\n  "at": "%s"\n}\n' \
    "$3" "$4" "$5" "$(clean "$6")" "$7"
}

field() {  # field <record> <key>
  [ -f "$1" ] || return 0
  sed -n 's/^  "'"$2"'": //p' "$1" | sed -n '1{s/,$//; s/^"//; s/"$//; p;}'
}

what_of() {  # what_of <source> <ref> <commit> <dirty> <from>: a source, in words
  case "$1" in
    release) printf 'the release %s' "$2" ;;
    main) printf 'main at %s' "$3" ;;
    *) printf 'the checkout %s at %s' "$5" "$3"
       if [ "$4" = true ]; then printf ', with changes not committed'; fi ;;
  esac
}

describe() {  # describe <record>: one line a person can read
  local at
  what_of "$(field "$1" source)" "$(field "$1" ref)" "$(field "$1" commit)" "$(field "$1" dirty)" "$(field "$1" from)"
  if [ "$(field "$1" left_alone)" = true ]; then printf ', but for the copies edited on this machine'; fi
  at="$(field "$1" at)"
  if [ -n "$at" ]; then printf ', installed %s' "$at"; fi
  printf '\n'
}

installed_now() {
  if [ -f "$RECORD" ]; then describe "$RECORD"
  elif [ -f "$STATE/version" ]; then cat "$STATE/version"   # installed by a script from before the record
  else echo "nothing this script knows of"
  fi
}

if [ "$SOURCE" = installed ]; then
  echo "Installed now: $(installed_now)"
  if [ -f "$BEFORE" ]; then echo "Before that:   $(describe "$BEFORE")"; fi
  if [ -f "$STATE/source" ]; then echo "The clone:     $(cat "$STATE/source")"; fi
  exit 0
fi

NEW=""
WAS="$(mktemp)"     # the record of what is installed as this run starts; empty when nothing is known
cleanup() {
  [ -z "$NEW" ] || rm -f "$NEW"
  rm -f "$WAS"
  [ -z "$TMP" ] || rm -rf "$TMP"
}
trap cleanup EXIT
if [ -f "$RECORD" ]; then
  cp "$RECORD" "$WAS"
else  # from before the record, a release is known by its line in the version file
  old="$(sed -n 's/^the release \(v[0-9][0-9.]*\)$/\1/p' "$STATE/version" 2>/dev/null || true)"
  if [ -n "$old" ] && c="$(git -C "$ROOT" rev-parse --short -q --verify "refs/tags/$old^{commit}" 2>/dev/null)"; then
    record_json release "$old" "$c" false false "$ROOT" "" > "$WAS"
  fi
fi

remember() {  # remember <true|false: copies edited on this machine were left alone>
  local same=no
  if [ "$ROLLBACK" = yes ] || [ ! -s "$WAS" ]; then
    rm -f "$BEFORE"
  else
    if [ "$(field "$WAS" source)" = "$S_SOURCE" ] && [ "$(field "$WAS" ref)" = "$S_REF" ]; then
      if [ "$S_SOURCE" = checkout ]; then          # one try, tried again
        if [ "$(field "$WAS" from)" = "$(clean "$S_FROM")" ]; then same=yes; fi
      elif [ "$(field "$WAS" commit)" = "$S_COMMIT" ]; then
        same=yes
      fi
    fi
    if [ "$same" = no ]; then cp "$WAS" "$BEFORE"; fi
  fi
  record_json "$S_SOURCE" "$S_REF" "$S_COMMIT" "$S_DIRTY" "$1" "$S_FROM" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$RECORD"
}

nothing() { echo "$1 Nothing was changed." >&2; exit 3; }

# What is to be installed: S_* is what the record will say, TREE what is taken out of git.
S_SOURCE="$SOURCE"; S_REF=""; S_COMMIT=""; S_DIRTY=false; S_FROM="$ROOT"
TREE=""
ROLLBACK=no
if [ -n "$FROM_TAG" ]; then
  S_SOURCE=release
  S_REF="$FROM_TAG"
  S_COMMIT="$(git -C "$ROOT" rev-parse --short -q --verify "refs/tags/$FROM_TAG^{commit}" 2>/dev/null || echo unknown)"
  what="${DOTAGENTS_WHAT:-the release $FROM_TAG}"
else
  case "$SOURCE" in
    checkout)
      S_REF="$(git -C "$ROOT" symbolic-ref --short -q HEAD 2>/dev/null || echo detached)"
      S_COMMIT="$(git -C "$ROOT" rev-parse --short -q --verify HEAD 2>/dev/null || echo "no commit")"
      if [ -n "$(git -C "$ROOT" status --porcelain 2>/dev/null)" ]; then S_DIRTY=true; fi ;;
    main)
      S_REF=main
      S_COMMIT="$(git -C "$ROOT" rev-parse --short -q --verify 'refs/heads/main^{commit}' 2>/dev/null)" \
        || nothing "There is no main branch in $ROOT."
      TREE=refs/heads/main ;;
    release)
      if [ "$RELEASE" = newest ]; then
        RELEASE="$(git -C "$ROOT" tag --list 'v*' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' \
          | sort -t. -k1.2,1n -k2,2n -k3,3n | tail -1 || true)"
        if [ -z "$RELEASE" ]; then
          echo "There is no release yet (no vX.Y.Z tag in $ROOT). Nothing was changed." >&2
          echo "Run git fetch --tags there, or bash install.sh --main to install what is on main." >&2
          exit 3
        fi
      fi
      S_REF="$RELEASE"
      S_COMMIT="$(git -C "$ROOT" rev-parse --short -q --verify "refs/tags/$RELEASE^{commit}" 2>/dev/null)" \
        || nothing "There is no release $RELEASE in $ROOT."
      TREE="refs/tags/$RELEASE" ;;
    rollback)
      [ -f "$BEFORE" ] || nothing "There is nothing to roll back to: no install before the one this machine has is known."
      ROLLBACK=yes
      S_SOURCE="$(field "$BEFORE" source)"; S_REF="$(field "$BEFORE" ref)"; S_COMMIT="$(field "$BEFORE" commit)"
      S_DIRTY="$(field "$BEFORE" dirty)"; S_FROM="$(field "$BEFORE" from)"
      if [ "$S_DIRTY" = true ]; then
        nothing "Before this, the machine had $(describe "$BEFORE"). Those changes are in no commit, so they cannot be put back: --release or --main installs one of those."
      fi
      TREE="$S_COMMIT"
      if [ "$S_SOURCE" = release ] && git -C "$ROOT" rev-parse -q --verify "refs/tags/$S_REF^{commit}" >/dev/null 2>&1; then
        TREE="refs/tags/$S_REF"
      fi
      git -C "$ROOT" cat-file -e "$TREE^{commit}" 2>/dev/null \
        || nothing "Before this, the machine had $(describe "$BEFORE"). That commit is no longer in $ROOT."
      ;;
  esac
  what="$(what_of "$S_SOURCE" "$S_REF" "$S_COMMIT" "$S_DIRTY" "$S_FROM")"
fi

# A release, main and a roll back are taken out of git into a throwaway folder and read from there.
if [ -n "$TREE" ]; then
  if [ "$DOCTOR" = yes ] && ! git -C "$ROOT" cat-file -e "$TREE:doctor.py" 2>/dev/null; then
    echo "There is no doctor in $what. Use --plan to compare the copies." >&2
    exit 3
  fi
  TMP="$(mktemp -d)"
  git -C "$ROOT" archive "$TREE" | tar -x -C "$TMP"
  SRC="$TMP"
  # What carries this hand-over installs itself, and this script remembers what it was. A release from
  # before the hand-over is installed by this script.
  if grep -q DOTAGENTS_RELEASE "$TMP/install.sh" 2>/dev/null; then
    flag=""
    if [ "$MODE" = check ]; then flag=--check; elif [ "$MODE" = force ]; then flag=--force; fi
    if [ "$DOCTOR" = yes ]; then flag=--doctor; fi
    label="$S_REF"
    if [ "$S_SOURCE" = checkout ]; then label="$S_COMMIT"; fi
    words=yes   # a script from before DOTAGENTS_WHAT calls everything "the release <label>"
    grep -q DOTAGENTS_WHAT "$TMP/install.sh" || words=no
    # What the install before this one changed under the open sessions says nothing of this one. The script
    # that takes over writes that anew, and one from before that record would leave the old names there.
    if [ "$MODE" != check ]; then mkdir -p "$STATE"; : > "$STATE/reread"; fi
    rc=0
    DOTAGENTS_ROOT="$ROOT" DOTAGENTS_RELEASE="$label" DOTAGENTS_WHAT="$what" DOTAGENTS_RECORD=caller \
      bash "$TMP/install.sh" $flag || rc=$?
    if [ "$S_SOURCE" = release ]; then words=yes; fi
    if [ "$words" = no ]; then echo "What it calls the release $label is $what."; fi
    if [ "$MODE" != check ] && { [ "$rc" -eq 0 ] || [ "$rc" -eq 2 ]; }; then
      left=false
      if [ "$rc" -eq 2 ]; then left=true; fi
      if [ "$words" = no ] && [ "$left" = true ]; then
        printf '%s, but copies edited on this machine were left alone\n' "$what" > "$STATE/version"
      elif [ "$words" = no ]; then
        printf '%s\n' "$what" > "$STATE/version"
      fi
      remember "$left"
    fi
    exit "$rc"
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
NEW="$(mktemp)"
conflicts=0
changed=0
reread=""   # what a session that is open has read already, and is now another: "the rules", and each skill

say() { printf '%-10s %s\n' "$1" "$2"; }

again() {  # remember that <destination> is something an open session read before this run changed it
  local name
  case "$1" in
    "$HOME/.claude/CLAUDE.md"|"$HOME/.codex/AGENTS.md"|"$HOME/.copilot/copilot-instructions.md") name="the rules" ;;
    "$HOME/.claude/skills/"*|"$HOME/.agents/skills/"*) name="$(basename "$1")" ;;
    *) return 0 ;;
  esac
  case "
$reread
" in *"
$name
"*) ;; *) reread="${reread:+$reread
}$name" ;; esac
}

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
      again "$dst"
    elif [ "$MODE" = force ]; then
      say "overwrite" "$dst  (was edited on this machine)"
      copy "$src" "$dst"
      changed=$((changed + 1))
      again "$dst"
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
# The file was instructions/AGENTS.md before v0.9.1, and global/AGENTS.md before v0.2.0.
RULES="$SRC/instructions/global-rules.md"
[ -f "$RULES" ] || RULES="$SRC/instructions/AGENTS.md"
[ -f "$RULES" ] || RULES="$SRC/global/AGENTS.md"
put "$RULES" "$HOME/.claude/CLAUDE.md"
put "$RULES" "$HOME/.codex/AGENTS.md"
put "$RULES" "$HOME/.copilot/copilot-instructions.md"

# Skills: every folder in skills/ that has a SKILL.md.
for d in "$SRC"/skills/*/; do
  [ -f "$d/SKILL.md" ] || continue
  s="$(basename "$d")"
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
  # Beside Claude Code's: what brings its sessions back after a restart. Copilot CLI does that by itself.
  if [ -f "$SRC/statusline/statusline_resume.py" ]; then
    put "$SRC/statusline/statusline_resume.py" "$HOME/.claude/statusline_resume.py"
  fi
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

if [ "$MODE" = check ]; then
  echo "$changed would change, $conflicts edited on this machine, to have $what. Nothing was changed."
  echo "Installed now: $(installed_now)"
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
  if [ "${DOTAGENTS_RECORD:-}" != caller ]; then   # the script that handed over to this one remembers
    if [ "$conflicts" -eq 0 ]; then remember false; else remember true; fi
  fi
  # A session that is open read the rules and its skills before this run. It goes by those until it is told.
  printf '%s' "${reread:+$reread
}" > "$STATE/reread"
  if [ -n "$reread" ]; then
    echo "Sessions that are open still go by what they read before. Changed under them: $(printf '%s' "$reread" | awk 'NR > 1 { printf ", " } { printf "%s", $0 }'). Tell each one that goes by one of these to read it again."
  fi
fi
if [ "$DOCTOR" = yes ]; then
  if [ -z "${PY:-}" ]; then echo "Cannot check agents without Python 3.7 or newer." >&2; exit 1; fi
  rc=0
  $PY "$(native "$SRC/doctor.py")" "$(native "$HOME")" "$(native "$ROOT")" || rc=$?
  [ "$conflicts" -eq 0 ] || exit 2
  [ "$changed" -eq 0 ] && [ "$rc" -eq 0 ] || exit 1
fi
[ "$conflicts" -eq 0 ] || exit 2
