#!/usr/bin/env bash
# TC-09: `brave exec` lists extension commands, rejects unknown commands, and explains a missing --extension.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-09-exec-command-catalog.sh [-h|--help]

TC-09: `brave exec` lists extension commands, rejects unknown commands, and explains a missing --extension.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-09-exec-command-catalog"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc09-$STAMP"
BH="$SCRATCH/home"
SOURCE="$REPO/extensions/brave-http-client"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc09-key-$STAMP"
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

echo "INTENT: Check the 'brave exec' command catalog with the brave-http-client extension."
echo "EXPECTATION: --list shows http:get. --json returns a JSON array. An unknown command exits 2 and names the fix. Without --extension, exec explains that no commands are available."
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

echo "STEP 1: List commands from the brave-http-client extension."
run "01-list" ./bin/brave.sh exec --extension "$SOURCE" --list
check "list exits 0" "0" "$RC"
check "list shows http:get" "yes" "$(printf '%s' "$OUT" | grep -q 'http:get' && echo yes || echo no)"

echo "STEP 2: List commands as JSON."
run "02-list-json" ./bin/brave.sh exec --extension "$SOURCE" --list --json
check "json list exits 0" "0" "$RC"
check "json list is an array" "list" "$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(type(json.load(sys.stdin)).__name__)' 2>/dev/null || echo invalid)"
check "json list contains http:get" "yes" "$(printf '%s' "$OUT" | grep -q '"http:get"' && echo yes || echo no)"

echo "STEP 3: Run an unknown command."
run "03-unknown-command" ./bin/brave.sh exec --extension "$SOURCE" no-such-command
check "unknown command exits 2" "2" "$RC"
check "error names the unknown command" "yes" "$(printf '%s' "$ERR" | grep -q "unknown command" && echo yes || echo no)"
check "error points to --list" "yes" "$(printf '%s' "$ERR" | grep -q -- '--list' && echo yes || echo no)"

echo "STEP 4: List commands without --extension."
run "04-list-no-extension" ./bin/brave.sh exec --list
check "no-extension list reports no commands" "yes" "$(printf '%s' "$ERR$OUT" | grep -q 'no commands' && echo yes || echo no)"


echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
