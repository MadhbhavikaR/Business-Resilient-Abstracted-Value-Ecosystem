#!/usr/bin/env bash
# TC-28: 'brave session new --cwd' stores the working folder, and 'use' accepts a unique id prefix.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-28-cli-session-cwd-and-use-prefix.sh [-h|--help]

TC-28: 'brave session new --cwd' stores the working folder, and 'use' accepts a unique id prefix.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-28-cli-session-cwd-and-use-prefix"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc28-$STAMP"
BH="$SCRATCH/home"
WORK="$SCRATCH/work"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH" "$WORK"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc28-key-$STAMP"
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

check_text() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$1"; then
    echo "  [PASS] $2"
  else
    echo "  [FAIL] $2 (missing text: $1)"
    FAILS=$((FAILS + 1))
  fi
}

check_exit() {
  if [ "$1" = "$2" ]; then
    echo "  [PASS] $3 (exit $2)"
  else
    echo "  [FAIL] $3 (expected exit $1, got $2)"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Create a session with '--cwd', check the stored folder, and switch to it by a unique id prefix."
echo "EXPECTATION: 'show --json' reports the --cwd folder. 'list --json' lists both sessions. 'use' accepts the id prefix and makes the session active."
echo

echo "STEP 1: Create 'first' and 'second' in a temporary BRAVE_HOME. 'second' uses --cwd."
run "01-new-first" ./bin/brave.sh session new first
check_exit 0 "$RC" "create first"
run "02-new-second-cwd" ./bin/brave.sh session new second --cwd "$WORK"
check_exit 0 "$RC" "create second with --cwd"

echo "STEP 2: Read 'second' with 'show --json' and check its cwd."
run "03-show-second" ./bin/brave.sh session show second --json
check_exit 0 "$RC" "show second exit code"
if printf '%s' "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d["cwd"]=="'"$WORK"'" else 1)'; then
  echo "  [PASS] show --json reports the --cwd folder"
else
  echo "  [FAIL] show --json does not report the --cwd folder ($WORK)"
  FAILS=$((FAILS + 1))
fi

echo "STEP 3: List sessions with '--json'. Both names must appear."
run "04-list-json" ./bin/brave.sh session list --json
check_exit 0 "$RC" "list --json exit code"
if printf '%s' "$OUT" | python3 -c 'import json,sys; names={d["name"] for d in json.load(sys.stdin)}; sys.exit(0 if {"first","second"}<=names else 1)'; then
  echo "  [PASS] list --json shows first and second"
else
  echo "  [FAIL] list --json does not show both sessions"
  FAILS=$((FAILS + 1))
fi

echo "STEP 4: Read the id of 'second' from 'show --json', then switch to it with a unique id prefix."
SECOND_ID="$(printf '%s' "$(cat "$EVID/snapshots/03-show-second.txt")" | python3 -c 'import sys,re; m=re.search(r"\"session_id\": \"([0-9a-f]+)\"", sys.stdin.read()); print(m.group(1) if m else "")')"
PREFIX="${SECOND_ID:0:8}"
echo "  id prefix: $PREFIX"
run "05-use-prefix" ./bin/brave.sh session use "$PREFIX"
check_exit 0 "$RC" "use by id prefix exit code"
check_text "second" "use reports the second session"

echo "STEP 5: Check that 'current' now reports 'second'."
run "06-current" ./bin/brave.sh session current
check_exit 0 "$RC" "current exit code"
check_text "second" "current reports second as active"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
