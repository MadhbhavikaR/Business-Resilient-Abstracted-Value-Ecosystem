#!/usr/bin/env bash
# TC-47: 'brave exec proxy:env' blocks extensions that are not whitelisted, applies the proxy to whitelisted ones, and rejects bad input.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-47-cli-brave-proxy-env.sh [-h|--help]

TC-47: 'brave exec proxy:env' blocks extensions that are not whitelisted, applies the proxy to whitelisted ones, and rejects bad input.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-47-cli-brave-proxy-env"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc47-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc47-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

PROXY_EXT="--extension extensions/brave-http-client --extension extensions/brave-auth --extension extensions/brave-proxy"
LISTS="$BH/brave-proxy/extension-lists.json"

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
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that proxy:env keeps a new extension off the proxy until it is whitelisted, then applies the proxy, and rejects bad URLs, schemes, and purposes."
echo "EXPECTATION: An installed extension that is not whitelisted gets no proxy and exits 0. A whitelisted extension gets HTTP_PROXY, HTTPS_PROXY, and ALL_PROXY set to the proxy URL, with the default NO_PROXY. --no-proxy replaces NO_PROXY. A missing proxy URL exits 2 with a fix hint. A ftp scheme exits 2. An unknown purpose exits 2."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME. No whitelist file exists yet."
mkdir -p "$EVID/snapshots" "$BH"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ] && [ ! -e "$LISTS" ]; then
  echo "  [PASS] setup folders exist, bin/brave.sh is executable, and no whitelist file exists"
else
  echo "  [FAIL] setup: the evidence folder, bin/brave.sh, or a clean scratch home is missing"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: Run proxy:env for brave-http-client with no whitelist. The extension is blacklisted by default."
run "01-blacklisted-default" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client --proxy-url http://p.example:8080
check "blacklisted proxy:env exits 0" "0" "$RC"
has "No proxy is applied." "output says no proxy is applied"

echo "STEP 2: Whitelist brave-http-client in the lists file. Run proxy:env again."
mkdir -p "$BH/brave-proxy"
printf '{"whitelist": ["brave-http-client"], "blacklist": []}' >"$LISTS"
run "02-whitelisted-env" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client --proxy-url http://p.example:8080
check "whitelisted proxy:env exits 0" "0" "$RC"
has "HTTP_PROXY=http://p.example:8080" "HTTP_PROXY is set to the proxy URL"
has "HTTPS_PROXY=http://p.example:8080" "HTTPS_PROXY is set to the proxy URL"
has "ALL_PROXY=http://p.example:8080" "ALL_PROXY is set to the proxy URL"
has "NO_PROXY=localhost,127.0.0.1" "NO_PROXY uses the default bypass list"

echo "STEP 3: Run proxy:env with --no-proxy. The bypass list is replaced."
run "03-no-proxy-override" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client --proxy-url http://p.example:8080 --no-proxy example.test
check "--no-proxy run exits 0" "0" "$RC"
has "NO_PROXY=example.test" "NO_PROXY is replaced by --no-proxy"

echo "STEP 4: Run proxy:env --json for the whitelisted extension."
run "04-json-envelope" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client --proxy-url http://p.example:8080 --json
check "--json run exits 0" "0" "$RC"
has '"command": "proxy:env"' "JSON names the proxy:env command"
has '"proxied": true' "JSON reports proxied true"

echo "STEP 5: Run proxy:env with a ftp proxy URL."
run "05-bad-scheme" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client --proxy-url ftp://p.example:21
check "bad scheme exits 2" "2" "$RC"
has "scheme 'ftp' is not allowed" "error names the rejected scheme"

echo "STEP 6: Run proxy:env with no proxy URL and no config value."
run "06-no-proxy-url" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client
check "missing proxy URL exits 2" "2" "$RC"
has "brave-proxy has no proxy URL" "error says the proxy URL is missing"

echo "STEP 7: Run proxy:env with an unknown purpose."
run "07-bad-purpose" ./bin/brave.sh exec $PROXY_EXT proxy:env --extension brave-http-client --proxy-url http://p.example:8080 --purpose bogus
check "unknown purpose exits 2" "2" "$RC"
has "invalid choice" "argparse rejects the unknown purpose"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
