#!/usr/bin/env bash
# TC-39: Marketplace pull, install, and uninstall validate their input and report unknown names with a fix.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-39-cli-marketplace-install-uninstall-errors.sh [-h|--help]

TC-39: Marketplace pull, install, and uninstall validate their input and report unknown names with a fix.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-39-cli-marketplace-install-uninstall-errors"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/39-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-39-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

MKT_SET="--extension extensions/brave-http-client --extension extensions/brave-auth --extension extensions/brave-marketplace --extension extensions/brave-workflows"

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

echo "INTENT: Check marketplace:pull, marketplace:sources, marketplace:install, and marketplace:uninstall on an empty catalog with no tracked extensions."
echo "EXPECTATION: Pull reports zero extensions. Sources report none. Install and uninstall of an unknown name exit 2 and name a fix. A positional name is rejected."
echo

echo "STEP 1: Run 'marketplace:pull'."
run "01-pull" ./bin/brave.sh exec $MKT_SET marketplace:pull
check "pull exit code" "0" "$RC"
contains "pull reports zero extensions" "pulled 0 extension(s)"

echo "STEP 2: Run 'marketplace:sources'."
run "02-sources" ./bin/brave.sh exec $MKT_SET marketplace:sources
check "sources exit code" "0" "$RC"
contains "sources reports none configured" "no marketplace sources configured"

echo "STEP 3: Run 'marketplace:install --name' with an unknown name."
run "03-install-unknown" ./bin/brave.sh exec $MKT_SET marketplace:install --name tc39-nosuch
check "install unknown exit code" "2" "$RC"
contains "install unknown names the fix" "fix: run marketplace:list"

echo "STEP 4: Run 'marketplace:uninstall --name' with a name that is not tracked."
run "04-uninstall-untracked" ./bin/brave.sh exec $MKT_SET marketplace:uninstall --name tc39-nosuch
check "uninstall untracked exit code" "2" "$RC"
contains "uninstall untracked says not tracked" "is not tracked"
contains "uninstall untracked names the fix" "fix: install it with marketplace:install first"

echo "STEP 5: Run 'marketplace:uninstall --name tc39-nosuch --mode purge'. The purge mode must be accepted."
run "05-uninstall-purge" ./bin/brave.sh exec $MKT_SET marketplace:uninstall --name tc39-nosuch --mode purge
check "uninstall with --mode purge exit code" "2" "$RC"
contains "purge mode reaches the name check" "is not tracked"

echo "STEP 6: Run 'marketplace:uninstall' with an invalid --mode value."
run "06-uninstall-bad-mode" ./bin/brave.sh exec $MKT_SET marketplace:uninstall --name tc39-nosuch --mode wipe
check "uninstall with bad --mode exit code" "2" "$RC"
contains "bad --mode names the choices" "keep-settings"

echo "STEP 7: Run 'marketplace:install' with a positional name instead of --name."
run "07-install-positional" ./bin/brave.sh exec $MKT_SET marketplace:install tc39-nosuch
check "install positional name exit code" "2" "$RC"
contains "install positional name is unrecognized" "unrecognized arguments"

echo "STEP 8: Run 'marketplace:list' and check the empty catalog."
run "08-list" ./bin/brave.sh exec $MKT_SET marketplace:list
check "list exit code" "0" "$RC"
contains "list reports an empty catalog" "catalog contains no extensions"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
