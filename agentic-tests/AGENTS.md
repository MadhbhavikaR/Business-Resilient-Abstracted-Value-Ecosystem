# Agentic Tests Contract

## Purpose

This folder holds end-to-end test cases for the BRAVE TUI.
Each test case drives the real TUI through herdr.
Each test case runs without an agent.

## Rules

- Write each test case as one shell script named `tc-NN-<name>.sh`.
- Give every script in this folder a `-h|--help` option, including `prerequisites.sh`. Put the check right after the `set` line.
- Print the usage text and exit `0` for `-h|--help`. Run no test and change nothing.
- Describe what the script tests in the help text. Do not use a fixed sentence for every script.
- Keep each test case self-contained. Do not source a shared shell library.
- Print `INTENT`, `EXPECTATION`, numbered steps, `ACTUAL RESULT`, and `VERDICT` in every test case.
- Exit `0` for `PASS` and `1` for `FAIL`.
- Run each test case in a named herdr session `agtc<NN><stamp>`. Never use the default herdr session.
- Unset every `HERDR_*` variable before a herdr call. Test cases can run from inside a herdr pane.
- Set `BRAVE_HOME` and `XDG_CONFIG_HOME` to directories under `agentic-tests/.scratch/`. Never read, write, or stat `~/.brave` or `~/.config`.
- Set `XDG_CONFIG_HOME` on every herdr call, the server start, and the `herdr pane run` command. Herdr puts its Unix sockets under the config dir, and macOS limits socket paths to about 104 bytes. Use a repo-relative `SCRATCH` path (`agentic-tests/.scratch/...`) and `cd "$REPO"` first, so the socket path fits. If the server still cannot bind, report the test as blocked.
- Log every shell command in `commands.log` in the evidence folder.
- Pipe every captured output through `redact_paths` before it reaches `commands.log` or `snapshots/`. Define `redact_paths` in each script, right after `REPO`. It turns the repo root into `.` and the home folder into `<HOME>`. Evidence must hold no absolute path.
- Save a text snapshot at the start, after every action, and at the end, in `snapshots/`. Number them in order (`00-start`, `01-…`, `NN-end`).
- Keep the snapshot `.txt` files as the evidence screenshots. Do not render images.
- Stop the herdr session and remove the scratch folder and the herdr session folder in a `trap` on `EXIT`.
- Keep the evidence folder. Remove only the scratch folder.
- Do not add a dependency outside the `agentic` group.

## Layout

| Path | Purpose |
|---|---|
| `prerequisites.sh` | Checks that herdr, uv, python3, `bin/brave.sh`, and the herdr skill are present. Run first. |
| `tc-NN-<name>.sh` | One test case. Self-contained. |
| `evidence/<test>/<ddmmyyhhmmss>/` | Output of one run: `commands.log` and `snapshots/*.txt`. The `.txt` snapshots are the screenshots. |

## Run

1. Run the prerequisites: `bash agentic-tests/prerequisites.sh`
2. Run one test case: `bash agentic-tests/tc-01-tui-launch-isolated-home.sh`
3. Run all test cases: `for t in agentic-tests/tc-*.sh; do bash "$t" || break; done`

## Style

- Use short sentences. Use active voice.
- Do not use the words "may", "might", "various", "appropriate", "properly", "easily", "simply", or "etc.".

## Child DOX Index

None. This folder has no child AGENTS.md.
