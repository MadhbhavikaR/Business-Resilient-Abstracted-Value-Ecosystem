# brave-browser-cdp

The `brave-browser-cdp` extension records a website session in Edge, Chrome, or Brave. It captures the page structure, screenshots, and API request details. It can then compare the captured API calls with an OpenAPI or Swagger specification.

## Workflow

1. Run `webui:capture` to open a page and record the interaction.
2. Run `webui:analyze` to create a page flow and screen specifications.
3. Review the generated files before using them to build an extension.

Without an API specification, analysis still creates the page flow. It lists API calls that it could not match.

## Start here

- [API reference](./api.md): command inputs, outputs, and service capability.
- [Capture help](../resources/help/webui-capture.md): browser selection, flow scripts, and captured data.
- [Analysis help](../resources/help/webui-analyze.md): specification matching and output files.
- [User help index](../resources/help/README.md): command examples.

## Security

This extension does not read or store tokens. It uses brave-auth when an API specification URL requires authentication.

## Related extensions

- [brave-auth](../../brave-auth/docs/README.md)
- [brave-http-client](../../brave-http-client/docs/README.md)
