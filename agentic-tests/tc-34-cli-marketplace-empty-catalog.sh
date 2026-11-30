#!/usr/bin/env bash
# TC-34: 'brave exec marketplace:*' reports an empty catalog and rejects a missing extension name.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-34-cli-marketplace-empty-catalog.sh [-h|--help]

TC-34: 'brave exec marketplace:*' reports an empty catalog and rejects a missing extension name.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-34-cli-marketplace-empty-catalog"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc34-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc34-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

MKT_EXT="--extension extensions/brave-marketplace --extension extensions/brave-http-client --extension extensions/brave-terminal --extension extensions/brave_tui --extension extensions/brave-auth"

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

echo "INTENT: Check that the marketplace commands report an empty catalog and reject an install without a name."
echo "EXPECTATION: With no sources configured, marketplace:sources exits 0 and says no sources are configured. marketplace:list exits 0 and says the catalog is empty. marketplace:install without a name exits 2 and names the missing input."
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

echo "STEP 1: List the marketplace sources."
run "01-sources" ./bin/brave.sh exec $MKT_EXT marketplace:sources
check "sources exits 0" "0" "$RC"
has "output says no sources are configured" "$OUT$ERR" "no marketplace sources configured"

echo "STEP 2: List the marketplace catalog."
run "02-list" ./bin/brave.sh exec $MKT_EXT marketplace:list
check "list exits 0" "0" "$RC"
has "output says the catalog is empty" "$OUT$ERR" "catalog contains no extensions"

echo "STEP 3: List the marketplace catalog as JSON."
run "03-list-json" ./bin/brave.sh exec $MKT_EXT marketplace:list --json
check "list --json exits 0" "0" "$RC"
has "JSON envelope has an empty extensions list" "$OUT" '"extensions": []'

echo "STEP 4: Install an extension without a name."
run "04-install-no-name" ./bin/brave.sh exec $MKT_EXT marketplace:install
check "install without a name exits 2" "2" "$RC"
has "error names the missing name input" "$OUT$ERR" "missing required input(s) for marketplace:install: name"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
