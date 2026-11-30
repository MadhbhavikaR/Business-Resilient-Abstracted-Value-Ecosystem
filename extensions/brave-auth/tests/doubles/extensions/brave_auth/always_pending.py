from doubles.extensions.brave_auth.fake_msal_app import FakeMsalApp


class AlwaysPending(FakeMsalApp):
    def acquire_token_by_device_flow(self, flow):
        self.calls += 1
        return {"error": "authorization_pending", "error_description": "still pending"}
