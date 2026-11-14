# DOX: packaging

## Purpose
Package metadata for the five core wheels.

## Ownership
- `brave-core-sdk/`: public core contract.
- `brave-tui-sdk/`: public TUI contract.
- `brave-tui-devtools-sdk/`: TUI developer tools.
- `brave-agents-sdk/`: agent harness contract.
- `brave-core/`: the runtime wheel.

## Local Contracts
- Keep only `pyproject.toml` and `README.md` in each folder.
- Never copy `src/` under `packaging/`. `bin/build.sh` reads the source from `src/`.
- Keep SDK wheels free of core modules. The runtime modules belong only in `brave-core`.
- Keep the build order in `bin/build.sh`. The SDK wheels come before `brave-core`.
- Give every new wheel a row in `bin/build.sh` and in the root `AGENTS.md` index.

## Verification
- `./bin/build.sh --target core`
