# /extension:settings

## Synopsis

`/extension:settings [extension-name]`

## Description

Opens extension settings. Without an argument it shows a selector of installed extensions.
With an extension name it opens a full-page table editor with:

- flattened dotted keys for nested config values (example: `providers.marketplace.flow`)
- mandatory description column resolved from extension `config.yaml` `settings_schema`
- searchable key list (type in the search field; press `/` to focus it)
- grouped key jump (`g` cycles top-level key groups)
- per-row reset to default (`d`)
- pagination (`n` next page, `p` previous page)

### Built-in framework settings entries

Use `/extension:settings general` to edit framework-level settings (not tied to a plugin), including:

- `log.level`
- `general.log.file.path`
- `general.update.check.enabled`
- `general.update.check.interval_hours`
- `general.shared_files.ttl_minutes` (default `3600`)

Use `/extension:settings agents` to edit settings that every agents harness shares (for example Copilot and Pi). The entry appears only when the agents SDK is installed. It includes:

- `agents.popup_wait_seconds` (default `120`)
- `agents.stop_wait_seconds` (default `10`)
- `agents.handoff_retention_days` (default `30`)
- `agents.model_cache_ttl_seconds` (default `3600`). Copilot model list and reasoning levels are saved for this many seconds. `0` turns the cache off.

### Required config metadata

Each extension `config.yaml` should define:

```yaml
settings_schema:
  descriptions:
    exact:
      timeout: "Request timeout in seconds"
    regex:
      '^providers\.[^.]+\.flow$': "Auth flow for provider"
```

`exact` matches one dotted key. `regex` supports reusable descriptions for repeating key families.

## See Also

[`/extensions:list`](extensions-list.md), [`/extension:set`](extensions-set.md), [`/extension:reset`](extensions-reset.md), [`/extension:install`](extensions-install.md)
