# DOX: bin/ci

## Purpose
Single-responsibility shell tasks called by GitHub Actions and developers.

## Local Contracts
- Start every script with `set -euo pipefail`.
- Support `-h` and `--help`.
- Exit 2 for invalid arguments.
- Resolve the repository root from the script path. Do not assume the current working directory.
- Use `uv --system-certs` for Python tooling.
- Keep validation, security scanning, building, and release validation separate.
- Do not publish artifacts from this directory. Publishing remains a protected workflow responsibility.
- `test.sh --mcp` runs the main suite once, then the MCP suite.
- `build.sh` runs targets in sequence. Do not run core and extension builds in parallel.
- `release-validate.sh` requires `GITHUB_REPOSITORY`, `gh`, and `jq`. It verifies the release tag, its main ancestry, and the successful aggregate CI job for the tagged SHA.

## Verification
- `bash -n bin/ci/*.sh`
- Run every script with `--help`.
