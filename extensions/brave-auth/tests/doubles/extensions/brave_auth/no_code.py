from doubles.extensions.brave_auth.fake_msal_app import FakeMsalApp


class NoCode(FakeMsalApp):
    def initiate_device_flow(self, scopes=None):
        return {"error": "invalid_scope", "error_description": "AADSTS14508"}
