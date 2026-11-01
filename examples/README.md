# BRAVE SDK Example Extensions

This folder contains production-style reference extensions for SDK consumers.

## Included extensions

1. `component-playground`
   - one-component-per-page showcase
   - per-usecase accordion sections
   - split workspace rendering (left: rendered UI, right: BSML/TCSS/Python/payload)
   - strict validation and navigation patterns (`p`/`n`, Previous/Next)

2. `inter-extension-communication-demo`
   - direct extension-to-extension capability collaboration
   - shared-file metadata and read-preview capabilities
   - explicit read/write command surface for developers

3. `workflow-dsl-demo`
   - manual step-by-step workflow execution
   - orchestration across peer extension capabilities
   - workflow summary persisted in runtime state
   - YAML DSL execution with variable interpolation and step chaining

## Run in CLI mode

```bash
./bin/brave-cli.sh examples/extensions
```

## Run in TUI mode with foundational stack

```bash
./bin/brave-cli.sh \
  extensions/http-client \
  extensions/auth \
  extensions/brave_tui \
  examples/extensions
```

Then run:

```text
/component-playground:overview
/component-playground:snippet status-footer
/component-playground:components
/component-playground:playground
/inter-extension-demo:path
/inter-extension-demo:read
/workflow-dsl-demo:start
/workflow-dsl-demo:dsl sdk_onboarding developer="Your Name" track=integration
```

## End-to-end walkthrough script

Use this sequence to verify the complete authoring showcase in one pass:

```text
# 1) Component showcase foundation
/component-playground:overview
/component-playground:components
/component-playground:playground

# 2) Component page navigation (keyboard)
n
n
p

# 3) Usecase-level interactive validation
/component-playground:demo input basic
/component-playground:demo input pattern
/component-playground:demo date-picker schedule

# 4) Direct inter-extension communication
/inter-extension-demo:write
/inter-extension-demo:path
/inter-extension-demo:read

# 5) Workflow DSL step-by-step orchestration
/workflow-dsl-demo:start
n
n
/workflow-dsl-demo:summary
/workflow-dsl-demo:dsl sdk_onboarding developer="Your Name" track=integration
```

Expected outcomes:

- Component pages open with left/right split.
- Left pane shows accordion usecases with rendered previews and run buttons.
- Right pane shows BSML + TCSS + Python logic + event payload details.
- `input pattern` rejects invalid keys and accepts `abc-123` style input.
- `date-picker schedule` accepts `YYYY-MM-DD` values and enforces ordering rules.
- Inter-extension demo writes metadata, then reads it back with preview.
- Workflow DSL opens step 1 first; each `n` advances to the next step and finally summary.
