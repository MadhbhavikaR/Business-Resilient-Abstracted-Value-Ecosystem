#!/usr/bin/env bash
# BRAVE release installer.
set -euo pipefail

REPO="lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem"
TAG="latest"
PYTHON_BIN="${PYTHON_BIN:-python3}"

usage() {
  cat <<'USAGE'
Usage: ./bin/install.sh [--repo owner/repo] [--tag tag] [--python /path/to/python]

Downloads BRAVE wheels from a GitHub Release and installs them into the selected Python environment.

Options:
  --repo     GitHub repository (default: lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem)
  --tag      Release tag to install (default: latest)
  --python   Python executable to install into (default: PYTHON_BIN or python3)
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

if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required" >&2
  exit 1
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

asset_rows="$(RELEASE_JSON="$release_json" "$PYTHON_BIN" - <<'PY'
import json
import os

required_prefixes = [
    "brave_core_sdk-",
    "brave_tui_sdk-",
    "brave_core-",
    "brave_extension_http_client-",
    "brave_extension_auth-",
    "brave_extension_brave_tui-",
]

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

echo "Installation complete."
