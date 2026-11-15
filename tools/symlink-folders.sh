#!/bin/bash
# Create the handy folder links in the home folder and on the Desktop:
#
#   ~/dropbox            -> the Dropbox folder
#   ~/Desktop/dropbox    -> the Dropbox folder
#   ~/Desktop/throwaway  -> <Dropbox folder>/throwaway
#   ~/Desktop/src        -> ~/src
#
# Safe to re-run. A link that is already right is left alone, and anything
# else already sitting at a link's place (a real folder, a file, a link
# pointing somewhere else) is reported and never touched.
#
# The Dropbox folder is taken from, in order:
#   1. the DROPBOX_HOME environment variable
#   2. ~/.dropbox/info.json, which the Dropbox app writes
#   3. a prompt
#
# Usage: symlink-folders.sh [--dry-run]

set -u

dry_run=false
case "${1:-}" in
  "") ;;
  --dry-run) dry_run=true ;;
  *) echo "Usage: $(basename "$0") [--dry-run]" >&2; exit 2 ;;
esac

# Print the Dropbox folder, asking for it if it cannot be worked out.
find_dropbox() {
  if [ -n "${DROPBOX_HOME:-}" ]; then
    echo "$DROPBOX_HOME"
    return
  fi

  local info="$HOME/.dropbox/info.json" account path found="" count=0
  if [ -f "$info" ]; then
    for account in personal business; do
      if path=$(plutil -extract "$account.path" raw -o - "$info" 2>/dev/null); then
        found="$path"
        count=$((count + 1))
      fi
    done
  fi
  if [ "$count" -eq 1 ]; then
    echo "$found"
    return
  fi

  if [ ! -t 0 ]; then
    echo "Could not work out the Dropbox folder." \
      "Set DROPBOX_HOME to its path and run again." >&2
    exit 1
  fi
  [ "$count" -gt 1 ] && echo "More than one Dropbox account is set up here." >&2
  read -r -p "Path of the Dropbox folder to link: " path
  [ -n "$path" ] || { echo "No path given." >&2; exit 1; }
  echo "${path/#\~/$HOME}"
}

# The real location of a folder, with every link in the path followed.
real_path() { (cd "$1" 2>/dev/null && pwd -P); }

problems=0

# make_link LINK TARGET
make_link() {
  local link="$1" target="$2"

  if [ ! -d "$target" ]; then
    echo "SKIPPED  $link: the folder $target does not exist"
    problems=1
  elif [ -L "$link" ]; then
    if [ "$(real_path "$link")" = "$(real_path "$target")" ]; then
      echo "ok       $link -> $(readlink "$link")"
    else
      echo "SKIPPED  $link: already a link to $(readlink "$link")," \
        "expected $target. Remove it and run again."
      problems=1
    fi
  elif [ -e "$link" ]; then
    echo "SKIPPED  $link: something real is already there." \
      "Move or remove it and run again."
    problems=1
  elif $dry_run; then
    echo "would create  $link -> $target"
  else
    ln -s "$target" "$link" && echo "created  $link -> $target" || problems=1
  fi
}

dropbox=$(find_dropbox) || exit 1
if [ ! -d "$dropbox" ]; then
  echo "The Dropbox folder $dropbox does not exist." >&2
  exit 1
fi
echo "Dropbox folder: $dropbox"
echo

make_link "$HOME/dropbox"           "$dropbox"
make_link "$HOME/Desktop/dropbox"   "$dropbox"
make_link "$HOME/Desktop/throwaway" "$dropbox/throwaway"
make_link "$HOME/Desktop/src"       "$HOME/src"

if [ "$problems" -ne 0 ]; then
  echo
  echo "Some links need attention; see SKIPPED above."
  exit 1
fi
