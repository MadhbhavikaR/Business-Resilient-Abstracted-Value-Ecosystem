#!/usr/bin/env bash
# TC-50: In the real TUI, each '!' command adds its own box to the bottom panel in order, and each box shows a copy control.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-50-tui-bottom-panel-append-and-copy.sh [-h|--help]

TC-50: In the real TUI, two '!' commands add two boxes to the bottom panel, oldest first.
Each box shows the '⧉ copy' control above it.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-50-tui-bottom-panel-append-and-copy"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
cd "$REPO" || exit 1
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="agentic-tests/.scratch/tc50-$STAMP"
SESSION="agtc50$STAMP"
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

# Poll the pane until the text appears in the snapshot. Return 1 after 30 seconds.
wait_for() {
  local name="$1" text="$2"
  for _ in $(seq 1 30); do
    snap "$name"
    grep -q -F -- "$text" "$EVID/snapshots/$name.txt" && return 0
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

# Print the line number of the last line that contains the text. Print nothing when it is absent.
line_of() {
  grep -n -F -- "$1" "$2" | tail -1 | cut -d: -f1
}

cleanup() {
  echo "CLEANUP: Stop the herdr session and remove the scratch folder and herdr session files. Keep the evidence folder."
  env $HERDR_UNSET XDG_CONFIG_HOME="$SCRATCH/xdg" herdr --session "$SESSION" session stop "$SESSION" >/dev/null 2>&1
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that each '!' command adds its own bottom panel box, oldest first, and that each box has a copy control."
echo "EXPECTATION: The output 'first-ok50a' appears above 'second-ok50b'. The panel shows the '⧉ copy' control."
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

echo "STEP 3: Type the first '!' command and press Enter."
hd pane send-text "$PANE" "!printf 'first-%s\\n' ok50a"
hd pane send-keys "$PANE" Enter
if ! wait_for "01-first-box" "first-ok50a"; then
  echo "  [FAIL] the first output never reached the panel"
  FAILS=$((FAILS + 1))
fi

echo "STEP 4: Clear the command center, then type the second '!' command and press Enter."
# A '!' command leaves its output in the command center. Ctrl+U clears it, so the next text does not append to it.
hd pane send-keys "$PANE" ctrl+u
sleep 1
hd pane send-text "$PANE" "!printf 'second-%s\\n' ok50b"
hd pane send-keys "$PANE" Enter
if ! wait_for "02-two-boxes" "second-ok50b"; then
  echo "  [FAIL] the second output never reached the panel"
  FAILS=$((FAILS + 1))
fi
snap "02-two-boxes"

echo "STEP 5: Check the two boxes."
check "first box shows its output" "first-ok50a" "$EVID/snapshots/02-two-boxes.txt"
check "second box shows its output" "second-ok50b" "$EVID/snapshots/02-two-boxes.txt"
FIRST_LINE="$(line_of "first-ok50a" "$EVID/snapshots/02-two-boxes.txt")"
SECOND_LINE="$(line_of "second-ok50b" "$EVID/snapshots/02-two-boxes.txt")"
if [ -n "$FIRST_LINE" ] && [ -n "$SECOND_LINE" ] && [ "$FIRST_LINE" -lt "$SECOND_LINE" ]; then
  echo "  [PASS] the first box is above the second box (line $FIRST_LINE < $SECOND_LINE)"
else
  echo "  [FAIL] the first box is not above the second box (lines '$FIRST_LINE', '$SECOND_LINE')"
  FAILS=$((FAILS + 1))
fi
check "a box shows the copy control" "⧉ copy" "$EVID/snapshots/02-two-boxes.txt"

echo "STEP 6: Capture the end state."
snap "03-end"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
