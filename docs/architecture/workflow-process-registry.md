# Workflow host process registry

## Scope

The workflow engine's RunPort is a host boundary. The engine does not own OS
process creation, process groups, containers, credentials, or resource limits.
This package now includes a SQLite persistence primitive that a concrete host
supervisor can use for its process journal.

SQLiteProcessRegistry stores:

- a unique reservation for each (workflow run, idempotency key);
- the host process identifier and lifecycle state;
- creation, update, and absolute maximum-lifetime timestamps;
- terminal stdout/stderr/exit-code results or failure text;
- queries for processes not represented by the active workflow checkpoint.

The database uses SQLite WAL, FULL synchronous writes, a busy timeout, and
transactional reservation/transition operations. It is intended for a single
host with durable local storage. Do not put the database on a shared network
filesystem or treat it as a distributed coordination service.

## Required host-supervisor protocol

1. Call reserve_start(run_id, idempotency_key, max_lifetime_seconds) before
   launching anything. Only the caller receiving newly_reserved=true may begin
   a first launch.
2. Persist a stable host process identity with attach_process before returning
   ProcessHandle to the workflow engine.
3. On a repeated key, return the already-registered process; never launch a
   second process merely because a workflow checkpoint lacks its handle.
4. Monitor the process and persist completed, failed, expired, missing, or
   cancelled through transition. Completed results must contain stdout, stderr,
   and an integer exit code.
5. On recovery, reconcile starting records with the OS/container supervisor.
   A starting record is ambiguous: the host may have crashed after spawning
   but before recording the process identity. Do not blindly relaunch it.
6. Compare list_orphans(run_id, active_checkpoint_keys) with host-owned process
   groups, then terminate orphan process trees and persist their terminal state.
7. Run expiry enforcement continuously. expire_due records an expired state,
   but does not itself terminate a process; the supervisor must kill the
   complete process tree and persist the observed terminal outcome.
8. On run cancellation or host shutdown, terminate all owned process trees and
   persist cancellation idempotently.

## Explicit limitations

This commit does not implement a RunPort adapter, OS process launch, process
identity recovery, process-tree termination, sandboxing, output streaming or
capture truncation, environment/secret redaction, or a background expiry
worker. Those require a concrete host runtime and platform policy. The registry
is a durable journal primitive, not a process supervisor, and must not be
advertised as providing exactly-once OS process creation: a crash between
spawn and attach_process remains an ambiguous launch that the host must
reconcile.

The host must also cap stdout/stderr while collecting output; storing unbounded
child output in SQLite is not safe. It must apply stricter per-task deadlines
and a configured maximum process lifetime, and may only shorten the lifetime
after the initial reservation.
