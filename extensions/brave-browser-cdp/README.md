# brave-browser-cdp

Capture a website session in Edge, Chrome, or Brave. The extension records page structure, screenshots, and API request details. It can compare captured API calls with an OpenAPI or Swagger specification.

## Workflow

1. Run `webui:capture` to open a page and record the interaction.
2. Run `webui:analyze` to create a page flow and screen specifications.
3. Review the generated files before using them to build an extension.

Without an API specification, analysis still creates the page flow. It lists API calls that it could not match.

## Documentation

- [Developer overview](./docs/README.md)
- [API reference](./docs/api.md)
- [Capture help](./resources/help/webui-capture.md)
- [Analysis help](./resources/help/webui-analyze.md)
- [User help index](./resources/help/README.md)

## Security

This extension does not read or store tokens. It uses [brave-auth](../brave-auth/docs/README.md) when an API specification URL requires authentication.
