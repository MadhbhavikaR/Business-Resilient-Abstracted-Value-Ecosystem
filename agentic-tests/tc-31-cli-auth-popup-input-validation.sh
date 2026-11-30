#!/usr/bin/env bash
# TC-31: 'brave exec auth:popup:*' validates popup input, masks secrets, and rejects bad input with a fix hint.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-31-cli-auth-popup-input-validation.sh [-h|--help]

TC-31: 'brave exec auth:popup:*' validates popup input, masks secrets, and rejects bad input with a fix hint.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-31-cli-auth-popup-input-validation"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc31-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc31-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

AUTH_EXT="--extension extensions/brave-http-client --extension extensions/brave-terminal --extension extensions/brave_tui --extension extensions/brave-auth --extension extensions/brave-workflows"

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

lacks() {
  if printf '%s' "$2" | grep -q -F -- "$3"; then
    echo "  [FAIL] $1 (found '$3')"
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

echo "INTENT: Check that auth popup commands accept valid input, mask the password, and reject bad input with a fix hint."
echo "EXPECTATION: A valid basic popup exits 0 and prints the password masked. A basic popup with an empty username exits 2 with a fix hint. An unknown popup kind exits 2 and lists the popup commands."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME."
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

echo "STEP 1: Run auth:popup:basic with a valid username and password."
run "01-basic-valid" ./bin/brave.sh exec $AUTH_EXT auth:popup:basic --username tc31user --password tc31secret
check "valid basic popup exits 0" "0" "$RC"
has "output confirms the basic input was accepted" "$OUT" "auth popup 'basic' input accepted"
has "output shows the username" "$OUT" "username=tc31user"
has "output masks the password" "$OUT" "password=********"
lacks "output never prints the password in clear text" "$OUT" "tc31secret"

echo "STEP 2: Run auth:popup:basic with --json and a valid password."
run "02-basic-json" ./bin/brave.sh exec $AUTH_EXT auth:popup:basic --username tc31user --password tc31secret --json
check "valid basic popup with --json exits 0" "0" "$RC"
has "JSON envelope names the command" "$OUT" '"command": "auth:popup:basic"'
has "JSON envelope masks the password" "$OUT" '"password": "********"'
lacks "JSON envelope never prints the password in clear text" "$OUT" "tc31secret"

echo "STEP 3: Run auth:popup:basic with an empty username."
run "03-basic-empty-username" ./bin/brave.sh exec $AUTH_EXT auth:popup:basic --username "" --password tc31secret
check "empty username exits 2" "2" "$RC"
has "error names the basic auth requirement" "$ERR" "basic auth requires username and password"
has "error gives a fix hint" "$ERR" "fix: enter a username and a password"

echo "STEP 4: Run an unknown auth popup kind."
run "04-unknown-popup" ./bin/brave.sh exec $AUTH_EXT auth:popup:nosuchkind
check "unknown popup exits 2" "2" "$RC"
has "error names the unknown command" "$ERR" "unknown command: 'auth:popup:nosuchkind'"
has "error lists the real popup commands" "$ERR" "auth:popup:basic"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
