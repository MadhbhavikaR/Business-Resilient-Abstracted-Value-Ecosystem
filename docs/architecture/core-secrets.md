# Core Secrets

Encrypted per-user secret store and user-home directory resolution. Code lives in `src/brave/core/secrets/` with tests mirrored under `tests/core/secrets/`. The resolved home doubles as the root of the user-home config layer — see [Core Config](./core-config.md).

## Components

| Module | Class / function | Responsibility |
| --- | --- | --- |
| `home_path.py` | `BRAVE_HOME_ENV = "BRAVE_HOME"`, `brave_home(environ=None)` | Resolves the user-home directory: `$BRAVE_HOME` when set, else `~/.brave`; pure resolution (no creation side effect) |
| `secret_store.py` | `SecretStore(path=None, master_key=None, allow_managed_key=True)`; constants `MAGIC`, `SALT_LENGTH`, `NONCE_LENGTH`, `KEY_FILE_SUFFIX`, `PBKDF2_ITERATIONS`, `AAD` | Encrypted name → string store persisted at `<path>` (default `<brave_home>/secrets.enc`) |
| `session_secret_store.py` | `SessionSecretStore(path=None, master_key=None, allow_managed_key=...)` | Runtime unlockable proxy used for prompt/env login workflows without persisting master key material |

Public API of `SecretStore`: `.path`, `.names` (insertion-ordered tuple), `.get(name)`, `.set(name, value)`, `.delete(name)`, plus `len()` and `in`. `SessionSecretStore` exposes the same value API and adds `unlock(master_key)` for interactive runtime login flows.

## File format & key handling

- Layout: `MAGIC || salt(16) || nonce(12) || ciphertext`, where the ciphertext is AES-256-GCM over a JSON object mapping secret names to string values, sealed with constant AAD.
- The 32-byte master key derives via PBKDF2-HMAC-SHA256 (480,000 iterations); every save uses fresh random salt and nonce.
- With no explicit `master_key` and `allow_managed_key=True`, the store manages a sibling `<stem>.key` file next to it: created once with 32 random bytes on first use, then read back so state survives across processes.
- With `allow_managed_key=False`, callers must provide a master key explicitly (prompt/env/runtime login) and no key sidecar file is written.

## Permissions & atomicity

- The store directory is created (and existing dirs normalized) at mode 700; data and key files exist only after first use, each at mode 600.
- `set`/`delete` persist on every call via fresh temp file + replace, so readers never observe a torn write.

## Bootstrap & engine wiring

- `BootstrapCompositionRoot.build_secret_store(path=None, master_key=None, environ=None, allow_managed_key=True)` constructs the concrete store (creating `<brave_home>` when needed). Master key resolution order: explicit argument > non-empty `BRAVE_MASTER_KEY` environment variable (UTF-8 encoded) > managed sibling file (only when managed keys are enabled).
- `run.run_platform(..., master_key_mode="auto")` pre-registers `SessionSecretStore` as service `secrets.store`.
- `master_key_mode` supports:
  - `prompt` (interactive prompt)
  - `env` (`BRAVE_MASTER_KEY` only)
  - `managed` (sidecar key file)
  - `auto` (env first, then prompt on interactive terminals, otherwise managed)
- The TUI runtime also exposes `/login <master-key>` to unlock the session store in-memory when login is deferred.

## Logging

Metadata only — never values. Ready state (path + secret count) and set/delete events log at DEBUG with key names; managed master-key generation and undecryptable payloads warn on load. No secret value ever appears in a log line.
