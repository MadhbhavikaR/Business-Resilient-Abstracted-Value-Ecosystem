#!/usr/bin/env bash
# TC-05: `brave add` rejects an empty source and a missing path, and writes no registry file.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-05-add-invalid-source.sh [-h|--help]

TC-05: `brave add` rejects an empty source and a missing path, and writes no registry file.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-05-add-invalid-source"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc05-$STAMP"
BH="$SCRATCH/home"
SOURCES="$BH/extensions.sources"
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

echo "INTENT: Check that 'brave add' fails safely on an empty source and on a missing path."
echo "EXPECTATION: Both calls exit non-zero, print an error on stderr, and create no extensions.sources file."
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

echo "STEP 1: Add an empty source."
run "01-add-empty" ./bin/brave.sh add ""
check "exit code is 2 (usage)" "2" "$RC"
check "stderr is not empty" "yes" "$([ -n "$ERR" ] && echo yes || echo no)"
check "no registry file is written" "no" "$([ -e "$SOURCES" ] && echo yes || echo no)"

echo "STEP 2: Add a path that does not exist."
run "02-add-missing-path" ./bin/brave.sh add "$SCRATCH/no-such-extension"
check "exit code is 1 (failure)" "1" "$RC"
check "stderr is not empty" "yes" "$([ -n "$ERR" ] && echo yes || echo no)"
check "no registry file is written" "no" "$([ -e "$SOURCES" ] && echo yes || echo no)"


echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
