#!/usr/bin/env bash
# TC-41: In the real TUI, the /tui:* aliases and the logs, notifications, session, extension, and help views open with their documented content.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-41-tui-alias-and-view-commands.sh [-h|--help]

TC-41: In the real TUI, the /tui:* aliases and the logs, notifications, session, extension, and help views open with their documented content.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-41-tui-alias-and-view-commands"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
cd "$REPO" || exit 1
SCRATCH="agentic-tests/.scratch/tc41-$STAMP"
SESSION="agtc41$STAMP"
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

# Close any open panel with Escape, then run the command.
send() {
  hd pane send-keys "$PANE" Escape
  sleep 1
  hd pane send-text "$PANE" "$1"
  hd pane send-keys "$PANE" Enter
}

cleanup() {
  echo "CLEANUP: Stop the herdr session and remove the scratch folder. Keep the evidence folder."
  env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" session stop "$SESSION" >/dev/null 2>&1
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Run the /tui:* aliases and the logs, notifications, session, extension, and help views in the real TUI."
echo "EXPECTATION: '/tui:status' reports a healthy runtime. '/tui:logs' lists runtime activity. '/notifications' opens the empty Notification Center. '/session:list' lists the startup session. '/extensions:list' lists the framework and installed extensions. '/tui:help' explains the engine."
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

echo "STEP 3: Run '/tui:status'. It must report a healthy runtime."
send "/tui:status"
hd pane wait-output "$PANE" --match "runtime healthy" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "01-tui-status"
check "/tui:status reports a healthy runtime" "runtime healthy" "$EVID/snapshots/01-tui-status.txt"

echo "STEP 4: Run '/tui:logs'. It must list runtime activity."
send "/tui:logs"
hd pane wait-output "$PANE" --match "runtime activity" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "02-tui-logs"
check "/tui:logs lists runtime activity" "runtime activity" "$EVID/snapshots/02-tui-logs.txt"

echo "STEP 5: Run '/notifications'. It must open the Notification Center with an empty list."
send "/notifications"
hd pane wait-output "$PANE" --match "Notification Center" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "03-notifications"
check "/notifications opens the Notification Center" "Notification Center" "$EVID/snapshots/03-notifications.txt"
check "/notifications shows the empty state" "No notifications" "$EVID/snapshots/03-notifications.txt"

echo "STEP 6: Run '/session:list'. It must list the startup session."
send "/session:list"
hd pane wait-output "$PANE" --match "session-" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "04-session-list"
check "/session:list shows the startup session" "session-" "$EVID/snapshots/04-session-list.txt"

echo "STEP 7: Run '/extensions:list'. It must list the framework and the installed extensions."
send "/extensions:list"
hd pane wait-output "$PANE" --match "Framework-wide settings" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "05-extensions-list"
check "/extensions:list shows the framework entry" "Framework-wide settings" "$EVID/snapshots/05-extensions-list.txt"
check "/extensions:list shows the brave-http-client extension" "brave-http-client" "$EVID/snapshots/05-extensions-list.txt"

echo "STEP 8: Run '/tui:help'. It must explain the engine."
send "/tui:help"
hd pane wait-output "$PANE" --match "Engine discovers extensions" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "06-tui-help"
check "/tui:help explains the engine" "Engine discovers extensions" "$EVID/snapshots/06-tui-help.txt"

echo "STEP 9: Capture the end state."
snap "07-end"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
