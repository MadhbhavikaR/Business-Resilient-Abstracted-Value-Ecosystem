#!/usr/bin/env bash
# TC-17: 'brave extension' scaffolds, validates, and packages an extension, and it rejects a broken manifest.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-17-extension-init-validate-package.sh [-h|--help]

TC-17: 'brave extension' scaffolds, validates, and packages an extension, and it rejects a broken manifest.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-17-extension-init-validate-package"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc17-$STAMP"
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
    echo "  [FAIL] $1 (missing '$3')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check the extension scaffold, validate, and package path, and check that a broken manifest fails."
echo "EXPECTATION: init creates the folder, validate passes it, and package writes dist/<name>-<version>.zip. A manifest without entry_point and a missing path both fail with exit 1 and a fix."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$BH" "$SCRATCH/broken"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder is missing or bin/brave.sh is not executable"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: Scaffold a new extension."
run "01-init" ./bin/brave.sh extension init "$SCRATCH/my-ext"
check "init exits 0" "0" "$RC"
has "init reports files created" "$OUT" "created"
if [ -f "$SCRATCH/my-ext/extension.yaml" ]; then
  echo "  [PASS] extension.yaml exists"
else
  echo "  [FAIL] extension.yaml is missing"
  FAILS=$((FAILS + 1))
fi

echo "STEP 2: Validate the scaffold."
run "02-validate-scaffold" ./bin/brave.sh extension validate "$SCRATCH/my-ext"
check "validate exits 0" "0" "$RC"
has "validate reports valid" "$OUT" "valid:"

echo "STEP 3: Package the scaffold."
run "03-package" ./bin/brave.sh extension package "$SCRATCH/my-ext"
check "package exits 0" "0" "$RC"
if [ -f "$SCRATCH/my-ext/dist/my-ext-1.0.0.zip" ]; then
  echo "  [PASS] dist/my-ext-1.0.0.zip exists"
else
  echo "  [FAIL] dist/my-ext-1.0.0.zip is missing"
  FAILS=$((FAILS + 1))
fi

echo "STEP 4: Validate a manifest without entry_point."
printf 'name: broken\nsdk: ">=0.1,<0.2"\nversion: "0.1.0"\n' >"$SCRATCH/broken/extension.yaml"
run "04-validate-broken" ./bin/brave.sh extension validate "$SCRATCH/broken"
check "broken manifest exits 1" "1" "$RC"
has "error names entry_point" "$OUT$ERR" "entry_point"
has "error gives a fix" "$OUT$ERR" "fix:"

echo "STEP 5: Validate a path that does not exist."
run "05-validate-missing" ./bin/brave.sh extension validate "$SCRATCH/nosuch"
check "missing path exits 1" "1" "$RC"
has "error says no manifest was found" "$OUT$ERR" "no extension manifest found"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
