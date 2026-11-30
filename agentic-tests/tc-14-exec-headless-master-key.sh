#!/usr/bin/env bash
# TC-14: 'brave exec' in auto mode needs a master key when no terminal is attached, and it runs once the key is set.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-14-exec-headless-master-key.sh [-h|--help]

TC-14: 'brave exec' in auto mode needs a master key when no terminal is attached, and it runs once the key is set.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-14-exec-headless-master-key"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc14-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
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

echo "INTENT: Check that 'brave exec' refuses to start headless without a master key and runs once the key is set."
echo "EXPECTATION: With no key and mode auto, exec exits 2 and the error gives the fix. With the key and mode env, the same command exits 0 and prints its output."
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

echo "STEP 1: Run exec with no master key and no master key mode."
run "01-no-key" env -u BRAVE_MASTER_KEY -u BRAVE_MASTER_KEY_MODE ./bin/brave.sh exec \
  --extension extensions/brave-terminal --extension extensions/brave_tui terminal:run "echo headless-ok"
check "no key exits 2" "2" "$RC"
if printf '%s' "$ERR" | grep -q -F -- "BRAVE_MASTER_KEY"; then
  echo "  [PASS] error names BRAVE_MASTER_KEY"
else
  echo "  [FAIL] error does not name BRAVE_MASTER_KEY"
  FAILS=$((FAILS + 1))
fi
if printf '%s' "$ERR" | grep -q -F -- "fix:"; then
  echo "  [PASS] error gives a fix"
else
  echo "  [FAIL] error gives no fix"
  FAILS=$((FAILS + 1))
fi

echo "STEP 2: Run the same command with the key and mode env."
export BRAVE_MASTER_KEY="agentic-tc14-key-$STAMP" BRAVE_MASTER_KEY_MODE=env
run "02-with-key" ./bin/brave.sh exec --extension extensions/brave-terminal --extension extensions/brave_tui terminal:run "echo headless-ok"
check "with key exits 0" "0" "$RC"
if [ "$OUT" = "headless-ok" ]; then
  echo "  [PASS] output is headless-ok"
else
  echo "  [FAIL] output is '$OUT'"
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
