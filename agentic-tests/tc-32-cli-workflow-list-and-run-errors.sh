#!/usr/bin/env bash
# TC-32: 'brave exec workflow:*' lists workflows, rejects bad ids, and keeps run folders in the scratch home.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-32-cli-workflow-list-and-run-errors.sh [-h|--help]

TC-32: 'brave exec workflow:*' lists workflows, rejects bad ids, and keeps run folders in the scratch home.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-32-cli-workflow-list-and-run-errors"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc32-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc32-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

WF_EXT="--extension extensions/brave-http-client --extension extensions/brave-terminal --extension extensions/brave_tui --extension extensions/brave-auth --extension extensions/brave-workflows"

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

echo "INTENT: Check that workflow:list shows the bundled workflow and that workflow:run and workflow:resume reject bad ids with a clear message."
echo "EXPECTATION: workflow:list --json lists draft_summary and exits 0. workflow:run without an id exits 2. An unknown workflow exits 2 and names it. workflow:resume with an unknown run exits 2 and gives a fix hint. A run without the copilot harness exits 1, writes its run folder under the scratch home, and names the harness extension to enable."
echo

echo "SETUP: Create the evidence folder, the scratch BRAVE_HOME, and a config that moves the workflow run folder into the scratch home."
mkdir -p "$EVID/snapshots" "$BH"
printf 'extensions:\n  brave-workflows:\n    runs_dir: %s\n' "$BH/runs" >"$BH/config.yaml"
if [ -d "$EVID/snapshots" ] && [ -f "$BH/config.yaml" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders and config exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder, config, or bin/brave.sh is missing"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: List workflows as JSON."
run "01-workflow-list-json" ./bin/brave.sh exec $WF_EXT workflow:list --json
check "workflow:list exits 0" "0" "$RC"
has "list names the draft_summary workflow" "$OUT" '"id": "draft_summary"'
has "list shows the required topic input" "$OUT" '"required": ['

echo "STEP 2: Run workflow:run without a workflow id."
run "02-run-no-id" ./bin/brave.sh exec $WF_EXT workflow:run
check "missing workflow id exits 2" "2" "$RC"
has "error names the workflow_id argument" "$ERR" "workflow_id"

echo "STEP 3: Run an unknown workflow id."
run "03-run-unknown" ./bin/brave.sh exec $WF_EXT workflow:run nosuch
check "unknown workflow exits 2" "2" "$RC"
has "message names the unknown workflow" "$OUT$ERR" "unknown workflow: 'nosuch'"

echo "STEP 4: Resume an unknown run id."
run "04-resume-unknown" ./bin/brave.sh exec $WF_EXT workflow:resume nosuch
check "unknown run id exits 2" "2" "$RC"
has "message names the run id" "$OUT$ERR" "no checkpoint for run 'nosuch'"
has "message gives a fix hint" "$OUT$ERR" "fix: check the run id"

echo "STEP 5: Run draft_summary without the copilot harness extension."
run "05-run-no-harness" ./bin/brave.sh exec $WF_EXT workflow:run draft_summary
check "run without a harness exits 1" "1" "$RC"
has "message names the missing harness capability" "$OUT$ERR" "capability service is not available: 'agents.invoke.copilot'"
has "message names the extension to enable" "$OUT$ERR" "enable the brave-harness-copilot extension"
if [ -d "$BH/runs" ] && [ -n "$(ls -A "$BH/runs" 2>/dev/null)" ]; then
  echo "  [PASS] run folder is written under the scratch home"
else
  echo "  [FAIL] run folder is missing under the scratch home"
  FAILS=$((FAILS + 1))
fi
if [ -e "$REPO/.brave/workflow-runs" ] || [ -e "$REPO/Users" ]; then
  echo "  [FAIL] run folder leaked into the repository"
  FAILS=$((FAILS + 1))
else
  echo "  [PASS] no run folder leaked into the repository"
fi

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
