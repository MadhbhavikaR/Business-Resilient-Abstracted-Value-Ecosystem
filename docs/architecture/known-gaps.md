# Known gaps

This page lists known differences between the documentation and the running code. It also lists features that the team has not verified on a live host.

Read this page before you rely on a feature in an extension. Each entry states the effect and the status.

## Status key

| Status | Meaning |
| --- | --- |
| Open | The gap exists. No fix is in place. |
| Not verified | The code exists. The team has not tested it on a live host. |

## CLI contract modules

| Gap | Effect for you | Status |
| --- | --- | --- |
| The `*_cli.py` modules that define `*CliContract` classes are declared by the layout rules. The runtime does not route them. Some CLI names and capability flags are declared but not used. | Do not depend on a declared CLI name to run a command. Use the documented `brave extension` commands. | Open |

## BSML events

| Gap | Effect for you | Status |
| --- | --- | --- |
| The `onchange` event is verified on `ol`, the accordion, and `textarea`. The dropdown is not verified. | Use `onclick` or a button for dropdown actions until the dropdown is verified. | Not verified |

## Agent harnesses

| Gap | Effect for you | Status |
| --- | --- | --- |
| The Copilot CLI protocol mapping (`map_record`, `final_text`) is not checked against a live run. | Treat Copilot run results as unverified until a live run confirms them. | Not verified |
| The pi RPC protocol shapes are not checked against a live run. | Treat pi run results as unverified until a live trace is captured. | Not verified |
| The Copilot harness does not send a cancel message. Stop kills the process. | A stopped Copilot run may lose output that the process had not written yet. | Open |
| The pi harness cancel path (cancel message, then kill) is not checked on a live host. | Use the pi harness with care for long runs until the cancel path is verified. | Not verified |

## Not verified on a live host

These features have tests or code. The team has not run them on a live host.

- Secrets store on a real system keychain.
- Interactive TTY prompts.
- Extension discovery from a real install.
- `brave://harness/invoke` with a real agent harness.
- `brave://validate/json-schema` on a live run.
- Workflow resume after an interruption.
- Workflow payload delivery at run time.
- TUI Previous and Next navigation.
- Live path autocomplete.
- The `checkbox` form kind.
- TUI playback.
- The `:invoke` mapping.
- `brave://capability` on a live host.
- Headless devtools. These need the master key.

## Flaky test

`tests/brave_tui_sdk/test_stage1_form_controls.py::test_stage1_form_submit_validation_and_reset_contracts` failed once in a full run and passed on the next run. The cause is not known. If it fails, run it alone and record the output.
