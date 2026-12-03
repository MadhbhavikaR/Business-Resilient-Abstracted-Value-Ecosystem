# Manual test guide

Use this guide for checks that need a person. These checks need a live terminal, a live BRAVE host, or a sign-in. Unit tests do not cover them.

Each test has a goal, steps, and an expected result. Mark each test PASS or FAIL. Write the output in the Result line.

## Before you start

1. Open a terminal in the repository root. The commands in this guide assume that folder.
2. Run `uv run --system-certs pytest -q`. Expected: the last line reports passed tests and no failures. Skipped tests are allowed.
3. Run `./bin/build.sh --target core`. Expected: the command exits with code 0 and prints `build succeeded`. The wheels appear in `output/`.
4. Check the Python version the installer uses. Run `python3 --version`. It must be 3.13 or later. If it is older, pass a 3.13+ interpreter to the installer with `--python <path>` in every install step, for example `./bin/install.sh --python /usr/local/bin/python3.13`. Find the path with `which -a python3.13` or `which -a python3.12`. The installer stops with `fix: rerun with a Python 3.13+ executable` when the version is too old.
5. Use a real terminal (a TTY). Do not run the steps through a pipe, a script, or a CI shell. The installer and the TUI need a TTY.
5. Tests that use a live harness need the harness on your PATH, or the path set in its environment variable. They also use model quota. Read the consent step in each test first.
6. Record your results in the `Result` line of each test. Use `PASS`, `FAIL`, or `BLOCKED`. Use `BLOCKED` when a step cannot run on your machine, and write the reason.

## MT-01: Copilot runtime check

Goal: confirm the Copilot runtime is installed.

1. Run `./bin/harness/brave-harness-copilot.sh check`.
2. Run `echo $?` on the next line. It prints the exit code.
3. Read the output.

Expected, when the runtime is installed:
- One line: `copilot: runtime found at <absolute path>`.
- The exit code is `0`.

Expected, when the runtime is missing:
- One line on the error stream: `copilot: runtime not available. fix: run ./bin/harness/brave-harness-copilot.sh install --yes`.
- The exit code is `1`.
- The script installs nothing.

If the runtime is missing, do not run the fix yet. Go to MT-02.

Result: ______

## MT-02: Copilot runtime install (consent required)

Goal: install the Copilot runtime only when you agree.

1. Confirm that `COPILOT_SKIP_CLI_DOWNLOAD` is not set. Run `echo "$COPILOT_SKIP_CLI_DOWNLOAD"`. Expected: an empty line.
2. Confirm that `COPILOT_CLI_PATH` is not set. Run `echo "$COPILOT_CLI_PATH"`. Expected: an empty line. If a path prints, the installer refuses to run. Unset the variable, or fix the path, then go on.
3. Run `./bin/harness/brave-harness-copilot.sh install`. Do not add `--yes`. You need a TTY so that the consent prompt appears.
4. Read the prompt: `Download the copilot runtime from GitHub Releases into the SDK cache? [y/N]`. Type `y` only if you agree to the download. Press Enter without typing to refuse.
5. Run `./bin/harness/brave-harness-copilot.sh check` again.

Expected:
- If you type `y`: the download runs. The output ends with `copilot: runtime installed at <path>`. The install exits with `0`.
- If you press Enter or type anything other than `y`: the install prints `install cancelled. Nothing was downloaded.` and exits with `1`. The next check still reports the runtime as not available.
- If the runtime is already installed, the install prints `copilot: runtime already available at <path>. Nothing to install.` It does not ask again.
- If you run the install with no TTY and no `--yes`, it prints `consent required. fix: rerun with --yes` and exits with code `2`. Run this case only in a non-TTY shell, for example `./bin/harness/brave-harness-copilot.sh install < /dev/null`.

Result: ______

## MT-03: Interactive installer questions

Goal: confirm the installer asks the right questions and saves your answers.

1. Run `./bin/install.sh` in a real terminal. Do not use `--non-interactive`. Do not pass `--agentic` or `--harness`. Those flags skip the questions.
2. Question 1: `Install agentic support (brave-agents-sdk)? [y/N]`. Type `y`.
3. Question 2: `Install the copilot harness add-on? [y/N]`. Type `y`.
4. Question 3: `Install the pi harness add-on? [y/N]`. Type `n`.
5. If the Copilot runtime is missing, question 4 appears: `Download the Copilot CLI runtime from GitHub Releases into the SDK cache? [y/N]`. Press Enter to refuse. Type `y` only if you agree to the download.
6. Read the install output and the harness report.
7. Run `cat "${BRAVE_HOME:-$HOME/.brave}/install-profile.json"`.

Expected:
- The installer asks these three questions, then question 4 when the Copilot runtime is missing. It asks no question about the foundational extensions.
- The installer installs `brave-agents-sdk` and does not install the pi add-on.
- After `y`, the output ends with `copilot: runtime installed at <path>`. After Enter, it prints `copilot: download skipped. fix: rerun the installer and answer yes at the Copilot runtime question, or set COPILOT_CLI_PATH to a copilot binary.`
- If the Copilot runtime is already present, question 4 does not appear. The output reads `copilot: runtime found at <path>.`
- A missing pi harness shows a `fix:` line. The installer does not run the pi fix.
- The profile file is JSON with `"agentic": true` and `"harnesses": ["copilot"]`.
- Run the installer again. It offers `y` as the default for both harness answers, because the profile saved them.

Result: ______

## MT-04: Installer without a terminal

Goal: confirm the installer does not prompt when it has no terminal.

1. Run `./bin/install.sh --non-interactive --agentic no < /dev/null`.

Expected: the installer finishes without a prompt. It uses the flags you passed. It does not download the Copilot runtime. If Copilot is selected and the runtime is missing, it prints `copilot: runtime not found. No download without a terminal. fix: ...`.

Result: ______

## MT-05: Live TUI command center

Goal: confirm slash commands and autocomplete work in the live TUI.

1. Run `./bin/brave.sh`. This is the TUI-only launcher with the foundational stack. Do not run `./bin/local-test.sh` for this test. That script resets `~/.brave`.
2. Type `/` in the command center.
3. Pick a command from the list. Check that the list shows the command and its help text.
4. Type a command that takes arguments. Press Tab after the command name.

Expected: the list shows only the commands the extensions register. Argument completion shows the valid values.

Result: ______

## MT-06: Input form popup

Goal: confirm the input form renders each field kind.

1. Run a command that opens an input form.
2. Check each field:
   - `text` accepts typed text.
   - `dropdown` lists the fixed options.
   - `checkbox` toggles between `true` and `false`.
   - `number` rejects letters.
   - `directory` opens a path entry.
3. Check that the form buttons are visible. On a small terminal, scroll the form to reach them.

Expected: each field shows its label and default. Submit runs the command with the values.

Result: ______

## MT-07: Argument precedence

Goal: confirm the order of values: command-center argument, then CLI or default, then settings.

1. Set a default in `config.yaml` for a dropdown.
2. Run the command with that field left out. Check that the form shows the settings value.
3. Run the command with a `name=value` argument for the same field. Check that the form shows the argument value.
4. Run the command with a value outside the options. Check that the bottom panel shows an error, and the popup does not open.

Expected: the argument wins over settings. A bad value shows an error in the bottom panel and the form does not open.

Result: ______

## MT-08: Workflow Previous and Next (TUI)

Goal: confirm screen navigation in a workflow run. This behaviour is not verified live.

1. Start a workflow that has two or more input steps.
2. Fill the first screen. Click Next.
3. Click Previous. Check that the first values remain.
4. Click Next until the summary screen appears.

Expected: Previous keeps the values you typed. If the workflow shows a summary screen, it is the last screen. Record any difference from this description as a FAIL.

Result: ______

## MT-09: Workflow payload delivery

Goal: confirm a workflow step passes its payload to a provider. This behaviour is not verified live.

1. Run a workflow that calls a capability, for example the workflow DSL demo.
2. Watch the run output.

Expected: the step result reaches the next step. The run ends with a validated outcome.

Result: ______

## MT-10: Auth popups

Goal: confirm each auth popup opens, and that Cancel saves nothing.

1. Run `./bin/brave.sh`.
2. Open the mode chooser with `auth:popup:mode`.
3. Open each kind in turn with `auth:popup:<kind>`. The kinds are `basic`, `client_credentials`, `device`, `personal_access_token`, `authorization_header`, and `environment`.
4. In the `basic` popup, press Cancel. Then run `auth:providers` in a second terminal. Check that no new credential appears.
5. Open `auth:popup:basic` again. Enter test values and submit. Run `auth:check <provider>` for that provider.

Expected:
- Each popup opens and shows its fields. Each popup closes with no error.
- Cancel saves nothing. `auth:providers` shows no new entry.
- A submitted popup stores the value. `auth:check <provider>` reports the provider as configured.

Result: ______

## MT-11: pi live prompt (model quota consent)

Goal: confirm a live pi prompt. This call uses model quota.

1. Confirm that you agree to use model quota.
2. Run the pi harness check with `./bin/harness/brave-harness-pi.sh check`.
3. Run one agentic step through pi.

Expected: the step returns a result. The workflow ends with a validated outcome.

Result: ______

## MT-12: Git warning at run end

Goal: confirm a Git failure adds a warning and does not fail the run.

1. Create an empty folder outside any Git repository. Run a workflow there, with that folder as the working directory.
2. Read the run output and the run summary.

Expected: the run status is success. The output shows a `GIT_DISABLED` event and a Git warning. The run still ends with its outcome.

Result: ______

## MT-13: Master-key login screen (brave_tui)

Goal: confirm the master-key login screen renders from brave_tui.

1. Start BRAVE with a master key that is not set.
2. Check that the login screen appears.
3. Type a wrong key and submit. Check that an error shows.
4. Type the correct key and submit. Check that the workspace opens.

Expected: the screen renders. The typed key shows as `******`. A wrong key does not open the workspace.

Result: ______

## MT-14: Device-code copy keys

Goal: confirm the device-code popup copies each value.

1. Start a device-code login from auth.
2. Press `C`. Paste into another app. Check that the code matches.
3. Press `U`. Paste. Check that the verification URL matches.
4. Press `M`. Paste. Check that the message matches.
5. Click each copy button. Check the same values.

Expected: each copy shows a confirmation line in the popup. Each pasted value matches. Open the URL by hand in a browser.

Result: ______

## MT-15: Password masking in key/value rows

Goal: confirm a row with type `password` masks its value.

1. Open an input form that has a key/value field.
2. Add a row. Set its type to `Password`.
3. Type a value in that row.

Expected: the value shows as `******`. Switching the type back to plain text shows the value.

Result: ______

## MT-16: Clipboard paste into the command center

Goal: confirm copied text pastes into the command center.

1. Copy the device code with `C` (MT-14).
2. Click into the command center. Paste with the terminal paste key.

Expected: the pasted text matches the copied code.

Result: ______

## MT-17: Copilot cancel (kill only)

Goal: confirm a cancelled Copilot step stops. Copilot has no cancel message, so the host closes stdin, waits, then kills the process. This uses model quota.

1. Confirm that the Copilot runtime is installed. Run `./bin/harness/brave-harness-copilot.sh check`. Expected: exit code `0`.
2. Start a workflow step that calls `agents.invoke.copilot`. Use a prompt that takes more than 10 seconds.
3. While the step runs, press the cancel action of the workflow run.
4. Time the stop with a watch. Note the time.

Expected:
- The step stops. The run does not wait for the model to finish.
- The stop takes about 2 seconds more than the cancel, because of the grace period. The stop does not take longer than 10 seconds.
- The run shows the step as cancelled. No partial result is shown as success.
- No `copilot` process remains. Check with `ps aux | grep -i copilot`.

Result: ______

## MT-18: pi cancel (graceful message)

Goal: confirm a cancelled pi step sends a cancel message before the process stops. This uses model quota.

1. Confirm that the pi runtime is installed. Run `./bin/harness/brave-harness-pi.sh check`. Expected: exit code `0`.
2. Start a workflow step that calls `agents.invoke.pi`. Use a prompt that takes more than 10 seconds.
3. While the step runs, press the cancel action of the workflow run.

Expected:
- The pi session receives a cancel message first. Then stdin closes.
- If pi exits within the 2-second grace period, the stop is clean.
- If pi does not exit, the host kills it after the grace period. The run shows the step as cancelled.
- No `pi` process remains after the run ends. Check with `ps aux | grep -i pi`.

Result: ______

## MT-19: Workflow help lists the harness arguments

Goal: confirm the workflow help documents `workingDirectory` and `options` for `brave://harness/invoke`.

1. Open `extensions/brave-workflows/resources/help/README.md` in an editor.
2. Find the row for `brave://harness/invoke`.

Expected: the row lists `workingDirectory` and `options` next to the other arguments. The text matches the harness contract in [agents-sdk](docs/architecture/agents-sdk.md).

Result: ______

## Report

After you finish, record the results in the Result lines. Report each FAIL with the step number and the output.


1. running of a non whitelisted command like !!copilot removes the command center text box.
2. for the /harness:model command, the list should be prepopulated and saved as a cache, with some ttl
3. the selected model is not yet persisted, so this is a problem? need to check how this can be improved  
4. the installed detection logic is not working properly example the terminal addon is already installed, but being listed in the marketplace as to be installed
5. market place table needs column borders or should have the x overflow enabled or  some thing else
6. extensions on serve are not getting reloaded? search or auto complete on the command center not working, installed the component playground extension then typing the /comp gave this incorreect listing
 ![alt text](image-1.png)
7. mermaid : component playground, sized compact zoom in 40 cells is not working  ![alt text](image.png)  
another issue is they are not interactive! should support keyboard as well as mouse based navigation
8. apart from Edge capture, add support for chrome and brave.

