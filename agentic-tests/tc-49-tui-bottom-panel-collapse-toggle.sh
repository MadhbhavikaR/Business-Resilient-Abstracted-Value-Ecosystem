#!/usr/bin/env bash
# TC-49: In the real TUI, long '!' output collapses to its last lines in the bottom panel. Ctrl+O expands and collapses it.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-49-tui-bottom-panel-collapse-toggle.sh [-h|--help]

TC-49: In the real TUI, '!' output of 15 lines collapses to its last 10 lines in the bottom panel.
Ctrl+O expands the newest box, and a second Ctrl+O collapses it again.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-49-tui-bottom-panel-collapse-toggle"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
cd "$REPO" || exit 1
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="agentic-tests/.scratch/tc49-$STAMP"
SESSION="agtc49$STAMP"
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

# Poll the pane until the text appears (or disappears) in the snapshot. Return 1 after 30 seconds.
wait_for() {
  local name="$1" text="$2" want="$3"
  for _ in $(seq 1 30); do
    snap "$name"
    if grep -q -F -- "$text" "$EVID/snapshots/$name.txt"; then
      [ "$want" = "present" ] && return 0
    else
      [ "$want" = "absent" ] && return 0
    fi
    sleep 1
  done
  return 1
}

check() {
  if grep -q -F -- "$2" "$3"; then
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing text: $2)"
    FAILS=$((FAILS + 1))
  fi
}

check_absent() {
  if grep -q -F -- "$2" "$3"; then
    echo "  [FAIL] $1 (unexpected text: $2)"
    FAILS=$((FAILS + 1))
  else
    echo "  [PASS] $1"
  fi
}

cleanup() {
  echo "CLEANUP: Stop the herdr session and remove the scratch folder and herdr session files. Keep the evidence folder."
  env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" session stop "$SESSION" >/dev/null 2>&1
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that the bottom panel collapses long output and that Ctrl+O toggles the full output."
echo "EXPECTATION: 15 lines show the last 10 lines and the hint '5 earlier lines hidden'. Ctrl+O shows all lines. A second Ctrl+O hides them again."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME."
mkdir -p "$EVID/snapshots" "$SCRATCH" "$BH"
# The TUI state root comes from extensions.brave_tui.home_root, not from BRAVE_HOME. Point it into the scratch home.
printf 'extensions:\n  brave_tui:\n    home_root: %s\n' "$REPO/$BH/tui" > "$BH/config.yaml"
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

echo "STEP 3: Type a command that prints 15 lines, and press Enter."
hd pane send-text "$PANE" "!printf 'row-%02d\\n' \$(seq 1 15)"
hd pane send-keys "$PANE" Enter
if ! wait_for "row-15" "row-15" present; then
  echo "  [FAIL] the 15-line output never reached the panel"
  FAILS=$((FAILS + 1))
fi
snap "01-collapsed"

echo "STEP 4: Check the collapsed box."
check "collapsed box shows the hidden-lines hint" "5 earlier lines hidden" "$EVID/snapshots/01-collapsed.txt"
check "collapsed box shows the newest line" "row-15" "$EVID/snapshots/01-collapsed.txt"
check "collapsed box shows the first preview line" "row-06" "$EVID/snapshots/01-collapsed.txt"
check_absent "collapsed box hides line 3" "row-03" "$EVID/snapshots/01-collapsed.txt"

echo "STEP 5: Press Ctrl+O to expand the newest box."
hd pane send-keys "$PANE" ctrl+o
if ! wait_for "5 earlier lines hidden" "5 earlier lines hidden" absent; then
  echo "  [FAIL] the hidden-lines hint did not go away after Ctrl+O"
  FAILS=$((FAILS + 1))
fi
snap "02-expanded"

echo "STEP 6: Check the expanded box."
check_absent "expanded box has no hidden-lines hint" "5 earlier lines hidden" "$EVID/snapshots/02-expanded.txt"
check "expanded box shows line 3" "row-03" "$EVID/snapshots/02-expanded.txt"
check "expanded box shows the newest line" "row-15" "$EVID/snapshots/02-expanded.txt"

echo "STEP 7: Press Ctrl+O again to collapse the box."
hd pane send-keys "$PANE" ctrl+o
if ! wait_for "5 earlier lines hidden" "5 earlier lines hidden" present; then
  echo "  [FAIL] the hidden-lines hint did not come back after the second Ctrl+O"
  FAILS=$((FAILS + 1))
fi
snap "03-collapsed-again"

echo "STEP 8: Check the collapsed box again."
check "box collapses again" "5 earlier lines hidden" "$EVID/snapshots/03-collapsed-again.txt"
check_absent "collapsed box hides line 3 again" "row-03" "$EVID/snapshots/03-collapsed-again.txt"

echo "STEP 9: Capture the end state."
snap "04-end"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
