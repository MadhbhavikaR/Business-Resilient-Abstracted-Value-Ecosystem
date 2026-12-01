# brave-http-client API

This page describes the HTTP service and the command-line requests.

## Service

The extension provides the manifest capability `http.request` and the service key `http.client`.

Other extensions obtain the service from their context:

```python
client = context.services.get("http.client")
response = client.get("/items", caller="my-extension")
```

The service sends HTTP requests and returns an `HttpResponse`.

| Response member | Meaning |
|---|---|
| `ok` | True for a successful HTTP status. |
| `status` | HTTP status code. |
| `json` | Decoded JSON response when the response contains valid JSON. |

Use `json_body` for JSON requests and `form_body` for form requests. Do not set both.

## Commands

| Command | Inputs | Purpose |
|---|---|---|
| `http:get <path>` | Required path | Sends a GET request. |
| `http:request <method> <path>` | Required method and path; optional `--body` and `--content_type` | Sends a request with the selected method and raw body. |

A non-success HTTP response returns exit code 1.

## Configuration

See [Configuration](./configuration.md) for the base URL, timeout, TLS verification, and connection pool settings.

## Related pages

- [Overview](./README.md)
- [User help](../resources/help/README.md)
- [Service help](../resources/help/service.md)
