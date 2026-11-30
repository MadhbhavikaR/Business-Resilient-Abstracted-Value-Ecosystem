#!/usr/bin/env bash
# TC-26: 'brave session rename' changes the name, 'show --json' reports it, and a duplicate name is refused.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-26-cli-session-rename-and-show-json.sh [-h|--help]

TC-26: 'brave session rename' changes the name, 'show --json' reports it, and a duplicate name is refused.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-26-cli-session-rename-and-show-json"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc26-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc26-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

run() {
  local snap="$1"
  shift
  printf '$ %s\n' "$*" | redact_paths >>"$LOG"
  OUT="$("$@" 2>"$SCRATCH/stderr.txt")"
  RC=$?
  ERR="$(cat "$SCRATCH/stderr.txt")"
  printf '%s\n[stderr] %s\n[exit %s]\n' "$OUT" "$ERR" "$RC" | redact_paths >>"$LOG"
  printf 'exit=%s\nstdout=%s\nstderr=%s\n' "$RC" "$OUT" "$ERR" | redact_paths >"$EVID/snapshots/$snap.txt"
}

check_text() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$1"; then
    echo "  [PASS] $2"
  else
    echo "  [FAIL] $2 (missing text: $1)"
    FAILS=$((FAILS + 1))
  fi
}

check_exit() {
  if [ "$1" = "$2" ]; then
    echo "  [PASS] $3 (exit $2)"
  else
    echo "  [FAIL] $3 (expected exit $1, got $2)"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Rename a session with 'brave session rename', read it back with 'show --json', and refuse a duplicate name."
echo "EXPECTATION: Rename exits 0 and prints 'renamed session'. 'show --json' reports the new name. Renaming to an existing name exits 1 with 'already exists'."
echo

echo "STEP 1: Create the sessions 'alpha' and 'beta' in a temporary BRAVE_HOME."
run "01-new-alpha" ./bin/brave.sh session new alpha
check_exit 0 "$RC" "create alpha"
run "02-new-beta" ./bin/brave.sh session new beta
check_exit 0 "$RC" "create beta"

echo "STEP 2: Rename 'beta' to 'gamma'."
run "03-rename" ./bin/brave.sh session rename beta gamma
check_exit 0 "$RC" "rename exit code"
check_text "renamed session" "rename prints 'renamed session'"
check_text "to gamma" "rename prints the new name"

echo "STEP 3: Read 'gamma' back with 'show --json'."
run "04-show-json" ./bin/brave.sh session show gamma --json
check_exit 0 "$RC" "show --json exit code"
if printf '%s' "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d["name"]=="gamma" else 1)'; then
  echo "  [PASS] show --json reports name gamma"
else
  echo "  [FAIL] show --json does not report name gamma"
  FAILS=$((FAILS + 1))
fi

echo "STEP 4: Confirm that 'beta' no longer resolves."
run "05-show-old-name" ./bin/brave.sh session show beta
check_exit 1 "$RC" "old name is gone"
check_text "no session matches 'beta'" "old name reports no match"

echo "STEP 5: Rename 'gamma' to 'alpha' (a name that exists)."
run "06-rename-duplicate" ./bin/brave.sh session rename gamma alpha
check_exit 1 "$RC" "duplicate rename is refused"
check_text "already exists" "duplicate rename explains the clash"

echo "STEP 6: Check that the failed rename left 'gamma' unchanged."
run "07-show-after" ./bin/brave.sh session show gamma --json
check_exit 0 "$RC" "gamma still resolves after refused rename"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
