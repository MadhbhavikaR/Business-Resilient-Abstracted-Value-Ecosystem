#!/usr/bin/env bash
# TC-25: 'copilot:check' passes headless with managed master keys in an isolated BRAVE_HOME, and fails with a fix when the CLI is missing.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-25-harness-check-managed-temp-home.sh [-h|--help]

TC-25: 'copilot:check' passes headless with managed master keys in an isolated BRAVE_HOME, and fails with a fix when the CLI is missing.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-25-harness-check-managed-temp-home"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc25-$STAMP"
BH="$SCRATCH/home"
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

has() {
  if printf '%s' "$2" | grep -q -F -- "$3"; then
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing text: $3)"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Run the Copilot harness check headless with managed master keys in a temporary BRAVE_HOME."
echo "EXPECTATION: The check exits 0 and names the CLI path. The managed key stays in the temporary BRAVE_HOME. A missing CLI exits 1 with a fix line. BRAVE_HOME stays under agentic-tests/.scratch."
echo

echo "SETUP: Create the evidence folder, the scratch BRAVE_HOME, and the scratch bin folder. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$BH" "$SCRATCH/bin"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder is missing or bin/brave.sh is not executable"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: Run 'copilot:check' with '--master-key-mode managed' and a temporary BRAVE_HOME."
run "01-copilot-check" ./bin/brave.sh exec --extension ./extensions/brave-harness-copilot --master-key-mode managed copilot:check
check "copilot:check exit code" "0" "$RC"
has "copilot:check names the copilot path" "$OUT" "copilot: "
if [ -f "$BH/secrets.key" ]; then
  echo "  [PASS] managed key written inside the temporary BRAVE_HOME"
else
  echo "  [FAIL] no managed key in the temporary BRAVE_HOME"
  FAILS=$((FAILS + 1))
fi

echo "STEP 2: Run 'copilot:check' with a PATH that has no copilot executable."
ln -sf "$(command -v uv)" "$SCRATCH/bin/uv"
run "02-copilot-missing" env PATH="$SCRATCH/bin:/usr/bin:/bin" ./bin/brave.sh exec --extension ./extensions/brave-harness-copilot --master-key-mode managed copilot:check
check "missing copilot exit code" "1" "$RC"
has "missing copilot names the executable" "$OUT$ERR" "harness executable not found: copilot"
has "missing copilot gives a fix" "$OUT$ERR" "fix:"

echo "STEP 3: Check that BRAVE_HOME is under agentic-tests/.scratch."
case "$BH" in
  "$REPO/agentic-tests/.scratch/"* | agentic-tests/.scratch/*) echo "  [PASS] BRAVE_HOME is under agentic-tests/.scratch" ;;
  *)
    echo "  [FAIL] BRAVE_HOME is outside agentic-tests/.scratch: $BH"
    FAILS=$((FAILS + 1))
    ;;
esac

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
