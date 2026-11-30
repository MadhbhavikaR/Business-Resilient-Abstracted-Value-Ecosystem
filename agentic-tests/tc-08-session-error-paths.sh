#!/usr/bin/env bash
# TC-08: The session CLI rejects duplicate names, unknown references, and a missing active session with clear errors.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-08-session-error-paths.sh [-h|--help]

TC-08: The session CLI rejects duplicate names, unknown references, and a missing active session with clear errors.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-08-session-error-paths"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc08-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc08-key-$STAMP"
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

check() {
  if [ "$2" = "$3" ]; then
    echo "  [PASS] $1 (got '$3')"
  else
    echo "  [FAIL] $1 (expected '$2', got '$3')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that the session CLI rejects bad input and reports each error with a fix."
echo "EXPECTATION: A duplicate name, an unknown reference, and 'current' with no active session each fail with exit 1 and a 'brave session:' error. Missing arguments exit 2."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$BH"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder is missing or bin/brave.sh is not executable"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 0: Check the empty state before any session exists."
run "00-current-empty" ./bin/brave.sh session current
check "current with no sessions exits 1" "1" "$RC"
check "current reports no active session" "yes" "$(printf '%s' "$ERR" | grep -q 'no active session' && echo yes || echo no)"

echo "STEP 1: Create session 'dup'."
run "01-new-dup" ./bin/brave.sh session new dup
check "first create exits 0" "0" "$RC"

echo "STEP 2: Create a second session named 'dup'."
run "02-new-dup-again" ./bin/brave.sh session new dup
check "duplicate name exits 1" "1" "$RC"
check "duplicate name error names the fix" "yes" "$(printf '%s' "$ERR" | grep -q 'already exists' && echo yes || echo no)"

echo "STEP 3: Switch to a reference that does not exist."
run "03-use-unknown" ./bin/brave.sh session use no-such-session
check "unknown reference exits 1" "1" "$RC"
check "error uses the brave session prefix" "yes" "$(printf '%s' "$ERR" | grep -q '^brave session:' && echo yes || echo no)"

echo "STEP 4: Run 'session rename' with a missing argument."
run "04-rename-missing-arg" ./bin/brave.sh session rename dup
check "missing argument exits 2" "2" "$RC"

echo "STEP 5: Run an unknown session subcommand."
run "05-unknown-subcommand" ./bin/brave.sh session explode
check "unknown subcommand exits 2" "2" "$RC"


echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
