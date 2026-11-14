# workflow-dsl-demo manual

Reference docs for the `workflow-dsl-demo` composite wizard extension.

## Pages

- [Composite onboarding wizard](workflow.md)

## Command line

Run the workflow commands without the TUI. Use `--help` for the full options. This extension
needs `component-playground` and `inter-extension-communication-demo` as sources too.

```shell
E=./examples/extensions
BRAVE="brave exec --extension $E/workflow-dsl-demo --extension $E/component-playground --extension $E/inter-extension-communication-demo"
$BRAVE --list
$BRAVE workflow-dsl-demo:workflows
$BRAVE workflow-dsl-demo:sdk_onboarding:inputs --help
$BRAVE workflow-dsl-demo:sdk_onboarding:inputs --track ui --developer Ada
$BRAVE workflow-dsl-demo:sdk_onboarding:inputs:save --developer Ada
$BRAVE workflow-dsl-demo:inputs sdk_onboarding --json
$BRAVE workflow-dsl-demo:inputs:save sdk_onboarding --input-json '{"track": "ui"}'
$BRAVE workflow-dsl-demo:inputs:saved sdk_onboarding
$BRAVE workflow-dsl-demo:inputs:clear sdk_onboarding
```

Each input of a workflow is a flag on `workflow-dsl-demo:<workflow_id>:inputs`. Enum inputs
list their values in `--help`. Use `--input-json` for any input that has no flag. Its value is inline JSON or the path of a
JSON file.

Input order: command-line or `--input-json` values, then saved values, then defaults. The
command never prompts. A required input that has no value stops the command with exit code `1`.
The message names the missing inputs. Supply them with flags or `--input-json`. Saved values
are encrypted and need the master password. Set `BRAVE_MASTER_KEY_MODE=env` and
`BRAVE_MASTER_KEY`, or use `--master-key-mode prompt`. `inputs:saved` prints names only.

Exit codes: `0` success, `1` a missing input, the workflow, or the store failed, `2` a usage or
invalid input error.

## Quick command walkthrough

```text
/workflow-dsl-demo:start
/workflow-dsl-demo:step-next
/workflow-dsl-demo:step-next
/workflow-dsl-demo:summary
/workflow-dsl-demo:dsl sdk_onboarding developer="Your Name" track=integration
/workflow-dsl-demo:usecases
```

Screen composition:

- The use case showcase is built from `src/workflow_dsl_demo/workflow_screen/workflow_usecase_catalog.py`
  with the SDK `UseCaseAccordionBuilder`.
- Summary and step page copy/templates are sourced from
  `src/workflow_dsl_demo/workflow_screen/components/*.bsml`.
- Python code handles workflow execution, navigation wiring, and data binding.
