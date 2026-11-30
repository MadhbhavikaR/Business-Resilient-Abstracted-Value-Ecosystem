# Core secrets

Scope: where the secret store keeps its files, the master key modes, the lock state, the store methods, and how an extension reads a secret.

## Summary

- BRAVE stores secrets in an encrypted file named `secrets.enc`.
- A master key unlocks the file. The master key is kept in memory while the store is unlocked.
- The host provides the store to extensions as the service `secrets.store`.
- Store secrets with `secrets.store`. Do not store secrets in `config.yaml`.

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
| `auto` | The default. The host uses the first source that applies: the config key `security.master_key.mode`, then `BRAVE_MASTER_KEY_MODE`, then `BRAVE_MASTER_KEY`, then a terminal prompt. When no source applies, the command fails. |
| `prompt` | The host asks for the master key in the terminal. |
| `env` | The host reads the master key from the variable `BRAVE_MASTER_KEY`. |
| `managed` | The host stores the master key in the key file `<stem>.key`. The host creates the key file when it does not exist. |

Use `env` for scripts and tests. Set `BRAVE_MASTER_KEY` before you run the command:

```bash
export BRAVE_MASTER_KEY='use-a-long-random-value-here'
export BRAVE_MASTER_KEY_MODE=env
```

Do not put the master key in a file that you commit to source control.

## The lock state

The store unlocks when the host gives it the master key.

The host sets a session timeout with `configure_session_timeout`. When no timeout is set, the store does not lock on its own. The store does not start the session clock in `managed` mode.

The brave-auth extension checks the store lock before its work. It uses the `secrets.locked` gate. See [core-bus.md](./core-bus.md).

## Store methods

The service `secrets.store` gives your extension the store object.

| Member | Purpose |
| --- | --- |
| `unlock(master_key, *, confirm_master_key=None)` | Unlock the store. Pass `confirm_master_key` when you set up a new master key. |
| `lock()` | Lock the store. |
| `unlocked` | Property. `True` when the store is unlocked. |
| `requires_master_key` | Property. `True` when the store needs a master key. |
| `needs_master_key_setup()` | Return `True` when first-time setup needs key confirmation. |
| `names` | Property. Return the names of all secrets. |
| `get(name)` | Return the value of one secret. |
| `set(name, value)` | Save the value of one secret. |
| `delete(name)` | Delete one secret. |
| `seal(plaintext, aad)` | Encrypt bytes with the store key. The `aad` value binds the data to a context. |
| `open_sealed(blob, aad)` | Decrypt bytes that `seal` created. The `aad` value must match. |
| `extend_session()` | Restart the session timeout. |
| `seconds_until_lock()` | Return the seconds left before the store locks, or `None`. |

Example of an extension that reads a secret:

```python
def run(self, context) -> list:
    store = context.services.get("secrets.store")
    if not store.unlocked:
        raise RuntimeError("The secret store is locked.")
    token = store.get("greeter.api-token")
    return []
```

Name each secret with the extension name as a prefix, for example `greeter.api-token`.

## Cryptography

The store encrypts the secrets file with AES-GCM. It derives the key with PBKDF2-HMAC-SHA256 and 480000 iterations. The master-key check uses PBKDF2-HMAC-SHA512 and 600000 iterations.
