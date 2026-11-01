## Extension Backlog

0. Enhance the http-client extension to support broad data types, compression, dynamic headers, redirect control, and request/response header propagation.
1. Convert the STTM Excel input into a standardized STTM YAML format.
2. Convert existing sync code into a slimmed-down extension: collibra_connect.
3. Build an extension for contract + STTM input as import.json.
4. Build an extension for contract_connect using oauth marketplace integration.
5. Build an extension for governance_connect using oauth marketplace integration.
6. Add operational data conversion support with XML handling.
7. Build product_dependency_scheduler extension.
8. Build visual_lineage_generator extension.
9. Build smart_synthetic_data extension.
10. Build ddl_generator extension.


## Example: contract-control Phase 1

Command shape:
- /contract:config <contract-id> [version] [sttm]

Flow intent:
1. Validate inputs (contract id required, semver optional, STTM optional).
2. Ensure valid OAuth token via oauth extension.
- Reuse active token if available.
- If unavailable, trigger device-code flow.
- Store/retrieve token securely.
3. If version is missing, resolve the latest version via contract metadata APIs + http-client.
4. Download governance metadata for the selected version.
5. Render results in TUI surfaces, then expand with workflow-specific presentation.

## Workflow Authoring Modes

For workflow extension developers:
1. Write orchestration in Python using SDK capabilities and runtime services.
2. Use workflow.yaml DSL to link extension commands and execution order.

Both modes should support TUI integration points so workflow steps can invoke extension-provided screens where needed.

## Near-Term Deliverables

1. Define and publish a standard CLI contract spec for all extensions.
2. Define workflow.yaml schema v1.
3. Implement contract-control phase 1 as a reference workflow extension.
4. Add tests for CLI-only execution and workflow orchestration paths.
