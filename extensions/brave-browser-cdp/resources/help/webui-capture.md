# webui:capture

Open a page in Microsoft Edge, Google Chrome, or Brave through the Chrome DevTools Protocol (CDP). Record the page elements, screenshots, and API calls.

## Inputs

| Input | Required | Default | Meaning |
|---|---|---|---|
| `url` | yes | none | Start page. Must start with `https://` or `http://`. |
| `output` | yes | none | Capture directory. The command writes `capture.json` and `screenshots/`. |
| `flow` | no | empty | Flow script file (YAML or JSON). Runs after the start page loads. |

## Settings used

- `browser`: browser to drive. `auto` uses the first installed of Edge, Chrome, or Brave.
- `browser_path`: optional full path to the browser executable. Leave it empty to auto-detect.
- `cdp_port`: CDP port on 127.0.0.1.
- `profile_dir`: browser profile. Log in to the site in this profile before the capture.
- `capture_timeout_seconds`: wait time for the browser and page loads.

## Flow script

```yaml
steps:
  - action: fill
    selector: "#email"
    value: "demo@example.test"
  - action: click
    selector: "button[type=submit]"
  - action: wait
    seconds: 2
  - action: goto
    url: "https://example.test/dashboard"
```

| Action | Keys | Effect |
|---|---|---|
| `goto` | `url` | Open the URL. |
| `click` | `selector` | Click the element. |
| `fill` | `selector`, `value` | Type the value. The value is not stored in the capture. |
| `wait` | `seconds` | Wait. Maximum 30 seconds. |

A script holds at most 50 steps.

## What is stored

- Page path, title, and the visible fields, actions, and links. Values are not stored.
- Screenshot per distinct page path.
- API calls made by the page: method, path, query keys, status, and JSON shape of the request and response.
- Tokens, cookies, and `Authorization` headers are never stored. Secret-like keys are stored as `redacted`.

## Errors

- `No browser found for <browsers>. Fix: install one, or set browser_path in the extension settings`.
- `Browser did not open the CDP endpoint on port <port>`. Fix: close other browser windows that use the same profile, or change `cdp_port`.
- `Playwright is not installed`. Fix: install the extension dependencies with `uv sync`.
- `flow step <n> ...`. Fix: correct the step named in the message.

## Example

```shell
brave exec --extension . webui:capture --url https://example.test --output ./capture
```
