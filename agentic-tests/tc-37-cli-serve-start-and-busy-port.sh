#!/usr/bin/env bash
# TC-37: 'serve' starts a web server that answers HTTP, and a busy port fails with a clear error and no traceback.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-37-cli-serve-start-and-busy-port.sh [-h|--help]

TC-37: 'serve' starts a web server that answers HTTP, and a busy port fails with a clear error and no traceback.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-37-cli-serve-start-and-busy-port"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/37-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""
SERVE_PID=""
BUSY_PID=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-37-key-$STAMP"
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

free_port() {
  python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

listener_pids() {
  lsof -tiTCP:"$1" -sTCP:LISTEN 2>/dev/null
}

stop_port() {
  local pid
  for pid in $(listener_pids "$1"); do
    kill "$pid" 2>/dev/null
  done
}

cleanup() {
  if [ -n "$SERVE_PID" ]; then
    kill "$SERVE_PID" 2>/dev/null
  fi
  if [ -n "$BUSY_PID" ]; then
    kill "$BUSY_PID" 2>/dev/null
  fi
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that 'serve' starts a web server, and that a port already in use fails with a clear message and no traceback."
echo "EXPECTATION: The root URL returns HTTP 200 while serve runs. A busy port exits non-zero, names the port, gives a fix, and prints no traceback."
echo

PORT="$(free_port)"
BUSY="$(free_port)"

echo "STEP 1: Start 'serve' on port $PORT in the background."
./bin/brave.sh serve --host 127.0.0.1 --port "$PORT" -- extensions/brave_tui >"$EVID/serve-start.log" 2>&1 &
SERVE_PID=$!
printf '$ ./bin/brave.sh serve --host 127.0.0.1 --port %s -- extensions/brave_tui\n' "$PORT" | redact_paths >>"$LOG"

echo "STEP 2: Wait until the root URL answers, up to 60 seconds."
CODE="000"
for _ in $(seq 1 60); do
  CODE="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 "http://127.0.0.1:$PORT/" || true)"
  if [ "$CODE" = "200" ]; then
    break
  fi
  sleep 1
done
printf 'http_code=%s\n' "$CODE" >"$EVID/snapshots/02-root-http.txt"
check_code="$CODE"
if [ "$check_code" = "200" ]; then
  echo "  [PASS] root URL returns HTTP 200 (got '$check_code')"
else
  echo "  [FAIL] root URL returns HTTP 200 (expected '200', got '$check_code')"
  FAILS=$((FAILS + 1))
fi

echo "STEP 3: Stop the serve process by its listening PID."
stop_port "$PORT"
sleep 2
AFTER="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 "http://127.0.0.1:$PORT/" || true)"
if [ "$AFTER" != "200" ]; then
  echo "  [PASS] port $PORT stops answering after stop (got '$AFTER')"
else
  echo "  [FAIL] port $PORT still answers after stop"
  FAILS=$((FAILS + 1))
fi
SERVE_PID=""

echo "STEP 4: Occupy port $BUSY with a static server, then start 'serve' on the same port."
python3 -m http.server "$BUSY" --bind 127.0.0.1 --directory "$SCRATCH" >"$EVID/busy-server.log" 2>&1 &
BUSY_PID=$!
sleep 2
run "04-serve-busy-port" ./bin/brave.sh serve --host 127.0.0.1 --port "$BUSY" -- extensions/brave_tui
echo "STEP 5: Check the busy-port exit code and the message."
if [ "$RC" -ne 0 ]; then
  echo "  [PASS] busy port exits non-zero (got '$RC')"
else
  echo "  [FAIL] busy port exits 0"
  FAILS=$((FAILS + 1))
fi
if printf '%s' "$OUT$ERR" | grep -q -F -- "$BUSY"; then
  echo "  [PASS] busy-port output names the port $BUSY"
else
  echo "  [FAIL] busy-port output does not name the port $BUSY"
  FAILS=$((FAILS + 1))
fi
echo "STEP 6: Check that the busy-port output has no traceback and gives a fix line."
if printf '%s' "$OUT$ERR" | grep -q -F "Traceback"; then
  echo "  [FAIL] busy-port output prints a Python traceback instead of a clear error"
  FAILS=$((FAILS + 1))
else
  echo "  [PASS] busy-port output prints no traceback"
fi
if printf '%s' "$OUT$ERR" | grep -q -F "fix:"; then
  echo "  [PASS] busy-port output gives a fix line"
else
  echo "  [FAIL] busy-port output gives no fix line"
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
