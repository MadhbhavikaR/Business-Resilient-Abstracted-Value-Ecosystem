# BRAVE Documentation Guide

This folder is the operator/developer documentation boundary for BRAVE.  
It explains runtime contracts, extension architecture, and SDK reference generation.

## Audience

- **Extension authors**: read architecture contracts and extension authoring rules.
- **Runtime maintainers**: read core + engine + TUI architecture pages and ADRs.
- **SDK consumers**: use generated API references from Sphinx output.

## Contents

- [architecture/](./architecture): architecture and runtime contracts
- [adr/](./adr): architecture decision records (ADRs)
- [specs/](./specs): agent-oriented implementation plans and execution specs
- [specs/agent-coding-execution-rules.md](./specs/agent-coding-execution-rules.md): mandatory coding and handoff execution rules
- [sphinx/](./sphinx): Sphinx source for generated SDK API references
- [bsml.md](./bsml.md): BSML tags and event attribute reference
- [architecture/agent-coding-framework.md](./architecture/agent-coding-framework.md): agent coding framework map
- [architecture/repository-architecture.md](./architecture/repository-architecture.md): end-to-end architecture map and diagrams

## Source of truth map

- Project setup and run flow: [../README.md](../README.md)
- Runtime/extension architecture contracts: [architecture/](./architecture)
- Decision history and trade-offs: [adr/](./adr)
- Execution plans and implementation constraints: [specs/](./specs)
- API signatures and docstrings: [sphinx/api/](./sphinx/api)

## Recommended reading order

1. [../README.md](../README.md)
2. [architecture/core-extensions.md](./architecture/core-extensions.md)
3. [architecture/engine.md](./architecture/engine.md)
4. [architecture/repository-architecture.md](./architecture/repository-architecture.md)
5. [architecture/tui.md](./architecture/tui.md)
6. [architecture/foundational-extensions.md](./architecture/foundational-extensions.md)
7. [architecture/extension-authoring-rules.md](./architecture/extension-authoring-rules.md)
8. [architecture/agent-coding-framework.md](./architecture/agent-coding-framework.md)

## Generate API documentation

```bash
uv run --system-certs sphinx-build -b html docs/sphinx docs/sphinx/_build/html
```

Generated HTML entrypoint:

- [sphinx/_build/html/index.html](./sphinx/_build/html/index.html)
