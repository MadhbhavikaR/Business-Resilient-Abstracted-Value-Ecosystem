---
name: brave-agentic-tests
description: Write and run self-contained shell test cases for the BRAVE CLI and the real BRAVE TUI driven through herdr, with an isolated BRAVE_HOME, command logs, and text snapshots as evidence. Use when asked to create agentic tests, herdr TUI tests, CLI shell tests, or evidence-based QA for BRAVE, including when the agentic-tests/ folder does not exist.
metadata:
  intents: "[\"agentic tests\", \"write test cases\", \"tui test cases\", \"herdr tui tests\", \"cli shell tests\", \"qa evidence screenshots\"]"
---

# BRAVE Agentic Tests

Use this skill to create a test suite under `agentic-tests/` in the BRAVE repo.
The skill is self-contained. It does not need the `agentic-tests/` folder.
Each test is one shell script. Each test runs without an agent.

## Dependencies

- `herdr` skill: `.github/skills/herdr/SKILL.md`. Read it before any herdr call.
- `tui-screenshot` skill: `.github/skills/tui-screenshot/SKILL.md`. Read it for TUI layout checks.
- `scripts/prerequisites.sh` checks herdr, uv, python3, `bin/brave.sh`, and the herdr skill.

## Rules For Every Test

1. One test is one file: `agentic-tests/tc-NN-<name>.sh`. Keep it self-contained. Do not source a shared library.
2. Print `INTENT`, `EXPECTATION`, numbered `STEP` lines, `ACTUAL RESULT`, and `VERDICT`.
3. Exit `0` for `PASS` and `1` for `FAIL`.
4. Use `BRAVE_HOME` under `agentic-tests/.scratch/`. Never use the default home `~/.brave/` in any test case, for CLI or TUI. Never read, write, create, or delete anything under `~/.brave/`.
4a. The TUI does not use `BRAVE_HOME` for its state. Its `extensions.brave_tui.home_root` defaults to `~/.brave/tui`. Every TUI test must write `$BH/config.yaml` before launch, with `extensions.brave_tui.home_root` set to `$BH/tui` (absolute path). Check that `~/.brave/` is unchanged after the run.
5. TUI tests run herdr in a named session `agtc<NN><stamp>`. Never use the default session.
6. Unset every `HERDR_*` variable on each herdr call. Tests can run from inside a herdr pane.
7. Set `XDG_CONFIG_HOME="$SCRATCH/xdg"` on every herdr call, the server start, and the `herdr pane run` command. `SCRATCH` is repo-relative and the script runs from `$REPO`, so the herdr socket path stays under 104 bytes. Herdr state then stays in the scratch folder. Do not fall back to `~/.config`.
8. Log every shell command to `commands.log` in the evidence folder. Pipe every captured output through a `redact_paths` function, defined in the script, so the evidence has no absolute path. Use `sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"`.
9. Save a text snapshot in `snapshots/` at the start (`00-start`), after every action, and at the end (`NN-end`). Number them in order. The `.txt` snapshots are the evidence screenshots. Do not render images.
10. In a `trap ... EXIT`, stop the herdr session and remove the scratch folder. Keep the evidence folder.
12. Set `BRAVE_MASTER_KEY` and `BRAVE_MASTER_KEY_MODE=env` for headless `brave exec` and `brave session` runs when a master key is needed.
13. Use `grep -q -F` for presence checks. A negative check needs an explicit `if grep -q ...; then FAIL`.
14. Do not add a dependency outside the `agentic` group.
15. Write in ASD-STE100 style: short sentences, active voice. Avoid "may", "might", "various", "appropriate", "properly", "easily", "simply", "etc.".

## Workflow

1. Run the prerequisites: `bash .github/skills/brave-agentic-tests/scripts/prerequisites.sh`.
2. Read the CLI or TUI source for the behavior under test. Find the exact message text and exit codes.
3. Pick a template:
   - TUI behavior: `templates/tui-test.sh`.
   - CLI behavior: `templates/cli-test.sh`.
4. Copy the template to `agentic-tests/tc-NN-<name>.sh`. Replace every `__PLACEHOLDER__`. Fill in the INTENT, EXPECTATION, steps, and checks.
5. Cover happy, sad, corner, and mutation cases. See `reference/coverage.md`.
6. Run the test: `bash agentic-tests/tc-NN-<name>.sh`. Read the output and the snapshot files.
7. Confirm no `agtc*` herdr session remains: `herdr session list` (run with the same `XDG_CONFIG_HOME` as the test).
8. Run the Python gates for any Python you add: `uv run --system-certs ruff check` and `ruff format --check`.

## Evidence Layout

```text
agentic-tests/evidence/<test-name>/<ddmmyyhhmmss>/
  commands.log
  snapshots/*.txt   # the evidence screenshots
```

The stamp is `date +%d%m%y%H%M%S`.

## Known Pitfalls

- macOS has no `timeout` command. Use the herdr `--timeout` flag on `wait-output`.
- Bash on macOS is 3.2. Do not use associative arrays or `mapfile`.
- `workspace create` returns JSON. Read the pane id from `.result.root_pane.pane_id`.
- The TUI footer shows `/help for help`. Wait for it before you type.
- A `check ... && { ... }` block runs only when the check passes. Use an explicit `if` for failure paths.

## Templates

- `templates/tui-test.sh`: herdr-driven TUI test with text snapshots as evidence.
- `templates/cli-test.sh`: shell CLI test with an isolated `BRAVE_HOME`.
- `reference/coverage.md`: list of behaviors to cover and the expected BRAVE messages.
