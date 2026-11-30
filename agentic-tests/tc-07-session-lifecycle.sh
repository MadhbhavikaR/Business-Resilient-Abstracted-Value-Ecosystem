#!/usr/bin/env bash
# TC-07: A session moves through create, rename, show, guarded delete, and delete. Each step checks the stored list.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-07-session-lifecycle.sh [-h|--help]

TC-07: A session moves through create, rename, show, guarded delete, and delete. Each step checks the stored list.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-07-session-lifecycle"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc07-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc07-key-$STAMP"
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

names_in_list() {
  ./bin/brave.sh session list --json 2>/dev/null |
    python3 -c 'import json,sys; print(" ".join(r["name"] for r in json.load(sys.stdin)))'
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
  case " $1 " in
    *" $2 "*) echo yes ;;
    *) echo no ;;
  esac
}

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check the full session lifecycle through the 'brave session' CLI with a master key."
echo "EXPECTATION: Create makes the session active. Rename changes the name. Delete without --yes is refused. Delete with --yes removes the session and clears the active id."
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

echo "STEP 1: Create session 'alpha'."
run "01-new-alpha" ./bin/brave.sh session new alpha
check "create exits 0" "0" "$RC"
check "create reports the active session" "yes" "$(printf '%s' "$OUT" | grep -q 'created and activated session' && echo yes || echo no)"
check "list holds alpha" "yes" "$(has "$(names_in_list)" alpha)"

echo "STEP 2: Rename 'alpha' to 'beta'."
run "02-rename" ./bin/brave.sh session rename alpha beta
check "rename exits 0" "0" "$RC"
NAMES="$(names_in_list)"
check "list holds beta" "yes" "$(has "$NAMES" beta)"
check "list no longer holds alpha" "no" "$(has "$NAMES" alpha)"

echo "STEP 3: Show 'beta' as JSON."
run "03-show-beta" ./bin/brave.sh session show beta --json
check "show exits 0" "0" "$RC"
check "show reports name beta" "yes" "$(printf '%s' "$OUT" | grep -q '"name": "beta"' && echo yes || echo no)"

echo "STEP 4: Delete 'beta' without --yes."
run "04-delete-no-confirm" ./bin/brave.sh session delete beta
check "delete without --yes exits non-zero" "yes" "$([ "$RC" -ne 0 ] && echo yes || echo no)"
check "delete without --yes asks for confirmation" "yes" "$(printf '%s' "$ERR" | grep -q 'needs confirmation' && echo yes || echo no)"
check "beta still exists after refused delete" "yes" "$(has "$(names_in_list)" beta)"

echo "STEP 5: Delete 'beta' with --yes."
run "05-delete-confirmed" ./bin/brave.sh session delete beta --yes
check "confirmed delete exits 0" "0" "$RC"
check "list no longer holds beta" "no" "$(has "$(names_in_list)" beta)"

echo "STEP 6: Check that no session is active after the active one is deleted."
run "06-current" ./bin/brave.sh session current
check "current exits 1" "1" "$RC"
check "current reports no active session" "yes" "$(printf '%s' "$ERR" | grep -q 'no active session' && echo yes || echo no)"


echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
