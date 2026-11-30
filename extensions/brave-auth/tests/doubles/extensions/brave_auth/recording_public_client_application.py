from doubles.extensions.brave_auth.fake_msal_app import FakeMsalApp


class RecordingPublicClientApplication:
    """Replaces msal.PublicClientApplication and records each created app."""

    def __init__(self) -> None:
        self.created: list[FakeMsalApp] = []

    def __call__(self, client_id=None, authority=None, verify=True, **kwargs) -> FakeMsalApp:
        del kwargs
        app = FakeMsalApp(client_id=client_id, authority=authority, verify=verify)
        self.created.append(app)
        return app
