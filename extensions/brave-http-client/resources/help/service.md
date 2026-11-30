# brave-http-client service

Provides the `http.client` service for foundational REST interactions.

## Highlights

- Relative URL support via configured base URL.
- Broad request body support (`json_body`, `form_body`, raw/body payloads, custom content-type).
- Compression support (`Accept-Encoding: gzip`, gzip request compression, gzip response decode).
- Dynamic headers (header values can be callables), header propagation controls.
- Redirect controls (`allow_redirects`, `max_redirects`).
- Explicit timeout and connection error classes.
