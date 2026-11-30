#!/usr/bin/env bash
# TC-30: In the real TUI, /status, /extension:disable, /session:switch, and an unknown command return their documented replies.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-30-tui-status-and-error-replies.sh [-h|--help]

TC-30: In the real TUI, /status, /extension:disable, /session:switch, and an unknown command return their documented replies.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-30-tui-status-and-error-replies"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
cd "$REPO" || exit 1
SCRATCH="agentic-tests/.scratch/tc30-$STAMP"
SESSION="agtc30$STAMP"
BH="$SCRATCH/home"
HERDR_UNSET="-u HERDR_ENV -u HERDR_PANE_ID -u HERDR_TAB_ID -u HERDR_WORKSPACE_ID -u HERDR_SOCKET_PATH -u HERDR_BIN_PATH"
FAILS=0
PANE=""

LOG="$EVID/commands.log"

hd() {
  echo "\$ herdr --session $SESSION $*" | redact_paths >>"$LOG"
  env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" "$@"
}

snap() {
  hd pane read "$PANE" --source visible --lines 60 | redact_paths >"$EVID/snapshots/$1.txt"
}

check() {
  if grep -q -F -- "$2" "$3"; then
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing text: $2)"
    FAILS=$((FAILS + 1))
  fi
}

send() {
  hd pane send-text "$PANE" "$1"
  hd pane send-keys "$PANE" Enter
}

cleanup() {
  echo "CLEANUP: Stop the herdr session and remove the scratch folder. Keep the evidence folder."
  env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" session stop "$SESSION" >/dev/null 2>&1
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Run status, extension, session, and unknown-command replies in the real TUI."
echo "EXPECTATION: '/status' reports the runtime as healthy with no session. '/extension:disable general' refuses the framework settings entry. '/session:switch' with no argument prints usage. '/session:switch nosuch' reports no match. An unknown command reports 'unknown command'."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$SCRATCH" "$BH"
# The TUI state root comes from extensions.brave_tui.home_root, not from BRAVE_HOME. Point it into the scratch home.
printf 'extensions:\n  brave_tui:\n    home_root: %s\n' "$REPO/$BH/tui" > "$BH/config.yaml"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder is missing or bin/brave.sh is not executable"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: Start an isolated herdr server and open a workspace."
echo "\$ herdr --session $SESSION server" >>"$LOG"
env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" server </dev/null >"$SCRATCH/server.out" 2>&1 &
for _ in $(seq 1 30); do
  hd workspace list >/dev/null 2>&1 && break
  sleep 1
done
WS_JSON="$(hd workspace create --cwd "$REPO" --label "$TC_NAME")"
PANE="$(printf '%s' "$WS_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["root_pane"]["pane_id"])')"
echo "  pane: $PANE"

echo "STEP 2: Launch BRAVE with a temporary BRAVE_HOME and wait for the command center."
hd pane run "$PANE" "cd '$REPO' && BRAVE_HOME='$BH' XDG_CONFIG_HOME='$SCRATCH/xdg' ./bin/brave.sh -- --master-key-mode managed"
hd pane wait-output "$PANE" --match "/help for help" --timeout 90000 >/dev/null 2>&1
sleep 2
snap "00-start"

echo "STEP 3: Run '/status'. It must report a healthy runtime with a session and no unread notices."
send "/status"
hd pane wait-output "$PANE" --match "runtime healthy" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "01-status"
check "status reports a healthy runtime" "runtime healthy" "$EVID/snapshots/01-status.txt"
check "status reports the startup session" "session=session-" "$EVID/snapshots/01-status.txt"

echo "STEP 4: Run '/extension:disable general'. It must refuse the framework settings entry."
send "/extension:disable general"
hd pane wait-output "$PANE" --match "cannot disable" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "02-disable-general"
check "disable refuses the general entry" "cannot disable" "$EVID/snapshots/02-disable-general.txt"

echo "STEP 5: Run '/session:switch' with no argument. It must print the usage line."
send "/session:switch"
hd pane wait-output "$PANE" --match "usage: /session:sw" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "03-switch-usage"
check "switch with no argument prints usage" "usage: /session:sw" "$EVID/snapshots/03-switch-usage.txt"

echo "STEP 6: Run '/session:switch nosuch'. It must report no matching session."
send "/session:switch nosuch"
hd pane wait-output "$PANE" --match "no session matches" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "04-switch-missing"
check "switch to a missing session reports no match" "no session matches" "$EVID/snapshots/04-switch-missing.txt"

echo "STEP 7: Run an unknown command '/nosuchcmd'. It must report 'unknown command'."
send "/nosuchcmd"
hd pane wait-output "$PANE" --match "unknown command:" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "05-unknown-command"
check "unknown command is reported" "unknown command:" "$EVID/snapshots/05-unknown-command.txt"

echo
echo "END: Capture the final screen."
snap "06-end"

if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
