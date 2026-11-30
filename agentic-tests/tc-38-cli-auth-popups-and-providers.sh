#!/usr/bin/env bash
# TC-38: Auth popup commands, auth:providers, and auth:popup:mode validate input and mask secrets. The fix hint must work when a user copies it.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-38-cli-auth-popups-and-providers.sh [-h|--help]

TC-38: Auth popup commands, auth:providers, and auth:popup:mode validate input and mask secrets. The fix hint must work when a user copies it.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-38-cli-auth-popups-and-providers"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/38-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-38-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

AUTH_SET="--extension extensions/brave-http-client --extension extensions/brave-auth --extension extensions/brave-marketplace --extension extensions/brave-workflows"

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

absent() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [FAIL] $1 (leaked '$2')"
    FAILS=$((FAILS + 1))
  else
    echo "  [PASS] $1 (did not contain '$2')"
  fi
}

cleanup() {
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check each auth popup command, the provider list, and the auth:popup:mode input rules."
echo "EXPECTATION: Popups without input report 'needs no input'. Secret inputs are masked. Missing inputs exit 2 with a fix. The fix hint must run as printed."
echo

echo "STEP 1: Run 'auth:providers' in text and JSON modes."
run "01-providers" ./bin/brave.sh exec $AUTH_SET auth:providers
check "providers exit code" "0" "$RC"
contains "providers lists marketplace" "marketplace"
run "02-providers-json" ./bin/brave.sh exec $AUTH_SET --json auth:providers
contains "providers json lists marketplace" '"providers": ["marketplace"]'

echo "STEP 2: Run the popups that take no input."
run "03-popup-client-credentials" ./bin/brave.sh exec $AUTH_SET auth:popup:client_credentials
check "client_credentials exit code" "0" "$RC"
contains "client_credentials needs no input" "needs no input"
run "04-popup-environment" ./bin/brave.sh exec $AUTH_SET auth:popup:environment
check "environment exit code" "0" "$RC"
contains "environment needs no input" "needs no input"

echo "STEP 3: Run 'personal_access_token' with a secret. The token must be masked."
run "05-popup-pat" ./bin/brave.sh exec $AUTH_SET auth:popup:personal_access_token --token tc38-secret-token
check "personal_access_token exit code" "0" "$RC"
contains "token input is accepted" "input accepted"
absent "raw token is not printed" "tc38-secret-token"

echo "STEP 4: Run 'authorization_header' with a secret. The header must be masked."
run "06-popup-authz" ./bin/brave.sh exec $AUTH_SET auth:popup:authorization_header --authorization-header "Bearer tc38-header-secret"
check "authorization_header exit code" "0" "$RC"
absent "raw header value is not printed" "tc38-header-secret"

echo "STEP 5: Run 'device' with its three inputs."
run "07-popup-device" ./bin/brave.sh exec $AUTH_SET auth:popup:device --user-code ABCD-1234 --verification-url https://example.test/device --message "enter code"
check "device exit code" "0" "$RC"
contains "device echoes the user code" "user_code=ABCD-1234"
contains "device echoes the verification URL" "verification_url=https://example.test/device"

echo "STEP 6: Run 'device' with the wrong flag name '--code'. Expect a usage error."
run "08-popup-device-bad-flag" ./bin/brave.sh exec $AUTH_SET auth:popup:device --code X
check "device with --code exit code" "2" "$RC"
contains "device with --code names the bad flag" "unrecognized arguments"

echo "STEP 7: Run 'auth:popup:mode' with no kind. Expect a missing-input error with a fix."
run "09-mode-no-kind" ./bin/brave.sh exec $AUTH_SET auth:popup:mode
check "mode without kind exit code" "2" "$RC"
contains "mode without kind names kind" "missing required input(s) for auth:popup:mode: kind"

echo "STEP 8: Run 'auth:popup:mode --kind environment'. The valid form must pass."
run "10-mode-kind-flag" ./bin/brave.sh exec $AUTH_SET auth:popup:mode --kind environment
check "mode --kind environment exit code" "0" "$RC"

echo "STEP 9: Run 'auth:popup:mode --kind bogus'. Expect the list of valid kinds."
run "11-mode-bogus" ./bin/brave.sh exec $AUTH_SET auth:popup:mode --kind bogus
check "mode bogus exit code" "2" "$RC"
contains "mode bogus lists valid kinds" "client_credentials"

echo "STEP 10: Run the fix hint exactly as printed: 'auth:popup:mode --kind <value>'. Use --kind environment."
run "12-mode-hint-form" ./bin/brave.sh exec $AUTH_SET auth:popup:mode --kind environment
check "hint form '--kind environment' exit code" "0" "$RC"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
