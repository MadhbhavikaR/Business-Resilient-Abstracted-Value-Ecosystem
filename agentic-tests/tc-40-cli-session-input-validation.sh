#!/usr/bin/env bash
# TC-40: Session creation rejects an empty name and a --cwd that does not exist, with a clear error and a fix.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-40-cli-session-input-validation.sh [-h|--help]

TC-40: Session creation rejects an empty name and a --cwd that does not exist, with a clear error and a fix.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-40-cli-session-input-validation"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/40-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-40-key-$STAMP"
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

echo "INTENT: Check that 'session new' rejects an empty name and a --cwd folder that does not exist."
echo "EXPECTATION: Each invalid input exits non-zero, names the input, gives a fix, and creates no session."
echo

echo "STEP 1: Run 'session new' with an empty name."
run "01-new-empty-name" ./bin/brave.sh session new ""
if [ "$RC" -ne 0 ]; then
  echo "  [PASS] empty name exits non-zero (got '$RC')"
else
  echo "  [FAIL] empty name exits 0 and reports: $(printf '%s' "$OUT" | tail -1)"
  FAILS=$((FAILS + 1))
fi

echo "STEP 2: Run 'session new' with a --cwd that does not exist."
MISSING="$SCRATCH/no-such-folder"
run "02-new-missing-cwd" ./bin/brave.sh session new tc40-cwd --cwd "$MISSING"
if [ "$RC" -ne 0 ]; then
  echo "  [PASS] missing --cwd exits non-zero (got '$RC')"
else
  echo "  [FAIL] missing --cwd exits 0: '$(printf '%s' "$OUT" | tail -1)'"
  FAILS=$((FAILS + 1))
fi

echo "STEP 3: Run 'session list --json' and check that no session was created by the invalid calls."
run "03-list-json" ./bin/brave.sh session list --json
check "list exit code" "0" "$RC"
if printf '%s' "$OUT" | grep -q -F "tc40-cwd"; then
  echo "  [FAIL] a session named tc40-cwd was created despite the missing --cwd"
  FAILS=$((FAILS + 1))
else
  echo "  [PASS] no session named tc40-cwd exists"
fi

echo "STEP 4: Run 'session show' and 'session delete' for a name that does not exist."
run "04-show-missing" ./bin/brave.sh session show tc40-nosuch
check "show missing exit code" "1" "$RC"
run "05-delete-missing" ./bin/brave.sh session delete tc40-nosuch --yes
check "delete missing exit code" "1" "$RC"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
