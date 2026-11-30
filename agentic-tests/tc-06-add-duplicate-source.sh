#!/usr/bin/env bash
# TC-06: `brave add` accepts a valid extension source and stores it only once when added twice.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-06-add-duplicate-source.sh [-h|--help]

TC-06: `brave add` accepts a valid extension source and stores it only once when added twice.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-06-add-duplicate-source"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc06-$STAMP"
BH="$SCRATCH/home"
SOURCES="$BH/extensions.sources"
SOURCE="$REPO/extensions/brave-http-client"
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

echo "INTENT: Check that 'brave add' accepts a valid extension and ignores a repeated add."
echo "EXPECTATION: Both adds exit 0 and print 'added extension source'. The registry file lists the source once."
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

echo "STEP 1: Add the brave-http-client extension."
run "01-add-first" ./bin/brave.sh add "$SOURCE"
check "first add exits 0" "0" "$RC"
check "first add reports success" "yes" "$(printf '%s' "$OUT" | grep -q 'added extension source' && echo yes || echo no)"
check "registry file exists" "yes" "$([ -f "$SOURCES" ] && echo yes || echo no)"

echo "STEP 2: Add the same extension again."
run "02-add-second" ./bin/brave.sh add "$SOURCE"
check "second add exits 0" "0" "$RC"

echo "STEP 3: Count the stored entries."
COUNT="$(grep -c -F -- "$SOURCE" "$SOURCES" 2>/dev/null || echo 0)"
printf 'entries=%s\n' "$COUNT" >"$EVID/snapshots/03-count.txt"
check "source is stored exactly once" "1" "$COUNT"


echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
