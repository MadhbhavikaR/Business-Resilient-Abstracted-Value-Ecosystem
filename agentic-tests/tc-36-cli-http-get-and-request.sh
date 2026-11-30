#!/usr/bin/env bash
# TC-36: The http:get and http:request commands return the response body, status, and exit code from a real local server.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-36-cli-http-get-and-request.sh [-h|--help]

TC-36: The http:get and http:request commands return the response body, status, and exit code from a real local server.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-36-cli-http-get-and-request"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/36-$STAMP"
BH="$SCRATCH/home"
SITE="$SCRATCH/site"
FAILS=0
RC=0
OUT=""
ERR=""
SRV_PID=""

mkdir -p "$EVID/snapshots" "$BH" "$SITE"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-36-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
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

contains() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [PASS] $1 (found '$2')"
  else
    echo "  [FAIL] $1 (missing '$2')"
    FAILS=$((FAILS + 1))
  fi
}

cleanup() {
  if [ -n "$SRV_PID" ]; then
    kill "$SRV_PID" 2>/dev/null
  fi
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that http:get and http:request call a real server, return the status and body, and map HTTP errors to exit codes."
echo "EXPECTATION: GET of an existing file returns status 200 and the file body, exit 0. A missing file returns 404 and exit 1. A method outside GET/POST/PUT/PATCH/DELETE exits 2."
echo

PORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
echo "hello-from-tc36" >"$SITE/index.txt"
cat >"$SCRATCH/cfg.yaml" <<EOF
extensions:
  brave-http-client:
    base_url: http://127.0.0.1:$PORT
EOF

echo "SETUP: Start a local static server on port $PORT that serves the scratch site folder."
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$SITE" >"$EVID/server.log" 2>&1 &
SRV_PID=$!
sleep 2

HC="--extension extensions/brave-http-client --config $SCRATCH/cfg.yaml"

echo "STEP 1: Run 'http:get index.txt' in text mode."
run "01-get-text" ./bin/brave.sh exec $HC http:get index.txt
check "GET existing file exit code" "0" "$RC"
contains "GET text output contains the file body" "hello-from-tc36"

echo "STEP 2: Run 'http:get index.txt' with --json and check status and body."
run "02-get-json" ./bin/brave.sh exec $HC --json http:get index.txt
check "GET json exit code" "0" "$RC"
contains "GET json reports status 200" '"status": 200'
contains "GET json reports the body" "hello-from-tc36"

echo "STEP 3: Run 'http:get missing.txt' and expect a 404 with exit 1."
run "03-get-404" ./bin/brave.sh exec $HC --json http:get missing.txt
check "GET missing file exit code" "1" "$RC"
contains "GET missing file reports status 404" '"status": 404'

echo "STEP 4: Run 'http:request GET index.txt' and check the body."
run "04-request-get" ./bin/brave.sh exec $HC http:request GET index.txt
check "request GET exit code" "0" "$RC"
contains "request GET returns the body" "hello-from-tc36"

echo "STEP 5: Run 'http:request POST' with a JSON body. The Python static server answers 501."
run "05-request-post" ./bin/brave.sh exec $HC --json http:request POST index.txt --body '{"a":1}' --content-type application/json
check "request POST exit code (static server rejects POST)" "1" "$RC"
contains "request POST reports status 501" '"status": 501'

echo "STEP 6: Run 'http:request TRACE' with a method outside the allowed list."
run "06-request-bad-method" ./bin/brave.sh exec $HC http:request TRACE index.txt
check "bad method exit code" "2" "$RC"
contains "bad method names the allowed choices" "GET"

echo "STEP 7: Run 'http:get' with no path."
run "07-get-no-path" ./bin/brave.sh exec $HC http:get
check "get without path exit code" "2" "$RC"
contains "get without path names path" "path"

echo "STEP 8: Stop the local server and run 'http:get' again. The request must fail."
kill "$SRV_PID" 2>/dev/null
SRV_PID=""
sleep 1
run "08-get-server-down" ./bin/brave.sh exec $HC --json http:get index.txt
if [ "$RC" -ne 0 ]; then
  echo "  [PASS] GET with server down exits non-zero (got '$RC')"
else
  echo "  [FAIL] GET with server down exits 0"
  FAILS=$((FAILS + 1))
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
