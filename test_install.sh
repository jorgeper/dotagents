#!/usr/bin/env bash
# Tests what install.sh promises the dev-install skill: a release, main and a checkout as sources, a plan
# that changes nothing, a record of what is installed, and a roll back.
#
#   bash test_install.sh
#
# It works in a throwaway clone and a throwaway home: nothing on this machine is touched.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export HOME="$T/home"
R="$T/clone"
STATE="$HOME/.config/dotagents"
mkdir -p "$HOME" "$R/instructions" "$R/skills/one"

g() { git -C "$R" -c user.name=test -c user.email=test@example.com "$@"; }
run() { bash "$R/install.sh" "$@" 2>&1; }
rules() { cat "$HOME/.claude/CLAUDE.md"; }
fail() { echo "FAILED: $1" >&2; exit 1; }
has() { case "$1" in *"$2"*) ;; *) fail "$3: no '$2' in: $1" ;; esac; }
is() { [ "$1" = "$2" ] || fail "$3: '$1', not '$2'"; }
status() { local rc=0; run "$@" >/dev/null || rc=$?; echo "$rc"; }

# The clone: v0.1.0 is installed by the script of the release before the record, when this clone has
# that release; v0.2.0 and main by this one.
cp "$HERE/.gitattributes" "$R/.gitattributes"
git -C "$HERE" show v0.12.0:install.sh > "$R/install.sh" 2>/dev/null || cp "$HERE/install.sh" "$R/install.sh"
echo "rules 1" > "$R/instructions/global-rules.md"
echo "one" > "$R/skills/one/SKILL.md"
g init -q -b main
g add -A; g commit -qm one; g tag v0.1.0
cp "$HERE/install.sh" "$R/install.sh"
echo "rules 2" > "$R/instructions/global-rules.md"
g add -A; g commit -qm two; g tag v0.2.0
echo "rules 3" > "$R/instructions/global-rules.md"
g add -A; g commit -qm three

# A plan changes nothing.
out="$(run --release --plan)"
has "$out" "to have the release v0.2.0. Nothing was changed." "the plan of a release"
[ ! -e "$HOME/.claude/CLAUDE.md" ] && [ ! -e "$STATE/install.json" ] || fail "a plan changed something"

# The newest release, and its record.
run --release >/dev/null
is "$(rules)" "rules 2" "the newest release"
has "$(run --installed)" "Installed now: the release v0.2.0" "what is installed"
has "$(cat "$STATE/install.json")" '"version": "0.2.0"' "the record of a release"

# main.
run --main >/dev/null
is "$(rules)" "rules 3" "main"
out="$(run --installed)"
has "$out" "Installed now: main at $(g rev-parse --short main)" "what is installed"
has "$out" "Before that:   the release v0.2.0" "what was installed before main"

# A checkout with changes not committed. Tried again, what was there before the try is still main.
echo "rules 4" > "$R/instructions/global-rules.md"
run >/dev/null
is "$(rules)" "rules 4" "a checkout"
has "$(cat "$STATE/install.json")" '"dirty": true' "the record of a checkout"
echo "rules 5" > "$R/instructions/global-rules.md"
run >/dev/null
out="$(run --installed)"
has "$out" "with changes not committed" "what is installed"
has "$out" "Before that:   main at" "what was installed before a try, tried twice"

# A roll back: its plan changes nothing, it puts main back, and there is one step of it.
has "$(run --rollback --plan)" "to have main at" "the plan of a roll back"
is "$(rules)" "rules 5" "the plan of a roll back changed something"
run --rollback >/dev/null
is "$(rules)" "rules 3" "a roll back"
has "$(run --installed)" "Installed now: main at" "what is installed after a roll back"
[ ! -e "$STATE/previous.json" ] || fail "a roll back left something to roll back to"
is "$(status --rollback)" 3 "a roll back with nothing before"

# A release by its number, installed by its own older script and remembered by this one. Installed
# again, what was there before is still main.
run --release 0.1.0 >/dev/null
is "$(rules)" "rules 1" "a release by number"
has "$(cat "$STATE/install.json")" '"version": "0.1.0"' "the record of an older release"
run --release v0.1.0 >/dev/null
has "$(run --installed)" "Before that:   main at" "the same release installed twice"

# A checkout whose changes were not committed cannot be put back.
run >/dev/null
run --main >/dev/null
is "$(status --rollback)" 3 "a roll back to changes not committed"
is "$(rules)" "rules 3" "a refused roll back changed something"

# A machine installed by a script from before the record: the release it names can be rolled back to.
rm -f "$STATE/install.json" "$STATE/previous.json"
echo "the release v0.1.0" > "$STATE/version"
has "$(run --installed)" "Installed now: the release v0.1.0" "what is installed, from before the record"
run --main >/dev/null
run --rollback >/dev/null
is "$(rules)" "rules 1" "a roll back to a release from before the record"

# What changed under the sessions that are open is said, and written down. A skill that is new is not:
# no session has read it.
run --main >/dev/null
echo "rules 4" > "$R/instructions/global-rules.md"
echo "one, again" > "$R/skills/one/SKILL.md"
mkdir -p "$R/skills/two"; echo "two" > "$R/skills/two/SKILL.md"
out="$(run)"
has "$out" "Changed under them: the rules, one. Tell each one" "what open sessions have to read again"
is "$(cat "$STATE/reread")" "the rules
one" "the record of what to read again"
out="$(run)"
case "$out" in *"Sessions that are open"*) fail "an install that changed nothing told sessions to read again" ;; esac
is "$(cat "$STATE/reread")" "" "the record of what to read again, after an install that changed nothing"

# A release that its own older script installs, one that knows nothing of that record, does not leave the
# names of the install before it there. Its plan leaves the record as it is.
printf 'the rules\nfrom-the-install-before\n' > "$STATE/reread"
run --release 0.1.0 --plan >/dev/null
has "$(cat "$STATE/reread")" "from-the-install-before" "the record of what to read again, after a plan"
run --release 0.1.0 >/dev/null
is "$(rules)" "rules 1" "a release by number, after a checkout"
case "$(cat "$STATE/reread")" in *from-the-install-before*) fail "an older release left the record of what to read again as the install before wrote it" ;; esac

is "$(status --main --release)" 64 "two sources at once"
echo "install.sh: all passed"
