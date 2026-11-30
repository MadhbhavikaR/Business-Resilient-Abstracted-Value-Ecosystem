from doubles.extensions.brave_auth.fake_msal_app import FakeMsalApp


class BrowserAppVerificationUriComplete(FakeMsalApp):
    def initiate_device_flow(self, scopes=None):
        data = super().initiate_device_flow(scopes)
        data["verification_uri_complete"] = "https://example.com/device-complete"
        return data
