#!/usr/bin/env bash
# TC-21: Two temporary BRAVE_HOME folders keep separate sessions, and both stay inside agentic-tests/.scratch.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-21-brave-home-isolation.sh [-h|--help]

TC-21: Two temporary BRAVE_HOME folders keep separate sessions, and both stay inside agentic-tests/.scratch.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-21-brave-home-isolation"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc21-$STAMP"
HOME_A="$SCRATCH/home-a"
HOME_B="$SCRATCH/home-b"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_MASTER_KEY="agentic-tc21-key-$STAMP"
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

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that sessions stay inside their own BRAVE_HOME and that both homes stay inside agentic-tests/.scratch."
echo "EXPECTATION: A session created in home A is not listed in home B. Both BRAVE_HOME paths are under agentic-tests/.scratch."
echo

echo "SETUP: Create the evidence folder and the two scratch BRAVE_HOME folders. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$HOME_A" "$HOME_B"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder is missing or bin/brave.sh is not executable"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo
echo "STEP 0: Check that both BRAVE_HOME paths are under agentic-tests/.scratch."
for H in "$HOME_A" "$HOME_B"; do
  case "$H" in
    "$REPO/agentic-tests/.scratch/"* | agentic-tests/.scratch/*) echo "  [PASS] $H is under agentic-tests/.scratch" ;;
    *)
      echo "  [FAIL] $H is outside agentic-tests/.scratch"
      FAILS=$((FAILS + 1))
      ;;
  esac
done

echo "STEP 1: Create session 'iso-a' in home A."
export BRAVE_HOME="$HOME_A"
run "01-new-in-a" ./bin/brave.sh session new iso-a
check "create in home A exits 0" "0" "$RC"

echo "STEP 2: List sessions in home B."
export BRAVE_HOME="$HOME_B"
run "02-list-in-b" ./bin/brave.sh session list
if printf '%s' "$OUT$ERR" | grep -q -F -- "no sessions"; then
  echo "  [PASS] home B reports no sessions"
else
  echo "  [FAIL] home B does not report no sessions"
  FAILS=$((FAILS + 1))
fi
if printf '%s' "$OUT$ERR" | grep -q -F -- "iso-a"; then
  echo "  [FAIL] home B lists iso-a"
  FAILS=$((FAILS + 1))
else
  echo "  [PASS] home B does not list iso-a"
fi

echo "STEP 3: List sessions in home A."
export BRAVE_HOME="$HOME_A"
run "03-list-in-a" ./bin/brave.sh session list
if printf '%s' "$OUT" | grep -q -F -- "iso-a"; then
  echo "  [PASS] home A lists iso-a"
else
  echo "  [FAIL] home A does not list iso-a"
  FAILS=$((FAILS + 1))
fi

echo "STEP 4: Check that the scratch homes hold the session files."
if [ -d "$HOME_A/sessions/iso-a" ] || [ -n "$(ls -A "$HOME_A/sessions" 2>/dev/null)" ]; then
  echo "  [PASS] home A holds session data"
else
  echo "  [FAIL] home A holds no session data"
  FAILS=$((FAILS + 1))
fi

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
