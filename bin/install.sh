#!/usr/bin/env bash
# BRAVE release installer.
set -euo pipefail

REPO="MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem"
TAG="latest"
PYTHON_BIN="${PYTHON_BIN:-python3}"
BRAVE_HOME_DIR="${BRAVE_HOME:-$HOME/.brave}"
PROFILE_PATH="$BRAVE_HOME_DIR/install-profile.json"
AGENTIC=""
HARNESSES=""
NON_INTERACTIVE="no"

usage() {
  cat <<'USAGE'
Usage: ./bin/install.sh [--repo owner/repo] [--tag tag] [--python /path/to/python]
                        [--agentic yes|no] [--harness copilot,pi] [--non-interactive]

Downloads BRAVE wheels from a GitHub Release and installs them into the selected Python environment.
The base install has the core SDKs and the foundational extensions (auth, http-client, brave_tui, terminal, workflows).

Without flags, and with a terminal attached, the installer asks:
  1. Install agentic support (brave-agents-sdk)?
  2. Install each harness add-on (copilot, pi)?
The answers are saved in $BRAVE_HOME/install-profile.json (default: ~/.brave).

Options:
  --repo             GitHub repository (default: MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem)
  --tag              Release tag to install (default: latest)
  --python           Python executable to install into (default: PYTHON_BIN or python3)
  --agentic          yes installs brave-agents-sdk. no skips it. Default: profile, or no.
  --harness          Comma list of harness add-ons: copilot, pi. Implies --agentic yes.
  --non-interactive  Never prompt. Uses flags, then the saved profile, then the defaults.

The installer never runs a harness helper script. It prints the exact step for a missing external tool.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)
      REPO="$2"
      shift 2
      ;;
    --tag)
      TAG="$2"
      shift 2
      ;;
    --python)
      PYTHON_BIN="$2"
      shift 2
      ;;
    --agentic)
      AGENTIC="$2"
      shift 2
      ;;
    --harness)
      HARNESSES="$2"
      shift 2
      ;;
    --non-interactive)
      NON_INTERACTIVE="yes"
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

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "python executable not found: $PYTHON_BIN" >&2
  exit 1
fi

if ! "$PYTHON_BIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "$PYTHON_BIN is Python $("$PYTHON_BIN" -c 'import sys; print("%d.%d" % sys.version_info[:2])'); brave-core requires Python >=3.11." >&2
  echo "fix: rerun with a Python 3.11+ executable, for example: --python python3.12" >&2
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required" >&2
  exit 1
fi

case "$AGENTIC" in
  ""|yes|no) ;;
  *)
    echo "invalid --agentic value: $AGENTIC. fix: use --agentic yes or --agentic no" >&2
    exit 2
    ;;
esac

for harness in ${HARNESSES//,/ }; do
  case "$harness" in
    copilot|pi) ;;
    *)
      echo "unknown harness: $harness. fix: use --harness copilot, --harness pi, or both separated by a comma" >&2
      exit 2
      ;;
  esac
done

if [[ -n "$HARNESSES" && "$AGENTIC" == "no" ]]; then
  echo "--harness conflicts with --agentic no. fix: remove --agentic no, or remove --harness" >&2
  exit 2
fi
if [[ -n "$HARNESSES" ]]; then
  AGENTIC="yes"
fi

# Reads the saved profile. Prints two lines: agentic (yes, no, or empty) and harnesses (comma list).
read_profile() {
  "$PYTHON_BIN" - "$PROFILE_PATH" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
agentic = data.get("agentic")
print("" if agentic is None else ("yes" if agentic else "no"))
print(",".join(data.get("harnesses", [])))
PY
}

{
  IFS= read -r PROFILE_AGENTIC
  IFS= read -r PROFILE_HARNESSES
} < <(read_profile)

ask_yes_no() {
  local question="$1" default_answer="$2" answer hint="[y/N]"
  if [[ "$default_answer" == "Y" ]]; then hint="[Y/n]"; fi
  read -r -p "$question $hint " answer
  if [[ -z "$answer" ]]; then
    [[ "$default_answer" == "Y" ]]
    return
  fi
  [[ "$answer" =~ ^[Yy]$ ]]
}

if [[ "$NON_INTERACTIVE" != "yes" && -t 0 ]]; then
  if [[ -z "$AGENTIC" ]]; then
    default_answer="N"
    if [[ "${PROFILE_AGENTIC:-no}" == "yes" ]]; then default_answer="Y"; fi
    if ask_yes_no "Install agentic support (brave-agents-sdk)?" "$default_answer"; then
      AGENTIC="yes"
    else
      AGENTIC="no"
    fi
  fi
  if [[ "$AGENTIC" == "yes" && -z "$HARNESSES" ]]; then
    selected=""
    for harness in copilot pi; do
      default_answer="N"
      case ",$PROFILE_HARNESSES," in *",$harness,"*) default_answer="Y" ;; esac
      if ask_yes_no "Install the $harness harness add-on?" "$default_answer"; then
        selected="${selected:+$selected,}$harness"
      fi
    done
    HARNESSES="$selected"
  fi
fi

if [[ -z "$AGENTIC" ]]; then
  AGENTIC="${PROFILE_AGENTIC:-no}"
fi
if [[ "$AGENTIC" == "yes" && -z "$HARNESSES" ]]; then
  HARNESSES="${PROFILE_HARNESSES:-}"
fi
if [[ "$AGENTIC" != "yes" ]]; then
  HARNESSES=""
fi

required_prefixes_text="brave_core_sdk-
brave_tui_sdk-
brave_tui_devtools_sdk-
brave_core-
brave_extension_http_client-
brave_extension_auth-
brave_extension_brave_tui-
brave_extension_terminal-
brave_extension_workflows-
"
if [[ "$AGENTIC" == "yes" ]]; then
  required_prefixes_text+="brave_agents_sdk-
"
  for harness in ${HARNESSES//,/ }; do
    required_prefixes_text+="brave_extension_agents_harness_${harness}-
"
  done
fi

if [[ "$TAG" == "latest" ]]; then
  RELEASE_API_URL="https://api.github.com/repos/$REPO/releases/latest"
else
  RELEASE_API_URL="https://api.github.com/repos/$REPO/releases/tags/$TAG"
fi

CURL_ARGS=(--fail --silent --show-error --location)
if [[ -n "${GITHUB_TOKEN:-}" ]]; then
  CURL_ARGS+=(--header "Authorization: Bearer ${GITHUB_TOKEN}")
fi
CURL_ARGS+=(--header "Accept: application/vnd.github+json")

release_json="$(curl "${CURL_ARGS[@]}" "$RELEASE_API_URL")"

tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

asset_rows="$(RELEASE_JSON="$release_json" REQUIRED_PREFIXES="$required_prefixes_text" "$PYTHON_BIN" - <<'PY'
import json
import os

required_prefixes = [prefix for prefix in os.environ["REQUIRED_PREFIXES"].split("\n") if prefix]

data = json.loads(os.environ["RELEASE_JSON"])
assets = data.get("assets", [])
missing: list[str] = []
rows: list[tuple[str, str]] = []

for prefix in required_prefixes:
    matches = [
        asset for asset in assets
        if str(asset.get("name", "")).startswith(prefix)
        and str(asset.get("name", "")).endswith(".whl")
    ]
    if not matches:
        missing.append(prefix)
        continue
    chosen = sorted(matches, key=lambda item: str(item.get("name", "")))[-1]
    rows.append((str(chosen["name"]), str(chosen["browser_download_url"])))

if missing:
    missing_text = ", ".join(missing)
    raise SystemExit(f"missing release wheel assets with prefixes: {missing_text}")

for name, url in rows:
    print(f"{name}\t{url}")
PY
)"

echo "Downloading BRAVE wheels from $REPO ($TAG)"
while IFS=$'\t' read -r name url; do
  [[ -z "$name" ]] && continue
  echo "- $name"
  curl "${CURL_ARGS[@]}" --output "$tmp_dir/$name" "$url"
done <<< "$asset_rows"

if command -v uv >/dev/null 2>&1; then
  echo "Installing wheels with uv pip"
  uv --system-certs pip install --python "$PYTHON_BIN" --force-reinstall "$tmp_dir"/*.whl
else
  echo "Installing wheels with pip"
  "$PYTHON_BIN" -m pip install --force-reinstall "$tmp_dir"/*.whl
fi

"$PYTHON_BIN" - "$PROFILE_PATH" "$AGENTIC" "$HARNESSES" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
agentic, harnesses = sys.argv[2], sys.argv[3]
path.parent.mkdir(parents=True, exist_ok=True)
data = {"agentic": agentic == "yes", "harnesses": [item for item in harnesses.split(",") if item]}
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
echo "Saved install profile: $PROFILE_PATH"

# Reports a missing external tool and the exact step. Never runs a helper script (D19).
report_harness_tool() {
  local harness="$1" command_name="$2" path_var="$3" install_step="$4"
  local path_value="${!path_var:-}"
  if [[ -n "$path_value" && -x "$path_value" ]] || command -v "$command_name" >/dev/null 2>&1; then
    echo "$harness: runtime found."
    return 0
  fi
  echo "$harness: runtime not found on PATH or in $path_var. fix: $install_step"
}

if [[ "$AGENTIC" == "yes" ]]; then
  for harness in ${HARNESSES//,/ }; do
    case "$harness" in
      copilot)
        report_harness_tool copilot copilot COPILOT_CLI_PATH \
          "from a repository checkout, run ./bin/harness/brave-harness-copilot.sh check, then install --yes when missing. The Copilot sign-in belongs to the auth extension."
        ;;
      pi)
        report_harness_tool pi pi PI_CLI_PATH \
          "from a repository checkout, run ./bin/harness/brave-harness-pi.sh install --yes (runs brew install pi-coding-agent), or install pi yourself and set PI_CLI_PATH."
        ;;
    esac
  done
fi

echo "Installation complete."
