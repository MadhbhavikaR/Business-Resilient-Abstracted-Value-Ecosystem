# Core secrets

This page explains how BRAVE stores secret values. It explains the master key, the storage files, the lock state, and how an extension reads a secret.

## Summary

- BRAVE stores secrets in an encrypted file named `secrets.enc`.
- A master key unlocks the file. The master key is held only in memory while the store is unlocked.
- The host provides the store to extensions as the service `secrets.store`.
- An extension must not store secrets in `config.yaml` or in plain text.

## Where the files are

| File | Purpose |
| --- | --- |
| `<BRAVE_HOME>/secrets.enc` | The encrypted secret store. |
| `<BRAVE_HOME>/<stem>.key` | The key file. It exists only in `managed` mode. |

The variable `BRAVE_HOME` sets the folder. When it is not set, the folder is `~/.brave`.

## Master key modes

Set the mode with the `--master-key-mode` option of `brave exec`, or with the variable `BRAVE_MASTER_KEY_MODE`.

| Mode | How the master key is found |
| --- | --- |
| `auto` | The host selects a mode. This is the default. The selection rules were not verified on a live host. |
| `prompt` | The host asks for the master key in the terminal. |
| `env` | The host reads the master key from the variable `BRAVE_MASTER_KEY`. |
| `managed` | The host stores the master key in the key file `<stem>.key`. |

Use `env` for scripts and tests. Set `BRAVE_MASTER_KEY` before you run the command:

```bash
export BRAVE_MASTER_KEY='use-a-long-random-value-here'
export BRAVE_MASTER_KEY_MODE=env
```

Do not put the master key in a file that you commit to source control.

## The lock state

The store unlocks when the host gives it the master key.

The host sets a session timeout with `configure_session_timeout`. When no timeout is set, the store does not lock on its own.

The auth extension blocks its work while the store is locked. It uses the `secrets.locked` block. See [core-bus.md](./core-bus.md).

## Store methods

These methods belong to the host store. The service `secrets.store` gives your extension this object.

| Method | Purpose |
| --- | --- |
| `unlock(master_key, confirm_master_key=None)` | Unlock the store. Pass a confirmation when the store is new. |
| `lock()` | Lock the store. |
| `unlocked` | Property. `True` when the store is unlocked. |
| `requires_master_key` | Property. `True` when the store needs a master key. |
| `needs_master_key_setup` | Property. `True` when the store has no master key yet. |
| `names()` | Return the names of all secrets. |
| `get(name)` | Return the value of one secret. |
| `set(name, value)` | Save the value of one secret. |
| `delete(name)` | Delete one secret. |
| `seal(plaintext, aad)` | Encrypt bytes with the store key. The `aad` value binds the data to a context. |
| `open_sealed(blob, aad)` | Decrypt bytes that `seal` created. The `aad` value must match. |
| `extend_session()` | Restart the session timeout. |
| `seconds_until_lock()` | Return the seconds left before the store locks, or `None`. |

Example of an extension that reads a secret:

```python
def on_activate(self) -> None:
    store = self._services.get("secrets.store")
    if not store.unlocked:
        raise RuntimeError("The secret store is locked.")
    self._token = store.get("greeter.api-token")
```

Use a name that identifies your extension, for example `greeter.api-token`.

## Cryptography

The store uses AES-GCM for encryption. It derives the key from the master key with PBKDF2. The session check uses PBKDF2 with SHA-512 and 600000 iterations. Read `src/brave/core/secrets` for the exact format. The format is not verified on a live host.

## Not verified on a live host

- The default session timeout. The code sets no timeout until the host calls `configure_session_timeout`.
- The unlock and lock flow in the terminal. This page was not checked with a live terminal session.
- The store file format and the key file format. These were read in code only.
