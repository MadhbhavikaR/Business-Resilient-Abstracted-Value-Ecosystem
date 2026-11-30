#!/usr/bin/env bash
# TC-18: A '--config' path that does not exist fails with a clear error that names the file and gives a fix.
# Known defect: the TUI entry point prints a Python traceback and no fix. The exec entry point is clean.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-18-config-file-missing.sh [-h|--help]

TC-18: A '--config' path that does not exist fails with a clear error that names the file and gives a fix.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-18-config-file-missing"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc18-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc18-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

run() {
  local snap="$1"
  shift
  printf '$ %s\n' "$*" | redact_paths >>"$LOG"
  OUT="$("$@" </dev/null 2>"$SCRATCH/stderr.txt")"
  RC=$?
  ERR="$(cat "$SCRATCH/stderr.txt")"
  printf '%s\n[stderr] %s\n[exit %s]\n' "$OUT" "$ERR" "$RC" | redact_paths >>"$LOG"
  printf 'exit=%s\nstdout=%s\nstderr=%s\n' "$RC" "$OUT" "$ERR" | redact_paths >"$EVID/snapshots/$snap.txt"
}

check_rc() {
  if [ "$RC" -ne 0 ]; then
    echo "  [PASS] $1 (exit $RC)"
  else
    echo "  [FAIL] $1 (exit 0)"
    FAILS=$((FAILS + 1))
  fi
}

check_has() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing '$2')"
    FAILS=$((FAILS + 1))
  fi
}

check_lacks() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [FAIL] $1 (found '$2')"
    FAILS=$((FAILS + 1))
  else
    echo "  [PASS] $1"
  fi
}

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that a missing --config file fails with an error that names the file, gives a fix, and prints no traceback."
echo "EXPECTATION: Both entry points exit non-zero. Both name the missing file. Both end with a 'fix:' line. Neither prints a Python traceback."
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

echo "STEP 1: Run 'exec --list' with a missing --config file (exec entry point)."
run "01-exec-missing-config" ./bin/brave.sh exec --config "$SCRATCH/nofile.yaml" --list
check_rc "exec exits non-zero"
check_has "exec names the missing file" "config file not found"
check_has "exec gives a fix" "fix:"
check_lacks "exec prints no traceback" "Traceback"

echo "STEP 2: Start the TUI with a missing --config file (TUI entry point)."
run "02-tui-missing-config" ./bin/brave.sh --config "$SCRATCH/nofile.yaml"
check_rc "TUI entry exits non-zero"
check_has "TUI names the missing file" "config file not found"
check_lacks "TUI prints no traceback" "Traceback"
check_has "TUI gives a fix" "fix:"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed. The TUI entry point shows a traceback and no fix. This is a product defect in src/brave/bootstrap.py and src/brave/core/config/file.py."
echo "VERDICT: FAIL"
exit 1
