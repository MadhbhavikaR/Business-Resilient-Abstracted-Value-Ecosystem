#!/usr/bin/env bash
# TC-48: 'brave exec proxy:preflight' reaches a local target through an auth provider and reports the HTTP status or a clear failure.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-48-cli-brave-proxy-preflight.sh [-h|--help]

TC-48: 'brave exec proxy:preflight' reaches a local target through an auth provider and reports the HTTP status or a clear failure.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-48-cli-brave-proxy-preflight"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc48-$STAMP"
BH="$SCRATCH/home"
SITE="$SCRATCH/site"
PORT=$((20000 + RANDOM % 20000))
SERVER_PID=""
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc48-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
# A fake token for the 'environment' auth type. It is not a real credential.
export TC48_PROXY_TOKEN="tc48-fake-token-$STAMP"
cd "$REPO" || exit 1

PREFLIGHT_EXT="--extension extensions/brave-http-client --extension extensions/brave-auth --extension extensions/brave-proxy"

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
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$1"; then
    echo "  [PASS] $2"
  else
    echo "  [FAIL] $2 (missing '$1')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  if [ -n "$SERVER_PID" ]; then
    kill "$SERVER_PID" 2>/dev/null
  fi
  echo "CLEANUP: Stop the local server and remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that proxy:preflight reaches a local target through the 'lab' auth provider and reports the HTTP status, and that it rejects an unknown provider."
echo "EXPECTATION: With a valid provider and a reachable target, proxy:preflight prints 'lab responded with HTTP 200' and exits 0. A target that returns 404 exits 1. An unknown provider exits 2 and lists the configured providers."
echo

echo "SETUP: Create the scratch home, a site with one file, and a config for an 'environment' auth provider that points brave-http-client at a local server."
mkdir -p "$EVID/snapshots" "$BH" "$SITE"
echo ok >"$SITE/probe.txt"
printf 'extensions:\n  brave-http-client:\n    base_url: http://127.0.0.1:%s\n  brave-auth:\n    providers:\n      lab:\n        default: pre\n        env:\n          pre:\n            auth_type: environment\n            token_env: TC48_PROXY_TOKEN\n' "$PORT" >"$BH/config.yaml"
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$SITE" >"$EVID/server.log" 2>&1 &
SERVER_PID=$!
READY=0
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -s -o /dev/null "http://127.0.0.1:$PORT/probe.txt"; then
    READY=1
    break
  fi
  sleep 0.5
done
if [ -f "$BH/config.yaml" ] && [ "$READY" -eq 1 ]; then
  echo "  [PASS] setup config exists and the local server answers on port $PORT"
else
  echo "  [FAIL] setup: the config is missing or the local server did not start on port $PORT"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: Run proxy:preflight for the 'lab' provider against an existing file."
run "01-preflight-ok" ./bin/brave.sh exec $PREFLIGHT_EXT proxy:preflight lab --extension brave-http-client --probe-target probe.txt
check "preflight with a reachable target exits 0" "0" "$RC"
has "lab responded with HTTP 200" "output reports HTTP 200 from the provider"

echo "STEP 2: Run proxy:preflight for the 'lab' provider against a missing file."
run "02-preflight-404" ./bin/brave.sh exec $PREFLIGHT_EXT proxy:preflight lab --extension brave-http-client --probe-target missing.txt
check "preflight with a 404 target exits 1" "1" "$RC"
has "command proxy:preflight failed" "output reports that the command failed"

echo "STEP 3: Run proxy:preflight for an unknown provider."
run "03-unknown-provider" ./bin/brave.sh exec $PREFLIGHT_EXT proxy:preflight nosuch --extension brave-http-client
check "unknown provider exits 2" "2" "$RC"
has "provider 'nosuch' is not configured" "error names the unknown provider"
has "use one of ['lab', 'marketplace']" "error lists the configured providers"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
