#!/usr/bin/env bash
# TC-13: /session:delete without the confirm word is refused in the real TUI, and the session survives.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-13-tui-session-delete-requires-confirm.sh [-h|--help]

TC-13: /session:delete without the confirm word is refused in the real TUI, and the session survives.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-13-tui-session-delete-requires-confirm"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
cd "$REPO" || exit 1
SCRATCH="agentic-tests/.scratch/tc13-$STAMP"
SESSION="agtc13$STAMP"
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

cleanup() {
  echo "CLEANUP: Stop the herdr session and remove the scratch folder and herdr session files. Keep the evidence folder."
  env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" session stop "$SESSION" >/dev/null 2>&1
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Create a session in the TUI, then run '/session:delete' without the confirm word."
echo "EXPECTATION: The TUI prints the usage line 'usage: /session:delete <ref> confirm'. The session still lists after the refused delete."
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

echo "STEP 3: Create a session named 'keepme' in the TUI."
hd pane send-text "$PANE" "/session:new keepme"
hd pane send-keys "$PANE" Enter
hd pane wait-output "$PANE" --match "keepme" --timeout 30000 >/dev/null 2>&1
sleep 1

snap "01-session-new"

echo "STEP 4: Run '/session:delete keepme' without the confirm word."
hd pane send-text "$PANE" "/session:delete keepme"
hd pane send-keys "$PANE" Enter
hd pane wait-output "$PANE" --match "usage: /session:delete" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "02-delete-no-confirm"
check "TUI shows the delete usage line" "usage: /session:delete" "$EVID/snapshots/02-delete-no-confirm.txt"
if grep -q -F -- "deleted session" "$EVID/snapshots/02-delete-no-confirm.txt"; then
  echo "  [FAIL] TUI reported a delete without confirm"
  FAILS=$((FAILS + 1))
else
  echo "  [PASS] TUI does not report a deleted session"
fi

echo "STEP 5: List sessions and check that 'keepme' still exists."
hd pane send-text "$PANE" "/session:list"
hd pane send-keys "$PANE" Enter
hd pane wait-output "$PANE" --match "session list open" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "03-session-list"
check "keepme still lists after refused delete" "keepme" "$EVID/snapshots/03-session-list.txt"


echo
echo "END: Capture the final screen."
snap "04-end"

if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
