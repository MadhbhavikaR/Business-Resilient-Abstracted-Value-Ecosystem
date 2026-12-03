#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/ci/release-validate.sh <release-tag> <tagged-sha> [-h|--help]"; }
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
if [[ $# -ne 2 ]]; then usage >&2; exit 2; fi
RELEASE_TAG="$1"
TAGGED_SHA="$2"
if [[ ! "$RELEASE_TAG" =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.([1-9][0-9]*)$ ]]; then
  echo "Invalid release tag: $RELEASE_TAG. Use vMAJOR.MINOR.PATCH.EPOCH." >&2
  exit 1
fi
git fetch --no-tags origin main:refs/remotes/origin/main
local_tag_sha="$(git rev-parse "refs/tags/$RELEASE_TAG^{commit}")"
[[ "$local_tag_sha" == "$TAGGED_SHA" ]] || { echo "Tag SHA mismatch." >&2; exit 1; }
git merge-base --is-ancestor "$TAGGED_SHA" refs/remotes/origin/main || {
  echo "Tag does not point to a commit on main." >&2; exit 1;
}
runs="$(gh api "repos/$GITHUB_REPOSITORY/actions/runs?head_sha=$TAGGED_SHA&per_page=100")"
run_id="$(jq -r '[.workflow_runs[] | select(.name == "BRAVE CI" and .head_sha == env.TAGGED_SHA and (.event == "push" or .event == "workflow_dispatch") and .conclusion == "success")] | sort_by(.run_number) | last | .id // empty' <<< "$runs")"
[[ -n "$run_id" ]] || { echo "No successful BRAVE CI run for $TAGGED_SHA." >&2; exit 1; }
jobs="$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run_id/jobs?per_page=100")"
jq -e '[.jobs[] | select(.name == "Required CI result" and .conclusion == "success")] | length == 1' <<< "$jobs" >/dev/null || {
  echo "Required CI result did not pass for $TAGGED_SHA." >&2; exit 1;
}
echo "Verified BRAVE CI run $run_id for $TAGGED_SHA."
