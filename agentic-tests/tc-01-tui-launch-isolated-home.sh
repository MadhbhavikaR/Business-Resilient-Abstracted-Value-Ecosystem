#!/usr/bin/env bash
# TC-01: The BRAVE TUI starts in herdr and writes only into a temporary BRAVE_HOME.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-01-tui-launch-isolated-home.sh [-h|--help]

TC-01: The BRAVE TUI starts in herdr and writes only into a temporary BRAVE_HOME.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-01-tui-launch-isolated-home"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
cd "$REPO" || exit 1
SCRATCH="agentic-tests/.scratch/tc01-$STAMP"
SESSION="agtc01$STAMP"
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

echo "INTENT: Start the real BRAVE TUI inside herdr with a temporary BRAVE_HOME."
echo "EXPECTATION: The TUI shows its banner and command center. BRAVE writes secrets.key and sessions/ into the temporary BRAVE_HOME only."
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

echo "STEP 2: Launch BRAVE with BRAVE_HOME=$BH in managed master-key mode."
hd pane run "$PANE" "cd '$REPO' && BRAVE_HOME='$BH' XDG_CONFIG_HOME='$SCRATCH/xdg' ./bin/brave.sh -- --master-key-mode managed"
hd pane wait-output "$PANE" --match "/help for help" --timeout 90000 >/dev/null 2>&1
sleep 2
snap "00-start"

echo "STEP 3: Check the TUI screen."
check "banner shows the BRAVE name" "Business Resilient Abstracted Value Ecosystem" "$EVID/snapshots/00-start.txt"
check "command center is shown" "command center" "$EVID/snapshots/00-start.txt"

echo "STEP 4: Check that BRAVE wrote into the temporary BRAVE_HOME only."
case "$BH" in
  "$REPO/agentic-tests/.scratch/"* | agentic-tests/.scratch/*) echo "  [PASS] BRAVE_HOME is under agentic-tests/.scratch" ;;
  *)
    echo "  [FAIL] BRAVE_HOME is outside agentic-tests/.scratch: $BH"
    FAILS=$((FAILS + 1))
    ;;
esac
if [ -f "$BH/secrets.key" ]; then
  echo "  [PASS] secrets.key exists in the temporary BRAVE_HOME"
else
  echo "  [FAIL] secrets.key missing in $BH"
  FAILS=$((FAILS + 1))
fi
if [ -d "$BH/sessions" ]; then
  echo "  [PASS] sessions/ exists in the temporary BRAVE_HOME"
else
  echo "  [FAIL] sessions/ missing in $BH"
  FAILS=$((FAILS + 1))
fi


echo
echo "END: Capture the final screen."
snap "01-end"

if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
