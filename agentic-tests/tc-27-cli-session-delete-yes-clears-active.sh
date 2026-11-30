#!/usr/bin/env bash
# TC-27: 'brave session delete --yes' removes the active session and clears the active pointer.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-27-cli-session-delete-yes-clears-active.sh [-h|--help]

TC-27: 'brave session delete --yes' removes the active session and clears the active pointer.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-27-cli-session-delete-yes-clears-active"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc27-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc27-key-$STAMP"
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

echo "INTENT: Delete the active session with '--yes' and check that no session stays active."
echo "EXPECTATION: 'delete --yes' exits 0 and prints 'deleted session'. The session no longer resolves. 'current' then exits 1 with 'no active session'."
echo

echo "STEP 1: Create the session 'doomed' in a temporary BRAVE_HOME. It becomes active."
run "01-new" ./bin/brave.sh session new doomed
check_exit 0 "$RC" "create doomed"
run "02-current-before" ./bin/brave.sh session current
check_exit 0 "$RC" "doomed is active before delete"
check_text "doomed" "current shows doomed"

echo "STEP 2: Delete 'doomed' with '--yes'."
run "03-delete-yes" ./bin/brave.sh session delete doomed --yes
check_exit 0 "$RC" "delete --yes exit code"
check_text "deleted session" "delete prints 'deleted session'"

echo "STEP 3: Check that 'doomed' no longer resolves."
run "04-show-deleted" ./bin/brave.sh session show doomed
check_exit 1 "$RC" "deleted session is gone"
check_text "no session matches 'doomed'" "show reports no match"

echo "STEP 4: Check that no session stays active."
run "05-current-after" ./bin/brave.sh session current
check_exit 1 "$RC" "current fails after the active session is deleted"
check_text "no active session" "current explains there is no active session"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
