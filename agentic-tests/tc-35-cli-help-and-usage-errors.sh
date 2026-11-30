#!/usr/bin/env bash
# TC-35: Help screens and usage errors for the CLI command groups exit with the right code and name the fix.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-35-cli-help-and-usage-errors.sh [-h|--help]

TC-35: Help screens and usage errors for the CLI command groups exit with the right code and name the fix.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-35-cli-help-and-usage-errors"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/35-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-35-key-$STAMP"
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

echo "INTENT: Check that every CLI group shows help and that a missing subcommand fails with a usage error."
echo "EXPECTATION: '--help' exits 0 and shows the usage text. A command group with no subcommand exits 2 and shows its usage."
echo

echo "STEP 1: Run 'brave --help'."
run "01-top-help" ./bin/brave.sh --help
echo "STEP 2: Check the exit code and the launcher usage text."
check "top help exit code" "0" "$RC"
contains "top help describes the launcher" "Run BRAVE with discovered extensions"
contains "top help names --config" "--config FILE"

echo "STEP 3: Run 'brave session --help' and 'brave exec --help'."
run "02-session-help" ./bin/brave.sh session --help
check "session help exit code" "0" "$RC"
contains "session help lists list" "list"
run "03-exec-help" ./bin/brave.sh exec --help
check "exec help exit code" "0" "$RC"
contains "exec help names --extension" "--extension"

echo "STEP 4: Run 'brave session' with no subcommand (CLI entry point)."
run "04-session-no-sub" ./bin/brave-cli.sh session
check "session without subcommand exit code" "2" "$RC"
contains "session without subcommand shows usage" "usage: brave session"

echo "STEP 5: Run 'brave add' with no source."
run "05-add-no-source" ./bin/brave.sh add
check "add without source exit code" "2" "$RC"
contains "add without source names source" "source"

echo "STEP 6: Run 'brave extension' with no subcommand."
run "06-extension-no-sub" ./bin/brave.sh extension
check "extension without subcommand exit code" "2" "$RC"
contains "extension without subcommand names command" "command"

echo "STEP 7: Run 'brave exec' with no command."
run "07-exec-no-command" ./bin/brave.sh exec
check "exec without command exit code" "2" "$RC"
contains "exec without command shows usage" "usage"

echo "STEP 8: Run 'brave serve --help'."
run "08-serve-help" ./bin/brave.sh serve --help
check "serve help exit code" "0" "$RC"
contains "serve help names --port" "--port"
contains "serve help names --host" "--host"

echo "STEP 9: Run 'brave extension test --help' and 'brave extension run --help'."
run "09-extension-test-help" ./bin/brave.sh extension test --help
check "extension test help exit code" "0" "$RC"
run "10-extension-run-help" ./bin/brave.sh extension run --help
check "extension run help exit code" "0" "$RC"

echo "STEP 10: Check the output for tracebacks."
run "11-session-list-empty" ./bin/brave.sh session list
if printf '%s' "$OUT$ERR" | grep -q -F "Traceback"; then
  echo "  [FAIL] session list prints a traceback"
  FAILS=$((FAILS + 1))
else
  echo "  [PASS] session list prints no traceback"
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
