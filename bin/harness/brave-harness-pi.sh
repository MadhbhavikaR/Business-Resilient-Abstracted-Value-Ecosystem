#!/usr/bin/env bash
# Helper for the pi harness runtime (D19, D24).
#   ./bin/harness/brave-harness-pi.sh check
#   ./bin/harness/brave-harness-pi.sh install --yes
# This script never installs on its own. Only the install command installs, and only with consent.
set -euo pipefail

HARNESS="pi"
PI_FORMULA="pi-coding-agent"
cd "$(dirname "$0")/../.."

usage() {
  cat <<USAGE
Usage: ./bin/harness/brave-harness-${HARNESS}.sh <check|install> [--yes]

Commands:
  check      Report whether the ${HARNESS} runtime is available. Installs nothing.
             Exit 0 when available. Exit 1 when missing.
  install    Install the ${HARNESS} runtime with Homebrew (formula: ${PI_FORMULA}).
             Asks for consent first. Exit 0 when the runtime is available after the run.

Options:
  --yes      Give consent without a prompt. Required when stdin is not a terminal.
  -h, --help Show this help.

Environment:
  PI_CLI_PATH  Path to a manually installed pi binary. Install refuses to run when set.
USAGE
}

COMMAND=""
CONSENT="no"
while [[ $# -gt 0 ]]; do
  case "$1" in
    check|install)
      COMMAND="$1"
      shift
      ;;
    --yes)
      CONSENT="yes"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$COMMAND" ]]; then
  echo "missing command. fix: use 'check' or 'install'" >&2
  usage >&2
  exit 2
fi

# Prints the runtime path and returns 0 when found. Returns 1 when missing.
locate_runtime() {
  if [[ -n "${PI_CLI_PATH:-}" ]]; then
    if [[ -x "$PI_CLI_PATH" ]]; then
      echo "$PI_CLI_PATH"
      return 0
    fi
    echo "PI_CLI_PATH is not an executable file: $PI_CLI_PATH. fix: point it to the pi binary or unset it" >&2
    return 1
  fi
  if command -v pi >/dev/null 2>&1; then
    command -v pi
    return 0
  fi
  return 1
}

run_check() {
  local runtime
  if runtime="$(locate_runtime)"; then
    echo "${HARNESS}: runtime available at $runtime"
    return 0
  fi
  echo "${HARNESS}: runtime not available. fix: run ./bin/harness/brave-harness-${HARNESS}.sh install --yes" >&2
  return 1
}

run_install() {
  local runtime
  if [[ -n "${PI_CLI_PATH:-}" ]]; then
    echo "PI_CLI_PATH is set. Install does not run while it is set. fix: unset PI_CLI_PATH or fix its path" >&2
    return 1
  fi
  if runtime="$(locate_runtime)"; then
    echo "${HARNESS}: runtime already available at $runtime. Nothing to install."
    return 0
  fi
  if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew is not installed. fix: install Homebrew, or install pi by another method and set PI_CLI_PATH" >&2
    return 1
  fi
  if [[ "$CONSENT" != "yes" ]]; then
    if [[ ! -t 0 ]]; then
      echo "consent required. fix: rerun with --yes" >&2
      return 2
    fi
    local answer
    read -r -p "Install the ${HARNESS} runtime with 'brew install ${PI_FORMULA}'? [y/N] " answer
    if [[ ! "$answer" =~ ^[Yy]$ ]]; then
      echo "install cancelled. Nothing was installed." >&2
      return 1
    fi
  fi
  brew install "$PI_FORMULA"
  if runtime="$(locate_runtime)"; then
    echo "${HARNESS}: runtime installed at $runtime"
    return 0
  fi
  echo "install finished but the runtime was not found. fix: run ./bin/harness/brave-harness-${HARNESS}.sh check and read the error above" >&2
  return 1
}

case "$COMMAND" in
  check) run_check ;;
  install) run_install ;;
esac
