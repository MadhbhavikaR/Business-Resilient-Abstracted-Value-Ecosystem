# Workflow host process registry and RunPort adapter

## Architecture boundary

The workflow engine does not launch OS processes. `SQLiteProcessRegistry`
provides durable single-host ownership and lifecycle storage;
`DurableRunPort` adapts that journal to the engine's `RunPort` contract;
`HostProcessBackend` is the platform-specific security and process-control
boundary that the BRAVE host must provide.

The SQLite database uses WAL, FULL synchronous writes, transactional
reservations/transitions, and a busy timeout. It requires durable local storage
and is not a distributed coordination service or a shared-network-filesystem
database.

## Adapter guarantees

- Stable `runId:taskPath` keys are reserved transactionally before launch.
- Repeated starts reuse the registry's process identity.
- If a host crashes after launch but before the identity is attached, the
  adapter calls `find_by_key`. If the backend cannot recover the process, the
  adapter refuses to launch a duplicate.
- Process status is read from the host backend and terminal results/errors are
  persisted in the registry.
- Awaited execution delegates to a backend method that explicitly accepts the
  stable idempotency key.
- Expiry can only be shortened; the shortened deadline is persisted and sent
  to the backend for enforcement.
- Orphan cleanup and run cancellation terminate backend-owned processes and
  persist cancellation.

## Required HostProcessBackend behavior

The host must implement this protocol using its actual process/container
runtime. It must:

1. Validate a strict host-owned execution policy; do not accept arbitrary
   shell strings or untrusted executable paths.
2. Atomically associate each run/key with a durable process identity during
   launch, so `find_by_key` can recover a spawn that preceded an adapter crash.
3. Verify process ownership when inspecting or terminating a process; protect
   against stale/reused operating-system identifiers.
4. Terminate the complete process tree, not just a parent process.
5. Enforce maximum lifetime and shortened task deadlines after host restart.
6. Capture stdout/stderr with hard byte limits and redact configured secrets.
7. Persist enough output/result metadata to recover completion after the
   adapter restarts.
8. Implement `execute_idempotent` with atomic deduplication for side effects.
9. Treat terminate, expiry, and repeated status inspection as idempotent.

## Remaining host-runtime work

This PR adds the reusable adapter and fake-backend tests, not a platform-specific
OS process backend. No production backend is wired into the extension factory:
the embedding BRAVE host must inject `DurableRunPort` with a compliant
`HostProcessBackend` and durable database path. The repository currently has
no approved executable policy, process/container runtime, ownership metadata
format, or output-retention policy from which a safe concrete launcher can be
implemented. Consequently, OS launch, process-tree termination, persistent
output capture, and actual post-restart process discovery remain host
integration requirements; the adapter tests do not prove those OS guarantees.
