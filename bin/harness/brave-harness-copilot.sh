#!/usr/bin/env bash
# Helper for the GitHub Copilot harness runtime (ADR-0021, D24).
#   ./bin/harness/brave-harness-copilot.sh check
#   ./bin/harness/brave-harness-copilot.sh install --yes
# This script never downloads on its own. Only the install command downloads, and only with consent.
set -euo pipefail

HARNESS="copilot"
cd "$(dirname "$0")/../.."

usage() {
  cat <<USAGE
Usage: ./bin/harness/brave-harness-${HARNESS}.sh <check|install> [--yes]

Commands:
  check      Report whether the ${HARNESS} runtime is available. Downloads nothing.
             Exit 0 when available. Exit 1 when missing.
  install    Download and cache the ${HARNESS} runtime from GitHub Releases.
             Asks for consent first. Exit 0 when the runtime is available after the run.

Options:
  --yes      Give consent without a prompt. Required when stdin is not a terminal.
  -h, --help Show this help.

Environment:
  COPILOT_CLI_PATH           Path to a manually installed runtime. Install refuses to run when set.
  COPILOT_SKIP_CLI_DOWNLOAD  Set to 1 or true to block downloads. Install then fails.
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
  if [[ -n "${COPILOT_CLI_PATH:-}" ]]; then
    if [[ -x "$COPILOT_CLI_PATH" ]]; then
      echo "$COPILOT_CLI_PATH"
      return 0
    fi
    echo "COPILOT_CLI_PATH is not an executable file: $COPILOT_CLI_PATH. fix: point it to the copilot binary or unset it" >&2
    return 1
  fi
  local cached
  cached="$(uv run --system-certs python -c 'from copilot import _cli_download as d; p = d.get_cache_dir(d.CLI_VERSION) / "prebuilds" / d.get_runtime_platform() / "copilot-runtime"; print(p if p.is_file() and p.stat().st_size > 0 else "")')"
  if [[ -n "$cached" ]]; then
    echo "$cached"
    return 0
  fi
  if command -v copilot >/dev/null 2>&1; then
    command -v copilot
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
  if [[ -n "${COPILOT_CLI_PATH:-}" ]]; then
    echo "COPILOT_CLI_PATH is set. Install does not run while it is set. fix: unset COPILOT_CLI_PATH or fix its path" >&2
    return 1
  fi
  if runtime="$(locate_runtime)"; then
    echo "${HARNESS}: runtime already available at $runtime. Nothing to install."
    return 0
  fi
  case "${COPILOT_SKIP_CLI_DOWNLOAD:-}" in
    1|true|TRUE|True)
      echo "downloads are disabled by COPILOT_SKIP_CLI_DOWNLOAD. fix: unset it, then rerun install" >&2
      return 1
      ;;
  esac
  if [[ "$CONSENT" != "yes" ]]; then
    if [[ ! -t 0 ]]; then
      echo "consent required. fix: rerun with --yes" >&2
      return 2
    fi
    local answer
    read -r -p "Download the ${HARNESS} runtime from GitHub Releases into the SDK cache? [y/N] " answer
    if [[ ! "$answer" =~ ^[Yy]$ ]]; then
      echo "install cancelled. Nothing was downloaded." >&2
      return 1
    fi
  fi
  # The SDK downloader uses certifi. truststore makes it trust the system certificates (uv --system-certs).
  uv run --system-certs --with truststore python -c "import runpy, sys, truststore; truststore.inject_into_ssl(); sys.argv = ['copilot', 'download-runtime']; runpy.run_module('copilot', run_name='__main__', alter_sys=True)"
  if runtime="$(locate_runtime)"; then
    echo "${HARNESS}: runtime installed at $runtime"
    return 0
  fi
  echo "download finished but the runtime was not found. fix: run ./bin/harness/brave-harness-${HARNESS}.sh check and read the error above" >&2
  return 1
}

case "$COMMAND" in
  check) run_check ;;
  install) run_install ;;
esac
