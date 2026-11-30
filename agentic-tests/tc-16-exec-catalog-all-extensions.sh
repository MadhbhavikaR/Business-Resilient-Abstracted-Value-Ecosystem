#!/usr/bin/env bash
# TC-16: 'brave exec --list' shows the commands of every foundational extension, and 'auth:check' rejects bad input.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-16-exec-catalog-all-extensions.sh [-h|--help]

TC-16: 'brave exec --list' shows the commands of every foundational extension, and 'auth:check' rejects bad input.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-16-exec-catalog-all-extensions"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc16-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc16-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

ALL_EXT="--extension extensions/brave-http-client --extension extensions/brave-terminal --extension extensions/brave_tui --extension extensions/brave-auth --extension extensions/brave-workflows"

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

echo "INTENT: Check that the command catalog lists every foundational extension and that auth:check rejects bad input."
echo "EXPECTATION: --list shows terminal, http, auth, and workflow commands. auth:check without a provider exits 2. An unknown provider exits 2 and lists the available providers."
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

echo "STEP 1: List every command from all five foundational extensions."
run "01-list-all" ./bin/brave.sh exec $ALL_EXT --list
check "list exits 0" "0" "$RC"
has "list shows terminal:run" "$OUT" "terminal:run"
has "list shows http:get" "$OUT" "http:get"
has "list shows auth:check" "$OUT" "auth:check"
has "list shows auth:popup:basic" "$OUT" "auth:popup:basic"
has "list shows workflow:run" "$OUT" "workflow:run"
has "list shows workflow:resume" "$OUT" "workflow:resume"

echo "STEP 2: Run auth:check without a provider."
run "02-auth-no-provider" ./bin/brave.sh exec $ALL_EXT auth:check
check "missing provider exits 2" "2" "$RC"
has "error names the missing provider argument" "$ERR" "provider"

echo "STEP 3: Run auth:check with an unknown provider."
run "03-auth-unknown-provider" ./bin/brave.sh exec $ALL_EXT auth:check nosuchprovider
check "unknown provider exits 2" "2" "$RC"
has "error names the unknown provider" "$ERR" "unknown auth provider 'nosuchprovider'"
has "error lists available providers" "$ERR" "available: marketplace"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
