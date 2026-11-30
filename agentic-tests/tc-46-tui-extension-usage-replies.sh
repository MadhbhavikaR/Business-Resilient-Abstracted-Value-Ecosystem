#!/usr/bin/env bash
# TC-46: In the real TUI, extension and update commands with missing or unknown arguments print their usage and error replies.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-46-tui-extension-usage-replies.sh [-h|--help]

TC-46: In the real TUI, extension and update commands with missing or unknown arguments print their usage and error replies.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-46-tui-extension-usage-replies"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
cd "$REPO" || exit 1
SCRATCH="agentic-tests/.scratch/tc46-$STAMP"
SESSION="agtc46$STAMP"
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

echo "INTENT: Run extension and update commands without their arguments in the real TUI."
echo "EXPECTATION: Each command with a missing or unknown argument prints its usage line or error, and the TUI stays open."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$SCRATCH" "$BH"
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

echo "STEP 3: Run '/extension:settings' with no name. It must ask for a name."
send "/extension:settings"
hd pane wait-output "$PANE" --match "choose extension" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "01-settings-no-name"
check "settings with no name asks for a name" "choose extension: /extension:settings" "$EVID/snapshots/01-settings-no-name.txt"

echo "STEP 4: Run '/extension:settings nosuch'. It must report an unknown extension."
send "/extension:settings nosuch"
hd pane wait-output "$PANE" --match "unknown extension: nosuch" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "02-settings-unknown"
check "settings with an unknown name is reported" "unknown extension: nosuch" "$EVID/snapshots/02-settings-unknown.txt"

echo "STEP 5: Run '/extension:enable' with no name. It must print the usage line."
send "/extension:enable"
hd pane wait-output "$PANE" --match "usage: /extension:enable" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "03-enable-usage"
check "enable with no name prints usage" "usage: /extension:enable <name>" "$EVID/snapshots/03-enable-usage.txt"

echo "STEP 6: Run '/extension:enable general'. It must report that the framework entry is always enabled."
send "/extension:enable general"
hd pane wait-output "$PANE" --match "always enabled" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "04-enable-general"
check "enable general reports always enabled" "framework settings entry is always enabled: general" "$EVID/snapshots/04-enable-general.txt"

echo "STEP 7: Run '/extension:remove' with no name. It must print the usage line."
send "/extension:remove"
hd pane wait-output "$PANE" --match "usage: /extension:remove" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "05-remove-usage"
check "remove with no name prints usage" "usage: /extension:remove <name> [keep-settings|purge]" "$EVID/snapshots/05-remove-usage.txt"

echo "STEP 8: Run '/extension:set' with no arguments. It must print the usage line."
send "/extension:set"
hd pane wait-output "$PANE" --match "usage: /extension:set" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "06-set-usage"
check "set with no arguments prints usage" "usage: /extension:set <name> <key> <value>" "$EVID/snapshots/06-set-usage.txt"

echo "STEP 9: Run '/extension:reset' with no arguments. It must print the usage line."
send "/extension:reset"
hd pane wait-output "$PANE" --match "usage: /extension:reset" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "07-reset-usage"
check "reset with no arguments prints usage" "usage: /extension:reset <name> <key>" "$EVID/snapshots/07-reset-usage.txt"

echo "STEP 10: Run '/extension:install' with no source. It must print the usage line."
send "/extension:install"
hd pane wait-output "$PANE" --match "usage: /extension:install" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "08-install-usage"
check "install with no source prints usage" "usage: /extension:install <local:path|git:url|pypi:package>" "$EVID/snapshots/08-install-usage.txt"

echo "STEP 11: Run '/updates:install' with no target. It must print the usage line."
send "/updates:install"
hd pane wait-output "$PANE" --match "usage: /updates:install" --timeout 30000 >/dev/null 2>&1
sleep 1
snap "09-updates-usage"
check "updates install with no target prints usage" "usage: /updates:install <cli|extension>" "$EVID/snapshots/09-updates-usage.txt"

echo
echo "END: Capture the final screen."
snap "10-end"
check "TUI is still open after the usage replies" "/help for help" "$EVID/snapshots/10-end.txt"

if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
