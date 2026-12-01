# DOX: bin

## Purpose
Launch, build, install, and test scripts for BRAVE.

## Local Contracts
- Start every bash script with `set -euo pipefail`.
- Give every script `-h` and `--help`. Exit with code 2 for an unknown argument.
- `brave.sh` starts `brave-http-client`, `brave-terminal`, `brave-auth`, `brave_tui`, and `brave-workflows`. It adds `brave-harness-copilot` when the package imports. When `$BRAVE_HOME/.venv` exists, it runs the TUI with that Python (`python -m brave.run`). Otherwise it uses the repo environment through `uv run`. It asks for `BRAVE_MASTER_KEY` in a terminal when the variable is unset, and sets `BRAVE_MASTER_KEY_MODE=env`. `brave.sh serve` uses the same extension list and the repo environment. It passes `bin/brave-serve.yaml` first, which sets `brave_tui.interactive_non_tty: true`. Without it, the TUI skips start in the web session and the page reports "Application failed to start".
- `build.sh` builds the core wheels in this order: `brave-core-sdk`, `brave-tui-sdk`, `brave-tui-devtools-sdk`, `brave-agents-sdk`, `brave-core`.
- `build.sh` copies the root `AGENTS.md` and `docs/` (without `docs/sphinx/_build`) into the `brave-core` wheel as `agent_docs/`.
- Each extension wheel carries its `AGENTS.md` and `docs/` in `brave_ext_meta_<name>/agent_docs/`.
- `install.sh` asks the agentic and harness questions. It saves the answers in `$BRAVE_HOME/install-profile.json`. It accepts `--agentic`, `--harness` (value `copilot` only), and `--non-interactive`. It downloads the Copilot runtime only after a yes answer (ADR-0021). The pi harness is not installed by this script. It is installed from the BRAVE-Extensions repository.
- `build.sh --target all` runs `build-catalog.py` on the output folder after the wheels build. It writes local catalogs with no base URL. The release workflow runs `build-catalog.py` again with release URLs.
- `build-catalog.py` writes `brave-marketplace.json` and `brave-framework.json` for a folder of wheels. It fails when the folder holds two versions of one package. Delete the older wheel. It takes each extension `description` from that extension's `extension.yaml` in `extensions/` or `examples/extensions/`. It fails when an extension has no `extension.yaml` description. Its signing rules match `install.sh` and the marketplace verifier. Run it with `uv --system-certs run --no-project python bin/build-catalog.py`. Use `--base-url` for release URLs. Leave it empty for local files. Use `--extensions-dir` to change the folders it reads. Wheels named `brave-extension-*` go to the marketplace catalog. For other extension wheels, repeat `--extension-package NAME`.
- `install.sh` finds the newest published GitHub Release that contains both `brave-framework.json` and `brave-marketplace.json`, then downloads them in that order. Set `BRAVE_RELEASE_TAG` to pin a specific release. Release tags use `vMAJOR.MINOR.PATCH.EPOCH`, where `EPOCH` is the Unix timestamp in seconds and is also written into both signed catalogs. Explicit `--pypi` and repeatable `--git <catalog-json-or-url>` flags select wheel sources in flag order. `--local <dir>` is exclusive. Each source fills only the missing packages. It checks each `--git` catalog's HMAC signature. The key is the sha256 of `brave/banner` in the catalog's `brave-core` wheel, so pass the framework catalog first. It reads a `git@github.com:` URL with the git binary and falls back to `gh` for GitHub releases. A local `.json` file reads its wheels from the same folder. It records each wheel source in `install-profile.json` under `wheel_sources`, and each local `.json` catalog under `catalogs`. The base install includes `brave-marketplace`.
- `local-test.sh` installs from the index for a new venv. It installs only missing wheels offline for an existing venv.
- `local-test.sh --git <catalog>` (repeatable) skips its own install. It asks the agentic and harness questions, then runs `install.sh --non-interactive` with those answers and the catalogs.
- `local-test.sh` clears `~/.brave`. It keeps `config.yaml` and `.venv`.
- `local-test.sh` starts the TUI with the source paths of the base extensions. It adds `extensions/brave-harness-copilot` only when the user selects the Copilot harness. The TUI loads only the paths it receives, so a harness that is not on this list does not appear.
- Do not run `build.sh` targets in parallel. A parallel Sphinx run gives a false failure.

## Child DOX Index
- [harness](./harness/AGENTS.md): consent-gated harness install scripts.

## Verification
- `bash -n bin/*.sh bin/harness/*.sh`
- `uv run --system-certs pytest -q tests/bin`
