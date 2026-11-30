#!/usr/bin/env bash
# __TC_NUM__: __INTENT_ONE_LINE__
set -uo pipefail

TC_NAME="__TC_NAME__"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
cd "$REPO" || exit 1
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="agentic-tests/.scratch/__TC_NUM__-$STAMP"
SESSION="agtc__TC_NUM_RAW__$STAMP"
BH="$SCRATCH/home"
HERDR_UNSET="-u HERDR_ENV -u HERDR_PANE_ID -u HERDR_TAB_ID -u HERDR_WORKSPACE_ID -u HERDR_SOCKET_PATH -u HERDR_BIN_PATH"
HERDR_XDG="XDG_CONFIG_HOME=$SCRATCH/xdg"
FAILS=0
PANE=""

mkdir -p "$EVID/snapshots" "$SCRATCH" "$BH"
# The TUI state root comes from extensions.brave_tui.home_root, not from BRAVE_HOME. Point it into the scratch home so ~/.brave stays untouched.
printf 'extensions:\n  brave_tui:\n    home_root: %s\n' "$REPO/$BH/tui" > "$BH/config.yaml"
LOG="$EVID/commands.log"

hd() {
  echo "\$ herdr --session $SESSION $*" >>"$LOG"
  env $HERDR_UNSET $HERDR_XDG herdr --session "$SESSION" "$@"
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
  env $HERDR_UNSET $HERDR_XDG herdr --session "$SESSION" session stop "$SESSION" >/dev/null 2>&1
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: __INTENT__"
echo "EXPECTATION: __EXPECTATION__"
echo

echo "STEP 1: Start an isolated herdr server and open a workspace."
echo "\$ herdr --session $SESSION server" >>"$LOG"
env $HERDR_UNSET $HERDR_XDG herdr --session "$SESSION" server </dev/null >"$SCRATCH/server.out" 2>&1 &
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

echo "STEP 3: Type '__COMMAND__' and press Enter."
hd pane send-text "$PANE" "__COMMAND__"
hd pane send-keys "$PANE" Enter
hd pane wait-output "$PANE" --match "__WAIT_TEXT__" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "01-__SNAPSHOT_NAME__"

echo "STEP 4: Check the message."
check "__CHECK_LABEL__" "__EXPECTED_TEXT__" "$EVID/snapshots/01-__SNAPSHOT_NAME__.txt"

echo "STEP 5: Capture the end state."
snap "02-end"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
