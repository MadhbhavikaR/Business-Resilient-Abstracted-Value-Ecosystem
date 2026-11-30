#!/usr/bin/env bash
# TC-43: Invalid exec global options (--log-level, --master-key-mode) exit 2 and list the valid choices.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-43-cli-exec-option-validation.sh [-h|--help]

TC-43: Invalid exec global options (--log-level, --master-key-mode) exit 2 and list the valid choices.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-43-cli-exec-option-validation"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/43-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-43-key-$STAMP"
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
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing '$2')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Invalid global exec options are rejected before any command runs."
echo "EXPECTATION: --log-level loud and --master-key-mode bogus exit 2 and list the valid choices."
echo

echo "STEP 1: Run exec with --log-level 'loud'. Expect exit 2 and the valid levels."
run "01-log-level-bogus" ./bin/brave.sh exec --log-level loud say:hello
check "bogus log level exit code" "2" "$RC"
contains "bogus log level lists valid levels" "choose from 'debug', 'info', 'warning', 'error', 'critical'"

echo "STEP 2: Run exec with --master-key-mode 'bogus'. Expect exit 2 and the valid modes."
run "02-master-key-mode-bogus" ./bin/brave.sh exec --master-key-mode bogus say:hello
check "bogus master key mode exit code" "2" "$RC"
contains "bogus master key mode lists valid modes" "choose from 'auto', 'prompt', 'env', 'managed'"

echo "STEP 3: Run exec with --log-level 'debug' and --list. The valid level must be accepted and emit DEBUG lines."
run "03-log-level-debug" ./bin/brave.sh exec --log-level debug --extension extensions/brave-http-client --list
check "debug log level is not rejected" "0" "$RC"
contains "debug log level emits DEBUG lines" "DEBUG"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
