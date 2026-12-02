#!/usr/bin/env bash
# BRAVE installer. Installs BRAVE from wheels into $BRAVE_HOME (default: ~/.brave).
set -euo pipefail

REPO="MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem"
GIT_HTTPS_PREFIX="https://github.com/$REPO/"
GIT_SSH_PREFIX="git@github.com:$REPO/"
RELEASE_TAG="${BRAVE_RELEASE_TAG:-}"
RELEASE_CATALOG_BASE=""
BRAVE_HOME_DIR="${BRAVE_HOME:-$HOME/.brave}"
VENV_DIR="$BRAVE_HOME_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"
BIN_DIR="$BRAVE_HOME_DIR/bin"
PROFILE_PATH="$BRAVE_HOME_DIR/install-profile.json"
SOURCE_SPECS=()
BANNER_KEY=""
LOCAL_DIR=""
AGENTIC=""
HARNESSES=""
NON_INTERACTIVE="no"
MIN_PYTHON_VERSION="3.11"

usage() {
  cat <<'USAGE'
Usage: ./bin/install.sh [--git URL]... [--pypi] [--local DIR]
                        [--agentic yes|no] [--harness copilot] [--non-interactive]

Installs BRAVE into $BRAVE_HOME (default: ~/.brave) with uv, and writes brave.sh to $BRAVE_HOME/bin.
The base install has the core framework, the three SDKs, and the brave-http-client, brave-auth, brave_tui, and brave-marketplace extensions.

Wheel sources. Sources are tried in the order given. A source that lacks a package passes it to the next source.
  --pypi       Use the package index that uv uses. Default source: the latest published GitHub Release with both catalog files.
               PyPI installs all missing packages in one step, so it either provides all of them or none.
               Set BRAVE_RELEASE_TAG to pin a specific release tag.
  --git VALUE  A release catalog JSON: brave-framework.json or brave-marketplace.json. Repeat for each file.
               Accepted values:
                 https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/...
                 git@github.com:MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/<path>
                 A local .json file, for example output/brave-framework.json. Its wheels sit next to it.
               Each catalog must have a valid HMAC signature. Each wheel is checked against its sha256 in the catalog.
               Pass brave-framework.json first. Its brave-core wheel gives the signing key for the other catalogs.
  --local DIR  A folder with the wheels. Exclusive: do not combine with --pypi or --git.

Without flags, and with a terminal attached, the installer asks:
  1. Install agentic support (brave-agents-sdk)?
  2. Install the copilot harness add-on?
The answers are saved in $BRAVE_HOME/install-profile.json.

Options:
  --agentic          yes installs brave-agents-sdk. no skips it. Default: profile, or no.
  --harness          Harness add-on to install: copilot. Implies --agentic yes.
  --non-interactive  Never prompt. Uses flags, then the saved profile, then the defaults.

Requires uv. Install uv first: https://docs.astral.sh/uv/getting-started/installation/
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --pypi)
      SOURCE_SPECS+=("pypi")
      shift
      ;;
    --git)
      if [[ $# -lt 2 ]]; then
        echo "--git needs a URL. fix: pass --git <catalog-json-url>" >&2
        exit 2
      fi
      case "$2" in
        "$GIT_HTTPS_PREFIX"*|"$GIT_SSH_PREFIX"*)
          SOURCE_SPECS+=("git:$2")
          ;;
        *)
          if [[ ! -f "$2" ]]; then
            echo "unsupported --git value: $2. fix: use a URL under ${GIT_HTTPS_PREFIX} or ${GIT_SSH_PREFIX}, or an existing catalog .json file" >&2
            exit 2
          fi
          SOURCE_SPECS+=("git:$(cd "$(dirname "$2")" && pwd)/$(basename "$2")")
          ;;
      esac
      shift 2
      ;;
    --local)
      if [[ $# -lt 2 ]]; then
        echo "--local needs a folder. fix: pass --local <folder-with-wheels>" >&2
        exit 2
      fi
      if [[ -n "$LOCAL_DIR" ]]; then
        echo "--local can be given once. fix: pass one --local <folder-with-wheels>" >&2
        exit 2
      fi
      LOCAL_DIR="$2"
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

if [[ -n "$LOCAL_DIR" ]]; then
  if [[ ${#SOURCE_SPECS[@]} -gt 0 ]]; then
    echo "--local is exclusive. fix: remove --pypi and --git, or remove --local" >&2
    exit 2
  fi
  if [[ ! -d "$LOCAL_DIR" ]]; then
    echo "--local folder not found: $LOCAL_DIR. fix: pass a folder that has the BRAVE .whl files" >&2
    exit 2
  fi
  SOURCE_SPECS=("local:$LOCAL_DIR")
fi
if [[ ${#SOURCE_SPECS[@]} -eq 0 ]]; then
  SOURCE_SPECS=("release-latest")
fi

if ! command -v uv >/dev/null 2>&1; then
  cat >&2 <<'MSG'
uv is required, and uv was not found on PATH.
fix: install uv, open a new terminal, then run this installer again.
  macOS or Linux: curl -LsSf https://astral.sh/uv/install.sh | sh
  Windows:        powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  Guide:          https://docs.astral.sh/uv/getting-started/installation/
MSG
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
    copilot) ;;
    *)
      echo "unknown harness: $harness. fix: use --harness copilot" >&2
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

interactive="no"
if [[ "$NON_INTERACTIVE" != "yes" && -t 0 ]]; then
  interactive="yes"
fi

if [[ "$interactive" == "yes" && -d "$VENV_DIR" ]]; then
  if ask_yes_no "Start fresh? This removes $VENV_DIR and keeps $BRAVE_HOME_DIR/config.yaml." "N"; then
    rm -rf "$VENV_DIR"
    echo "Removed $VENV_DIR"
  fi
fi

if [[ -x "$VENV_PYTHON" ]] && ! "$VENV_PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Existing $VENV_DIR uses Python $("$VENV_PYTHON" -c 'import sys; print("%d.%d" % sys.version_info[:2])')."
  echo "brave-core requires Python >=$MIN_PYTHON_VERSION. Recreating $VENV_DIR."
  rm -rf "$VENV_DIR"
fi

if [[ ! -x "$VENV_PYTHON" ]]; then
  if ! uv --system-certs python find ">=$MIN_PYTHON_VERSION" >/dev/null 2>&1; then
    echo "No Python >=$MIN_PYTHON_VERSION found by uv." >&2
    echo "fix: run 'uv python install $MIN_PYTHON_VERSION' and run this installer again." >&2
    exit 1
  fi
  mkdir -p "$BRAVE_HOME_DIR"
  echo "Creating $VENV_DIR with Python >=$MIN_PYTHON_VERSION"
  uv --system-certs venv --python ">=$MIN_PYTHON_VERSION" "$VENV_DIR"
fi

# Resolve the newest published release that contains both signed catalog assets.
if [[ "${SOURCE_SPECS[0]:-}" == "release-latest" ]]; then
  if [[ -z "$RELEASE_TAG" ]]; then
    if ! command -v curl >/dev/null 2>&1; then
      echo "curl is required to find the latest BRAVE release. fix: install curl or set BRAVE_RELEASE_TAG." >&2
      exit 1
    fi
    release_api_args=(--fail --silent --show-error --location
      --header "Accept: application/vnd.github+json"
      --header "X-GitHub-Api-Version: 2022-11-28")
    if [[ -n "${GITHUB_TOKEN:-}" ]]; then
      release_api_args+=(--header "Authorization: Bearer ${GITHUB_TOKEN}")
    fi
    release_json="$(curl "${release_api_args[@]}" "https://api.github.com/repos/$REPO/releases?per_page=100")" || {
      echo "Could not query GitHub Releases. fix: check network access or set BRAVE_RELEASE_TAG." >&2
      exit 1
    }
    RELEASE_TAG="$(printf '%s' "$release_json" | "$VENV_PYTHON" -c '
import json
import sys

releases = json.load(sys.stdin)
required = {"brave-framework.json", "brave-marketplace.json"}
candidates = [
    release for release in releases
    if not release.get("draft")
    and release.get("published_at")
    and required.issubset({asset.get("name") for asset in release.get("assets", [])})
]
if not candidates:
    raise SystemExit("No published BRAVE release has both catalog assets. fix: publish both catalog JSON files or set BRAVE_RELEASE_TAG.")
latest = max(candidates, key=lambda release: release["published_at"])
print(latest["tag_name"])
')" || exit 1
  fi
  RELEASE_CATALOG_BASE="https://github.com/$REPO/releases/download/$RELEASE_TAG"
  SOURCE_SPECS=(
    "git:${RELEASE_CATALOG_BASE}/brave-framework.json"
    "git:${RELEASE_CATALOG_BASE}/brave-marketplace.json"
  )
  echo "Using BRAVE release: $RELEASE_TAG"
fi

# Reads the saved profile. Prints two lines: agentic (yes, no, or empty) and harnesses (comma list).
read_profile() {
  "$VENV_PYTHON" - "$PROFILE_PATH" <<'PY'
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

if [[ "$interactive" == "yes" ]]; then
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
    for harness in copilot; do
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

# Wheel name prefixes for the base install. Each prefix ends with "-" so that a
# prefix matches one distribution only, for example brave_extension_brave_harness_copilot- does not match brave_agents_sdk-.
required_prefixes_text="brave_core-
brave_core_sdk-
brave_tui_sdk-
brave_tui_devtools_sdk-
brave_extension_brave_http_client-
brave_extension_brave_auth-
brave_extension_brave_tui-
brave_extension_brave_marketplace-
"
if [[ "$AGENTIC" == "yes" ]]; then
  required_prefixes_text+="brave_agents_sdk-
"
  for harness in ${HARNESSES//,/ }; do
    required_prefixes_text+="brave_extension_brave_harness_${harness}-
"
  done
fi

tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

# Match the PyYAML override in the repository root pyproject.toml. The installer
# installs standalone wheels, so uv cannot read that project-level setting.
# serverlessworkflow-sdk currently pins PyYAML 6.0, which conflicts with BRAVE's
# minimum supported version. Keep the override active for every install source.
override_file="$tmp_dir/uv-overrides.txt"
printf '%s\\n' 'pyyaml>=6.0.4,<7' > "$override_file"

# One line per provided wheel: prefix, wheel path ("-" when pypi installed it), and source label.
found_file="$tmp_dir/found.tsv"
: > "$found_file"

# Prints each required prefix that no source has provided yet.
missing_prefixes() {
  local prefix
  while IFS= read -r prefix; do
    [[ -z "$prefix" ]] && continue
    if ! awk -F'\t' -v p="$prefix" '$1 == p { found = 1 } END { exit !found }' "$found_file"; then
      echo "$prefix"
    fi
  done <<< "$required_prefixes_text"
}

record_wheel() {
  printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$found_file"
}

# Installs the missing packages from the index that uv uses. Returns 1 when the index lacks one of them.
install_from_pypi() {
  local missing prefix name names=()
  missing="$(missing_prefixes)"
  while IFS= read -r prefix; do
    [[ -z "$prefix" ]] && continue
    name="${prefix%-}"
    names+=("${name//_/-}")
  done <<< "$missing"
  if [[ ${#names[@]} -eq 0 ]]; then
    return 0
  fi
  echo "Installing from pypi: ${names[*]}"
  uv --system-certs pip install --python "$VENV_PYTHON" --override "$override_file" "${names[@]}" || return 1
  while IFS= read -r prefix; do
    [[ -z "$prefix" ]] && continue
    record_wheel "$prefix" "-" "pypi"
  done <<< "$missing"
}

# Downloads an https URL into a file. Uses gh for a GitHub release asset when GitHub answers 401, 403, or 404.
fetch_https() {
  local url="$1" dest="$2" status repo tag file
  local curl_args=(--silent --location --output "$dest" --write-out '%{http_code}')
  if [[ -n "${GITHUB_TOKEN:-}" ]]; then
    curl_args+=(--header "Authorization: Bearer ${GITHUB_TOKEN}")
  fi
  status="$(curl "${curl_args[@]}" "$url" || true)"
  if [[ "$status" == "200" ]]; then
    return 0
  fi
  if [[ "$status" =~ ^(401|403|404)$ && "$url" =~ ^https://github\.com/([^/]+/[^/]+)/releases/(latest/download|download/([^/]+))/([^/]+)$ ]]; then
    repo="${BASH_REMATCH[1]}"
    tag="${BASH_REMATCH[3]}"
    file="${BASH_REMATCH[4]}"
    fetch_with_gh "$repo" "$tag" "$file" "$dest" && return 0
  fi
  echo "download failed (HTTP ${status:-none}): $url" >&2
  return 1
}

# Downloads a GitHub release asset with gh. An empty tag selects the latest release.
fetch_with_gh() {
  local repo="$1" tag="$2" file="$3" dest="$4" gh_dir
  if ! command -v gh >/dev/null 2>&1; then
    echo "gh is not installed, so $repo cannot be read without a login. fix: install gh and run gh auth login" >&2
    return 1
  fi
  gh_dir="$(mktemp -d "$tmp_dir/gh.XXXXXX")"
  if ! gh release download ${tag:+"$tag"} --repo "$repo" --pattern "$file" --dir "$gh_dir" --clobber; then
    echo "gh could not download $file from $repo. fix: run gh auth login and check repository access" >&2
    return 1
  fi
  mv "$gh_dir/$file" "$dest"
}

# Reads a catalog JSON into a file. Accepts https URLs and git@github.com:OWNER/REPO.git/<path> URLs.
fetch_catalog() {
  local url="$1" dest="$2" spec repo_url file_path clone_dir
  case "$url" in
    "$GIT_SSH_PREFIX"*)
      spec="${url#git@github.com:}"
      if [[ "$spec" != *.git/* ]]; then
        echo "git URL has no file path: $url. fix: use git@github.com:OWNER/REPO.git/<path-to-catalog.json>" >&2
        return 1
      fi
      repo_url="git@github.com:${spec%%.git/*}.git"
      file_path="${spec#*.git/}"
      clone_dir="$(mktemp -d "$tmp_dir/clone.XXXXXX")"
      if ! git clone --quiet --depth 1 --filter=blob:none --no-checkout "$repo_url" "$clone_dir"; then
        echo "git clone failed: $repo_url. fix: check your SSH access to GitHub, or use the https URL" >&2
        return 1
      fi
      if ! git -C "$clone_dir" show "HEAD:$file_path" > "$dest"; then
        echo "file not found in $repo_url: $file_path. fix: commit the catalog file or fix the path" >&2
        return 1
      fi
      ;;
    /*)
      if [[ ! -f "$url" ]]; then
        echo "catalog file not found: $url. fix: pass an existing brave-framework.json or brave-marketplace.json" >&2
        return 1
      fi
      cp "$url" "$dest"
      ;;
    *)
      fetch_https "$url" "$dest"
      ;;
  esac
}

# Reads a wheel from an https URL or copies it from a local absolute path.
fetch_artifact() {
  local source="$1" dest="$2"
  case "$source" in
    http://*|https://*)
      fetch_https "$source" "$dest"
      ;;
    /*)
      if [[ ! -f "$source" ]]; then
        echo "wheel not found: $source. fix: check the artifact_url in the catalog" >&2
        return 1
      fi
      cp "$source" "$dest"
      ;;
    *)
      echo "unsupported artifact location: $source. fix: publish an https or absolute artifact_url" >&2
      return 1
      ;;
  esac
}

# Fails when the sha256 of a file is not the expected value.
check_sha256() {
  local file="$1" expected="$2" actual
  actual="$("$VENV_PYTHON" -c 'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$file")" || return 1
  if [[ "$actual" != "$expected" ]]; then
    echo "sha256 mismatch for $(basename "$file"). fix: fetch the catalog again, or republish it" >&2
    return 1
  fi
}

# Prints the signing key: the sha256 of the brave/banner file inside a brave-core wheel.
banner_key_of_wheel() {
  "$VENV_PYTHON" - "$1" <<'PY'
import hashlib
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as wheel:
    if "brave/banner" not in wheel.namelist():
        raise SystemExit(f"{sys.argv[1]} has no brave/banner file. fix: publish brave-core with its banner")
    print(hashlib.sha256(wheel.read("brave/banner")).hexdigest())
PY
}

# Fails when the HMAC-SHA256 signature of a catalog does not match the key.
verify_catalog_signature() {
  "$VENV_PYTHON" - "$1" "$2" <<'PY'
import hashlib
import hmac
import json
import pathlib
import sys

payload = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
signature = payload.get("signature")
if not isinstance(signature, dict):
    raise SystemExit("catalog has no signature. fix: publish the catalog from tag-release-wheels")
if signature.get("algorithm") != "HMAC-SHA256":
    raise SystemExit("catalog uses an unsupported signature algorithm. fix: publish the catalog from tag-release-wheels")
unsigned = {key: value for key, value in payload.items() if key != "signature"}
message = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
expected = hmac.new(sys.argv[2].encode("ascii"), message, hashlib.sha256).hexdigest()
if not hmac.compare_digest(str(signature.get("value", "")), expected):
    raise SystemExit("catalog signature check failed. fix: fetch the catalog again, or republish it from the tag")
PY
}

# Checks the catalog signature before its wheels are used. The key comes from the brave-core wheel
# in the catalog. The first catalog that verifies sets the key for the catalogs after it.
check_catalog_signature() {
  local catalog="$1" rows="$2" core_row fname furl fsha wheel key
  if [[ -n "$BANNER_KEY" ]]; then
    verify_catalog_signature "$catalog" "$BANNER_KEY"
    return
  fi
  core_row="$(awk -F'\t' 'index($1, "brave_core-") == 1' <<< "$rows" | sort -V | tail -1 || true)"
  if [[ -z "$core_row" ]]; then
    echo "catalog has no brave-core wheel, so its signing key is unknown. fix: pass the framework catalog before this one" >&2
    return 1
  fi
  IFS=$'\t' read -r fname furl fsha <<< "$core_row"
  wheel="$tmp_dir/$fname"
  if ! fetch_artifact "$furl" "$wheel"; then
    echo "could not download $fname for the signing key. fix: check the catalog URLs" >&2
    return 1
  fi
  check_sha256 "$wheel" "$fsha" || return 1
  key="$(banner_key_of_wheel "$wheel")" || return 1
  verify_catalog_signature "$catalog" "$key" || return 1
  BANNER_KEY="$key"
}

# Downloads the missing wheels that one catalog lists. The catalog signature and each sha256 must match.
install_from_git() {
  local url="$1" catalog="$tmp_dir/catalog-$RANDOM.json" rows missing prefix chosen fname furl fsha dest
  fetch_catalog "$url" "$catalog" || return 1
  rows="$("$VENV_PYTHON" - "$catalog" "$url" <<'PY'
import json
import os
import pathlib
import sys
from urllib.parse import urljoin, urlparse

data = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
base = sys.argv[2]
rows = data.get("extensions")
if not isinstance(rows, list):
    raise SystemExit("catalog has no extensions array. fix: publish the catalog from tag-release-wheels")
for row in rows:
    artifact_url = str(row.get("artifact_url", ""))
    sha = str(row.get("sha256", ""))
    if artifact_url == "" or sha == "":
        raise SystemExit(f"catalog row {row.get('name')!r} has no artifact_url or sha256. fix: republish the catalog")
    if urlparse(artifact_url).scheme in ("http", "https"):
        resolved = artifact_url
    elif base.startswith(("http://", "https://")):
        resolved = urljoin(base, artifact_url)
    elif base.startswith("/"):
        resolved = os.path.normpath(os.path.join(os.path.dirname(base), artifact_url))
    else:
        raise SystemExit(
            f"catalog row {row.get('name')!r} has a relative artifact_url and no base. "
            "fix: publish an absolute artifact_url"
        )
    print(f"{resolved.rsplit('/', 1)[-1]}\t{resolved}\t{sha}")
PY
)" || return 1
  check_catalog_signature "$catalog" "$rows" || return 1
  missing="$(missing_prefixes)"
  while IFS= read -r prefix; do
    [[ -z "$prefix" ]] && continue
    chosen="$(awk -F'\t' -v p="$prefix" 'index($1, p) == 1' <<< "$rows" | sort -V | tail -1 || true)"
    if [[ -z "$chosen" ]]; then
      continue
    fi
    IFS=$'\t' read -r fname furl fsha <<< "$chosen"
    dest="$tmp_dir/$fname"
    if ! fetch_artifact "$furl" "$dest"; then
      echo "could not download $fname. Trying the next wheel." >&2
      continue
    fi
    check_sha256 "$dest" "$fsha" || return 1
    echo "- $fname (git)"
    record_wheel "$prefix" "$dest" "git:$url"
  done <<< "$missing"
}

# Uses the wheels in a local folder for the missing packages.
install_from_local() {
  local dir="$1" missing prefix chosen
  if [[ ! -d "$dir" ]]; then
    echo "local folder not found: $dir. fix: pass a folder that has the BRAVE .whl files" >&2
    return 1
  fi
  missing="$(missing_prefixes)"
  while IFS= read -r prefix; do
    [[ -z "$prefix" ]] && continue
    chosen="$(printf '%s\n' "$dir"/"$prefix"*.whl 2>/dev/null | sort -V | tail -1 || true)"
    if [[ -z "$chosen" || ! -f "$chosen" ]]; then
      continue
    fi
    echo "- $(basename "$chosen") (local)"
    record_wheel "$prefix" "$chosen" "local:$dir"
  done <<< "$missing"
}

for source_spec in "${SOURCE_SPECS[@]}"; do
  if [[ -z "$(missing_prefixes)" ]]; then
    break
  fi
  echo "Trying source: $source_spec"
  case "$source_spec" in
    pypi)
      install_from_pypi || echo "pypi: not all packages are on the index. Trying the next source." >&2
      ;;
    git:*)
      install_from_git "${source_spec#git:}" || echo "git: $source_spec failed. Trying the next source." >&2
      ;;
    local:*)
      install_from_local "${source_spec#local:}" || echo "local: folder failed. Trying the next source." >&2
      ;;
  esac
done

missing="$(missing_prefixes)"
if [[ -n "$missing" ]]; then
  echo "BRAVE packages not found in any source: $(echo "$missing" | tr '\n' ' ')" >&2
  echo "fix: publish the packages to the index, pass a --git catalog that lists them, or pass --local with their wheels" >&2
  exit 1
fi

wheel_paths=()
while IFS=$'\t' read -r prefix wheel_path source; do
  if [[ "$wheel_path" != "-" ]]; then
    wheel_paths+=("$wheel_path")
  fi
done < "$found_file"

source_count="$(cut -f3 "$found_file" | sort -u | wc -l | tr -d ' ')"
if [[ "$source_count" -gt 1 ]]; then
  echo "warning: wheels come from $source_count sources. Check that the versions match." >&2
fi

if [[ ${#wheel_paths[@]} -gt 0 ]]; then
  reinstall_args=()
  for wheel in "${wheel_paths[@]}"; do
    dist_name="$(basename "$wheel" | cut -d- -f1 | tr _ -)"
    reinstall_args+=(--reinstall-package "$dist_name")
  done

  echo "Installing BRAVE wheels into $VENV_DIR"
  uv --system-certs pip install --python "$VENV_PYTHON" --override "$override_file" "${reinstall_args[@]}" "${wheel_paths[@]}"
fi

# Starts BRAVE from the installed environment. Extension wheels register their manifests with the installed distributions.
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/brave.sh" <<LAUNCHER
#!/usr/bin/env bash
# Starts BRAVE from the environment that install.sh created.
set -euo pipefail
exec "$VENV_PYTHON" -m brave.run "\$@"
LAUNCHER
chmod +x "$BIN_DIR/brave.sh"
echo "Wrote launcher: $BIN_DIR/brave.sh"

local_catalogs=()
for source_spec in "${SOURCE_SPECS[@]}"; do
  case "$source_spec" in
    git:/*) local_catalogs+=("${source_spec#git:}") ;;
  esac
done

"$VENV_PYTHON" - "$PROFILE_PATH" "$AGENTIC" "$HARNESSES" "$found_file" ${local_catalogs[@]+"${local_catalogs[@]}"} <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
agentic, harnesses, found_file = sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
catalogs = []
for path_text in sys.argv[5:]:
    payload = json.loads(pathlib.Path(path_text).read_text(encoding="utf-8"))
    kind = payload.get("kind")
    if kind not in ("extensions", "framework"):
        raise SystemExit(f"catalog {path_text} has no valid kind. fix: publish the catalog from tag-release-wheels")
    catalogs.append({"path": path_text, "kind": kind})
path.parent.mkdir(parents=True, exist_ok=True)
wheel_sources = {}
for line in found_file.read_text(encoding="utf-8").splitlines():
    prefix, _path, source = line.split("\t")
    wheel_sources[prefix.rstrip("-")] = source
data = {
    "agentic": agentic == "yes",
    "harnesses": [item for item in harnesses.split(",") if item],
    "wheel_sources": wheel_sources,
    "catalogs": catalogs,
}
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
echo "Saved install profile: $PROFILE_PATH"

# Records each installed extension name, so the marketplace and TUI show it as installed.
"$VENV_PYTHON" - "$BRAVE_HOME_DIR" "$found_file" <<'PY'
import pathlib
import sys

from brave_core_sdk.extension_name_registry import ExtensionNameRegistry

home, found_file = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
registry = ExtensionNameRegistry(home / "extension-names.json")
for line in found_file.read_text(encoding="utf-8").splitlines():
    prefix = line.split("\t")[0].rstrip("-")
    if prefix.startswith("brave_extension_"):
        registry.add(prefix.removeprefix("brave_extension_").replace("_", "-"))
PY

# Reports a missing external tool and the exact step. Does not install it.
report_harness_tool() {
  local harness="$1" command_name="$2" path_var="$3" install_step="$4"
  local path_value="${!path_var:-}"
  if [[ -n "$path_value" && -x "$path_value" ]] || command -v "$command_name" >/dev/null 2>&1; then
    echo "$harness: runtime found."
    return 0
  fi
  echo "$harness: runtime not found on PATH or in $path_var. fix: $install_step"
}

# Same SDK pin as uv.lock. Runs in an isolated environment, so no repository checkout is needed.
COPILOT_SDK_SPEC="github-copilot-sdk==1.0.31"
COPILOT_LOCATE_PY='from copilot import _cli_download as d; p = d.get_cache_dir(d.CLI_VERSION) / "prebuilds" / d.get_runtime_platform() / "copilot-runtime"; print(p if p.is_file() and p.stat().st_size > 0 else "")'
COPILOT_FIX="rerun the installer and answer yes at the Copilot runtime question, or set COPILOT_CLI_PATH to a copilot binary."

# Finds the Copilot runtime. Asks for consent before it downloads. Never downloads without a yes answer.
ensure_copilot_runtime() {
  local cached=""
  if [[ -n "${COPILOT_CLI_PATH:-}" && -x "${COPILOT_CLI_PATH}" ]]; then
    echo "copilot: runtime found at COPILOT_CLI_PATH."
    return 0
  fi
  cached="$(cd "$HOME" && uv --system-certs run --no-project --python 3.11 --with "$COPILOT_SDK_SPEC" python -c "$COPILOT_LOCATE_PY" 2>/dev/null || true)"
  if [[ -n "$cached" ]]; then
    echo "copilot: runtime found at $cached."
    return 0
  fi
  case "${COPILOT_SKIP_CLI_DOWNLOAD:-}" in
    1|true|TRUE|True)
      echo "copilot: runtime not found. Downloads are disabled by COPILOT_SKIP_CLI_DOWNLOAD. fix: unset it, then $COPILOT_FIX"
      return 0
      ;;
  esac
  if [[ "$interactive" != "yes" ]]; then
    echo "copilot: runtime not found. No download without a terminal. fix: $COPILOT_FIX"
    return 0
  fi
  if ! ask_yes_no "Download the Copilot CLI runtime from GitHub Releases into the SDK cache?" "N"; then
    echo "copilot: download skipped. fix: $COPILOT_FIX"
    return 0
  fi
  if ! (cd "$HOME" && uv --system-certs run --no-project --python 3.11 --with "$COPILOT_SDK_SPEC" --with truststore python -c "import runpy, sys, truststore; truststore.inject_into_ssl(); sys.argv = ['copilot', 'download-runtime']; runpy.run_module('copilot', run_name='__main__', alter_sys=True)"); then
    echo "copilot: download failed. Read the error above. fix: $COPILOT_FIX"
    return 0
  fi
  cached="$(cd "$HOME" && uv --system-certs run --no-project --python 3.11 --with "$COPILOT_SDK_SPEC" python -c "$COPILOT_LOCATE_PY" 2>/dev/null || true)"
  if [[ -n "$cached" ]]; then
    echo "copilot: runtime installed at $cached."
    return 0
  fi
  echo "copilot: download finished but the runtime was not found. fix: $COPILOT_FIX"
}

if [[ "$AGENTIC" == "yes" ]]; then
  for harness in ${HARNESSES//,/ }; do
    case "$harness" in
      copilot)
        ensure_copilot_runtime
        ;;
    esac
  done
fi

echo "Installation complete."
if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
  echo "Add BRAVE to your PATH. Run this line, then open a new terminal:"
  echo "  export PATH=\"$BIN_DIR:\$PATH\""
fi
echo "Start BRAVE with: brave.sh"
