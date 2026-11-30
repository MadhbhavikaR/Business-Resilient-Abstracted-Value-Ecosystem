# /status:threads

## Synopsis

`/status:threads`

## Description

Shows a table of every runtime worker and every live Python thread.

Columns:

- `SOURCE`: extension that spawned the worker, or `os-thread` for a Python thread.
- `STATUS`: `running`, `completed`, `cancelled`, or `failed` for workers. `alive` or `daemon` for OS threads.
- `THREAD ID`: first 8 characters of the worker id, or `os:<ident>` for OS threads.
- `NAME`: worker name, or thread name.
- `STARTED (UTC)`: worker start time.
- `ELAPSED`: run time for running workers. Total run time for finished workers.
- `LAST EVENT`: last `runtime.worker.*` event seen for the worker.
- `ERROR`: error text for failed workers. Truncated to 60 characters.

## See Also

[`/status`](status.md), [`/logs`](logs.md)
