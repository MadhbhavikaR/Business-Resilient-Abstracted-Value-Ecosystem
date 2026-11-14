# /extension:settings

## Synopsis

`/extension:settings [extension-name]`

## Description

Opens extension settings. Without arguments it lists installed extensions.
With an extension name it opens a full-page table editor with:

- flattened dotted keys for nested config values (example: `providers.marketplace.flow`)
- typed validation against default value types
- mandatory description column resolved from extension `config.yaml` `settings_schema`
- searchable key list (type in the search field; press `/` to focus it)
- grouped key jump (`G` cycles top-level key groups such as `providers`, `api`, `root`)
- per-row reset to default (`Default` column button or `D`)
- pagination (`N` next page, `P` previous page)
- back navigation (`Esc` or `B`)

### Built-in framework settings entry

Use `/extension:settings general` to edit framework-level settings (not tied to a plugin), including:

- `log.level`
- `general.log.file.*`
- `general.update.repository`
- `general.update.check.enabled`
- `general.update.check.interval_hours`
- `general.shared_files.ttl_minutes` (default `3600`; takes effect after TUI restart)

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
