#!/usr/bin/env bash
# TC-29: In the real TUI, /session:new, /session:current, /session:switch, and /session:rename work on the happy path.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-29-tui-session-new-switch-rename.sh [-h|--help]

TC-29: In the real TUI, /session:new, /session:current, /session:switch, and /session:rename work on the happy path.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-29-tui-session-new-switch-rename"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
cd "$REPO" || exit 1
SCRATCH="agentic-tests/.scratch/tc29-$STAMP"
SESSION="agtc29$STAMP"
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

echo "INTENT: Create, inspect, switch, and rename sessions in the real TUI with the /session:* commands."
echo "EXPECTATION: Each command prints its success line. /session:current names the active session after each switch. The rename replaces the name."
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

echo "STEP 3: Run '/session:current'. The TUI starts with an active session, so it must name one."
send "/session:current"
hd pane wait-output "$PANE" --match "active session:" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "01-current-start"
check "current names the startup session" "active session: session-" "$EVID/snapshots/01-current-start.txt"

echo "STEP 4: Create 'alpha' with '/session:new'. The footer shows only the last reply, so check it now."
send "/session:new alpha"
hd pane wait-output "$PANE" --match "started session alpha" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "02-new-alpha"
check "new prints 'started session alpha'" "started session alpha" "$EVID/snapshots/02-new-alpha.txt"

echo "STEP 5: Create 'beta' with '/session:new'. 'beta' becomes the active session."
send "/session:new beta"
hd pane wait-output "$PANE" --match "started session beta" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "03-new-beta"
check "new prints 'started session beta'" "started session beta" "$EVID/snapshots/03-new-beta.txt"

echo "STEP 6: Switch to 'alpha' and check the reply, then check that 'alpha' is active."
send "/session:switch alpha"
hd pane wait-output "$PANE" --match "switched to session" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "04-switch"
check "switch prints 'switched to session'" "switched to session" "$EVID/snapshots/04-switch.txt"
send "/session:current"
hd pane wait-output "$PANE" --match "active session: alpha" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "05-current-alpha"
check "current reports alpha after switch" "active session: alpha" "$EVID/snapshots/05-current-alpha.txt"

echo "STEP 7: Rename 'alpha' to 'renamed'. Check the reply, then check the new name."
send "/session:rename alpha renamed"
hd pane wait-output "$PANE" --match "renamed session to" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "06-rename"
check "rename prints 'renamed session to'" "renamed session to renamed" "$EVID/snapshots/06-rename.txt"
send "/session:current"
hd pane wait-output "$PANE" --match "active session: renamed" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "07-current-renamed"
check "current reports the new name" "active session: renamed" "$EVID/snapshots/07-current-renamed.txt"

echo
echo "END: Capture the final screen."
snap "08-end"

if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
