#!/usr/bin/env bash
# TC-42: 'extension test' and 'extension run' report a missing test folder, pass a passing suite, and fail a failing suite.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-42-cli-extension-test-and-run.sh [-h|--help]

TC-42: 'extension test' and 'extension run' report a missing test folder, pass a passing suite, and fail a failing suite.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-42-cli-extension-test-and-run"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/42-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-42-key-$STAMP"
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

contains() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [PASS] $1 (found '$2')"
  else
    echo "  [FAIL] $1 (missing '$2')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check 'extension test' with no tests folder, with a passing suite, and with a failing suite. Check 'extension run --help'."
echo "EXPECTATION: No tests folder exits 1 with a fix. A passing suite exits 0. A failing suite exits non-zero. Help exits 0."
echo

echo "STEP 1: Scaffold an extension with 'extension init'."
run "01-init" ./bin/brave.sh extension init "$SCRATCH/my-ext"
check "init exit code" "0" "$RC"

echo "STEP 2: Remove the tests folder and run 'extension test'. It must exit 1 and name the missing path with a fix."
rm -rf "$SCRATCH/my-ext/tests"
run "02-test-missing-folder" ./bin/brave.sh extension test "$SCRATCH/my-ext"
check "missing tests folder exit code" "1" "$RC"
contains "missing tests folder names the path" "no tests directory at"
contains "missing tests folder gives a fix" "fix: Create tests/ with at least one test_*.py file."

echo "STEP 3: Add a passing test and run 'extension test'. It must exit 0."
mkdir -p "$SCRATCH/my-ext/tests"
printf 'def test_passes():\n    assert 1 + 1 == 2\n' >"$SCRATCH/my-ext/tests/test_pass.py"
run "03-test-pass" ./bin/brave.sh extension test "$SCRATCH/my-ext"
check "passing suite exit code" "0" "$RC"

echo "STEP 4: Add a failing test and run 'extension test'. It must exit non-zero."
printf 'def test_fails():\n    assert 1 == 2\n' >"$SCRATCH/my-ext/tests/test_fail.py"
run "04-test-fail" ./bin/brave.sh extension test "$SCRATCH/my-ext"
if [ "$RC" -ne 0 ]; then
  echo "  [PASS] failing suite exits non-zero (got '$RC')"
else
  echo "  [FAIL] failing suite exits 0"
  FAILS=$((FAILS + 1))
fi

echo "STEP 5: Run 'extension run --help' and 'extension test --help'. Both must exit 0."
run "05-run-help" ./bin/brave.sh extension run --help
check "extension run --help exit code" "0" "$RC"
run "06-test-help" ./bin/brave.sh extension test --help
check "extension test --help exit code" "0" "$RC"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
