# Coverage Checklist

Cover each class below for every feature under test. Write one test per distinct behavior.

| Class | What to test | Example |
|---|---|---|
| Happy | The main success path works and prints the expected text. | `/login <known>` opens the login flow. |
| Sad | Bad input fails with a clear message and a non-zero exit. | `brave add ""` exits 2 with "extension source must be non-empty". |
| Corner | Empty, whitespace, duplicate, or boundary input. | Duplicate session name prints "already exists". |
| Mutation | A changed input or a skipped step changes the result. | `session delete` without `--yes` is refused and the session remains. |
| Isolation | `BRAVE_HOME`, XDG, and TUI `home_root` point under `.scratch/`. `~/.brave/` is unchanged. | `BRAVE_HOME` points under `.scratch/`. `~/.brave/` mtimes match before and after the run. |
| Cleanup | The herdr session and scratch folder are removed. | `herdr session list` shows no `agtc*` session. |

## Known Behaviors And Messages

Read the source before you assert text. Verify the message with a run.

| Area | Command | Expected |
|---|---|---|
| Add extension | `brave add ""` | Exit 2. "extension source must be non-empty". |
| Add extension | `brave add <missing path>` | Exit 1. |
| Session | `brave session create <name>` | Exit 0. Session becomes active. |
| Session | `brave session create <dup>` | Exit 1. Message contains "already exists". |
| Session | `brave session delete <name>` (no `--yes`) | Refused. Session remains. |
| Session | `brave session delete <name> --yes` | Exit 0. Session removed. |
| Session | `brave session current` (none active) | Exit 1. Stderr says "no active session. fix: run 'brave session use <name>'". |
| Session | Bad usage | Exit 2. |
| Exec | `brave exec <command>` | Exit 0 on success, 1 on command failure, 2 on usage error. |
| Exec | Headless without master key | Auto mode exits 2. Set `BRAVE_MASTER_KEY` and `BRAVE_MASTER_KEY_MODE=env`. |
| TUI | `/login nosuchprovider` | Message "unknown provider: nosuchprovider". No login starts. |
| TUI | Any slash command | Registered with `allow_when_locked=True`. Shows a message in the command center. |
| TUI | `/nosuch arg1` | Message "unknown command: /nosuch arg1". The footer stays. A bare `/nosuch` opens the palette, so add an argument. |
| TUI | `!echo <text>` | Output shows in the command center. |
| Exec | `exec` with no key, mode auto | Exit 2. Names `BRAVE_MASTER_KEY`. Gives a `fix:` line. |
| Exec | `exec` with `--config <missing>` | Exit 2. Names the file. Gives a `fix:` line. |
| Exec | `terminal:run` | Passes the shell exit code through. `--timeout` gives exit 124 and `timed_out: true`. Needs `brave_tui` loaded. |
| Exec | `auth:check` with no provider | Exit 2. Argparse "required: provider". |
| Exec | `auth:check bogus` | Exit 2. Lists `available: marketplace`. |
| Extension | `extension init/validate/package` | Init creates files. Validate prints `valid:`. Package writes `dist/<name>-1.0.0.zip`. A missing `entry_point` exits 1. |
| CLI | Bad `--master-key-mode` or `serve --port` | Exit 2. Names the bad value. |
| CLI | `session use <missing>` | Exit 1. Active session stays the same. |
| Auth | `auth:popup:basic --username u --password p` | Exit 0. Prints `password=********`. The password never appears in output, with or without `--json`. Pass flags, not `key=value`. |
| Auth | `auth:popup:basic --username ""` | Exit 2. "basic auth requires username and password". `fix:` line. |
| Auth | `auth:popup:<unknown>` | Exit 2. "unknown command". Lists the popup commands. |
| Workflow | `workflow:list --json` | Exit 0. Lists `draft_summary` with its input schema. |
| Workflow | `workflow:run` with no id | Exit 2. Argparse "required: workflow_id". |
| Workflow | `workflow:run nosuch` | Exit 2. Message on stdout: "unknown workflow: 'nosuch'". |
| Workflow | `workflow:resume nosuch` | Exit 2. Message on stdout: "no checkpoint for run". `fix:` line. |
| Workflow | `workflow:run draft_summary` without `brave-harness-copilot` | Exit 1. Names `agents.invoke.copilot` and the extension to enable. Set `extensions: brave-workflows: runs_dir` to a scratch path. The default runs dir is cwd-relative `.brave/workflow-runs`. |
| Marketplace | `marketplace:sources` and `marketplace:list` with no sources | Exit 0. "no marketplace sources configured". "catalog contains no extensions". |
| Marketplace | `marketplace:install` with no name | Exit 2. "missing required input(s) for marketplace:install: name". |
| CLI | `exec --log-level <bad>` and `exec --master-key-mode <bad>` | Exit 2. Argparse lists the valid choices. `--log-level debug` emits DEBUG lines. TC-43. |
| CLI | `brave <missing source path>` (default run) | Exit 2. Names the path. `fix:` line. No traceback. TC-45. |
| HTTP | `http:get` and `http:request` with `extensions: brave-http-client: base_url` | GET 200 prints the body. 404 exits 1. POST to a static server exits 1 (501). A bad method exits 2 (argparse choices). A server down exits 1. |
| Serve | `serve --host --port -- <ext>` | Root returns 200. A busy port exits 1 with an `error:` line and a `fix:` line. TC-37 passes. |
| Auth | `auth:providers` | Lists `marketplace`. JSON gives `{"providers": [...]}`. |
| Auth | `auth:popup:mode` with no kind | Exit 2. Names `kind` and prints the fix `brave exec auth:popup:mode --kind <value>`. |
| Auth | `auth:popup:mode --kind <value>` (fix hint form) | Exit 0 for a valid kind. TC-38 passes. The `kind=<value>` form is not a CLI form. It works only in `/name key=value` slash commands. |
| Marketplace | `marketplace:install --name <x>` and `marketplace:uninstall --name <x>` with unknown names | Exit 2. "fix: run marketplace:list" and "is not tracked". A positional name exits 2. |
| Session | `session new ""` and `session new x --cwd <missing>` | Exit 1 with an error and a `fix:` line. Blank names and missing `--cwd` are not auto-named or silently accepted. TC-40 passes. |
| Session | `session show` and `session delete` with a missing name | Exit 1. |
| Extension | `extension test` with no `tests/` folder | Exit 1. Names the path. `fix:` line. |
| Extension | `extension test` with a passing or failing suite | Exit 0 or non-zero. Help for `run` and `test` exits 0. |
| TUI | `/tui:status`, `/tui:logs`, `/notifications`, `/session:list`, `/extensions:list`, `/tui:help` | Status: "runtime healthy". Logs: "runtime activity". Notifications opens the Notification Center. Extensions lists `general` and `brave-http-client`. Help: "Engine discovers extensions". Press Escape before each command. |
| TUI | `/extension:settings`, `/extension:enable`, `/extension:remove`, `/extension:set`, `/extension:reset`, `/extension:install`, `/updates:install` with no argument | Each prints its usage line, e.g. "usage: /extension:enable <name>". `/extension:settings nosuch` gives "unknown extension". `/extension:enable general` gives "always enabled". TC-46. |
| TUI | `/extension:settings` with no name | Opens the Extension Settings help panel. Press Escape before the next command. | Its manifest depends on `pypi:brave-extension-brave-http-client==0.1.0`, which does not resolve. Loading it fails. |
| Proxy | `proxy:env` with an unlisted, whitelisted, or `--no-proxy` extension; `--json`; bad scheme; no proxy URL; bad `--purpose` | Unlisted extension prints "No proxy is applied." Whitelisted extension gets HTTP_PROXY, HTTPS_PROXY, ALL_PROXY, and NO_PROXY. Bad input exits 2 with a `fix:`-style error. TC-47 passes. |
| Proxy | `proxy:preflight <provider>` against a local target, a 404 target, and an unknown provider | Reachable target prints "lab responded with HTTP 200" and exits 0. A 404 exits 1. An unknown provider exits 2 and lists the configured providers. Uses the `environment` auth type with a fake token and a local server. TC-48 passes. |
| TUI | `!printf 'bang-%s\n' ok23` | The output line `bang-ok23` shows in the bottom panel and the command center. The check must not match the typed text, which contains `bang-%s`. TC-23 passes. |
| TUI | `!printf 'row-%02d\n' $(seq 1 15)` | The box shows the last 10 lines and `5 earlier lines hidden`. Ctrl+O shows all lines. A second Ctrl+O collapses the box. TC-49 passes. |
| TUI | Two `!` commands, each followed by Ctrl+U | Each command adds a box, oldest first. Each box shows `⧉ copy`. Without Ctrl+U the second text appends to the first output and fails as an unknown command. TC-50 passes. |
| Not covered | `brave-harness-*`, marketplace pull from a live source, `auth:check` | Need a live harness, a network source, or device-code access to github.com. `auth:check` exits 1 with an SSL error offline. | Need a live harness, a network source, or device-code access to github.com. `auth:check` exits 1 with an SSL error offline. |
| Defect | TUI with `--config <missing>` | Exit 2 with `error:` and a `fix:` line. No traceback. TC-18 passes. |

The list grows as you add tests. Keep each row true for the current code.
