#!/usr/bin/env bash
# TC-20: 'brave session use' switches the active session, and an unknown name fails without changing it.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-20-session-switch-current.sh [-h|--help]

TC-20: 'brave session use' switches the active session, and an unknown name fails without changing it.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-20-session-switch-current"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc20-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc20-key-$STAMP"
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

check() {
  if [ "$2" = "$3" ]; then
    echo "  [PASS] $1 (got '$3')"
  else
    echo "  [FAIL] $1 (expected '$2', got '$3')"
    FAILS=$((FAILS + 1))
  fi
}

has() {
  if printf '%s' "$2" | grep -q -F -- "$3"; then
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing '$3')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that 'session use' moves the active session between two sessions, and that an unknown name leaves it unchanged."
echo "EXPECTATION: Each 'use' makes its session active, as 'session current' shows. An unknown name exits 1 and the active session stays the same."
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

echo "STEP 1: Create sessions 'alpha' and 'bravo'. 'bravo' becomes active."
run "01-new-alpha" ./bin/brave.sh session new alpha
run "02-new-bravo" ./bin/brave.sh session new bravo
check "create bravo exits 0" "0" "$RC"

echo "STEP 2: Switch to 'alpha' and check the active session."
run "03-use-alpha" ./bin/brave.sh session use alpha
check "use alpha exits 0" "0" "$RC"
run "04-current-alpha" ./bin/brave.sh session current
has "current is alpha" "$OUT" "(alpha)"

echo "STEP 3: Switch to 'bravo' and check the active session."
run "05-use-bravo" ./bin/brave.sh session use bravo
check "use bravo exits 0" "0" "$RC"
run "06-current-bravo" ./bin/brave.sh session current
has "current is bravo" "$OUT" "(bravo)"

echo "STEP 4: Switch to a name that does not exist."
run "07-use-unknown" ./bin/brave.sh session use nosuch
check "unknown name exits 1" "1" "$RC"
has "error names the fix" "$ERR" "fix: run 'brave session list'"
run "08-current-after-error" ./bin/brave.sh session current
has "active session is still bravo" "$OUT" "(bravo)"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
