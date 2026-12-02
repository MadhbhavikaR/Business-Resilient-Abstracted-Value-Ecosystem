# BRAVE extensions

This directory contains first-party extensions. Each extension adds services or user features to BRAVE.

Each extension has its own manifest, settings, source code, tests, and user help. Read the extension guide before you build or change an extension.

## Extension catalogue

| Extension | Purpose | Documentation |
|---|---|---|
| `brave-auth` | Credential flows and the shared authentication service. | [Overview](./brave-auth/docs/README.md) · [API](./brave-auth/docs/api.md) · [Configuration](./brave-auth/docs/configuration.md) |
| `brave-browser-cdp` | Browser capture and analysis. | [Overview](./brave-browser-cdp/docs/README.md) · [API](./brave-browser-cdp/docs/api.md) · [Help](./brave-browser-cdp/resources/help/README.md) |
| `brave-harness-copilot` | GitHub Copilot CLI integration for agent requests. | [Overview](./brave-harness-copilot/docs/README.md) · [API](./brave-harness-copilot/docs/api.md) |
| `brave-http-client` | Shared HTTP requests for other extensions. | [Overview](./brave-http-client/docs/README.md) · [API](./brave-http-client/docs/api.md) · [Configuration](./brave-http-client/docs/configuration.md) |
| `brave-marketplace` | Release catalog browsing and extension installation. | [Overview](./brave-marketplace/docs/README.md) · [API](./brave-marketplace/docs/api.md) · [Catalog format](./brave-marketplace/docs/catalog-format.md) |
| `brave-mcp` | Access to BRAVE commands through MCP clients. | [Overview](./brave-mcp/docs/README.md) · [API](./brave-mcp/docs/api.md) · [Client setup](./brave-mcp/docs/client-setup.md) |
| `brave-proxy` | Outbound proxy settings and connection checks. | [Overview](./brave-proxy/docs/README.md) · [API](./brave-proxy/docs/api.md) |
| `brave-site-extender` | Generate an extension from a captured website flow. | [Overview](./brave-site-extender/docs/README.md) · [API](./brave-site-extender/docs/api.md) |
| `brave-terminal` | Run shell commands from the command center. | [Overview](./brave-terminal/docs/README.md) · [API](./brave-terminal/docs/api.md) · [Configuration](./brave-terminal/docs/configuration.md) |
| `brave-workflows` | Run and resume Serverless Workflow definitions. | [Overview](./brave-workflows/docs/README.md) · [API](./brave-workflows/docs/api.md) |
| `brave_tui` | The interactive terminal interface and command center. | [Overview](./brave_tui/docs/README.md) · [API](./brave_tui/docs/api.md) |

## Build an extension

Start with the [extension development guide](../docs/architecture/extension-guide.md). Use the [extension authoring rules](../docs/architecture/extension-authoring-rules.md) as the release checklist.

## Documentation types

- `docs/` explains the extension design, settings, and service contract.
- `resources/help/` contains instructions for people who use the extension.
- `AGENTS.md` contains repository instructions for coding agents.
