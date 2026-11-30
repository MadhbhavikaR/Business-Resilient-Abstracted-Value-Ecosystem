#!/usr/bin/env bash
# __TC_NUM__: __INTENT_ONE_LINE__
set -uo pipefail

TC_NAME="__TC_NAME__"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/__TC_NUM__-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
# Never use the default home ~/.brave. Every run uses only the scratch BRAVE_HOME.
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-__TC_NUM_RAW__-key-$STAMP"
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
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: __INTENT__"
echo "EXPECTATION: __EXPECTATION__"
echo

echo "STEP 1: Run '__COMMAND__'."
run "01-__SNAPSHOT_NAME__" ./bin/brave.sh __COMMAND_ARGS__
echo "STEP 2: Check the exit code."
check "__CHECK_LABEL__ exit code" "__EXPECTED_EXIT__" "$RC"

echo "STEP 3: Check the output text."
if printf '%s' "$OUT$ERR" | grep -q -F -- "__EXPECTED_TEXT__"; then
  echo "  [PASS] output contains '__EXPECTED_TEXT__'"
else
  echo "  [FAIL] output lacks '__EXPECTED_TEXT__'"
  FAILS=$((FAILS + 1))
fi

echoif [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
