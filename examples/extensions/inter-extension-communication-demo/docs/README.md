# Inter-Extension Communication Demo Docs

This example shows direct extension-to-extension communication through shared capabilities. A writer extension publishes a path and writes a file. A reader extension uses the capability to read it back, without knowing the writer's internals.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Page: [writer](../resources/help/writer.md)

## Capabilities

- `inter.demo.write`: write the shared artifact.
- `inter.demo.path`: return the path of the shared artifact.
- `inter.demo.read`: read the shared artifact.
- Output type: `inter.demo.writer.record`.

## Settings (`extensions.inter-extension-communication-demo.*`)

- `message`: payload written into the shared demo file.
- `file_name`: name of the generated artifact (default: `hello-shared.json`).
- `relative_output_dir`: output directory, relative to the user home (default: `.brave/examples/sdk-demo`).

## Runtime modules

- `src/inter_extension_communication_demo/inter_extension_communication_demo_ext.py`: entry point and extension class.
- `src/inter_extension_communication_demo/inter_extension_communication_demo_writer_settings.py`: `WriterSettings`.
- `src/inter_extension_communication_demo/inter_extension_communication_demo_writer_record.py`: `WriterRecord`.
- `src/inter_extension_communication_demo/inter_extension_communication_demo_reader_report.py`: `ReaderReport`.
- `src/inter_extension_communication_demo/inter_extension_communication_demo_file_record.py`: `FileRecord`.
- `src/inter_extension_communication_demo/inter_extension_communication_demo_shared_file_store.py`: `SharedFileStore`.
- `src/inter_extension_communication_demo/inter_extension_communication_demo_shared_file_locator_service.py`: `SharedFileLocatorService`.

## Dependencies

- `component-playground==3.0.0`.

The workflow demo uses this extension as one of its peer steps. See [workflow-dsl-demo](../../workflow-dsl-demo/docs/README.md).
